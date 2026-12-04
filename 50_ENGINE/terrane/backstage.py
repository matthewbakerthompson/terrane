"""Backstage as a source Terrane reads.

Backstage's catalog is not the model, so nothing here writes to Backstage and
nothing here changes the model. This module holds what the drift report starts
from: the settings in `60_SOURCES/backstage/`, the per-field owner file, a
catalog read from a file or from Backstage itself, and the reconciliation of
that catalog against the
model, four passes weakest last as `terrane.cmdb` matches, a weak match
shown and never applied.

Three choices keep the read honest:

* a file that is no catalog at all (empty, a bare entity, a list of numbers)
  is an error with one sentence to print, because reading it as an empty
  catalog would report every record as missing from Backstage;
* an entity with no name is skipped and counted, never guessed at, so a
  half-broken export shows how much of it was lost;
* every well-formed entity of every kind is kept: which kinds and which
  namespace count is the matcher's decision, not the reader's.
"""

from __future__ import annotations

import csv
import http.client
import ipaddress
import json
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any, Dict, List, NamedTuple, Optional, Tuple

from .cmdb import FUZZY_THRESHOLD
from .loader import ModelFileError, read_data_file
from .match import Matcher, normalize
from .model import Model
from .schema import ENTITY_TYPES

#: The annotation that carries a record's Terrane id on a Backstage entity.
ID_ANNOTATION = "architecture-as-code/id"
#: The environment variable the URL reader takes a bearer token from.
TOKEN_ENV = "BACKSTAGE_TOKEN"
#: The catalog's paged entities query, under the Backstage backend's address.
ENTITIES_PATH = "/api/catalog/entities/by-query"
#: A body larger than this is refused rather than held in memory: a page of
#: entities is a few megabytes, and a server that never stops is not a catalog.
MAX_PAGE_BYTES = 64 * 1024 * 1024
#: Pages read before the fetch gives up on a server whose cursors never end.
MAX_PAGES = 10000
#: The folder under `60_SOURCES/` an estate keeps its Backstage settings in.
SOURCE_FOLDER = "backstage"

#: Backstage's `spec.lifecycle` is free text; these are the usual values and
#: the model status each reads as. A `lifecycles` block in `source.yaml`
#: replaces the whole map, so an estate's own words never meet ours halfway.
DEFAULT_LIFECYCLES: Dict[str, str] = {
    "experimental": "Proposed",
    "production": "Active",
    "deprecated": "Deprecated",
    "proposed": "Proposed",
    "planned": "Planned",
    "active": "Active",
    "retired": "Retired",
}

_DEFAULT_PUBLISH = ("Group", "Domain", "System", "API")


class CatalogError(Exception):
    """A catalog could not be read; the message is one sentence fit to print."""


class Settings(NamedTuple):
    namespace: str
    lifecycles: Dict[str, str]
    publish: Tuple[str, ...]
    app_url: str


class Catalog(NamedTuple):
    entities: List[dict]
    #: Entries that were not well-formed entities and were left out.
    skipped: int
    source: str


def load_settings(folder: Path) -> Settings:
    """Settings from `<folder>/source.yaml`; a missing folder or file gives the defaults."""
    path = Path(folder) / "source.yaml"
    data: Any = read_data_file(path) if path.exists() else None
    if not isinstance(data, dict):
        data = {}
    lifecycles = data.get("lifecycles")
    if isinstance(lifecycles, dict) and lifecycles:
        lifecycles = {str(k).strip().lower(): str(v) for k, v in lifecycles.items()}
    else:
        lifecycles = dict(DEFAULT_LIFECYCLES)
    publish = data.get("publish")
    if isinstance(publish, list) and publish:
        publish = tuple(str(k) for k in publish)
    else:
        publish = _DEFAULT_PUBLISH
    return Settings(
        namespace=str(data.get("namespace") or "default"),
        lifecycles=lifecycles,
        publish=publish,
        app_url=str(data.get("app_url") or ""),
    )


