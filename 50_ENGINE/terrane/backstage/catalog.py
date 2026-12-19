"""A catalog read from a file or from Backstage itself."""

from __future__ import annotations

import http.client
import ipaddress
import json
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any, List, NamedTuple, Optional, Tuple

from ..loader import ModelFileError, read_data_file
from .settings import TOKEN_ENV, CatalogError

#: The catalog's paged entities query, under the Backstage backend's address.
ENTITIES_PATH = "/api/catalog/entities/by-query"
#: A body larger than this is refused rather than held in memory: a page of
#: entities is a few megabytes, and a server that never stops is not a catalog.
MAX_PAGE_BYTES = 64 * 1024 * 1024
#: Pages read before the fetch gives up on a server whose cursors never end.
MAX_PAGES = 10000


class Catalog(NamedTuple):
    entities: List[dict]
    #: Entries that were not well-formed entities and were left out.
    skipped: int
    source: str
    #: Entities listed again after their first listing, left out.
    repeats: int = 0


def entity_ref(entity: dict) -> str:
    """`<kind>:<namespace>/<name>`, lower case, namespace `default` when absent."""
    meta = entity.get("metadata") or {}
    namespace = str(meta.get("namespace") or "default")
    return f"{entity['kind']}:{namespace}/{meta['name']}".lower()


def _well_formed(entry: Any) -> bool:
    if not isinstance(entry, dict) or not isinstance(entry.get("kind"), str) or not entry["kind"].strip():
        return False
    meta = entry.get("metadata")
    name = meta.get("name") if isinstance(meta, dict) else None
    return isinstance(name, str) and bool(name.strip())


def _catalog(entries: List[Any], source: str) -> Catalog:
    """The well-formed entries, each entity once. Read twice, an entity
    contested its own record with itself, and the held-back sentence read
    "It and  both claim"; the first listing is kept, as Backstage keeps one
    entity per ref, and the repeats are counted as the malformed are."""
    entities: List[dict] = []
    seen = set()
    malformed = 0
    for entry in entries:
        if not _well_formed(entry):
            malformed += 1
            continue
        entity = _normalized(entry)
        ref = entity_ref(entity)
        if ref not in seen:
            seen.add(ref)
            entities.append(entity)
    return Catalog(entities, malformed, source, len(entries) - malformed - len(entities))


def left_out(catalog: Catalog) -> List[str]:
    """What the reader left out, a line per reason, said alike by the drift
    report's command and the pull's."""
    lines = []
    if catalog.skipped:
        lines.append("%d entr%s left out: not an entity with a kind and a metadata name"
                     % (catalog.skipped, "y" if catalog.skipped == 1 else "ies"))
    if catalog.repeats:
        lines.append("%d repeat%s left out: an entity listed more than once is read once, as first listed"
                     % (catalog.repeats, "" if catalog.repeats == 1 else "s"))
    return lines


_EXPECTED = "one JSON or YAML document holding a list of entities (or an object with items) is expected"


def _several_documents(path: Path) -> bool:
    """A YAML file with a `---` between two documents. The bundled reader
    keeps the last document of several, so a `catalog-info.yaml` of many
    entities read as a catalog of one and reported the rest missing."""
    if path.suffix.lower() == ".json":
        return False
    seen_content = False
    for line in path.read_text(encoding="utf-8-sig").splitlines():
        if line.rstrip() == "---" or line.startswith("--- "):
            if seen_content:
                return True
        elif line.strip() and not line.lstrip().startswith("#"):
            seen_content = True
    return False


def read_catalog_file(path: Path) -> Catalog:
    """Read a Backstage catalog from a YAML or JSON file.

    The file may be a list of entities, an object with an `items` list (what
    the catalog's entities endpoint returns), or one entity.
    """
    path = Path(path)
    label = path.name or str(path)
    if not path.is_file():
        raise CatalogError(f"The catalog file {label} does not exist.")
    try:
        if _several_documents(path):
            raise CatalogError(f"The catalog file {label} holds several documents, as a catalog-info.yaml "
                               f"does: {_EXPECTED}.")
        data = read_data_file(path)
    except (ModelFileError, UnicodeDecodeError, OSError) as exc:
        # read_data_file decodes outside its own try, so a binary file arrives
        # as a raw UnicodeDecodeError and not as a ModelFileError.
        raise CatalogError(f"The catalog file {label} could not be read: {_EXPECTED}.") from exc
    if isinstance(data, dict) and isinstance(data.get("items"), list):
        entries = data["items"]
    elif isinstance(data, list):
        entries = data
    elif _well_formed(data):
        entries = [data]
    else:
        raise CatalogError(f"The file {label} is not a Backstage catalog: {_EXPECTED}.")
    catalog = _catalog(entries, str(path))
    if entries and not catalog.entities:
        raise CatalogError(f"The file {label} holds no Backstage entity with a kind and a metadata name.")
    return catalog


