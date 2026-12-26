"""The plan a pull makes: what it adds, links, updates, retires and holds back.

A pure function of the model, the catalog and the settings. It reads and
decides and writes nothing, so the dry run, the picture and the real run all
print and apply one plan, and a person sees everything a pull will do before
any of it is done.

What the plan never does, whatever the catalog says: create a system, apply
a pass 4 (candidate) match, or overwrite a record no Component links to. Each
of those is held back with a sentence saying why, for a person to settle.
"""

from __future__ import annotations

import re
from typing import Any, Dict, List, NamedTuple, Optional, Tuple, Union

from ..match import normalize
from ..model import Model
from ..schema import ENTITY_TYPES
from ..validate import ID_PATTERN
from .catalog import Catalog
from .matching import (Links, _annotation, _compared, _Context, _flat, _meta, _reference_key, _retirable, _shown_name,
                       _spec, _text, entity_ref, field_owner, kind_word, links)
from .dependencies import plan_relations
from .settings import MADE_ANNOTATION, Settings

#: A pull that would retire more than this share of the software components
#: the model holds writes nothing unless told to: a catalog that is a slice
#: of the real one (a kind filter, one team's export) reads as most of the
#: estate gone.
RETIRE_FRACTION = 0.2


class Add(NamedTuple):
    record_type: str            # "software_components" or "org_units"
    record_id: str
    values: Dict[str, Any]      # every field written, backstage_ref and source ("Backstage") included
    entity_ref: str


class Link(NamedTuple):         # backstage_ref written on a record linked by pass 1 or 3
    record_type: str
    record_id: str
    entity_ref: str
    #: "annotation" or "name": how this pull matched the two, which holds
    #: for this pull even where the link cannot be written to the file.
    how: str = ""


class Update(NamedTuple):
    record_type: str
    record_id: str
    field: str
    before: str
    #: Empty when Backstage no longer has the field: written, the record
    #: leaves the field out, as an add of the same Component would.
    after: str


class Retire(NamedTuple):
    record_id: str
    backstage_ref: str


class Held(NamedTuple):
    entity_ref: str
    reason: str                 # a whole sentence, shown as it is
    #: The software component's field the reason is about (system_id,
    #: owner_org_id or status), where it is about one; the drift report
    #: puts a linked Component's row on it.
    field: str = ""
    #: The drift report's category for that row: UNRESOLVED_REF,
    #: UNMAPPED_VALUE or HELD_BACK, decided where the reason is made.
    category: str = ""


class PullPlan(NamedTuple):
    adds: List[Add]
    links: List[Link]
    updates: List[Update]
    retires: List[Retire]
    held: List[Held]
    notes: List[str]            # e.g. "The catalog holds no Component, so nothing is retired."
    retire_of: Tuple[int, int]  # (would retire, software components the model holds)
    needs_confirm: bool         # retire_of[0] > RETIRE_FRACTION * retire_of[1]
    #: What the software components depend on, relation name to rows: the
    #: whole of the pull's own relations file. None leaves the file alone.
    relations: Optional[Dict[str, List[Dict[str, str]]]] = None


#: The fields of a software component a pull keeps equal to its Component.
#: `source` is not among them: it says where a record came from, and a
#: record written by hand and linked later was still written by hand.
#: `backstage_ref` is a `Link`'s to write.
_SOFTWARE_COMPONENT_FIELDS = ("name", "description", "status", "system_id", "owner_org_id", "software_type",
                              "repository_url", "catalog_url")

#: Said when `field_sot.yaml` gives a system's product to Backstage, which
#: a pull once skipped without a word.
PRODUCT_NOT_PULLED = ("field_sot.yaml gives a system's product to Backstage, but a pull does not bring it in: a "
                      "system's product is the product that includes it, set on the product, not a field of the "
                      "system.")


def _id_part(name: str) -> str:
    return re.sub(r"[^A-Z0-9]+", "-", name.upper())


def software_component_id(name: str) -> str:
    """`SWC-` and the Backstage name, upper-cased, every run of other
    characters one dash: `payments-api` gives `SWC-PAYMENTS-API`."""
    return "SWC-" + _id_part(name)


def org_unit_id(name: str) -> str:
    """`ORG-` and a Group's name, by the same rule."""
    return "ORG-" + _id_part(name)


def repository_url(entity: dict) -> str:
    """Where the Component's code is: its source location without the
    `url:` Backstage puts before it, else its GitHub project, else empty."""
    location = _annotation(entity, "backstage.io/source-location")
    if location:
        return location[len("url:"):] if location.startswith("url:") else location
    slug = _annotation(entity, "github.com/project-slug")
    return "https://github.com/" + slug if slug else ""