def load_field_sot(path: Path) -> Dict[str, Dict[str, str]]:
    """Per-field owner by record type: `model` or `backstage`. A missing file means the model owns all."""
    if not Path(path).exists():
        return {}
    data = read_data_file(Path(path)) or {}
    if not isinstance(data, dict):
        return {}
    return {
        str(record_type): {str(f): str(owner).lower() for f, owner in fields.items()}
        for record_type, fields in data.items()
        if isinstance(fields, dict)
    }


def _well_formed(entry: Any) -> bool:
    if not isinstance(entry, dict) or not isinstance(entry.get("kind"), str) or not entry["kind"].strip():
        return False
    meta = entry.get("metadata")
    name = meta.get("name") if isinstance(meta, dict) else None
    return isinstance(name, str) and bool(name.strip())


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
    entities = [_normalized(e) for e in entries if _well_formed(e)]
    if entries and not entities:
        raise CatalogError(f"The file {label} holds no Backstage entity with a kind and a metadata name.")
    return Catalog(entities, len(entries) - len(entities), str(path))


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
    entities = [_normalized(e) for e in entries if _well_formed(e)]
    if entries and not entities:
        raise CatalogError(f"Backstage at {source} holds no entity with a kind and a metadata name.")
    return Catalog(entities, len(entries) - len(entities), source)


def entity_ref(entity: dict) -> str:
    """`<kind>:<namespace>/<name>`, lower case, namespace `default` when absent."""
    meta = entity.get("metadata") or {}
    namespace = str(meta.get("namespace") or "default")
    return f"{entity['kind']}:{namespace}/{meta['name']}".lower()


class Kind(NamedTuple):
    backstage_kind: str
    #: The record types an entity of this kind may be, searched in order.
    types: Tuple[str, ...]
    #: How the report names a few of them.
    plural: str


#: The kinds reconciled, in the report's order. An API is an offered
#: interface or, for a connection through none, the interface itself, as
#: `terrane export backstage` writes it.
KINDS: Tuple[Kind, ...] = (
    Kind("System", ("systems",), "systems"),
    Kind("Group", ("org_units",), "org units"),
    Kind("Domain", ("products",), "products"),
    Kind("API", ("offered_interfaces", "interfaces"), "APIs"),
)


class DriftRow(NamedTuple):
    category: str
    record_type: str
    record_id: str
    entity_ref: str
    model_name: str
    backstage_name: str
    field: str
    model_value: str
    backstage_value: str
    confidence: str
    note: str


class DriftResult(NamedTuple):
    rows: List[DriftRow]
    counts: Dict[str, int]
    field_sot: Dict[str, Dict[str, str]]
    source: str
    #: Per record type reconciled: (records linked by passes 1 to 3, records).
    coverage: Dict[str, Tuple[int, int]]
    #: Entities compared with no record, by why: "components", "other
    #: namespaces", "other kinds". Only the reasons that occurred.
    set_aside: Dict[str, int]
    #: Record types of a kind the catalog holds that were still not
    #: compared: `interfaces` when no API links a connection of the model's.
    uncompared: Tuple[str, ...] = ()


class _Match(NamedTuple):
    entity: dict
    #: "linked" (passes 1 and 2), "name" (pass 3), "candidate" (pass 4),
    #: "ambiguous" or "none".
    outcome: str
    confidence: str
    #: (record_type, record) pairs: one, except for an ambiguous name.
    records: Tuple[Tuple[str, dict], ...] = ()
    note: str = ""


def _record_id(record_type: str, record: dict) -> str:
    return str(record[ENTITY_TYPES[record_type].pk])


def _meta(entity: dict) -> dict:
    meta = entity.get("metadata")
    return meta if isinstance(meta, dict) else {}


def _spec(entity: dict) -> dict:
    spec = entity.get("spec")
    return spec if isinstance(spec, dict) else {}


