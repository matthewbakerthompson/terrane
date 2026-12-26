"""What the teams say their software needs, read from a catalog.

A Component's `dependsOn`, `providesApis` and `consumesApis` are kept by the
people who write the code, which makes them the best evidence there is of a
connection nobody recorded. They are evidence and no more: a dependency says
two things talk and never how, so a pull keeps them as relations of the
software components, the drift report names each pair of systems they join
where the model has no connection, and nothing here makes an interface.
"""

from __future__ import annotations

from typing import Any, Dict, List, NamedTuple, Set, Tuple

from ..loader import ModelFileError, parse_data_text
from ..model import Model
from .matching import Links, _annotation, _reference_key, _spec, _text, entity_ref
from .settings import ID_ANNOTATION

DEPENDS_ON = "software_component_depends_on"
USES = "software_component_uses_interface"
#: The one file a pull keeps relations in. It writes the whole of it, so
#: nothing by hand goes there.
RELATIONS_FILE = "10_MODEL/relations/backstage.yaml"


class Need(NamedTuple):
    """One thing a Component says: `source` is always the Component whose
    software needs or provides `target`."""
    source: str                 # an entity ref
    how: str                    # "depends on", "Provides" or "Consumes"
    target: str                 # an entity ref


def _listed(entity: dict, field: str) -> List[str]:
    value = _spec(entity).get(field)
    values = value if isinstance(value, list) else [value] if isinstance(value, str) else []
    return [_text(v) for v in values if isinstance(v, str) and _text(v)]


def needs(entity: dict) -> List[Need]:
    """What one Component says, in the order it says it, each once.
    `dependencyOf` is the same fact from the other end."""
    ref = entity_ref(entity)
    out: List[Need] = []
    for written in _listed(entity, "dependsOn"):
        out.append(Need(ref, "depends on", _reference_key(written, "component", entity)[1]))
    for written in _listed(entity, "dependencyOf"):
        out.append(Need(_reference_key(written, "component", entity)[1], "depends on", ref))
    for field, how in (("providesApis", "Provides"), ("consumesApis", "Consumes")):
        for written in _listed(entity, field):
            out.append(Need(ref, how, _reference_key(written, "api", entity)[1]))
    return list(dict.fromkeys(out))


class Relations(NamedTuple):
    #: Relation name to its rows, sorted, both names always there.
    rows: Dict[str, List[Dict[str, str]]]
    #: What was said and not brought in, a sentence each.
    notes: List[str]


def _row(need: Need, source: str, target: str) -> Tuple[str, Dict[str, str]]:
    if need.how == "depends on":
        return DEPENDS_ON, {"from_software_component_id": source, "to_software_component_id": target}
    return USES, {"software_component_id": source, "offered_interface_id": target, "part": need.how}


def _key(row: Dict[str, Any]) -> Tuple[str, ...]:
    return tuple(str(row.get(c) or "") for c in ("from_software_component_id", "to_software_component_id",
                                                 "software_component_id", "offered_interface_id", "part"))


def _in_file(row: Dict[str, Any]) -> bool:
    return str(row.get("_source") or "").replace("\\", "/").endswith(RELATIONS_FILE)


def _ours(model: Model) -> Dict[str, List[Dict[str, str]]]:
    """The rows of the pull's own file, without the reader's marks."""
    return {name: [{k: str(v) for k, v in r.items() if not k.startswith("_")}
                   for r in model.relation_rows(name) if _in_file(r)] for name in (DEPENDS_ON, USES)}


_PK = {"software_components": "software_component_id", "offered_interfaces": "offered_interface_id"}


def _by_ref(model: Model, record_type: str) -> Dict[str, str]:
    """The records of a type by the entity their `backstage_ref` names,
    whatever namespace it is in and whether this catalog lists it or not."""
    kind = "component" if record_type == "software_components" else "api"
    return {_reference_key(_text(r["backstage_ref"]), kind, {})[1]: str(r[_PK[record_type]])
            for r in model.all_of(record_type) if _text(r.get("backstage_ref"))}


