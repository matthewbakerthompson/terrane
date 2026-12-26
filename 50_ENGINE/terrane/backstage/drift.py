"""The drift between a catalog and the model, and the report that says so."""

from __future__ import annotations

import csv
from pathlib import Path
from typing import Any, Dict, List, NamedTuple, Optional, Tuple

from ..model import Model
from .catalog import Catalog
from .dependencies import Unrecorded, unrecorded
from .matching import (KINDS, Kind, _compared, _Context, _links, _links_of, _Match, _matches, _record_id,
                       _records_of, _reference_key, _retirable, _shown_name, _spec, _flat, entity_ref, field_owner)
from .pull import Components, _decided, _read
from .settings import ID_ANNOTATION, Settings

#: What a Component says for each field a pull can hold its software
#: component back on: the reference or the word, as Backstage wrote it.
_WRITTEN_AS = {"system_id": "system", "owner_org_id": "owner", "status": "lifecycle"}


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
    #: Entities compared with no record, by why: "other namespaces",
    #: "other kinds". Only the reasons that occurred.
    set_aside: Dict[str, int]
    #: Record types of a kind the catalog holds that were still not
    #: compared: `interfaces` when no API links a connection of the model's.
    uncompared: Tuple[str, ...] = ()


def _rows_for(m: _Match, ctx: _Context, decided: Optional[Components] = None) -> List[DriftRow]:
    """The rows one entity's match gives. `decided` is what the pull would
    do with each Component, so a Component's rows say what the pull would
    do with it, in the pull's own words: a field it would update, or why it
    would hold it back. A row the report holds is then never one the next
    pull settles by itself without saying so."""
    ref, shown = entity_ref(m.entity), _shown_name(m.entity)
    held = {h.entity_ref: h for h in decided.held} if decided else {}

    def row(category, record_type="", record_id="", model_name="", field="", model_value="",
            backstage_value="", note=""):
        return DriftRow(category, record_type, record_id, ref, model_name, shown, field, model_value,
                        backstage_value, m.confidence, note)

    if m.outcome == "none":
        # A Component is the one kind a pull brings in; every other is
        # never created in the model, and its note says no more. A Component
        # the pull holds back is promised no add: a library with no system
        # or one a person owns is common in a real catalog.
        note = "In Backstage, absent from the model."
        if m.entity["kind"] == "Component":
            note = ("In Backstage, absent from the model; a pull holds it back: " + held[ref].reason if ref in held
                    else "In Backstage, absent from the model; a pull adds it.")
        elif decided is not None and ref in decided.groups:
            # A Group that owns a software component the pull adds or
            # re-owns comes in with it, which "absent" alone did not say.
            note = ("In Backstage, absent from the model; a pull brings it in as the org unit %s, with the "
                    "software component it owns." % decided.groups[ref])
        return [row("BACKSTAGE_ONLY", backstage_value=m.entity["kind"], note=note)]
    if m.outcome == "ambiguous":
        types = sorted({t for t, _r in m.records})
        return [row("AMBIGUOUS", ";".join(types), ";".join(_record_id(t, r) for t, r in m.records), note=m.note)]
    record_type, record = m.records[0]
    record_id, name = _record_id(record_type, record), str(record.get("name") or "")
    if m.outcome == "candidate":
        # Never compared: a difference from a record it may not be is noise.
        return [row("CANDIDATE_MATCH", record_type, record_id, name, note=m.note)]
    rows = []
    if record_type == "software_components" and decided is not None:
        # Compared on every field the pull keeps, by the pull's own plan:
        # compared by `_compared` alone, a Component moved to another
        # system read LINKED_OK, system_id never looked at, and one the
        # pull would hold back said nothing of it.
        if ref in held:
            hold = held[ref]
            written = _flat(_spec(m.entity).get(_WRITTEN_AS.get(hold.field, "")))
            # The planner files the reason where it makes it: a reference
            # the model links nothing to, a lifecycle word with no entry,
            # or held back for anything else.
            rows.append(row(hold.category or "HELD_BACK", record_type, record_id, name, hold.field,
                            str(record.get(hold.field) or ""), written, note="A pull holds it back: " + hold.reason))
        for update in decided.changes.get(ref, []):
            rows.append(row("ATTR_MISMATCH", record_type, record_id, name, update.field, update.before,
                            update.after, note="source of truth: %s"
                            % field_owner(ctx.field_sot, record_type, update.field)))
    else:
        rows.extend(_field_rows(m, record_type, record, ctx, decided, row))
    if m.outcome == "name":
        rows.insert(0, row("UNLINKED_MATCH", record_type, record_id, name, "backstage_ref", "", ref,
                           note="Matched on name. Annotate the entity to make the link durable."))
    elif not rows:
        # An unmapped lifecycle or an unresolved reference holds this back
        # too: the pair may agree, and nobody can say so until the word has
        # an entry or the Group or Domain is linked.
        rows.append(row("LINKED_OK", record_type, record_id, name))
    return rows


