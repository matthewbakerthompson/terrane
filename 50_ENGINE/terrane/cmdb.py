"""ServiceNow CMDB reconciliation.

The CMDB is not trusted yet, so nothing here writes to it and nothing here
changes the model. The adapter reads a CI export, matches it against the model,
and produces a drift report. Three things follow from that:

* the model stays authoritative while the CMDB is unreliable;
* the drift report is the evidence that makes the CMDB better, one reconciled
  CI at a time;
* when a field in the CMDB does become trustworthy, `field_sot.yaml` flips it
  without a code change.

A CI is reconciled against the kind of record its class says it is: a CSDM
business capability against the capabilities, an information object against
the business objects, a technology management service or offering against
the technology services, and any other class against the systems, as every
CI was before 2026-11-25 (a CMDB files its applications under many classes).
A kind the export holds no CI of is not reconciled at all: an export of
business applications says nothing about capabilities, and reading its
silence as two hundred missing CIs would bury the findings. Two sorts of CI
are compared with no record and counted apart: one carrying the id of a row
`terrane export csdm` worked out, and an offering of a business service,
which no kind of record is (sent to the systems, one such row in an
offerings export read every system as missing).

Matching runs in four passes, weakest last, and a weak match is reported as a
candidate for a human rather than applied: the Terrane id a CI carries as its
`correlation_id` (what `terrane export csdm` writes on every row), the
record's `cmdb_ci_sys_id`, the exact name, and the matcher's score.
"""

from __future__ import annotations

import csv
from pathlib import Path
from typing import Dict, List, NamedTuple, Optional, Sequence, Tuple

from .loader import read_data_file
from .match import Matcher
from .match import normalize as normalize_name  # noqa: F401  (the name this module has always had)
from .model import Model
from .schema import ENTITY_TYPES

#: Columns this adapter reads from a `cmdb_ci` export for a system. Extra
#: columns are kept and ignored; missing ones simply produce no comparison
#: for that field.
DEFAULT_FIELD_MAP = {
    "sys_id": "cmdb_ci_sys_id",
    "name": "name",
    "sys_class_name": "cmdb_ci_class",
    "operational_status": "status",
    "business_criticality": "criticality",
    "owned_by": "owner_org_id",
    "environment": "environment",
    "u_hosting": "hosting",
}

#: ServiceNow's vocabulary is not the model's. Anything not listed here is
#: compared as-is and will show up as a mismatch, which is the honest outcome.
VALUE_MAP = {
    "status": {
        "1": "Active",
        "operational": "Active",
        "non-operational": "Retired",
        "retired": "Retired",
        "6": "Retired",
        "installed": "Active",
    },
    "criticality": {
        "1 - most critical": "High",
        "2 - somewhat critical": "High",
        "3 - less critical": "Medium",
        "4 - not critical": "Low",
        "most critical": "High",
        "less critical": "Medium",
        "not critical": "Low",
    },
}

#: The matcher's score a CI's name needs to be offered as a record's. The
#: estate's distinct systems score at most 0.825 against one another
#: (Point-of-Sale Finance Web against Point-of-Sale Finance Service), and a
#: name one letter short scores 0.923 against its own.
FUZZY_THRESHOLD = 0.86


class Kind(NamedTuple):
    type_name: str
    #: How the report names a few of them.
    plural: str
    #: The CSDM classes whose CIs are this kind; empty for the systems,
    #: which take every class no other kind claims.
    classes: Tuple[str, ...]
    field_map: Dict[str, str]


#: The kinds a CI export is reconciled against, in the report's order. The
#: classes are CSDM 5's tables for what `terrane export csdm` writes, which
#: a test holds to `60_SOURCES/servicenow/csdm.yaml`.
KINDS: Tuple[Kind, ...] = (
    Kind("systems", "systems", (), DEFAULT_FIELD_MAP),
    Kind("capabilities", "capabilities", ("cmdb_ci_business_capability",),
         {"sys_id": "cmdb_ci_sys_id", "name": "name"}),
    Kind("business_objects", "business objects", ("cmdb_ci_information_object",),
         {"sys_id": "cmdb_ci_sys_id", "name": "name", "data_classification": "classification"}),
    Kind("tech_services", "technology services", ("cmdb_ci_service_technical", "service_offering"),
         {"sys_id": "cmdb_ci_sys_id", "name": "name", "sys_class_name": "cmdb_ci_class",
          "operational_status": "status"}),
)