def _normalized(entity: dict) -> dict:
    """The entity with `kind` in Backstage's capitalization: `API` stays upper case."""
    kind = entity["kind"].strip()
    kind = "API" if kind.upper() == "API" else kind[:1].upper() + kind[1:].lower()
    return {**entity, "kind": kind}


_DEFAULT_PORTS = {"http": 80, "https": 443}


def _is_loopback(host: str) -> bool:
    if host == "localhost":
        return True
    try:
        return ipaddress.ip_address(host).is_loopback
    except ValueError:
        return False


def _origin(url: str) -> Tuple[str, str, Optional[int]]:
    parts = urllib.parse.urlsplit(url)
    try:
        port = parts.port
    except ValueError:
        port = None
    scheme = parts.scheme.lower()
    return scheme, (parts.hostname or "").lower(), port or _DEFAULT_PORTS.get(scheme)


class _SameOrigin(urllib.request.HTTPRedirectHandler):
    """Follows a redirect only within the address the fetch was given.

    urllib's own handler follows a redirect anywhere and carries the
    Authorization header with it, so a catalog that answered 302 to another
    host would have been handed the token."""

    def __init__(self, origin: Tuple[str, str, Optional[int]], label: str) -> None:
        self.origin, self.label = origin, label

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        target = urllib.parse.urljoin(req.full_url, newurl)
        if _origin(target) != self.origin:
            fp.close()
            raise CatalogError(f"Backstage at {self.label} redirected the catalog read to another address, "
                               f"which is not followed; pass the address it moved to with --url.")
        return super().redirect_request(req, fp, code, msg, headers, target)


def _opener(origin: Tuple[str, str, Optional[int]], label: str) -> urllib.request.OpenerDirector:
    """HTTP and HTTPS alone, with the redirect rule above. Built by hand
    because `build_opener` adds file, FTP and data handlers and its own
    redirect handler whatever is passed."""
    director = urllib.request.OpenerDirector()
    # A proxy for this machine's own address is a detour at best; the
    # environment's proxies stand for every other host.
    proxies = urllib.request.ProxyHandler({}) if _is_loopback(origin[1]) else urllib.request.ProxyHandler()
    for handler in (proxies, urllib.request.HTTPHandler(), urllib.request.HTTPSHandler(),
                    _SameOrigin(origin, label), urllib.request.HTTPDefaultErrorHandler(),
                    urllib.request.HTTPErrorProcessor()):
        director.add_handler(handler)
    return director


def _base(base_url: str, token: Optional[str]) -> str:
    """The address to read from, checked before any request is made, with
    no query, fragment or trailing slash. Every refusal names the address
    without credentials, since one that carries them is itself refused."""
    try:
        parts = urllib.parse.urlsplit(str(base_url).strip())
        parts.port  # noqa: B018 - a port that is not a number raises here, not mid-fetch
    except ValueError:
        raise CatalogError("The Backstage address given to --url is not a web address.") from None
    scheme = parts.scheme.lower()
    if scheme not in ("http", "https"):
        raise CatalogError("The Backstage address must start with https:// (or http:// for this machine).")
    if "@" in parts.netloc:
        raise CatalogError("The Backstage address carries credentials; the token goes in %s, not the address."
                           % TOKEN_ENV)
    if not parts.hostname:
        raise CatalogError("The Backstage address names no host.")
    source = urllib.parse.urlunsplit((scheme, parts.netloc, parts.path.rstrip("/"), "", ""))
    if token and scheme == "http" and not _is_loopback(parts.hostname.lower()):
        # Plain http off the machine would hand the token to anyone on the path.
        raise CatalogError(f"{source} is plain http to another machine, and {TOKEN_ENV} is set: a token is sent "
                           f"only over https, or over http to this machine.")
    return source


def _read_body(response, label: str, deadline: float) -> bytes:
    """The body, read a piece at a time so a server that sends a byte now
    and then, each inside the socket timeout, still meets an end."""
    chunks: List[bytes] = []
    total = 0
    while True:
        if time.monotonic() > deadline:
            raise CatalogError(f"Backstage at {label} took too long to send a page of the catalog.")
        chunk = response.read1(1 << 16)
        if not chunk:
            return b"".join(chunks)
        total += len(chunk)
        if total > MAX_PAGE_BYTES:
            raise CatalogError(f"Backstage at {label} sent a page of the catalog larger than "
                               f"{MAX_PAGE_BYTES // (1024 * 1024)} MB.")
        chunks.append(chunk)


