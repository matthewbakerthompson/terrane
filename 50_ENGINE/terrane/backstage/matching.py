"""The four passes that match a catalog's entities to the model's records."""

from __future__ import annotations

from typing import Any, Dict, List, NamedTuple, Optional, Tuple

from ..cmdb import FUZZY_THRESHOLD
from ..match import Matcher, normalize
from ..model import Model
from ..schema import ENTITY_TYPES
from .catalog import Catalog, entity_ref
from .settings import ID_ANNOTATION, MADE_ANNOTATION, Settings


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
    Kind("Component", ("software_components",), "software components"),
)


def field_owner(field_sot: Dict[str, Dict[str, str]], record_type: str, field: str) -> str:
    """Who wins a field, `model` or `backstage`. Every field of a software
    component is Backstage's, whatever `field_sot.yaml` says: the record
    came from a Component and has no other author to side with."""
    if record_type == "software_components":
        return "backstage"
    return field_sot.get(record_type, {}).get(field, "model")


def _retirable(record: dict, namespace: str, catalog_refs: frozenset) -> bool:
    """Whether a pull retires this software component: one a pull linked
    (its `backstage_ref` names a Component of the namespace read) whose
    Component the catalog no longer holds, not retired already. One with no
    `backstage_ref` was written by hand and is never Backstage's to retire,
    and one of another namespace is beyond what the catalog read can say."""
    ref = _text(record.get("backstage_ref")).lower()
    kind, _, rest = ref.partition(":")
    return (kind == "component" and rest.partition("/")[0] == namespace.strip().lower()
            and ref not in catalog_refs and _text(record.get("status")) != "Retired")


class _Match(NamedTuple):
    entity: dict
    #: "linked" (passes 1 and 2), "name" (pass 3), "candidate" (pass 4),
    #: "ambiguous" or "none".
    outcome: str
    confidence: str
    #: (record_type, record) pairs: one, except for an ambiguous name.
    records: Tuple[Tuple[str, dict], ...] = ()
    note: str = ""
    #: The pass that linked it, set where the match is made: "annotation",
    #: "ref" or "name" (passes 1 to 3), empty for the rest.
    how: str = ""
    #: For an entity made ambiguous by another claiming its one record: the
    #: refs of every entity claiming it, itself included. Empty when it is
    #: ambiguous because it could be several records, which reads the
    #: other way round and needs the other advice.
    claimants: Tuple[str, ...] = ()
    #: Whether those claims were explicit (passes 1 and 2) rather than by
    #: name: the way out of each is different.
    explicit: bool = False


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


def _flat(value: Any) -> str:
    """A value as a record's file holds it once written: `records.field_lines`
    writes text on one line, every run of white space one space. The one
    rule the drift report and the pull compare by: compared raw, a
    description Backstage wraps over two lines was planned as an update on
    every pull, and with the report stripping alone and the pull flattening,
    a clean pull left it an `ATTR_MISMATCH` in the report for good."""
    return " ".join(str(value or "").split())


def kind_word(kind: str) -> str:
    """A Backstage kind in a sentence, with its article: "an API", "a System"."""
    word = "API" if kind.lower() == "api" else kind[:1].upper() + kind[1:]
    # "an" before a vowel sound: "an API", but "a User".
    return ("an " if word[:1] in "AEIO" else "a ") + word


def _annotation(entity: dict, key: str) -> str:
    annotations = _meta(entity).get("annotations")
    return _text(annotations.get(key)) if isinstance(annotations, dict) else ""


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
        elif entity["kind"] not in wanted:
            why = "other kinds"
        elif _annotation(entity, MADE_ANNOTATION):
            # The Component that holds the export's own pages: read as a
            # software component, every pull held it back for no system.
            why = "Terrane's own pages"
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
            first.append(_Match(entity, "linked", "annotation", (by_id[claimed],), how="annotation"))
        elif len(named_by) == 1:
            first.append(_Match(entity, "linked", "linked", tuple(named_by), how="ref"))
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
            return _Match(entity, "name", "name-exact", tuple(hits), how="name")
        if hits:
            return _Match(entity, "ambiguous", "name-exact", tuple(hits),
                          "%d %s share this normalized name" % (len(hits), kind.plural))
    return _Match(entity, "none", "none")


def _several_claims(matches: List[_Match]) -> List[_Match]:
    """Several entities linked to one record. An explicit claim (passes 1
    and 2, the annotation or the record's `backstage_ref`) beats a claim by
    name, as the passes rank them: the one explicit claimant keeps the
    record, and an entity that only shares its name is matched as if pass 3
    had found nothing. Otherwise none is taken over the other, several
    explicit claims or several by name alike: Backstage holding a record
    twice is the finding. Equal footing for all once froze a Component a
    pull had linked the day another took the same title."""
    claims: Dict[Tuple[str, str], List[_Match]] = {}
    for m in matches:
        if m.outcome in ("linked", "name"):
            claims.setdefault((m.records[0][0], _record_id(*m.records[0])), []).append(m)
    out = []
    for m in matches:
        if m.outcome in ("linked", "name"):
            rivals = claims[(m.records[0][0], _record_id(*m.records[0]))]
            explicit = [r for r in rivals if r.outcome == "linked"]
            if len(explicit) == 1 and len(rivals) > 1:
                if m.outcome == "name":
                    m = _Match(m.entity, "none", "none")
            elif len(rivals) > 1:
                # Among explicit claims a name claim is weaker still, so
                # only the explicit ones contest the record.
                equal = explicit or rivals
                if m in equal:
                    m = m._replace(outcome="ambiguous", note="%d entities claim this record" % len(equal),
                                   claimants=tuple(sorted(entity_ref(r.entity) for r in equal)),
                                   explicit=bool(explicit))
                else:
                    m = _Match(m.entity, "none", "none")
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


