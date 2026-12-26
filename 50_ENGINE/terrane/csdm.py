"""The estate as ServiceNow's Common Service Data Model holds it.

Files out, never a write in. `terrane export csdm` writes a CSV per CSDM
table and one of CI relationships into `70_ARTIFACTS/export/csdm/`, for an
import set and its transform map to load. Nothing here has a ServiceNow
client, a credential or a write path, which keeps AAC-06's Safety section
true: a live pull is an item of its own, and a write-back a project of its
own.

Which table a kind of record goes to, which column a field fills and which
CI relationship type a relation is, is data and not code:
`60_SOURCES/servicenow/csdm.yaml`, an estate's own where it keeps one and the
shipped one otherwise, so an instance with columns of its own changes a line.

Every row carries the record's Terrane id as `correlation_id`, the column a
CI keeps for another system's key. A transform map coalesces on it, so a
second load updates what the first made rather than doubling it, and the
reconcile finds the CIs it made by it before anything else.

Some rows are worked out rather than read, each from facts the model holds:

* an application service for each system that names its environment, the
  business application where it runs, named for both, which the business
  application consumes (`per`);
* a technology management service for each service category, which the
  technology services in it are offerings of (`group`);
* a technology service offering contains the application services of the
  systems that use it (a business application depends on nothing in CSDM;
  what it runs on is its application service's);
* a business application uses the business objects held by the stores it
  reads and writes, as well as the ones it is said to use.

The same estate is the same bytes: rows sorted, `\\n` line ends, no date.
"""

from __future__ import annotations

import csv
import io
import re
from pathlib import Path
from urllib.parse import quote
from typing import Dict, List, NamedTuple, Optional, Sequence, Tuple

from .loader import read_data_file
from .model import Model
from .schema import ENTITY_TYPES, RELATION_TYPES

MAPPING = Path("60_SOURCES") / "servicenow" / "csdm.yaml"

#: The rows a mapping may ask for that no single relation holds, each
#: worked out in `_pairs` from facts the model does hold.
DERIVED = {
    "system_consumes_application_service":
        "a system to the application service made for it where it names its environment",
    "tech_service_contains_application_service":
        "a technology service to the application services of the systems that use it",
    "system_uses_business_object_through_data_asset":
        "a business object held by a data asset the system reads or writes",
}

#: The ends each worked-out relationship joins: the parent's kind and
#: shape, then the child's, a shape being a table of records ("plain") or
#: the application services made per system ("per").
DERIVED_ENDS = {
    "system_consumes_application_service": ("systems", "plain", "systems", "per"),
    "tech_service_contains_application_service": ("tech_services", "plain", "systems", "per"),
    "system_uses_business_object_through_data_asset": ("systems", "plain", "business_objects", "plain"),
}

#: The relationships file's columns. `parent` and `child` are correlation
#: ids, which a transform map resolves with `correlation_id` as the
#: referenced value field; the names are there for a person reading it.
REL_COLUMNS = ("parent", "parent_class", "parent_name", "type", "child", "child_class", "child_name")
REL_FILE = "cmdb_rel_ci.csv"

_TABLE_KEYS = ("from", "table", "label", "columns", "per", "group", "name", "except_tag", "coalesce")
_COLUMN_KEYS = ("field", "by", "values", "value", "group")


class CsdmError(ValueError):
    """The mapping cannot be applied; every problem is named at once."""


#: What a table's name says after this, in every refusal of one.
_OWN_FOLDER = "a table's file sits in the export's own folder"


def _leaves_the_folder(file_name: str) -> bool:
    """Whether a table's file would be written anywhere but in the folder
    the export was given. The file is `<table>.csv`, or `<key>.csv`, as the
    mapping names them, and `table: ../../x` in an estate's own mapping
    wrote a CSV two folders up; a name with any separator or a drive in it
    is no name of a ServiceNow table either."""
    return any(mark in file_name for mark in ("/", "\\", ":", "\x00"))


