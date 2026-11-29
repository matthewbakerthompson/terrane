"""Connection kinds: the ways two systems are connected here.

`24_CONNECTIONS/` names the recurring shapes of the estate's interfaces -- an
integration style, the protocols that carry it, the authentication it uses --
and the pattern each is built with. An interface is of a kind when its style
is the kind's and its protocol is one of the kind's, which is read off the
interface's own fields: nothing records the kind, so the catalog describes the
estate as it is, and an interface made by hand is counted the same as one made
from a kind. Two kinds may not share a style and a protocol, so an interface is
of one kind at most.
"""

from __future__ import annotations

from contextlib import contextmanager
from contextvars import ContextVar
from pathlib import Path
from typing import Dict, Iterator, List, NamedTuple, Optional, Sequence, Set, Tuple

from .library import LibraryError, load_layer
from .schema import INTEGRATION_STYLES
from .shipped import shipped_root

#: The estate a read is for, while one is under way (`reading_for`): a
#: drawing adopted into an estate with connection kinds of its own is read
#: with those kinds, after the shipped ones.
_READING_FOR: ContextVar[Optional[Path]] = ContextVar("aac_reading_for", default=None)


@contextmanager
def reading_for(root) -> Iterator[None]:
    """While the block runs, the readers go by the connection kinds of the
    estate at `root` (the shipped ones alone when `root` is None)."""
    token = _READING_FOR.set(Path(root) if root is not None else None)
    try:
        yield
    finally:
        _READING_FOR.reset(token)


def kinds_for_reading() -> Dict[str, "ConnectionKind"]:
    """The connection kinds a reader goes by: the estate's own after the
    shipped ones when the read is for an estate, the shipped ones alone
    otherwise, and none when the library cannot be read, since a drawing
    is not the place to say what is wrong with the library."""
    root = _READING_FOR.get()
    try:
        return load_connections(root if root is not None else shipped_root())
    except LibraryError:
        return {}

CONNECTIONS_DIR = "24_CONNECTIONS"


class ConnectionKind(NamedTuple):
    connection_id: str
    name: str
    description: str
    integration_style: str
    protocols: Tuple[str, ...]
    auth_methods: Tuple[str, ...]
    frequency: str
    direction: str
    patterns: Tuple[str, ...]
    #: Which end of the interface is a data store where the kind is a way
    #: into or out of one: "target", "source" or "both", or "" for a kind
    #: that is neither. The chooser offers it first where that end is one.
    datastore: str = ""
    #: How a connection of this kind reaches into a bought core it touches
    #: (`CORE_ACCESS`), or "" for a kind that says nothing about it. Read
    #: by the clean-core checks only where an end is tagged `clean-core`.
    core_access: str = ""
    source: Optional[Path] = None
    library: str = ""
    replaced: str = ""

    def defaults(self) -> Dict[str, object]:
        """The fields a new interface of this kind is proposed with."""
        out: Dict[str, object] = {"integration_style": self.integration_style}
        if self.protocols:
            out["protocol"] = self.protocols[0]
        if self.auth_methods:
            out["auth_method"] = self.auth_methods[0]
        if self.frequency:
            out["frequency"] = self.frequency
        if self.direction:
            out["direction"] = self.direction
        if self.patterns:
            out["patterns"] = list(self.patterns)
        return out


#: The ends a kind may say are a data store: the one it goes into, the one
#: it comes out of, or both, as a replica's.
DATASTORE_ENDS = ("target", "source", "both")

#: How a connection reaches into a packaged core, best first: through an
#: interface the vendor publishes and keeps stable across upgrades; through
#: an older one it still supports; through its internals, which an upgrade
#: may change; by modifying it. SAP's clean-core levels A to D say the same
#: four things of an S/4HANA extension, in SAP's terms (AAC-11): released
#: APIs, classic APIs such as BAPIs and RFCs, internal objects, and
#: modifications. Published and Classic keep a core clean; Internal and
#: Modification do not, which is `clean_core.reach_in`.
CORE_ACCESS = ("Published", "Classic", "Internal", "Modification")


def data_stores(library) -> Set[str]:
    """The component types that are data stores: those the library draws
    as a cylinder, every notation's shape for what holds data and the one
    place the library already says it. A relational database, a cache, an
    object store and an archive are; an ETL pipeline and a BI layer are
    not."""
    return {type_id for type_id, kind in (library or {}).items() if getattr(kind, "shape", "") == "cylinder"}


def fits(kind: "ConnectionKind", from_store: bool, to_store: bool) -> bool:
    """Whether a kind is a way in or out of a data store that these two
    ends call for: into one from something that is not one, out of one
    where the source is, from one to another where both are. A database
    does not read and write another as its own, and a backup goes to a
    store, not to a web front end."""
    if kind.datastore == "target":
        return to_store and not from_store
    if kind.datastore == "source":
        return from_store
    if kind.datastore == "both":
        return from_store and to_store
    return False