def plan_relations(model: Model, components: List[dict], found: Links, added: Dict[str, str],
                   held: Set[str], namespace: str = "default", has_apis: bool = True) -> Relations:
    """The rows a pull's file holds once `components` are in. `added` is the
    id of each software component the pull adds, by ref; `held` the refs it
    holds back, whose rows stay as they are, since holding a Component back
    means touching nothing of it. So do the rows of a component of another
    `namespace` than the one read, of which this catalog says nothing, and
    where it lists no API (`has_apis`) the rows of what a component still
    names and nothing here can place. A row somebody wrote in another file
    is theirs, and is not said twice."""
    recorded = {t: _by_ref(model, t) for t in _PK}

    def record_of(ref: str, record_type: str) -> str:
        if record_type == "software_components" and ref in added:
            return added[ref]
        linked = found.linked.get(ref)
        if linked and linked.record_type == record_type:
            return linked.record_id
        # A slice of the catalog, or another namespace's entity: the model
        # knows the record by the link it already carries.
        return recorded[record_type].get(ref, "")

    by_hand = {(name, _key(r)) for name in (DEPENDS_ON, USES) for r in model.relation_rows(name) if not _in_file(r)}
    rows: Dict[str, Dict[Tuple[str, ...], Dict[str, str]]] = {DEPENDS_ON: {}, USES: {}}
    missing: List[str] = []
    other: List[str] = []
    unplaced: Set[str] = set()

    def keep(name: str, row: Dict[str, str]) -> None:
        if (name, _key(row)) not in by_hand:
            rows[name][_key(row)] = row

    for entity in components:
        if entity_ref(entity) in held:
            continue
        for need in needs(entity):
            wanted = "software_components" if need.how == "depends on" else "offered_interfaces"
            kinds = {need.source.partition(":")[0], need.target.partition(":")[0]}
            if need.how == "depends on" and kinds != {"component"}:
                other.append(need.target)
                continue
            source, target = record_of(need.source, "software_components"), record_of(need.target, wanted)
            if not source or not target:
                missing.append(need.source if not source else need.target)
                if need.how != "depends on" and not has_apis:
                    unplaced.add(source)
            elif source != target:
                keep(*_row(need, source, target))
    # Held back, by whichever way the Component and its record meet: a
    # contested one is linked to nothing, and is still the record's.
    holding = {found.linked[ref].record_id for ref in held if ref in found.linked}
    holding |= {recorded["software_components"][ref] for ref in held if ref in recorded["software_components"]}
    holding |= {_annotation(e, ID_ANNOTATION) for e in components if entity_ref(e) in held}
    elsewhere = {i for ref, i in recorded["software_components"].items()
                 if ref.partition(":")[2].partition("/")[0] != (namespace.strip().lower() or "default")}
    for name, ours in _ours(model).items():
        for row in ours:
            speaker = row.get("from_software_component_id") or row.get("software_component_id")
            ends = {speaker, row.get("to_software_component_id")}
            if ends & holding or speaker in elsewhere or name == USES and speaker in unplaced:
                keep(name, row)
    notes = []
    if missing:
        notes.append("%d dependenc%s left out: %s in the model for %s."
                     % (len(missing), "y was" if len(missing) == 1 else "ies were",
                        "there is no software component or offered interface", _few(set(missing))))
    if other:
        notes.append("%d dependenc%s on something other than a Component left out: %s."
                     % (len(other), "y" if len(other) == 1 else "ies", _few(set(other))))
    return Relations({name: [rows[name][k] for k in sorted(rows[name])] for name in rows}, notes)


def _short(ref: str) -> str:
    """A ref as a person says it: the name alone in the usual namespace."""
    rest = ref.partition(":")[2]
    return rest[len("default/"):] if rest.startswith("default/") else rest