class _Reading(NamedTuple):
    """The catalog as the plan reads it, worked out once."""
    found: Links
    #: The entities of the namespace read, by ref: the ones matching ran on.
    entities: Dict[str, dict]
    #: Every entity's ref, whatever its namespace.
    catalog_refs: frozenset
    #: The Components of the namespace read, sorted by ref, so which of two
    #: claims on one id wins never turns on the order the pages came in.
    components: List[dict]
    #: Whether the catalog holds a Component in any namespace at all.
    any_component: bool


def _read(model: Model, catalog: Catalog, settings: Settings, found: Optional[Links] = None) -> _Reading:
    """`found` is the matching already done, when the caller has it."""
    namespace = settings.namespace.strip().lower()
    here = {entity_ref(e): e for e in catalog.entities
            if str(_meta(e).get("namespace") or "default").strip().lower() == namespace}
    # Not the Component the export made to hold its own pages, which is no
    # team's software: matching passes over it, and so does the plan.
    components = [here[ref] for ref in sorted(here) if here[ref]["kind"] == "Component"
                  and not _annotation(here[ref], MADE_ANNOTATION)]
    return _Reading(found if found is not None else links(model, catalog, settings), here, frozenset(entity_ref(e) for e in catalog.entities),
                    components, any(e["kind"] == "Component" and not _annotation(e, MADE_ANNOTATION)
                                    for e in catalog.entities))


class _Owner(NamedTuple):
    org_id: str
    #: The Group to bring in as that org unit, when no org unit links to it.
    group: Optional[dict] = None


#: The drift report's category for each kind of reason a pull holds a
#: linked Component back: a reference naming an entity the model links
#: nothing to, a lifecycle word the settings lack, and the rest. Decided
#: here, where the reason is made: filed by the field alone, a Component
#: with no lifecycle read "Link the System, Group or Domain first".
UNRESOLVED, UNMAPPED, HELD = "UNRESOLVED_REF", "UNMAPPED_VALUE", "HELD_BACK"


class _Why(NamedTuple):
    """Why a Component is held back, the field of its software component
    that the reason is about, and the drift report's category for it."""
    field: str
    reason: str
    category: str = HELD


def _owner(entity: dict, reading: _Reading) -> Union[_Owner, _Why]:
    """The org unit that owns a Component, or why there is none to name."""
    def why(reason: str, category: str = HELD) -> _Why:
        return _Why("owner_org_id", reason, category)

    written = _text(_spec(entity).get("owner"))
    if not written:
        return why("It names no owner (spec.owner), and a software component is owned by a team.")
    kind, key = _reference_key(written, "group", entity)
    if kind == "user":
        return why("It is owned by a User, %s, and a software component is owned by a team: a Group." % key)
    if kind != "group":
        return why("Its owner, %s, is %s, not a Group." % (key, kind_word(kind)))
    hit = reading.found.linked.get(key)
    if hit and hit.record_type == "org_units":
        return _Owner(hit.record_id)
    if key in reading.found.candidates:
        # Bringing the Group in beside an org unit it is likely to be would
        # make the duplicate a person then has to merge.
        org = reading.found.candidates[key][1]
        return why("Its owner, %s, may be the org unit %s (a close name, not applied); put backstage_ref: %s on "
                   "%s if they are one, then pull again." % (key, org, key, org), UNRESOLVED)
    if key in reading.found.ambiguous:
        orgs = ", ".join(i for _t, i in reading.found.ambiguous[key])
        return why("Its owner, %s, could be any of the org units %s; put backstage_ref: %s on the one it is, "
                   "and on no other, then pull again." % (key, orgs, key), UNRESOLVED)
    if key in reading.found.contested:
        (_t, org), claimants, explicit = reading.found.contested[key]
        return why("Its owner, %s, %s" % (key, _contested(claimants, explicit, key, "Groups", "org unit", org)),
                   UNRESOLVED)
    group = reading.entities.get(key)
    if group is None:
        if key in reading.catalog_refs:
            return why("Its owner, %s, is in a namespace other than the one read." % key)
        return why("Its owner, %s, is no Group in the catalog." % key)
    return _Owner(org_unit_id(str(_meta(group)["name"])), group)