class Linked(NamedTuple):
    record_type: str
    record_id: str
    #: "annotation", "ref" or "name": passes 1, 2 and 3.
    how: str


class Links(NamedTuple):
    #: Entity ref to the record passes 1 to 3 link it to.
    linked: Dict[str, Linked]
    #: Entity ref to the (record_type, record_id) pass 4 proposed. A person
    #: confirms it first, so a pull never applies one.
    candidates: Dict[str, Tuple[str, str]]
    #: Entity ref to every record it could be, when it could be several.
    ambiguous: Dict[str, Tuple[Tuple[str, str], ...]]
    #: Entity ref to the one record it and other entities all claim, with
    #: every claimant's ref, itself included, and whether the claims are
    #: explicit (else by name). Only one of them can be it.
    contested: Dict[str, Tuple[Tuple[str, str], Tuple[str, ...], bool]]


def links(model: Model, catalog: Catalog, settings: Settings) -> Links:
    """What each entity of the reconciled kinds came to, with how it was linked."""
    return _links_of(_matches(model, catalog, settings)[0])


def _links_of(matches: Dict[str, List[_Match]]) -> Links:
    linked: Dict[str, Linked] = {}
    candidates: Dict[str, Tuple[str, str]] = {}
    ambiguous: Dict[str, Tuple[Tuple[str, str], ...]] = {}
    contested: Dict[str, Tuple[Tuple[str, str], Tuple[str, ...], bool]] = {}
    for kind_matches in matches.values():
        for m in kind_matches:
            ref = entity_ref(m.entity)
            pairs = tuple((t, _record_id(t, r)) for t, r in m.records)
            if m.outcome in ("linked", "name"):
                linked[ref] = Linked(pairs[0][0], pairs[0][1], m.how)
            elif m.outcome == "candidate":
                candidates[ref] = pairs[0]
            elif m.outcome == "ambiguous" and m.claimants:
                contested[ref] = (pairs[0], m.claimants, m.explicit)
            elif m.outcome == "ambiguous":
                ambiguous[ref] = pairs
    return Links(linked, candidates, ambiguous, contested)


def link(model: Model, catalog: Catalog, settings: Settings) -> Dict[str, Tuple[str, str]]:
    """Entity ref to (record_type, record_id) for every pair passes 1 to 3
    link. A candidate is not a link: a person confirms it first."""
    return {ref: (v.record_type, v.record_id) for ref, v in links(model, catalog, settings).linked.items()}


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


def _reference_key(text: str, default_kind: str, entity: dict) -> Tuple[str, str]:
    """A `[kind:][namespace/]name` reference as (its kind, the entity ref it
    names), the kind and namespace filled in as Backstage fills them: the
    kind the field expects, the namespace of the entity that wrote it."""
    written = text.strip()
    kind, _, rest = written.partition(":") if ":" in written else (default_kind, "", written)
    kind = (kind or default_kind).strip().lower()
    namespace, _, name = rest.rpartition("/")
    namespace = namespace or str(_meta(entity).get("namespace") or "default")
    return kind, f"{kind}:{namespace}/{name}".lower()


def _resolve(text: str, ref: _Reference, entity: dict, ctx: _Context) -> Tuple[Optional[str], str]:
    """A `[kind:][namespace/]name` reference as (the id of the record its
    entity links to, ""), or (None, why it resolves to none). A reference
    that cannot be resolved is not a disagreement: compared as written, an
    unlinked Group read as a mismatch on every system it owns."""
    kind, key = _reference_key(text, ref.kind, entity)
    if kind != ref.kind:
        return None, "The %s is %s, not a %s." % (ref.role, kind_word(kind), ref.label)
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
    """Each field the pair has to compare, both sides as a record's file
    holds them (`_flat`), so the report and the pull, which both read this,
    find the same differences. An unmapped lifecycle comes back with a model
    value of None, and an owner or domain that resolves to no record with
    the reason, to be said apart from a disagreement."""
    fields = {f.name for f in ENTITY_TYPES[record_type].fields}
    meta, spec = _meta(entity), _spec(entity)
    out: List[_Compared] = []
    # The name only against a title: Backstage keeps metadata.name to a
    # slug, which no model name with a space in it can equal.
    for field, theirs in (("name", meta.get("title")), ("description", meta.get("description"))):
        if field in fields and _flat(theirs):
            out.append(_Compared(field, _flat(record.get(field)), _flat(theirs)))
    lifecycle = _flat(spec.get("lifecycle"))
    if lifecycle and "status" in fields:
        status = ctx.settings.lifecycles.get(lifecycle.lower())
        out.append(_Compared("status", _flat(record.get("status")) if status else None, _flat(status) or lifecycle))
    references = []
    if _flat(spec.get("owner")) and "owner_org_id" in fields:
        references.append(("owner_org_id", _flat(record.get("owner_org_id")), str(spec["owner"]), _OWNER))
    if record_type == "systems" and _flat(spec.get("domain")):
        references.append(("product", _flat(ctx.product_of.get(_record_id(record_type, record), "")),
                           str(spec["domain"]), _DOMAIN))
    for field, ours, written, ref in references:
        resolved, why = _resolve(written, ref, entity, ctx)
        out.append(_Compared(field, ours, _flat(resolved if resolved is not None else written), why))
    return out