def _records_of(model: Model, record_type: str) -> List[dict]:
    """The records an entity may be. An interface through an offered
    interface is a use of that API, not one of its own, and the export
    writes none for it (`exports.export_backstage`): counted here, a
    faithful catalog read seventeen of them as missing from Backstage."""
    records = model.all_of(record_type)
    if record_type != "interfaces":
        return records
    return [r for r in records if not model.get("offered_interfaces", str(r.get("offered_interface_id") or ""))]


def _text(value: Any) -> str:
    # Both sides stripped: a description written as a YAML block scalar
    # keeps its newline, and read raw it was a mismatch with its own words.
    return str(value or "").strip()


def _shown_name(entity: dict) -> str:
    meta = _meta(entity)
    return str(meta.get("title") or meta.get("name") or "").strip()


def _partition(catalog: Catalog, settings: Settings) -> Tuple[Dict[str, List[dict]], Dict[str, int]]:
    """The entities reconciled, by kind, and the rest counted by why."""
    wanted = {k.backstage_kind for k in KINDS}
    namespace = settings.namespace.strip().lower()
    groups: Dict[str, List[dict]] = {}
    set_aside: Dict[str, int] = {}
    for entity in catalog.entities:
        if str(_meta(entity).get("namespace") or "default").strip().lower() != namespace:
            why = "other namespaces"
        elif entity["kind"] == "Component":
            why = "components"
        elif entity["kind"] not in wanted:
            why = "other kinds"
        else:
            groups.setdefault(entity["kind"], []).append(entity)
            continue
        set_aside[why] = set_aside.get(why, 0) + 1
    return groups, set_aside


def _match_kind(model: Model, kind: Kind, entities: List[dict]) -> List[_Match]:
    """Each entity of one kind matched to its records, passes 1 to 4."""
    records = [(t, r) for t in kind.types for r in _records_of(model, t)]
    by_id: Dict[str, Tuple[str, dict]] = {}
    by_ref: Dict[str, List[Tuple[str, dict]]] = {}
    by_name: Dict[str, List[Tuple[str, dict]]] = {}
    for pair in records:
        record_type, record = pair
        by_id.setdefault(_record_id(record_type, record), pair)
        ref = str(record.get("backstage_ref") or "").strip().lower()
        if ref:
            by_ref.setdefault(ref, []).append(pair)
        by_name.setdefault(normalize(record.get("name") or ""), []).append(pair)

    first: List[_Match] = []
    for entity in entities:
        annotations = _meta(entity).get("annotations")
        claimed = str((annotations or {}).get(ID_ANNOTATION) or "").strip() if isinstance(annotations, dict) else ""
        named_by = by_ref.get(entity_ref(entity), [])
        if claimed in by_id:
            first.append(_Match(entity, "linked", "annotation", (by_id[claimed],)))
        elif len(named_by) == 1:
            first.append(_Match(entity, "linked", "linked", tuple(named_by)))
        elif named_by:
            # Two records naming one entity: taking the first in file order
            # would hide that the model holds it twice.
            first.append(_Match(entity, "ambiguous", "linked", tuple(named_by),
                                "%d %s carry this backstage_ref" % (len(named_by), kind.plural)))
        else:
            first.append(_name_match(entity, by_name, kind))
    first = _several_claims(first)

    # The weakest pass offers only a record nothing links: its advice is to
    # link the two, and a record already linked is not short of an entity.
    taken = {(t, _record_id(t, r)) for m in first if m.outcome in ("linked", "name") for t, r in m.records}
    unlinked = {_record_id(t, r) for t, r in records
                if (t, _record_id(t, r)) not in taken and not r.get("backstage_ref")}
    matcher = Matcher((_record_id(t, r), str(r.get("name") or "")) for t, r in records)
    out = []
    for m in first:
        if m.outcome == "none":
            close = [c for c in matcher.rank(_shown_name(m.entity), limit=1, among=unlinked)
                     if c.score >= FUZZY_THRESHOLD]
            if close:
                m = _Match(m.entity, "candidate", "%.2f" % close[0].score, (by_id[close[0].id],), "Not applied")
        out.append(m)
    return out