class DriftRow(NamedTuple):
    category: str
    #: The kind of record the row is about: systems, capabilities, ...
    record_type: str
    record_id: str
    cmdb_sys_id: str
    model_name: str
    cmdb_name: str
    field: str
    model_value: str
    cmdb_value: str
    confidence: str
    note: str


class DriftResult(NamedTuple):
    rows: List[DriftRow]
    counts: Dict[str, int]
    field_sot: Dict[str, str]
    export_path: str
    #: Per kind reconciled: (records linked to a CI by sys_id, records). A
    #: record with three mismatched fields is one record linked, which the
    #: count of mismatch rows it was once added up from was not.
    coverage: Optional[Dict[str, Tuple[int, int]]] = None
    #: CIs compared with no record: those carrying the id of a row
    #: `terrane export csdm` worked out (an application service, a
    #: category's technology management service), and offerings of a
    #: business service, which no kind of record is.
    set_aside: int = 0


def _map_value(field: str, value: str) -> str:
    text = str(value or "").strip()
    lookup = VALUE_MAP.get(field)
    if lookup:
        return lookup.get(text.lower(), text)
    return text


def read_ci_export(path: Path) -> List[dict]:
    with Path(path).open("r", encoding="utf-8-sig", newline="") as handle:
        return [dict(row) for row in csv.DictReader(handle)]


def read_ci_exports(paths: Sequence[Path]) -> List[dict]:
    """Several exports as one list of CIs: a list export is per table, and a
    CMDB's business applications, capabilities and services come in three."""
    rows: List[dict] = []
    for path in paths:
        rows.extend(read_ci_export(path))
    return rows


def sample_exports(root: Path) -> List[Path]:
    """The sample CI exports in `60_SOURCES/servicenow/`, one per table."""
    folder = Path(root) / "60_SOURCES" / "servicenow"
    return sorted(folder.glob("sample_*_export.csv"))


def exports_in(folder: Path) -> List[Path]:
    """The CSVs in a folder that read as a CI export, by a `sys_id` column:
    a source is a folder, and its exports are one per table."""
    out = []
    for path in sorted(Path(folder).glob("*.csv")):
        try:
            with path.open("r", encoding="utf-8-sig", newline="") as handle:
                header = [h.strip().lower() for h in next(csv.reader(handle), [])]
        except (OSError, UnicodeDecodeError):
            continue
        if "sys_id" in header:
            out.append(path)
    return out


def load_field_sot(path: Path) -> Dict[str, str]:
    """Per-field owner: `model` or `cmdb`. Missing file means the model owns all."""
    if not Path(path).exists():
        return {}
    data = read_data_file(Path(path)) or {}
    fields = data.get("fields") or {}
    return {str(k): str(v).lower() for k, v in fields.items()}


def kind_of(ci: dict) -> Optional[Kind]:
    """The kind of record a CI is reconciled against, by its class; None
    for a business service's offering, which no kind of record is. An
    offering whose export has no `service_classification` column is taken
    for a Technical Service, as an offerings export of technology is."""
    cls = str(ci.get("sys_class_name") or "").strip()
    if cls == "service_offering" and str(ci.get("service_classification") or "Technical Service").strip() \
            != "Technical Service":
        return None
    for kind in KINDS[1:]:
        if cls in kind.classes:
            return kind
    return KINDS[0]


def reconcile(
    model: Model,
    ci_rows: Sequence[dict],
    field_sot: Optional[Dict[str, str]] = None,
    field_map: Optional[Dict[str, str]] = None,
    export_path: str = "",
) -> DriftResult:
    """`field_map`, when given, is the systems' columns; each other kind
    reads its own."""
    field_sot = dict(field_sot or {})
    groups: Dict[str, List[dict]] = {}
    set_aside = 0
    linked_ids = {str(r["cmdb_ci_sys_id"]) for k in KINDS for r in model.all_of(k.type_name)
                  if r.get("cmdb_ci_sys_id")}
    fields = {f.name for t in ENTITY_TYPES.values() for f in t.fields}
    for ci in ci_rows:
        kind = kind_of(ci)
        if kind is None or _worked_out(ci, model, fields, linked_ids):
            set_aside += 1
            continue
        groups.setdefault(kind.type_name, []).append(ci)
    rows: List[DriftRow] = []
    coverage: Dict[str, Tuple[int, int]] = {}
    for kind in KINDS:
        if kind.type_name not in groups:
            continue
        columns = dict(field_map or kind.field_map) if kind.type_name == "systems" else kind.field_map
        linked = _reconcile_kind(model, kind, groups[kind.type_name], field_sot, columns, rows)
        coverage[kind.type_name] = (linked, len(model.all_of(kind.type_name)))
    counts: Dict[str, int] = {}
    for row in rows:
        counts[row.category] = counts.get(row.category, 0) + 1
    return DriftResult(rows=rows, counts=counts, field_sot=field_sot, export_path=str(export_path),
                       coverage=coverage, set_aside=set_aside)