class Column(NamedTuple):
    name: str
    field: str = ""
    #: A reference's target written by `correlation_id` or by `name`.
    by: str = ""
    #: The model's value to CSDM's, for a field with a fixed list.
    values: Optional[Dict[str, str]] = None
    #: A value every row has.
    value: str = ""
    #: A `group` table's key: the correlation id of the row it made from
    #: this record's value of its field.
    group: str = ""


class Table(NamedTuple):
    key: str
    kind: str
    table: str
    label: str
    columns: Tuple[Column, ...]
    #: A row per record that names this field, named and identified for
    #: both: an application service per system with an environment.
    per: str = ""
    #: A row per value of this field among the records: a technology
    #: management service per service category.
    group: str = ""
    #: A `group` row's name, `{value}` standing for the field's value.
    name: str = ""
    #: Records with this tag are not rows: a subnet is infrastructure a
    #: CMDB discovers, not an offering a team provides.
    except_tag: str = ""
    #: The column a transform map coalesces this file on: `correlation_id`,
    #: or `name` for a table that is not a CI (a group).
    coalesce: str = "correlation_id"

    @property
    def file(self) -> str:
        return "%s.csv" % (self.key if (self.per or self.group or self.table == "service_offering")
                           else self.table)


class Relationship(NamedTuple):
    relation: str
    type: str
    parent: str
    child: str


class Mapping(NamedTuple):
    csdm: str
    tables: Tuple[Table, ...]
    relationships: Tuple[Relationship, ...]
    #: What the mapping leaves out on purpose, said in the export's README.
    unmapped: Tuple[str, ...]
    path: str


class Export(NamedTuple):
    #: File name to its text, the README last.
    files: List[Tuple[str, str]]
    counts: Dict[str, int]
    notes: List[str]


def mapping_path(root: Path) -> Path:
    """The estate's own mapping where it keeps one, else the shipped one."""
    own = Path(root) / MAPPING
    if own.is_file():
        return own
    from .shipped import shipped_root

    return shipped_root() / MAPPING


def load_mapping(path: Path) -> Mapping:
    return parse_mapping(read_data_file(Path(path)), str(path))


def _column(key: str, name: str, rule, entity_type, fields, problems: List[str]) -> Optional[Column]:
    where = "tables %s columns %s" % (key, name)
    if isinstance(rule, (list, tuple)):
        problems.append("%s: expected a field, or field, by, values, value or group under it" % where)
        return None
    rule = rule if isinstance(rule, dict) else {"field": rule}
    for part in rule:
        if part not in _COLUMN_KEYS:
            problems.append("%s: %s is not part of a column (%s)" % (where, part, ", ".join(_COLUMN_KEYS)))
    values = rule.get("values")
    if isinstance(values, dict) and any(v in (None, "") for v in values.values()):
        # `High:` with nothing after it read as None, and went out as the
        # word "None".
        problems.append("%s: no CSDM value for %s" % (where, ", ".join(
            str(k) for k, v in values.items() if v in (None, ""))))
        return None
    if "values" in rule and not (isinstance(values, dict) and values):
        # A list, or an empty table being filled in, was once dropped
        # without a word, and the model's own words went out as written.
        problems.append("%s: values are `model word: CSDM word` lines, every one of the field's" % where)
        values = None
    column = Column(name, str(rule.get("field") or ""), str(rule.get("by") or ""),
                    {str(k): str(v) for k, v in values.items()} if values else None,
                    str(rule.get("value") or ""), str(rule.get("group") or ""))
    if sum(1 for said in (column.field, column.value, column.group) if said) != 1:
        problems.append("%s: say a field, a value or a group, one of them" % where)
        return None
    if column.field and column.field not in fields:
        problems.append("%s: %s is not a field of a %s" % (where, column.field, entity_type.label))
        return None
    field = fields.get(column.field)
    if column.by and not (field and field.ref):
        problems.append("%s: by is for a reference, and %s is not one" % (where, column.field or "this"))
    elif field is not None and field.ref and column.by not in ("correlation_id", "name"):
        problems.append("%s: %s is a reference; say by: correlation_id or by: name" % (where, column.field))
    if field is not None and field.enum:
        # A field with a fixed list says what each of its words is in the
        # instance's choice list, the same word included, so no model word
        # reaches a choice column unsaid.
        missing = [v for v in field.enum if v not in (column.values or {})]
        if column.values is None and "values" not in rule:
            problems.append("%s: %s has a fixed list (%s); say its values, every one of them"
                            % (where, column.field, ", ".join(field.enum)))
        elif missing and column.values is not None:
            problems.append("%s: no CSDM value for %s" % (where, ", ".join(missing)))
    return column