def _name_match(entity: dict, by_name: Dict[str, List[Tuple[str, dict]]], kind: Kind) -> _Match:
    """Pass 3: the title, then the name, against the records' names."""
    meta = _meta(entity)
    for text in (meta.get("title"), meta.get("name")):
        key = normalize(str(text or ""))
        # Guarded on the normalized text: a title of punctuation alone
        # normalized to "", the key every nameless record sits under.
        hits = by_name.get(key) if key else None
        if hits and len(hits) == 1:
            return _Match(entity, "name", "name-exact", tuple(hits))
        if hits:
            return _Match(entity, "ambiguous", "name-exact", tuple(hits),
                          "%d %s share this normalized name" % (len(hits), kind.plural))
    return _Match(entity, "none", "none")


def _several_claims(matches: List[_Match]) -> List[_Match]:
    """Two entities linked to one record are two claims on it, and neither
    is taken over the other: Backstage holding a record twice is the
    finding, whichever pass each came by."""
    claims: Dict[Tuple[str, str], int] = {}
    for m in matches:
        if m.outcome in ("linked", "name"):
            key = (m.records[0][0], _record_id(*m.records[0]))
            claims[key] = claims.get(key, 0) + 1
    out = []
    for m in matches:
        if m.outcome in ("linked", "name"):
            n = claims[(m.records[0][0], _record_id(*m.records[0]))]
            if n > 1:
                m = m._replace(outcome="ambiguous", note="%d entities claim this record" % n)
        out.append(m)
    return out


def _matches(model: Model, catalog: Catalog, settings: Settings
             ) -> Tuple[Dict[str, List[_Match]], Dict[str, int]]:
    groups, set_aside = _partition(catalog, settings)
    matches = {k.backstage_kind: _match_kind(model, k, groups[k.backstage_kind])
               for k in KINDS if groups.get(k.backstage_kind)}
    return matches, set_aside


def _links(matches: Dict[str, List[_Match]]) -> Dict[str, Tuple[str, str]]:
    return {entity_ref(m.entity): (m.records[0][0], _record_id(*m.records[0]))
            for kind_matches in matches.values() for m in kind_matches if m.outcome in ("linked", "name")}


def link(model: Model, catalog: Catalog, settings: Settings) -> Dict[str, Tuple[str, str]]:
    """Entity ref to (record_type, record_id) for every pair passes 1 to 3
    link. A candidate is not a link: a person confirms it first."""
    return _links(_matches(model, catalog, settings)[0])


class _Context(NamedTuple):
    settings: Settings
    field_sot: Dict[str, Dict[str, str]]
    links: Dict[str, Tuple[str, str]]
    #: A system's product, the first `product_includes_system` names, as the
    #: export picks the domain it writes.
    product_of: Dict[str, str]
    #: Every entity the catalog holds, by ref, to tell a reference to no
    #: entity from one to an entity that links to no record.
    catalog_refs: frozenset


class _Reference(NamedTuple):
    #: What `spec.owner` or `spec.domain` points at: a Group or a Domain.
    kind: str
    label: str
    record_type: str
    #: The record type in the singular, for the note.
    record_noun: str
    #: What the reference is, for the note on one to the wrong kind.
    role: str


_OWNER = _Reference("group", "Group", "org_units", "org unit", "owner")
_DOMAIN = _Reference("domain", "Domain", "products", "product", "domain")


def _resolve(text: str, ref: _Reference, entity: dict, ctx: _Context) -> Tuple[Optional[str], str]:
    """A `[kind:][namespace/]name` reference as (the id of the record its
    entity links to, ""), or (None, why it resolves to none). A reference
    that cannot be resolved is not a disagreement: compared as written, an
    unlinked Group read as a mismatch on every system it owns."""
    written = text.strip()
    kind, _, rest = written.partition(":") if ":" in written else (ref.kind, "", written)
    kind = (kind or ref.kind).strip().lower()
    if kind != ref.kind:
        return None, "The %s is a %s, not a %s." % (ref.role, kind, ref.label)
    namespace, _, name = rest.rpartition("/")
    namespace = namespace or str(_meta(entity).get("namespace") or "default")
    key = f"{kind}:{namespace}/{name}".lower()
    hit = ctx.links.get(key)
    if hit and hit[0] == ref.record_type:
        return hit[1], ""
    if key not in ctx.catalog_refs:
        return None, "No %s of that name is in the catalog." % ref.label
    return None, "The %s links to no %s." % (ref.label, ref.record_noun)