def _few(refs: Set[str], limit: int = 6) -> str:
    shown = sorted(refs)
    return ", ".join(shown[:limit]) + (", and %d more" % (len(shown) - limit) if len(shown) > limit else "")


_HEAD = "# What the software components depend on, from Backstage."


def not_ours(text: str) -> str:
    """Why the file at `RELATIONS_FILE` is not the pull's to write over, or
    "": somebody's own file of that name was once emptied of the relations a
    pull knows nothing of."""
    if not text.lstrip("\ufeff").startswith(_HEAD):
        return "a pull did not write it"
    try:
        names = set(parse_data_text(text, RELATIONS_FILE) or {})
    except ModelFileError:
        return "it does not read"
    others = sorted(str(n) for n in names - {DEPENDS_ON, USES})
    return "it also holds %s" % ", ".join(others) if others else ""


def relations_text(rows: Dict[str, List[Dict[str, str]]]) -> str:
    """The pull's file: every value an id or a word of the schema's own, so
    none needs a quote."""
    lines = [_HEAD,
             "# `terrane backstage pull` writes the whole of this file. A row of your own",
             "# goes in another file of this folder."]
    for name in (DEPENDS_ON, USES):
        if not rows.get(name):
            continue
        lines += ["", "%s:" % name]
        for row in rows[name]:
            lines += ["  %s %s: %s" % (" " if i else "-", k, v) for i, (k, v) in enumerate(row.items())]
    return "\n".join(lines) + "\n"


def changed(model: Model, rows: Dict[str, List[Dict[str, str]]]) -> Tuple[int, int]:
    """How many rows the pull's file gains and loses."""
    before = {(name, _key(r)) for name, ours in _ours(model).items() for r in ours}
    after = {(name, _key(r)) for name, ours in rows.items() for r in ours}
    return len(after - before), len(before - after)


class Unrecorded(NamedTuple):
    """Two systems whose software says they talk, with no connection
    between them in the model."""
    source: str                 # a system id
    target: str
    #: Each thing the teams say, as a phrase.
    evidence: Tuple[str, ...]
    #: The Component that says the first of them.
    entity_ref: str


def unrecorded(model: Model, components: List[dict], entities: Dict[str, dict], found: Links) -> List[Unrecorded]:
    """Every pair of systems a Component's needs join, one entry a pair
    whichever way round, where no live connection does."""
    def system_of(ref: str) -> str:
        linked = found.linked.get(ref)
        if linked and linked.record_type == "offered_interfaces":
            # The model's own word for whose interface it is comes first.
            return str((model.get("offered_interfaces", linked.record_id) or {}).get("system_id") or "")
        written = _text(_spec(entities.get(ref) or {}).get("system"))
        if not written:
            return ""
        hit = found.linked.get(_reference_key(written, "system", entities[ref])[1])
        return hit.record_id if hit and hit.record_type == "systems" else ""

    joined = {frozenset((str(r.get("source_system_id") or ""), str(r.get("target_system_id") or "")))
              for r in model.all_of("interfaces") if str(r.get("status") or "") != "Retired"}
    said: Dict[frozenset, Tuple[str, str, str, List[str]]] = {}
    for entity in components:
        for need in needs(entity):
            source, target = system_of(need.source), system_of(need.target)
            pair = frozenset((source, target))
            # A Component providing another system's API is a question of
            # whose API it is, not of who talks to whom.
            if need.how == "Provides" or not source or not target or source == target or pair in joined:
                continue
            words = "%s %s %s" % (_short(need.source), "consumes" if need.how == "Consumes" else "depends on",
                                  _short(need.target))
            said.setdefault(pair, (source, target, entity_ref(entity), []))[3].append(words)
    return [Unrecorded(s, t, tuple(dict.fromkeys(words)), ref)
            for s, t, ref, words in sorted(said.values(), key=lambda v: (v[0], v[1]))]