def parse_mapping(data: object, label: str = "the CSDM mapping") -> Mapping:
    problems: List[str] = []
    if not isinstance(data, dict):
        raise CsdmError("%s: expected csdm, tables and relationships" % label)
    for key in data:
        if key not in ("csdm", "checked", "sources", "tables", "relationships", "unmapped"):
            problems.append("%s is not something the CSDM mapping says" % key)
    tables: List[Table] = []
    raw_tables = data.get("tables") or {}
    if not isinstance(raw_tables, dict):
        problems.append("tables: expected a table per key, each with table, label and columns")
        raw_tables = {}
    for key, spec in raw_tables.items():
        key = str(key)
        if not isinstance(spec, dict):
            problems.append("tables %s: expected table, label and columns under it" % key)
            continue
        for part in spec:
            if part not in _TABLE_KEYS:
                problems.append("tables %s: %s is not part of a table (%s)" % (key, part, ", ".join(_TABLE_KEYS)))
        kind = str(spec.get("from") or key)
        entity_type = ENTITY_TYPES.get(kind)
        if entity_type is None:
            problems.append("tables %s: %s is not a kind of record the model holds" % (key, kind))
            continue
        fields = {f.name: f for f in entity_type.fields}
        fields[entity_type.pk] = None
        per, group = str(spec.get("per") or ""), str(spec.get("group") or "")
        for said, what in ((per, "per"), (group, "group")):
            if said and said not in fields:
                problems.append("tables %s: %s %s is not a field of a %s" % (key, what, said, entity_type.label))
        if per and group:
            problems.append("tables %s: a row per record (per) or per value (group), not both" % key)
        if group and "{value}" not in str(spec.get("name") or ""):
            problems.append("tables %s: a group's rows need a name with {value} in it" % key)
        raw_columns = spec.get("columns") or {}
        if not isinstance(raw_columns, dict):
            problems.append("tables %s columns: expected `CSDM column: field` lines" % key)
            raw_columns = {}
        columns = [c for c in (_column(key, str(n), rule, entity_type, fields, problems)
                               for n, rule in raw_columns.items()) if c is not None]
        if "correlation_id" in {c.name for c in columns}:
            problems.append("tables %s: correlation_id is the Terrane id on every row; it is not mapped" % key)
        if group and any(c.field for c in columns if c.field not in ("name", group)):
            problems.append("tables %s: a group's row is no one record, so its columns are values" % key)
        coalesce = str(spec.get("coalesce") or "correlation_id")
        if coalesce != "correlation_id" and coalesce not in {c.name for c in columns}:
            problems.append("tables %s: coalesce on %s, which is not one of its columns" % (key, coalesce))
        table = Table(key, kind, str(spec.get("table") or ""), str(spec.get("label") or key), tuple(columns),
                      per, group, str(spec.get("name") or ""), str(spec.get("except_tag") or ""), coalesce)
        if not table.table:
            problems.append("tables %s: no CSDM table named" % key)
        tables.append(table)
    by_file: Dict[str, List[str]] = {}
    for table in tables:
        by_file.setdefault(table.file, []).append(table.key)
    for name, keys in sorted(by_file.items()):
        if len(keys) > 1:
            # The second would be written over the first.
            problems.append("tables %s all write %s; give one of them a key of its own file"
                            % (" and ".join(keys), name))
        if name in (REL_FILE, "README.md"):
            problems.append("tables %s: %s is the export's own file" % (keys[0], name))
        if _leaves_the_folder(name):
            problems.append("tables %s: %r is outside the export's folder; %s"
                            % (keys[0], name[:-len(".csv")], _OWN_FOLDER))
    by_key = {t.key: t for t in tables}
    for table in tables:
        for column in table.columns:
            target = by_key.get(column.group) if column.group else None
            if column.group and (target is None or not target.group or target.kind != table.kind):
                problems.append("tables %s columns %s: %s is not a group table of %s"
                                % (table.key, column.name, column.group, table.kind))
    relationships: List[Relationship] = []
    raw_relationships = data.get("relationships") or []
    if not isinstance(raw_relationships, list):
        problems.append("relationships: expected a list, each with relation, type, parent and child")
        raw_relationships = []
    for spec in raw_relationships:
        if not isinstance(spec, dict):
            problems.append("relationships: expected relation, type, parent and child")
            continue
        rel = Relationship(*(str(spec.get(k) or "") for k in ("relation", "type", "parent", "child")))
        where = "relationships %s" % (rel.relation or "?")
        if rel.relation not in RELATION_TYPES and rel.relation not in DERIVED:
            problems.append("%s: not a relation the model holds, nor one worked out here (%s)"
                            % (where, ", ".join(sorted(DERIVED))))
        if not re.match(r"^[^:]+::[^:]+$", rel.type):
            problems.append("%s: type %r is not ServiceNow's `Parent::Child` words" % (where, rel.type))
        for end in (rel.parent, rel.child):
            if end not in by_key:
                problems.append("%s: %s is not one of the tables above" % (where, end or "an end"))
        if rel.parent in by_key and rel.child in by_key:
            ends = (by_key[rel.parent], by_key[rel.child])
            shapes = tuple("per" if t.per else "group" if t.group else "plain" for t in ends)
            if rel.relation in RELATION_TYPES:
                spec_ = RELATION_TYPES[rel.relation]
                kinds = (ends[0].kind, ends[1].kind)
                if spec_.left == spec_.right:
                    problems.append("%s: joins a %s to another, and the export has no way to say which end is "
                                    "which" % (where, ENTITY_TYPES[spec_.left].label))
                elif set(kinds) != {spec_.left, spec_.right} or kinds[0] == kinds[1]:
                    problems.append("%s: joins %s to %s, not %s to %s"
                                    % (where, spec_.left, spec_.right, kinds[0], kinds[1]))
                elif shapes != ("plain", "plain"):
                    # A worked-out row's id is never one the relation holds.
                    problems.append("%s: joins records, and %s is made per value"
                                    % (where, ends[0].key if shapes[0] != "plain" else ends[1].key))
            elif rel.relation in DERIVED_ENDS:
                want = DERIVED_ENDS[rel.relation]
                if (ends[0].kind, shapes[0], ends[1].kind, shapes[1]) != want:
                    problems.append("%s: joins %s (%s) to %s (%s)" % (
                        where, want[0], "records" if want[1] == "plain" else "made per system",
                        want[2], "records" if want[3] == "plain" else "made per system"))
        relationships.append(rel)
    unmapped = data.get("unmapped") or []
    if not isinstance(unmapped, list) or not all(isinstance(u, str) for u in unmapped):
        problems.append("unmapped: expected a list of sentences")
        unmapped = []
    if problems:
        raise CsdmError("%s cannot be applied:\n%s" % (label, "\n".join("  - %s" % p for p in problems)))
    return Mapping(str(data.get("csdm") or ""), tuple(tables), tuple(relationships), tuple(unmapped), label)