def _page(opener, url: str, token: Optional[str], label: str, number: int, timeout: float) -> Any:
    """One page's JSON. Every failure becomes a sentence of our own, raised
    from None: urllib's exceptions hold the request, and the request holds
    the Authorization header."""
    request = urllib.request.Request(url, headers={"Accept": "application/json", "User-Agent": "terrane"})
    if token:
        request.add_header("Authorization", "Bearer " + token)
    response = None
    try:
        with opener.open(request, timeout=timeout) as response:
            body = _read_body(response, label, time.monotonic() + 10 * timeout)
    except urllib.error.HTTPError as exc:
        code = exc.code
        exc.close()
        if code in (401, 403):
            raise CatalogError(f"Backstage at {label} refused the catalog read ({code}); check that {TOKEN_ENV} "
                               f"holds a token it accepts.") from None
        if 300 <= code < 400:
            raise CatalogError(f"Backstage at {label} redirected the catalog read ({code}) somewhere it is not "
                               f"followed.") from None
        raise CatalogError(f"Backstage at {label} answered {code} for page {number} of the catalog, so nothing "
                           f"was read.") from None
    except urllib.error.URLError as exc:
        reason = exc.reason
        if isinstance(reason, TimeoutError):
            why = f"did not answer within {timeout:g} seconds"
        elif isinstance(reason, OSError):
            why = f"could not be reached ({type(reason).__name__})"
        else:
            why = "could not be reached"
        raise CatalogError(f"Backstage at {label} {why}.") from None
    except (OSError, http.client.HTTPException, ValueError) as exc:
        # A timeout or a dropped connection arrives raw, not as a URLError,
        # once the request is sent: urllib wraps the send and not the wait
        # for the status line. A ValueError is http.client refusing what it
        # was to send.
        if isinstance(exc, TimeoutError) and response is None:
            # Nothing came back at all, which "failed while reading" hid.
            raise CatalogError(f"Backstage at {label} did not answer within {timeout:g} seconds.") from None
        raise CatalogError(f"The connection to Backstage at {label} failed while reading page {number} of the "
                           f"catalog.") from None
    try:
        return json.loads(body.decode("utf-8"))
    except (UnicodeDecodeError, ValueError, RecursionError):
        raise CatalogError(f"Backstage at {label} answered page {number} with something other than "
                           f"the catalog's JSON.") from None


def fetch_catalog(base_url: str, token: Optional[str] = None, page_size: int = 500,
                  timeout: float = 30.0) -> Catalog:
    """Read every entity from a Backstage catalog, page by page.

    `base_url` is the Backstage backend's address; the entities come from
    `GET <base>/api/catalog/entities/by-query?limit=N`, then `&cursor=C`
    from each page's `pageInfo.nextCursor` until a page gives none. A token
    goes as `Authorization: Bearer`, and only over https or to this machine.
    A failure on any page fails the whole read: a catalog cut short would
    report the rest of the estate as missing from Backstage.
    """
    if not isinstance(page_size, int) or page_size < 1:
        raise ValueError("page_size must be a positive whole number")
    token = (token or "").strip() or None
    if token and not all(0x21 <= ord(c) <= 0x7E for c in token):
        # http.client's own refusal quotes the header value, token and all.
        raise CatalogError(f"{TOKEN_ENV} holds a character a request header cannot carry.")
    source = _base(base_url, token)
    opener = _opener(_origin(source), source)
    entries: List[Any] = []
    cursor: Optional[str] = None
    seen = set()
    for number in range(1, MAX_PAGES + 1):
        query = {"limit": page_size}
        if cursor is not None:
            query["cursor"] = cursor
        url = source + ENTITIES_PATH + "?" + urllib.parse.urlencode(query)
        data = _page(opener, url, token, source, number, timeout)
        if not isinstance(data, dict) or not isinstance(data.get("items"), list):
            raise CatalogError(f"Backstage at {source} answered page {number} with no list of entities.")
        entries.extend(data["items"])
        info = data.get("pageInfo")
        cursor = info.get("nextCursor") if isinstance(info, dict) else None
        if cursor in (None, ""):
            break
        if not isinstance(cursor, str):
            raise CatalogError(f"Backstage at {source} answered page {number} with a next cursor that is not text.")
        if cursor in seen:
            raise CatalogError(f"Backstage at {source} gave the same cursor twice, so the catalog would never "
                               f"end; nothing was read.")
        seen.add(cursor)
    else:
        raise CatalogError(f"Backstage at {source} had more than {MAX_PAGES} pages of catalog; nothing was read.")
    catalog = _catalog(entries, source)
    if entries and not catalog.entities:
        raise CatalogError(f"Backstage at {source} holds no entity with a kind and a metadata name.")
    return catalog