def _worked_out(ci: dict, model: Model, fields: set, linked_ids: set) -> bool:
    """Whether a CI carries the id of a row `terrane export csdm` worked
    out: `SYS-X@Production`, a record's id and a value, or
    `service_category@AI`, a field and a value. Any `@` once set a CI
    aside, one another integration gave such an id with it, even when its
    sys_id was a record's own link."""
    correlation = str(ci.get("correlation_id") or "")
    if "@" not in correlation or str(ci.get("sys_id") or "").strip() in linked_ids:
        return False
    left = correlation.split("@", 1)[0]
    return left in fields or any(model.get(type_name, left) for type_name in ENTITY_TYPES)


def _reconcile_kind(model: Model, kind: Kind, ci_rows: Sequence[dict], field_sot: Dict[str, str],
                    field_map: Dict[str, str], rows: List[DriftRow]) -> int:
    """Append one kind's rows; return how many of its records are linked."""
    type_name = kind.type_name
    pk = ENTITY_TYPES[type_name].pk
    fields = {f.name for f in ENTITY_TYPES[type_name].fields}
    records = model.all_of(type_name)
    by_id = {str(r[pk]): r for r in records}
    by_sys_id = {str(r["cmdb_ci_sys_id"]): r for r in records if r.get("cmdb_ci_sys_id")}
    by_name: Dict[str, list] = {}
    for record in records:
        by_name.setdefault(normalize_name(record.get("name") or ""), []).append(record)
    # The weakest pass offers only a record with no CMDB record yet: its
    # advice is to set the record's cmdb_ci_sys_id, and a record that has
    # one is not short of it ("Test Copy of Core Card Ledger" is not the
    # ledger's record).
    unlinked = {str(r[pk]) for r in records if not r.get("cmdb_ci_sys_id")}
    matcher = Matcher((str(r[pk]), str(r.get("name") or "")) for r in records)

    def row(category, record_id, ci_sys_id, model_name, cmdb_name, field="", model_value="", cmdb_value="",
            confidence="", note=""):
        rows.append(DriftRow(category, type_name, record_id, ci_sys_id, model_name, cmdb_name, field,
                             model_value, cmdb_value, confidence, note))

    matched = set()
    linked = set()
    unmatched_ci: List[dict] = []

    for ci in ci_rows:
        ci_sys_id = str(ci.get("sys_id") or "").strip()
        ci_name = str(ci.get("name") or "").strip()
        correlation = str(ci.get("correlation_id") or "").strip()
        record = by_id.get(correlation) if correlation else None
        confidence = "correlation-id"
        if record is None:
            record = by_sys_id.get(ci_sys_id) if ci_sys_id else None
            confidence = "linked"

        if record is None:
            candidates = by_name.get(normalize_name(ci_name)) or []
            if len(candidates) == 1 and candidates[0].get("cmdb_ci_sys_id"):
                # The name is a record's that names another CI: a duplicate,
                # or a sign that record's link is stale. Either way it is not
                # that record's CI, and the record keeps its own standing.
                other = candidates[0]
                unmatched_ci.append(dict(ci, _note="Shares its name with %s, which is linked to CI %s: a duplicate, "
                                                   "or that link is stale."
                                                   % (other[pk], other["cmdb_ci_sys_id"])))
                continue
            if len(candidates) == 1:
                record = candidates[0]
                confidence = "name-exact"
            elif len(candidates) > 1:
                row("AMBIGUOUS", ";".join(str(c[pk]) for c in candidates), ci_sys_id, "", ci_name,
                    confidence="name-exact",
                    note="%d %s share this normalized name" % (len(candidates), kind.plural))
                continue

        if record is None:
            close = [c for c in matcher.rank(ci_name, limit=1, among=unlinked) if c.score >= FUZZY_THRESHOLD]
            if close:
                candidate = by_id[close[0].id]
                row("CANDIDATE_MATCH", str(candidate[pk]), ci_sys_id, str(candidate.get("name") or ""), ci_name,
                    confidence="fuzzy-%.2f" % close[0].score,
                    note="Not applied. Confirm, then set cmdb_ci_sys_id on the record.")
                continue
            unmatched_ci.append(ci)
            continue

        record_id = str(record[pk])
        model_name = str(record.get("name") or "")
        matched.add(record_id)
        own = str(record.get("cmdb_ci_sys_id") or "")
        mismatches = 0
        for ci_column, model_field in field_map.items():
            if model_field == "cmdb_ci_sys_id" or model_field not in fields or ci_column not in ci:
                continue
            cmdb_value = _map_value(model_field, ci.get(ci_column, ""))
            model_value = str(record.get(model_field) or "")
            if cmdb_value == model_value or (not cmdb_value and not model_value):
                continue
            mismatches += 1
            row("ATTR_MISMATCH", record_id, ci_sys_id, model_name, ci_name, model_field, model_value, cmdb_value,
                confidence, "source of truth: %s" % field_sot.get(model_field, "model"))
        if confidence == "correlation-id" and own and ci_sys_id and own != ci_sys_id:
            # The CI says it is this record, and the record names another CI.
            mismatches += 1
            row("ATTR_MISMATCH", record_id, ci_sys_id, model_name, ci_name, "cmdb_ci_sys_id", own, ci_sys_id,
                confidence, "The CI carries this record's id as its correlation_id and the record names "
                            "another CI.")
        elif confidence in ("name-exact", "correlation-id") and not own:
            row("UNLINKED_MATCH", record_id, ci_sys_id, model_name, ci_name, "cmdb_ci_sys_id", "", ci_sys_id,
                confidence,
                "Matched on name. Record cmdb_ci_sys_id to make it durable." if confidence == "name-exact"
                else "Matched on the Terrane id the CI carries. Record cmdb_ci_sys_id so the model links back.")
        else:
            if confidence != "name-exact":
                linked.add(record_id)
            if mismatches == 0 and confidence != "name-exact":
                row("LINKED_OK", record_id, ci_sys_id, model_name, ci_name, confidence=confidence)

    for ci in unmatched_ci:
        row("CMDB_ONLY", "", str(ci.get("sys_id") or ""), "", str(ci.get("name") or ""),
            cmdb_value=str(ci.get("sys_class_name") or ""), confidence="none",
            note=ci.get("_note") or "In the CMDB, absent from the model.")

    for record in records:
        record_id = str(record[pk])
        if record_id in matched:
            continue
        row("MODEL_ONLY", record_id, str(record.get("cmdb_ci_sys_id") or ""), str(record.get("name") or ""), "",
            model_value=str(record.get("status") or ""), confidence="none",
            note="In the model, absent from the CI export.")
    return len(linked)