def _key(text: str) -> str:
    """A field's value as part of a worked-out row's id, one id per value:
    `Network`, `AI%2FML`. A slug made `Data` and `data`, or any two names in
    a script it dropped, one id, and a transform map one CI."""
    return quote(text, safe="")


def _tags(record: dict) -> List[str]:
    tags = record.get("tags") or []
    return [str(t).strip() for t in (tags if isinstance(tags, list) else str(tags).split(";"))]


def _group_id(field: str, value: str) -> str:
    return "%s@%s" % (field, _key(value))


def _records(model: Model, table: Table) -> List[dict]:
    return [r for r in model.all_of(table.kind) if not (table.except_tag and table.except_tag in _tags(r))]


def _rows_of(model: Model, table: Table) -> List[Tuple[str, str, dict]]:
    """(correlation id, name, record) for each row the table has; a group's
    row has no one record, and carries an empty one."""
    pk = ENTITY_TYPES[table.kind].pk
    out = []
    if table.group:
        values = {str(r.get(table.group) or "").strip() for r in _records(model, table)} - {""}
        out = [(_group_id(table.group, v), table.name.replace("{value}", v), {table.group: v}) for v in values]
    for record in ([] if table.group else _records(model, table)):
        entity_id, name = str(record[pk]), str(record.get("name") or "")
        if table.per:
            value = str(record.get(table.per) or "").strip()
            if value:
                out.append(("%s@%s" % (entity_id, _key(value)), "%s (%s)" % (name, value), record))
        else:
            out.append((entity_id, name, record))
    return sorted(out, key=lambda r: (r[0], r[1]))