def _listed(value) -> Tuple[str, ...]:
    if value in (None, ""):
        return ()
    if isinstance(value, (list, tuple)):
        return tuple(str(v).strip() for v in value if str(v).strip())
    return (str(value).strip(),)


def parse_connection(data: dict, source: Optional[Path] = None) -> ConnectionKind:
    where = " (%s)" % source.name if source else ""
    if not isinstance(data, dict) or not data.get("connection_id"):
        raise LibraryError("a connection kind needs a connection_id%s" % where)
    kind_id = str(data["connection_id"])
    if not data.get("name"):
        raise LibraryError("connection kind %s needs a name%s" % (kind_id, where))
    style = str(data.get("integration_style") or "")
    if style not in INTEGRATION_STYLES:
        raise LibraryError(
            "connection kind %s has integration_style %r; it is one of %s%s"
            % (kind_id, style, ", ".join(INTEGRATION_STYLES), where)
        )
    protocols = _listed(data.get("protocols"))
    if not protocols:
        # A kind with no protocol recognizes nothing, and says nothing a new
        # interface could be proposed with.
        raise LibraryError("connection kind %s names no protocol%s" % (kind_id, where))
    core_access = str(data.get("core_access") or "")
    if core_access and core_access not in CORE_ACCESS:
        raise LibraryError(
            "connection kind %s has core_access %r; it is one of %s%s"
            % (kind_id, core_access, ", ".join(CORE_ACCESS), where)
        )
    datastore = str(data.get("datastore") or "")
    if datastore and datastore not in DATASTORE_ENDS:
        raise LibraryError(
            "connection kind %s has datastore %r; it is one of %s%s"
            % (kind_id, datastore, ", ".join(DATASTORE_ENDS), where)
        )
    return ConnectionKind(
        connection_id=kind_id,
        name=str(data["name"]),
        description=" ".join(str(data.get("description") or "").split()),
        integration_style=style,
        protocols=protocols,
        auth_methods=_listed(data.get("auth_methods")),
        frequency=str(data.get("frequency") or ""),
        direction=str(data.get("direction") or ""),
        patterns=_listed(data.get("patterns")),
        datastore=datastore,
        core_access=core_access,
        source=source,
    )


def load_connections(root: Path) -> Dict[str, ConnectionKind]:
    """Every kind, in file order, the organization's after the shipped ones.
    A missing folder is an empty catalog: the kinds describe an estate, and
    an estate need not have any yet."""
    return load_layer(
        root, CONNECTIONS_DIR, parse_connection, lambda k: k.connection_id, "connection kind"
    )


def overlaps(kinds: Dict[str, ConnectionKind]) -> List[str]:
    """Each style and protocol two kinds both claim, said as a finding. An
    interface over it would be of both, and the catalog would count it twice."""
    claimed: Dict[Tuple[str, str], str] = {}
    out: List[str] = []
    for kind in kinds.values():
        for protocol in kind.protocols:
            key = (kind.integration_style, protocol.lower())
            if key in claimed:
                out.append(
                    "connection kinds %s and %s both claim %s over %s"
                    % (claimed[key], kind.connection_id, kind.integration_style, protocol)
                )
            else:
                claimed[key] = kind.connection_id
    return out


def find_kind(word: str, kinds: Dict[str, ConnectionKind]) -> Optional[ConnectionKind]:
    """The kind a word names, by its id or its name, case aside: what an
    arrow says (`API call`, `api-call`) or a notebook asks for."""
    key = str(word or "").strip().lower()
    if not key:
        return None
    for kind in kinds.values():
        if key in (kind.connection_id.lower(), kind.name.lower()):
            return kind
    return None


def kind_by_protocol(protocol: str, kinds: Dict[str, ConnectionKind]) -> Optional[ConnectionKind]:
    """The one kind that carries a protocol, when exactly one does: an
    arrow that says `MQ` is a request on a queue here, and one that says a
    protocol two kinds carry says nothing about its kind."""
    key = str(protocol or "").strip().lower()
    hits = [k for k in kinds.values() if key and key in (p.lower() for p in k.protocols)]
    return hits[0] if len(hits) == 1 else None


def kind_of(interface: dict, kinds: Dict[str, ConnectionKind]) -> Optional[str]:
    """The kind an interface's own fields say it is, or None."""
    style = str(interface.get("integration_style") or "")
    protocol = str(interface.get("protocol") or "").lower()
    for kind in kinds.values():
        if kind.integration_style == style and protocol in (p.lower() for p in kind.protocols):
            return kind.connection_id
    return None


def sorted_by_kind(
    interfaces: Sequence[dict], kinds: Dict[str, ConnectionKind]
) -> Tuple[Dict[str, List[dict]], List[dict]]:
    """Each kind's interfaces, and the ones of no kind, in id order."""
    by_kind: Dict[str, List[dict]] = {kind_id: [] for kind_id in kinds}
    none: List[dict] = []
    for record in sorted(interfaces, key=lambda r: str(r.get("interface_id"))):
        found = kind_of(record, kinds)
        (by_kind[found] if found else none).append(record)
    return by_kind, none