class _Compared(NamedTuple):
    field: str
    #: None for a lifecycle word with no entry: no status to compare with.
    ours: Optional[str]
    theirs: str
    #: Why a reference resolved to no record; empty when it did, or for a
    #: field that is no reference.
    unresolved: str = ""


def _compared(entity: dict, record_type: str, record: dict, ctx: _Context) -> List[_Compared]:
    """Each field the pair has to compare. An unmapped lifecycle comes back
    with a model value of None, and an owner or domain that resolves to no
    record with the reason, to be said apart from a disagreement."""
    fields = {f.name for f in ENTITY_TYPES[record_type].fields}
    meta, spec = _meta(entity), _spec(entity)
    out: List[_Compared] = []
    # The name only against a title: Backstage keeps metadata.name to a
    # slug, which no model name with a space in it can equal.
    for field, theirs in (("name", meta.get("title")), ("description", meta.get("description"))):
        if field in fields and _text(theirs):
            out.append(_Compared(field, _text(record.get(field)), _text(theirs)))
    lifecycle = _text(spec.get("lifecycle"))
    if lifecycle and "status" in fields:
        status = ctx.settings.lifecycles.get(lifecycle.lower())
        out.append(_Compared("status", _text(record.get("status")) if status else None, _text(status) or lifecycle))
    references = []
    if _text(spec.get("owner")) and "owner_org_id" in fields:
        references.append(("owner_org_id", _text(record.get("owner_org_id")), str(spec["owner"]), _OWNER))
    if record_type == "systems" and _text(spec.get("domain")):
        references.append(("product", ctx.product_of.get(_record_id(record_type, record), ""),
                           str(spec["domain"]), _DOMAIN))
    for field, ours, written, ref in references:
        resolved, why = _resolve(written, ref, entity, ctx)
        out.append(_Compared(field, ours, resolved if resolved is not None else written.strip(), why))
    return out


def _rows_for(m: _Match, ctx: _Context) -> List[DriftRow]:
    """The rows one entity's match gives."""
    ref, shown = entity_ref(m.entity), _shown_name(m.entity)

    def row(category, record_type="", record_id="", model_name="", field="", model_value="",
            backstage_value="", note=""):
        return DriftRow(category, record_type, record_id, ref, model_name, shown, field, model_value,
                        backstage_value, m.confidence, note)

    if m.outcome == "none":
        return [row("BACKSTAGE_ONLY", backstage_value=m.entity["kind"], note="In Backstage, absent from the model.")]
    if m.outcome == "ambiguous":
        types = sorted({t for t, _r in m.records})
        return [row("AMBIGUOUS", ";".join(types), ";".join(_record_id(t, r) for t, r in m.records), note=m.note)]
    record_type, record = m.records[0]
    record_id, name = _record_id(record_type, record), str(record.get("name") or "")
    if m.outcome == "candidate":
        # Never compared: a difference from a record it may not be is noise.
        return [row("CANDIDATE_MATCH", record_type, record_id, name, note=m.note)]
    rows = []
    for c in _compared(m.entity, record_type, record, ctx):
        if c.unresolved:
            rows.append(row("UNRESOLVED_REF", record_type, record_id, name, c.field, c.ours or "", c.theirs,
                            note=c.unresolved))
        elif c.ours is None:
            rows.append(row("UNMAPPED_VALUE", record_type, record_id, name, c.field,
                            str(record.get(c.field) or ""), c.theirs,
                            note="No entry for this lifecycle in the source's lifecycles."))
        elif c.ours != c.theirs:
            owner = ctx.field_sot.get(record_type, {}).get(c.field, "model")
            rows.append(row("ATTR_MISMATCH", record_type, record_id, name, c.field, c.ours, c.theirs,
                            note="source of truth: %s" % owner))
    if m.outcome == "name":
        rows.insert(0, row("UNLINKED_MATCH", record_type, record_id, name, "backstage_ref", "", ref,
                           note="Matched on name. Annotate the entity to make the link durable."))
    elif not rows:
        # An unmapped lifecycle or an unresolved reference holds this back
        # too: the pair may agree, and nobody can say so until the word has
        # an entry or the Group or Domain is linked.
        rows.append(row("LINKED_OK", record_type, record_id, name))
    return rows