def _cell(model: Model, table: Table, column: Column, record: dict, name: str, by_key: Dict[str, Table]) -> str:
    if column.value:
        return column.value
    if column.field == "name":
        return name
    if column.group:
        field = by_key[column.group].group
        value = str(record.get(field) or "").strip()
        return _group_id(field, value) if value else ""
    value = record.get(column.field)
    if isinstance(value, (list, tuple)):
        value = ";".join(str(v) for v in value)
    text = "" if value is None else str(value)
    field = next((f for f in ENTITY_TYPES[table.kind].fields if f.name == column.field), None)
    if text and field is not None and field.ref and column.by == "name":
        target = model.get(field.ref, text)
        text = str(target.get("name") or text) if target else text
    if text and column.values is not None:
        text = column.values.get(text, text)
    return text


def _table_text(header: Sequence[str], rows: Sequence[Sequence[str]]) -> str:
    handle = io.StringIO()
    writer = csv.writer(handle, lineterminator="\n")
    writer.writerow(header)
    writer.writerows(rows)
    return handle.getvalue()


def _instances(rows: Dict[str, str]) -> Dict[str, List[str]]:
    """An application service's correlation ids by the system they are of."""
    out: Dict[str, List[str]] = {}
    for corr in rows:
        out.setdefault(corr.split("@")[0], []).append(corr)
    return out


def _pairs(model: Model, rel: Relationship, by_key: Dict[str, Table],
           rows: Dict[str, Dict[str, str]]) -> List[Tuple[str, str]]:
    """(parent correlation id, child correlation id) for every row of one
    relationship whose two ends are rows of their tables."""
    parent, child = by_key[rel.parent], by_key[rel.child]
    pairs: List[Tuple[str, str]] = []
    if rel.relation in RELATION_TYPES:
        # parse_mapping refused a relationship whose ends are the wrong kinds.
        spec = RELATION_TYPES[rel.relation]
        sides = {spec.left: spec.left_column, spec.right: spec.right_column}
        for row in model.relation_rows(rel.relation):
            pairs.append((str(row[sides[parent.kind]]), str(row[sides[child.kind]])))
    elif rel.relation == "system_consumes_application_service":
        pairs = [(corr.split("@")[0], corr) for corr in rows[child.key]]
    elif rel.relation == "tech_service_contains_application_service":
        services = _instances(rows[child.key])
        for row in model.relation_rows("system_uses_tech_service"):
            for corr in services.get(str(row["system_id"]), ()):
                pairs.append((str(row["tech_service_id"]), corr))
    elif rel.relation == "system_uses_business_object_through_data_asset":
        held: Dict[str, List[str]] = {}
        for row in model.relation_rows("data_asset_holds_business_object"):
            held.setdefault(str(row["data_asset_id"]), []).append(str(row["business_object_id"]))
        for row in model.relation_rows("system_reads_writes"):
            for obj in held.get(str(row["data_asset_id"]), ()):
                pairs.append((str(row["system_id"]), obj))
    return [(p, c) for p, c in pairs if p in rows[parent.key] and c in rows[child.key]]