def write_drift_csv(result: DriftResult, path: Path) -> Path:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    order = {k.type_name: i for i, k in enumerate(KINDS)}
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle, lineterminator='\n')
        writer.writerow(DriftRow._fields)
        for row in sorted(result.rows, key=lambda r: (order.get(r.record_type, 9), r.category, r.record_id,
                                                       r.field, r.cmdb_name)):
            writer.writerow(list(row))
    return path


_ACTIONS = (
    ("LINKED_OK", "Nothing. Linked and agreeing."),
    ("ATTR_MISMATCH", "Decide per field. `field_sot.yaml` records who wins."),
    ("UNLINKED_MATCH", "Record `cmdb_ci_sys_id` on the record to make the link durable."),
    ("CANDIDATE_MATCH", "Human confirmation. Not applied automatically."),
    ("AMBIGUOUS", "Disambiguate the model names, then re-run."),
    ("MODEL_ONLY", "Either the CI is missing from ServiceNow, or the record is stale."),
    ("CMDB_ONLY", "Either the model is incomplete, or the CI is junk. Usually the latter, for now."),
)


def set_aside_sentence(count: int, markdown: bool = True) -> str:
    """What the CIs compared with no record are, said once for the report,
    the command and the app; the app's has no backticks, which it would
    show as they are."""
    text = ("%d CI%s compared with no record: a row `terrane export csdm` worked out (an application "
            "service, a category's technology management service), or an offering of a business service, "
            "which no kind of record is." % (count, " is" if count == 1 else "s are"))
    return text if markdown else text.replace("`", "")