def reconcile(model: Model, catalog: Catalog, settings: Settings,
              field_sot: Optional[Dict[str, Dict[str, str]]] = None) -> DriftResult:
    """The drift between a catalog and the model. Nothing is written to
    either. A kind the catalog holds no entity of is not reconciled: a
    catalog of systems says nothing about the org units, and reading its
    silence as every org unit missing would bury the findings."""
    field_sot = dict(field_sot or {})
    matches, set_aside = _matches(model, catalog, settings)
    # The links come first, all kinds at once: a System's owner and domain
    # are compared through the Group and the Domain they link to.
    product_of: Dict[str, str] = {}
    for rel in model.relation_rows("product_includes_system"):
        product_of.setdefault(str(rel["system_id"]), str(rel["product_id"]))
    ctx = _Context(settings, field_sot, _links(matches), product_of,
                   frozenset(entity_ref(e) for e in catalog.entities))
    rows: List[DriftRow] = []
    coverage: Dict[str, Tuple[int, int]] = {}
    uncompared: List[str] = []
    for kind in KINDS:
        if kind.backstage_kind not in matches:
            continue
        for m in matches[kind.backstage_kind]:
            rows.extend(_rows_for(m, ctx))
        linked = {ctx.links[entity_ref(m.entity)] for m in matches[kind.backstage_kind]
                  if m.outcome in ("linked", "name")}
        for record_type in kind.types:
            if record_type == "interfaces" and not any(t == record_type for t, _i in linked):
                # An API per connection is the export's convention; a catalog
                # teams wrote has none, and counting the connections made
                # every one of them missing from Backstage, the report's
                # largest number and all of it noise.
                uncompared.append(record_type)
                continue
            records = _records_of(model, record_type)
            coverage[record_type] = (sum(1 for t, _i in linked if t == record_type), len(records))
            for record in records:
                record_id = _record_id(record_type, record)
                if (record_type, record_id) in linked:
                    continue
                # No field and so no value: the status here once read as one
                # Backstage disagreed with.
                rows.append(DriftRow("MODEL_ONLY", record_type, record_id, "", str(record.get("name") or ""), "",
                                     "", "", "", "none", "No Backstage entity is linked to it."))
    counts: Dict[str, int] = {}
    for r in rows:
        counts[r.category] = counts.get(r.category, 0) + 1
    return DriftResult(rows, counts, field_sot, catalog.source, coverage, set_aside, tuple(uncompared))


def sample_catalog(root: Path) -> Optional[Path]:
    """The sample catalog in `60_SOURCES/backstage/`, when the estate keeps one."""
    path = Path(root) / "60_SOURCES" / SOURCE_FOLDER / "sample_catalog.json"
    return path if path.is_file() else None


#: How the report names each record type a kind is reconciled against.
_TYPE_LABELS = {
    "systems": "Systems",
    "org_units": "Org units",
    "products": "Products",
    "offered_interfaces": "Offered interfaces",
    "interfaces": "Interfaces",
}


def _kind_of_row(row: DriftRow) -> Optional[Kind]:
    """The kind a row belongs to: by its entity where it has one, since a
    row only Backstage has names no record type, else by its record type."""
    prefix = row.entity_ref.partition(":")[0]
    for kind in KINDS:
        if prefix and prefix == kind.backstage_kind.lower():
            return kind
        if not prefix and row.record_type in kind.types:
            return kind
    return None