def build(model: Model, mapping: Mapping) -> Export:
    """Every file `terrane export csdm` writes, as text, and what it says
    about the estate: how many rows each file has, and what was left out."""
    files: List[Tuple[str, str]] = []
    counts: Dict[str, int] = {}
    notes: List[str] = []
    rows: Dict[str, Dict[str, str]] = {}
    by_key = {t.key: t for t in mapping.tables}
    for table in mapping.tables:
        made = _rows_of(model, table)
        rows[table.key] = {corr: name for corr, name, _record in made}
        header = ["correlation_id"] + [c.name for c in table.columns]
        body = [[corr] + [_cell(model, table, c, record, name, by_key) for c in table.columns]
                for corr, name, record in made]
        files.append((table.file, _table_text(header, body)))
        counts[table.key] = len(body)
        label = ENTITY_TYPES[table.kind].label
        if table.except_tag and not table.group:
            tagged = len(model.all_of(table.kind)) - len(_records(model, table))
            if tagged:
                notes.append("%d %ss tagged %s are not %ss: infrastructure a CMDB discovers as CIs of its own, "
                             "not offerings a team provides." % (tagged, label, table.except_tag,
                                                                  table.label.lower()))
        if table.per:
            left = len(_records(model, table)) - len(body)
            if left:
                notes.append("%d %s%s name no %s, so have no %s." % (
                    left, label, "s" if left != 1 else "", table.per.replace("_", " "), table.label.lower()))
    seen = set()
    rel_rows: List[List[str]] = []
    for rel in mapping.relationships:
        parent, child = by_key[rel.parent], by_key[rel.child]
        for p, c in _pairs(model, rel, by_key, rows):
            key = (p, rel.type, c)
            if key in seen:
                continue
            seen.add(key)
            rel_rows.append([p, parent.table, rows[parent.key][p], rel.type, c, child.table, rows[child.key][c]])
    rel_rows.sort(key=lambda r: (r[3], r[0], r[4]))
    files.append((REL_FILE, _table_text(REL_COLUMNS, rel_rows)))
    counts["relationships"] = len(rel_rows)
    files.append(("README.md", _readme(mapping, counts, notes)))
    return Export(files, counts, notes)


def _readme(mapping: Mapping, counts: Dict[str, int], notes: List[str]) -> str:
    lines = ["# The estate in CSDM %s" % mapping.csdm, "",
             "Written by `terrane export csdm` from `60_SOURCES/servicenow/csdm.yaml`. Files out: "
             "nothing was written to ServiceNow. Each file loads through an import set and a transform "
             "map, coalescing on `correlation_id`, the record's Terrane id, unless the table below says "
             "otherwise; through the IRE, the same value is the source native key under a data source "
             "named Terrane (AAC-06).", "",
             "| File | CSDM table | Rows | Coalesce on |", "|---|---|---:|---|"]
    for table in mapping.tables:
        lines.append("| `%s` | %s, `%s` | %d | `%s` |" % (table.file, table.label, table.table, counts[table.key],
                                                         table.coalesce))
    lines.append("| `%s` | CI relationships, `cmdb_rel_ci` | %d | `parent`, `type` and `child` |"
                 % (REL_FILE, counts["relationships"]))
    lines += ["", "Load them in this order, each after the files its references name: %s, and `%s` last. In "
                  "`%s`, `parent` and `child` are correlation ids: map them with `correlation_id` as the "
                  "referenced value field, each scoped by its `_class` column."
              % (", ".join("`%s`" % t.file for t in _load_order(mapping)), REL_FILE, REL_FILE)]
    by_id = ["`%s` in `%s`" % (c.name, t.file) for t in mapping.tables for c in t.columns
             if c.by == "correlation_id" or c.group]
    by_name = ["`%s` in `%s`" % (c.name, t.file) for t in mapping.tables for c in t.columns if c.by == "name"]
    if by_id:
        lines += ["", "These columns hold another row's correlation id, mapped with `correlation_id` as the "
                      "referenced value field: %s." % ", ".join(by_id)]
    if by_name:
        lines += ["", "These hold another row's name: %s." % ", ".join(by_name)]
    own = ["`%s` in `%s`" % (c.name, t.file) for t in mapping.tables for c in t.columns
           if c.by and _ref_of(t, c) == t.kind]
    if own:
        # A capability's parent and a group's are rows of the same file, and
        # a transform map resolves a reference against what is loaded.
        lines += ["", "A reference to another row of the same file (%s) resolves once that row is loaded: "
                      "run that file's transform map a second time." % ", ".join(own)]
    if notes or mapping.unmapped:
        lines += ["", "## Left out", ""]
        lines += ["- %s" % n for n in notes]
        lines += ["- %s" % u for u in mapping.unmapped]
    return "\n".join(lines) + "\n"