def write_drift_markdown(result: DriftResult, path: Path, model: Model) -> Path:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    coverage = result.coverage or {}

    lines: List[str] = []
    lines.append("# ServiceNow CMDB drift report")
    lines.append("")
    lines.append(
        "Generated by `terrane cmdb drift`. Read-only: nothing was written to ServiceNow "
        "and nothing was written to the model."
    )
    lines.append("")
    lines.append("**CI export:** `%s`" % (result.export_path or "unspecified"))
    lines.append("")
    lines.append("## Coverage")
    lines.append("")
    kinds_seen = [k for k in KINDS if k.type_name in coverage]
    if kinds_seen:
        lines.append("Each kind of record the export holds CIs of; a kind it holds none of is not reconciled.")
        lines.append("")
        lines.append("| Kind | In the model | Linked to a CI | Coverage |")
        lines.append("|---|---:|---:|---:|")
        for kind in kinds_seen:
            linked, total = coverage[kind.type_name]
            lines.append("| %s | %d | %d | %s |" % (kind.plural.capitalize(), total, linked,
                                                   "%.0f%%" % (100.0 * linked / total) if total else "n/a"))
    else:
        lines.append("The export holds no CI of a kind the model reconciles, so nothing was compared.")
    lines.append("")
    if result.set_aside:
        lines.append(set_aside_sentence(result.set_aside))
        lines.append("")
    if kinds_seen:
        lines.append("## Findings")
        lines.append("")
        lines.append("| Category | %s | What to do |" % " | ".join(k.plural.capitalize() for k in kinds_seen))
        lines.append("|---|%s|---|" % "|".join("---:" for _ in kinds_seen))
        for category, action in _ACTIONS:
            per = [sum(1 for r in result.rows if r.category == category and r.record_type == k.type_name)
                   for k in kinds_seen]
            if any(per):
                lines.append("| `%s` | %s | %s |" % (category, " | ".join(str(n) for n in per), action))
        lines.append("")

    mismatches = [r for r in result.rows if r.category == "ATTR_MISMATCH"]
    if mismatches:
        lines.append("## Attribute mismatches")
        lines.append("")
        lines.append("| Record | Field | Model | CMDB | Source of truth |")
        lines.append("|---|---|---|---|---|")
        for row in sorted(mismatches, key=lambda r: (r.record_type, r.record_id, r.field))[:200]:
            lines.append(
                "| `%s` | `%s` | %s | %s | %s |"
                % (
                    row.record_id,
                    row.field,
                    row.model_value or "—",
                    row.cmdb_value or "—",
                    result.field_sot.get(row.field, "model"),
                )
            )
        if len(mismatches) > 200:
            lines.append("")
            lines.append("_%d further mismatches are in the CSV._" % (len(mismatches) - 200))
        lines.append("")

    candidates = [r for r in result.rows if r.category == "CANDIDATE_MATCH"]
    if candidates:
        lines.append("## Candidate matches awaiting confirmation")
        lines.append("")
        lines.append("| Model record | CMDB name | CMDB sys_id | Confidence |")
        lines.append("|---|---|---|---|")
        for row in sorted(candidates, key=lambda r: (r.confidence, r.record_id), reverse=True)[:100]:
            lines.append(
                "| `%s` %s | %s | `%s` | %s |"
                % (row.record_id, row.model_name, row.cmdb_name, row.cmdb_sys_id, row.confidence)
            )
        lines.append("")

    lines.append("## How to read this while the CMDB is immature")
    lines.append("")
    lines.append(
        "A high `CMDB_ONLY` count is expected and is not a defect in the model. The "
        "number worth tracking over time is coverage, kind by kind, and the number worth "
        "escalating is `ATTR_MISMATCH` on fields the CMDB is supposed to own."
    )
    lines.append("")
    path.write_text("\n".join(lines), encoding="utf-8")
    return path