def write_drift_csv(result: DriftResult, path: Path) -> Path:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    order = {k.backstage_kind: i for i, k in enumerate(KINDS)}

    def key(r: DriftRow):
        kind = _kind_of_row(r)
        return (order.get(kind.backstage_kind, 9) if kind else 9, r.category, r.record_id, r.field, r.backstage_name)

    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle, lineterminator="\n")
        writer.writerow(DriftRow._fields)
        for row in sorted(result.rows, key=key):
            writer.writerow(list(row))
    return path


_ACTIONS = (
    ("LINKED_OK", "Nothing. Linked and agreeing."),
    ("ATTR_MISMATCH", "Decide per field. `field_sot.yaml` records who wins."),
    # The annotation alone: the model takes no `backstage_ref` until the
    # pull arrives, and advising one gave a validation warning per record.
    ("UNLINKED_MATCH", "Annotate the entity with `%s` to make the link durable." % ID_ANNOTATION),
    ("CANDIDATE_MATCH", "Human confirmation. Not applied automatically."),
    ("AMBIGUOUS", "Disambiguate the model names, or the entities that claim one record, then re-run."),
    ("MODEL_ONLY", "Either the entity is missing from Backstage, or the record is stale."),
    ("BACKSTAGE_ONLY", "Either the model is incomplete, or the entity is not architecture. Never created in "
                       "the model."),
    ("UNMAPPED_VALUE", "Give the lifecycle word an entry in `lifecycles` in `source.yaml`, then re-run."),
    ("UNRESOLVED_REF", "Link the Group or Domain first; then the comparison can be made."),
)

#: A Markdown cell's longest text; `drift.csv` keeps every value whole.
_CELL_LIMIT = 120


def _cell(value: Any) -> str:
    """Free text made safe for one Markdown table cell. Descriptions are
    routinely several lines, and one holding a pipe and a `## heading` broke
    its row and put a stray heading in the report."""
    text = " ".join(str(value or "").split())
    if len(text) > _CELL_LIMIT:
        text = text[:_CELL_LIMIT - 1].rstrip() + "…"
    return text.replace("|", "\\|")


def set_aside_sentence(why: str, count: int, markdown: bool = True) -> str:
    """What one reason for setting entities aside means, said once for the
    report and the command; the command's has no backticks."""
    entities = "entity" if count == 1 else "entities"
    if why == "components":
        text = ("%d Component%s set aside: software components are not compared with the model yet."
                % (count, "" if count == 1 else "s"))
    elif why == "other namespaces":
        text = "%d %s set aside: in a namespace other than the one `source.yaml` names." % (count, entities)
    else:
        text = ("%d %s set aside: of a kind no record is (not a System, Group, Domain, API or Component)."
                % (count, entities))
    return text if markdown else text.replace("`", "")