def _wanted(entity: dict, reading: _Reading, settings: Settings) -> Union[Tuple[Dict[str, Any], _Owner], _Why]:
    """A software component's every field as its Component gives them, with
    its owner, or why it is held back. A value is never guessed: a system,
    an owner or a status that does not resolve holds the whole software
    component, not the one field."""
    spec = _spec(entity)
    written = _text(spec.get("system"))
    if not written:
        return _Why("system_id", "It names no system (spec.system), and a software component is always part of one.")
    kind, key = _reference_key(written, "system", entity)
    if kind != "system":
        return _Why("system_id", "Its system, %s, is %s, not a System." % (key, kind_word(kind)))
    hit = reading.found.linked.get(key)
    if not hit or hit.record_type != "systems":
        if key not in reading.catalog_refs:
            return _Why("system_id", "Its system, %s, is no System in the catalog." % key)
        return _Why("system_id", "Its system, %s, is linked to no system in the model, and a pull never creates "
                                 "one." % key, UNRESOLVED)
    owner = _owner(entity, reading)
    if isinstance(owner, _Why):
        return owner
    lifecycle = _text(spec.get("lifecycle"))
    if not lifecycle:
        return _Why("status", "It has no lifecycle (spec.lifecycle), and a status is never guessed.")
    status = settings.lifecycles.get(lifecycle.lower())
    if not status:
        return _Why("status", 'Its lifecycle, "%s", has no entry in lifecycles in source.yaml, and a status is '
                              'never guessed.' % lifecycle, UNMAPPED)
    values: Dict[str, Any] = {"name": _flat(_shown_name(entity)), "status": status, "source": "Backstage",
                              "backstage_ref": entity_ref(entity), "system_id": hit.record_id,
                              "owner_org_id": owner.org_id}
    # An empty optional field is left out, not written empty, so a record
    # written once and read back compares equal to the next pull's.
    for field, value in (("description", _flat(_meta(entity).get("description"))),
                         ("software_type", _flat(spec.get("type"))),
                         ("repository_url", _flat(repository_url(entity))),
                         ("catalog_url", _flat(_annotation(entity, "backstage.io/view-url")))):
        if value:
            values[field] = value
    return values, owner


def _contested(claimants: Tuple[str, ...], explicit: bool, ref: str, kind_plural: str, noun: str,
               record_id: str) -> str:
    """The rest of the sentence for an entity that other entities claim one
    record with, naming only ways out that work. Explicit claims are the
    annotation in Backstage and the record's own `backstage_ref`; claims by
    name end once the record's `backstage_ref` names one of them, since an
    explicit claim beats a name."""
    others = ", ".join(c for c in claimants if c != ref)
    both = "both" if len(claimants) == 2 else "all"
    if explicit:
        return ("and %s %s claim the %s %s, and only one of them can be it. Leave the "
                "architecture-as-code/id annotation in Backstage, and the record's backstage_ref, naming that "
                "one alone, then pull again." % (others, both, noun, record_id))
    return ("and %s %s match the %s %s by name, and only one of them can be it. Put backstage_ref: %s on %s if "
            "it is this one, or give the other %s a title and a name of their own in Backstage, then pull again."
            % (others, both, noun, record_id, ref, record_id, kind_plural))


def _id_taken(record_id: str, ref: str, model: Model, taken: Dict[str, str]) -> str:
    """Why `record_id` cannot be written for the entity `ref`, or "" when it
    can. Ids are unique across every kind, so any record holding it counts."""
    if not ID_PATTERN.match(record_id):
        return "%s is no valid id." % record_id
    if record_id in taken:
        if taken[record_id] == ref:
            return ""
        return ("%s is taken by %s, which this pull adds: their two names make one id."
                % (record_id, taken[record_id]))
    hit = model.find(record_id)
    if hit is None:
        return ""
    record_type, record = hit
    said = '%s is already the %s "%s", and a pull never overwrites a record' % (
        record_id, ENTITY_TYPES[record_type].label, _text(record.get("name")))
    if _text(record.get("backstage_ref")):
        return said + "."
    return said + "; put backstage_ref: %s on it if they are one, then pull again." % ref


class Components(NamedTuple):
    """What a pull decides for the Components of the namespace read."""
    adds: List[Add]
    updates: List[Update]
    held: List[Held]
    #: A linked Component's updates, by its ref: none when it agrees.
    changes: Dict[str, List[Update]]
    #: Each Group a pull brings in as an org unit, by its ref, with the id.
    groups: Dict[str, str]