def _load_order(mapping: Mapping) -> List[Table]:
    """The tables, each after the ones its columns name, in the mapping's
    order otherwise: a reference resolves against what is loaded."""
    def needs(table: Table) -> List[str]:
        out = []
        for column in table.columns:
            if column.group:
                out.append(column.group)
            elif column.by and _ref_of(table, column) != table.kind:
                out += [t.key for t in mapping.tables
                        if t.kind == _ref_of(table, column) and not (t.per or t.group)]
        return [k for k in out if k != table.key]

    order: List[Table] = []
    by_key = {t.key: t for t in mapping.tables}

    def visit(table: Table, seen: Tuple[str, ...]) -> None:
        if table in order or table.key in seen:
            return
        for key in needs(table):
            visit(by_key[key], seen + (table.key,))
        order.append(table)

    for table in mapping.tables:
        visit(table, ())
    return order


def _ref_of(table: Table, column: Column) -> str:
    field = next((f for f in ENTITY_TYPES[table.kind].fields if f.name == column.field), None)
    return str(field.ref) if field is not None and field.ref else ""


_LISTED = re.compile(r"^\| `([A-Za-z0-9_.-]+\.csv)` \|", re.M)


def _listed(readme: Path) -> List[str]:
    """The CSVs an earlier run of this export wrote, as its own README
    lists them; nothing when the folder's README is anyone else's."""
    try:
        text = readme.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError):
        return []
    if not text.startswith("# The estate in CSDM") or "Written by `terrane export csdm`" not in text:
        return []
    return _LISTED.findall(text)


def export_csdm(model: Model, root: Path, out_dir: Path) -> List[Path]:
    """Write the CSDM files into `out_dir`. Only a file this export wrote
    before goes, as its own README listed it: a table the mapping no longer
    names left its rows in the committed folder, which the freshness check
    could not see, and `--out` may name a folder of a person's own files."""
    result = build(model, load_mapping(mapping_path(root)))
    out_dir = Path(out_dir)
    # Before the folder is made or anything in it goes: a mapping made in
    # code was never read, so its names are checked where they are used.
    outside = [name for name, _text in result.files if _leaves_the_folder(name)]
    if outside:
        raise CsdmError("%s is outside %s; %s" % (", ".join("%r" % n for n in outside), out_dir, _OWN_FOLDER))
    out_dir.mkdir(parents=True, exist_ok=True)
    keep = {name for name, _text in result.files}
    for name in _listed(out_dir / "README.md"):
        stale = out_dir / name
        if name not in keep and stale.is_file() and stale.parent == out_dir:
            stale.unlink()
    written: List[Path] = []
    for name, text in result.files:
        path = out_dir / name
        if path.resolve().parent != out_dir.resolve():
            # A link in the folder, under a table's name, to a file elsewhere.
            raise CsdmError("%s is outside %s; %s" % (name, out_dir, _OWN_FOLDER))
        path.write_bytes(text.encode("utf-8"))
        written.append(path)
    return written