def write_drift_markdown(result: DriftResult, path: Path, model: Model) -> Path:
    """The report, in the CMDB report's sections and order, so a reader of
    one reads the other. `model` is unused: it keeps both writers called
    the same way."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    coverage = result.coverage or {}

    lines: List[str] = []
    lines.append("# Backstage catalog drift report")
    lines.append("")
    lines.append(
        "Generated by `terrane backstage drift`. Read-only: nothing was written to Backstage "
        "and nothing was written to the model."
    )
    lines.append("")
    lines.append("**Catalog:** `%s`" % (result.source or "unspecified"))
    lines.append("")
    lines.append("## Coverage")
    lines.append("")
    kinds_seen = [k for k in KINDS if any(t in coverage for t in k.types)]
    if kinds_seen:
        lines.append("Each kind the catalog holds entities of; a kind it holds none of is not reconciled.")
        lines.append("")
        lines.append("| Kind | Record type | In the model | Linked to an entity | Coverage |")
        lines.append("|---|---|---:|---:|---:|")
        for kind in kinds_seen:
            for record_type in kind.types:
                if record_type not in coverage:
                    continue
                linked, total = coverage[record_type]
                lines.append("| %s | %s | %d | %d | %s |" % (
                    kind.backstage_kind, _TYPE_LABELS.get(record_type, record_type), total, linked,
                    "%.0f%%" % (100.0 * linked / total) if total else "n/a"))
    else:
        lines.append("The catalog holds no entity of a kind the model reconciles, so nothing was compared.")
    lines.append("")
    if "interfaces" in result.uncompared:
        lines.append("No API in the catalog is a connection of the model's, so interfaces are not compared.")
        lines.append("")
    for why, count in sorted(result.set_aside.items()):
        lines.append(set_aside_sentence(why, count))
        lines.append("")
    if kinds_seen:
        lines.append("## Findings")
        lines.append("")
        lines.append("| Category | %s | What to do |" % " | ".join(k.backstage_kind for k in kinds_seen))
        lines.append("|---|%s|---|" % "|".join("---:" for _ in kinds_seen))
        for category, action in _ACTIONS:
            per = [sum(1 for r in result.rows if r.category == category and _kind_of_row(r) == k)
                   for k in kinds_seen]
            if any(per):
                lines.append("| `%s` | %s | %s |" % (category, " | ".join(str(n) for n in per), action))
        lines.append("")
        if result.counts.get("MODEL_ONLY") or result.counts.get("BACKSTAGE_ONLY"):
            lines.append("The `MODEL_ONLY` and `BACKSTAGE_ONLY` rows, one per record or entity, are listed in "
                         "`drift.csv` beside this report.")
            lines.append("")

    mismatches = [r for r in result.rows if r.category == "ATTR_MISMATCH"]
    if mismatches:
        lines.append("## Attribute mismatches")
        lines.append("")
        lines.append("| Record | Field | Model | Backstage | Source of truth |")
        lines.append("|---|---|---|---|---|")
        for row in sorted(mismatches, key=lambda r: (r.record_type, r.record_id, r.field))[:200]:
            lines.append("| `%s` | `%s` | %s | %s | %s |" % (
                _cell(row.record_id), _cell(row.field), _cell(row.model_value) or "—",
                _cell(row.backstage_value) or "—",
                _cell(result.field_sot.get(row.record_type, {}).get(row.field, "model"))))
        if len(mismatches) > 200:
            lines.append("")
            lines.append("_%d further mismatches are in `drift.csv`._" % (len(mismatches) - 200))
        lines.append("")

    candidates = [r for r in result.rows if r.category == "CANDIDATE_MATCH"]
    if candidates:
        lines.append("## Candidate matches awaiting confirmation")
        lines.append("")
        lines.append("| Model record | Backstage title | Backstage entity | Confidence |")
        lines.append("|---|---|---|---|")
        for row in sorted(candidates, key=lambda r: (r.confidence, r.record_id), reverse=True)[:100]:
            lines.append("| `%s` %s | %s | `%s` | %s |" % (_cell(row.record_id), _cell(row.model_name),
                                                        _cell(row.backstage_name), _cell(row.entity_ref),
                                                        _cell(row.confidence)))
        if len(candidates) > 100:
            lines.append("")
            lines.append("_%d further candidates are in `drift.csv`._" % (len(candidates) - 100))
        lines.append("")

    lines.append("## How to read this")
    lines.append("")
    lines.append(
        "A kind is reconciled once the catalog holds one entity of it, and every record of that kind "
        "no entity links to is a `MODEL_ONLY` row: a catalog that holds part of the estate shows many. "
        "Interfaces are the exception, compared only once an API links one of the model's connections. "
        "The number worth tracking over time is coverage, kind by kind, and the number worth "
        "escalating is `ATTR_MISMATCH` on fields `field_sot.yaml` gives to the model."
    )
    lines.append("")
    path.write_text("\n".join(lines), encoding="utf-8")
    return path