def _field_rows(m: _Match, record_type: str, record: dict, ctx: _Context, decided: Optional[Components],
                row) -> List[DriftRow]:
    """The rows of a linked record of a kind the model authors, field by
    field as `_compared` gives them."""
    record_id, name = _record_id(record_type, record), str(record.get("name") or "")
    rows = []
    for c in _compared(m.entity, record_type, record, ctx):
        if c.unresolved:
            rows.append(row("UNRESOLVED_REF", record_type, record_id, name, c.field, c.ours or "", c.theirs,
                            note=_unresolved_note(m.entity, c.field, c.unresolved, decided)))
        elif c.ours is None:
            rows.append(row("UNMAPPED_VALUE", record_type, record_id, name, c.field,
                            str(record.get(c.field) or ""), c.theirs,
                            note="No entry for this lifecycle in the source's lifecycles."))
        elif c.ours != c.theirs:
            owner = field_owner(ctx.field_sot, record_type, c.field)
            rows.append(row("ATTR_MISMATCH", record_type, record_id, name, c.field, c.ours, c.theirs,
                            note="source of truth: %s" % owner))
    return rows


def _unresolved_note(entity: dict, field: str, why: str, decided: Optional[Components]) -> str:
    """Why a reference resolves to nothing, and, for an owning Group the
    next pull brings in itself (it owns a software component the pull adds),
    that it does: "link the Group first" was the advice for one."""
    if field != "owner_org_id" or decided is None:
        return why
    _kind, key = _reference_key(str(_spec(entity).get("owner") or ""), "group", entity)
    if key not in decided.groups:
        return why
    return "%s; a pull brings it in as the org unit %s, with the software component it owns." % (
        why.rstrip("."), decided.groups[key])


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
    # Once for the whole report, from the matches already made: what the
    # pull would do with the Components, and the Groups it brings in.
    decided = _decided(model, catalog, settings, _links_of(matches)) if "Component" in matches else None
    rows: List[DriftRow] = []
    coverage: Dict[str, Tuple[int, int]] = {}
    uncompared: List[str] = []
    for kind in KINDS:
        if kind.backstage_kind not in matches:
            continue
        for m in matches[kind.backstage_kind]:
            rows.extend(_rows_for(m, ctx, decided))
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
                                     "", "", "", "none", _model_only_note(record_type, record, ctx)))
    if "Component" in matches:
        found = _links_of(matches)
        reading = _read(model, catalog, settings, found)
        rows.extend(_connection_row(model, u)
                    for u in unrecorded(model, reading.components, reading.entities, found))
    counts: Dict[str, int] = {}
    for r in rows:
        counts[r.category] = counts.get(r.category, 0) + 1
    return DriftResult(rows, counts, field_sot, catalog.source, coverage, set_aside, tuple(uncompared))


def _connection_row(model: Model, u: Unrecorded) -> DriftRow:
    names = [str((model.get("systems", s) or {}).get("name") or s) for s in (u.source, u.target)]
    return DriftRow("CONNECTION_MISSING", "interfaces", "%s;%s" % (u.source, u.target), u.entity_ref,
                    " to ".join(names), "", "", "", "; ".join(u.evidence), "none",
                    "The teams' software joins these two systems and the model records no connection between them.")