def _plan_software_components(model: Model, reading: _Reading, settings: Settings) -> Components:
    """Each Component of the namespace read: added, brought up to date, or
    held back. An owning Group comes in as an org unit only with a software
    component that needs it, so a directory of hundreds of Groups brings in
    the few that own something."""
    adds: List[Add] = []
    updates: List[Update] = []
    held: List[Held] = []
    changes: Dict[str, List[Update]] = {}
    taken: Dict[str, str] = {}
    for entity in reading.components:
        ref = entity_ref(entity)
        found = reading.found
        if ref in found.candidates:
            record_id = found.candidates[ref][1]
            held.append(Held(ref, "It may be the software component %s (a close name, not applied); put "
                                  "backstage_ref: %s on %s if they are one, then pull again."
                                  % (record_id, ref, record_id)))
            continue
        if ref in found.ambiguous:
            ids = ", ".join(i for _t, i in found.ambiguous[ref])
            held.append(Held(ref, "It could be any of the software components %s; put backstage_ref: %s on "
                                  "the one it is, and on no other, then pull again." % (ids, ref)))
            continue
        if ref in found.contested:
            (_t, record_id), claimants, explicit = found.contested[ref]
            held.append(Held(ref, "It " + _contested(claimants, explicit, ref, "Components", "software component",
                                                     record_id)))
            continue
        wanted = _wanted(entity, reading, settings)
        if isinstance(wanted, _Why):
            held.append(Held(ref, wanted.reason, wanted.field, wanted.category))
            continue
        values, owner = wanted
        group_ref = entity_ref(owner.group) if owner.group is not None else ""
        if group_ref:
            # A Group another outranked for an org unit of its own name (it
            # claimed it by name alone, the other by the annotation or the
            # record's ref) is matched as if its name found nothing, and came
            # in beside that org unit as a second one of the same name.
            twin = _same_name(owner.group, model)
            if twin:
                held.append(Held(ref, "Its owner, %s, has the name of the org unit %s, which another Group is "
                                      "linked to; brought in, it would be a second org unit of that name. If it "
                                      "is another team, give the Group a title of its own; if it is that one, "
                                      "put backstage_ref: %s on %s and take the other Group's claim off, then "
                                      "pull again." % (group_ref, twin, group_ref, twin), "owner_org_id", UNRESOLVED))
                continue
            why = _id_taken(owner.org_id, group_ref, model, taken)
            if why:
                held.append(Held(ref, "Its owner, %s, would come in as the org unit %s, but %s"
                                      % (group_ref, owner.org_id, why), "owner_org_id", HELD))
                continue
        linked = found.linked.get(ref)
        if linked is None:
            record_id = software_component_id(str(_meta(entity)["name"]))
            why = _id_taken(record_id, ref, model, taken)
            if why:
                held.append(Held(ref, why))
                continue
            adds.append(Add("software_components", record_id, values, ref))
            taken[record_id] = ref
        else:
            record = model.get(linked.record_type, linked.record_id) or {}
            changes[ref] = [Update(linked.record_type, linked.record_id, field, _flat(record.get(field)),
                                   _flat(values.get(field)))
                            for field in _SOFTWARE_COMPONENT_FIELDS
                            if _flat(record.get(field)) != _flat(values.get(field))]
            updates.extend(changes[ref])
        if group_ref and owner.org_id not in taken:
            adds.append(Add("org_units", owner.org_id, _org_unit_values(owner.group), group_ref))
            taken[owner.org_id] = group_ref
    groups = {a.entity_ref: a.record_id for a in adds if a.record_type == "org_units"}
    return Components(adds, updates, held, changes, groups)


def _same_name(group: dict, model: Model) -> str:
    """The id of an org unit the model holds under this Group's name, or
    nothing: the first by id, so the sentence naming it is the same each run."""
    name = normalize(_shown_name(group))
    twins = sorted(str(o["org_unit_id"]) for o in model.all_of("org_units")
                   if name and normalize(o.get("name") or "") == name)
    return twins[0] if twins else ""


def _org_unit_values(group: dict) -> Dict[str, Any]:
    # A Group has no lifecycle to read a status from; one Backstage holds
    # is a team at work today, which is what Active says.
    values: Dict[str, Any] = {"name": _flat(_shown_name(group)), "status": "Active", "source": "Backstage",
                              "backstage_ref": entity_ref(group)}
    description = _flat(_meta(group).get("description"))
    if description:
        values["description"] = description
    return values


def _decided(model: Model, catalog: Catalog, settings: Settings, found: Links) -> Components:
    """What a pull would do with each Component: what the drift report says
    of a Component it lists comes from the decision the plan makes, not a
    second copy of its rules."""
    return _plan_software_components(model, _read(model, catalog, settings, found), settings)