def _model_only_note(record_type: str, record: dict, ctx: _Context) -> str:
    """A software component is the one record a pull retires, and only one
    it brought in: saying so of one written by hand, or retired already,
    would promise a change the pull does not make."""
    if record_type != "software_components":
        return "No Backstage entity is linked to it."
    if _retirable(record, ctx.settings.namespace, ctx.catalog_refs):
        return "No Backstage Component is linked to it; a pull retires it."
    return "No Backstage Component is linked to it."


#: Said by the report and by the command's summary, in the same words: the
#: summary once left it out, and no interfaces line read as none missing.
INTERFACES_NOT_COMPARED = "No API in the catalog is a connection of the model's, so interfaces are not compared."

#: How the report names each record type a kind is reconciled against.
_TYPE_LABELS = {
    "systems": "Systems",
    "org_units": "Org units",
    "products": "Products",
    "offered_interfaces": "Offered interfaces",
    "interfaces": "Interfaces",
    "software_components": "Software components",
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
                       "the model, except a Component, which a pull adds as a software component, and a Group "
                       "that owns one a pull adds or re-owns, which it brings in as an org unit."),
    ("UNMAPPED_VALUE", "Give the lifecycle word an entry in `lifecycles` in `source.yaml`, then re-run."),
    # A Group the next pull brings in needs no linking, and its row's note
    # says so; a software component's system is a reference too.
    ("UNRESOLVED_REF", "Link the System, Group or Domain first, unless the note says a pull brings the Group in; "
                       "then the comparison can be made."),
    ("CONNECTION_MISSING", "Ask the teams what the connection is, and record it as an interface. A dependency says "
                           "that two systems talk, not how, so a pull never makes one."),
    # A linked Component a pull holds back for any other reason: no system,
    # owner or lifecycle, an owner that is a User, a System that is not one.
    ("HELD_BACK", "Put right what the note names, in Backstage or in the model, then pull again."),
)

#: A Markdown cell's longest text; `drift.csv` keeps every value whole.
_CELL_LIMIT = 120


def _cell(value: Any, limit: int = _CELL_LIMIT) -> str:
    """Free text made safe for one Markdown table cell. Descriptions are
    routinely several lines, and one holding a pipe and a `## heading` broke
    its row and put a stray heading in the report."""
    text = " ".join(str(value or "").split())
    if len(text) > limit:
        text = text[:limit - 1].rstrip() + "…"
    return text.replace("|", "\\|")


def set_aside_sentence(why: str, count: int, markdown: bool = True) -> str:
    """What one reason for setting entities aside means, said once for the
    report and the command; the command's has no backticks."""
    entities = "entity" if count == 1 else "entities"
    if why == "other namespaces":
        text = "%d %s set aside: in a namespace other than the one `source.yaml` names." % (count, entities)
    elif why == "Terrane's own pages":
        text = "%d %s set aside: the pages `terrane export backstage --docs` wrote." % (count, entities)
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
        lines.append(INTERFACES_NOT_COMPARED)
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
                _cell(field_owner(result.field_sot, row.record_type, row.field))))
        if len(mismatches) > 200:
            lines.append("")
            lines.append("_%d further mismatches are in `drift.csv`._" % (len(mismatches) - 200))
        lines.append("")

    missing = [r for r in result.rows if r.category == "CONNECTION_MISSING"]
    if missing:
        lines.append("## Connections Backstage shows and the model lacks")
        lines.append("")
        lines.append("| Systems | What the teams say |")
        lines.append("|---|---|")
        for row in missing[:100]:
            lines.append("| %s | %s |" % (_cell(row.model_name), _cell(row.backstage_value, 400)))
        if len(missing) > 100:
            lines.append("")
            lines.append("_%d further pairs are in `drift.csv`._" % (len(missing) - 100))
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