def _plan_links(model: Model, reading: _Reading, held: List[Held]) -> List[Link]:
    """`backstage_ref` on every record passes 1 to 3 link whose ref is not
    that entity's already. A held Component's record is left as it is,
    its link included: holding it back means touching nothing of it."""
    holding = {h.entity_ref for h in held}
    out = []
    for ref, linked in reading.found.linked.items():
        record = model.get(linked.record_type, linked.record_id) or {}
        if ref not in holding and _text(record.get("backstage_ref")).lower() != ref:
            out.append(Link(linked.record_type, linked.record_id, ref, linked.how))
    return out


def _plan_model_kind_updates(model: Model, reading: _Reading, settings: Settings,
                             field_sot: Dict[str, Dict[str, str]]) -> List[Update]:
    """A field of a system, an org unit, a product or an API's record,
    compared as the drift report compares it, and updated only where
    `field_sot.yaml` gives it to Backstage and both sides have a value."""
    ctx = _Context(settings, field_sot, {r: (l.record_type, l.record_id) for r, l in reading.found.linked.items()},
                   {}, reading.catalog_refs)
    out = []
    for ref, linked in reading.found.linked.items():
        if linked.record_type == "software_components":
            continue
        record = model.get(linked.record_type, linked.record_id) or {}
        for c in _compared(reading.entities[ref], linked.record_type, record, ctx):
            # A system's product is compared through the relation that
            # includes it, which a field written here would not change: the
            # next pull would plan the same update again.
            if c.field == "product" or c.unresolved or not c.ours or not c.theirs or c.ours == c.theirs:
                continue
            if field_owner(field_sot, linked.record_type, c.field) == "backstage":
                out.append(Update(linked.record_type, linked.record_id, c.field, c.ours, c.theirs))
    return out


def _plan_retirements(model: Model, reading: _Reading, settings: Settings
                      ) -> Tuple[List[Retire], List[str], Tuple[int, int]]:
    """A software component a pull brought in whose Component is gone. Only
    against a catalog that holds Components of the namespace read: one with
    none is a catalog of other kinds, not proof that every one went."""
    # Those of another namespace are beyond what this catalog can say, and
    # counted here they hid a whole namespace going behind a larger one.
    here = "component:%s/" % settings.namespace.strip().lower()
    live = [r for r in model.all_of("software_components") if _text(r.get("status")) != "Retired"
            and (not _text(r.get("backstage_ref")) or _text(r.get("backstage_ref")).lower().startswith(here))]
    if not reading.components:
        if reading.any_component:
            note = ("The catalog holds no Component in the namespace %s, so nothing is retired."
                    % settings.namespace.strip().lower())
        else:
            note = "The catalog holds no Component, so nothing is retired."
        return [], [note], (0, len(live))
    linked = {l.record_id for l in reading.found.linked.values() if l.record_type == "software_components"}
    retires = [Retire(str(r["software_component_id"]), _text(r.get("backstage_ref")).lower()) for r in live
               if str(r["software_component_id"]) not in linked
               and _retirable(r, settings.namespace, reading.catalog_refs)]
    return retires, [], (len(retires), len(live))


def plan_pull(model: Model, catalog: Catalog, settings: Settings,
              field_sot: Dict[str, Dict[str, str]]) -> PullPlan:
    """What a pull of `catalog` into `model` does. Nothing is written."""
    reading = _read(model, catalog, settings)
    adds, updates, held, _changes, _groups = _plan_software_components(model, reading, settings)
    plan_links = _plan_links(model, reading, held)
    updates = updates + _plan_model_kind_updates(model, reading, settings, field_sot)
    retires, notes, retire_of = _plan_retirements(model, reading, settings)
    if field_owner(field_sot, "systems", "product") == "backstage":
        notes = notes + [PRODUCT_NOT_PULLED]
    relations = None
    if reading.components:
        # A catalog with no Component says nothing of what they need: read
        # as "nothing", it would empty the file.
        planned = plan_relations(model, reading.components, reading.found,
                                 {a.entity_ref: a.record_id for a in adds if a.record_type == "software_components"},
                                 {h.entity_ref for h in held}, settings.namespace,
                                 any(e["kind"] == "API" for e in catalog.entities))
        relations, notes = planned.rows, notes + planned.notes
    return PullPlan(
        adds=sorted(adds, key=lambda a: (a.record_id, a.record_type)),
        links=sorted(plan_links, key=lambda l: (l.record_id, l.record_type)),
        updates=sorted(updates, key=lambda u: (u.record_id, u.record_type, u.field)),
        retires=sorted(retires),
        held=sorted(held),
        notes=notes,
        retire_of=retire_of,
        needs_confirm=retire_of[0] > RETIRE_FRACTION * retire_of[1],
        relations=relations,
    )
