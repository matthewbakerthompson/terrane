"""An inventory read through a mapping, for `terrane import csv --map`.

A real inventory -- a ServiceNow export, a portfolio tool's, a spreadsheet --
has its own column names, its own values (`Tier 1`, `Retired - pending`) and
its own ids (`APP001`, a sys_id). Until this, it was shaped into metamodel v2
CSVs by hand or by a script nobody kept. A mapping says the same thing once,
in a file that sits beside the inventory and is reviewed like the rest of the
model: which column is which field, which of its values is which of ours, and
how its codes become ids. The format is in AAC-15; a sample is in
`60_SOURCES/inventory/`.

What it does not do is guess.

* A value the mapping does not place and the metamodel does not list, a
  reference to nothing the model or the import holds, a required field left
  empty: each holds its row back and says so, grouped by field and value, so
  the answer is one line in the mapping and a second run. A held row is not
  written at all, rather than written without the field, because the second
  run would find it already in the model and leave the fix out.
* Two rows that make the same id and say different things are a conflict, and
  neither is written: which of them is the real one is the guess. Two that say
  the same thing are one record, which is how a file of applications also
  yields the departments that own them.
* A reference is resolved by an exact id, name or inventory code, ignoring
  case and spacing only. A name two records share resolves to neither.
* A mapping that is wrong in itself -- a field the type does not have, a value
  mapped to something the metamodel does not list, a column the file does not
  have -- is refused whole before anything is read, with every problem in one
  message, rather than discovered row by row.

A portfolio tool's export says more than one record per row, and four keys
read the rest of it (AAC-15; `60_SOURCES/leanix/` is the worked example):

* `relations` reads a column of names as relation rows: an application's
  "IT Components" cell, `Oracle Database 19c;SAP NetWeaver 7.5`, is two
  `system_uses_tech_service` rows. A name that resolves to nothing holds
  that row back and not the record, since the record is right without it.
* `each` makes a record per name in a column: a LeanIX interface has one
  provider and many consumers, and the model's interface joins two systems,
  so an interface with three consumers is three interfaces, each named for
  its consumer and given an id from both names.
* `skip_rows` passes over rows under the header that are not records:
  LeanIX writes each column's translation under its technical key.
* `path_separator` reads a hierarchical display name, `Sales / Order
  Management`, by its last part when the whole does not resolve: the tool
  names a child with its parents, the model names it alone.

A date in a field the model keeps as a quarter -- a lifecycle phase, a work
package's start -- is read as the quarter it falls in, and said once: a
portfolio exports days and the model plans in quarters.
"""

from __future__ import annotations

import csv
import re
import unicodedata
from pathlib import Path
from typing import Dict, List, NamedTuple, Optional, Sequence, Set, Tuple

from .lifecycle import LIFECYCLE_FIELDS
from .loader import read_data_file
from .model import Model
from .schema import ENTITY_TYPES, RELATION_TYPES, EntityType, RelationType, field_map

ID_PATTERN = re.compile(r"^[A-Z][A-Z0-9]*(-[A-Z0-9]+)+$")
_PREFIX = re.compile(r"^[A-Z][A-Z0-9]*-?$")

#: The keys a type's entry may have. Anything else is a typo, and a typo in a
#: mapping is a column silently not read.
TYPE_KEYS = ("file", "sheet", "code", "id", "columns", "ignore", "values", "defaults",
             "relations", "each", "skip_rows", "separator", "path_separator")

#: The fields the model keeps as `YYYY-Qn`, which take a `YYYY-MM-DD` and keep
#: its quarter.
QUARTER_FIELDS = frozenset(LIFECYCLE_FIELDS + ("start_date", "end_date"))
_DAY = re.compile(r"^(\d{4})-(\d{2})-(\d{2})$")


def quarter_of(text: str) -> Optional[str]:
    """`2027-07-01` as `2027-Q3`, or None for anything that is not a day."""
    m = _DAY.match(str(text or "").strip())
    if not m or not 1 <= int(m.group(2)) <= 12:
        return None
    return "%s-Q%d" % (m.group(1), (int(m.group(2)) - 1) // 3 + 1)
ID_FROM = ("name", "code")

#: Made by expanding a shape, never brought in; the plain importer drops them
#: for the same reason (`importer.DERIVED_FIELDS`).
_DERIVED = ("archetype", "archetype_instance")

#: How many rows a report line names before it counts the rest.
_NAMED = 5


class MappingError(ValueError):
    """The mapping cannot be applied as written; nothing has been read or written."""


class TypeMap(NamedTuple):
    entity_type: EntityType
    file: str
    code: Optional[str]
    prefix: Optional[str]
    id_from: Optional[str]
    columns: Dict[str, List[str]]
    ignore: List[str]
    #: Field to {inventory value, case and spacing folded: model value}. A
    #: model value of "" leaves the field empty, which is a decision too.
    values: Dict[str, Dict[str, str]]
    defaults: Dict[str, str]
    #: The sheet of a workbook the rows are on; None for a CSV, or for the
    #: first sheet with a header row.
    sheet: Optional[str] = None
    #: Column to the relation its names are rows of.
    relations: Optional[Dict[str, "RelationMap"]] = None
    #: The column whose names each make a record of their own.
    each: Optional[str] = None
    #: Rows under the header that are not records.
    skip_rows: int = 0
    #: What divides the names in a cell.
    separator: str = ";"
    #: What divides a display name's parents from its own name.
    path_separator: Optional[str] = None
    #: The tool the codes are from, said once at the top of the mapping.
    source: str = ""


class RelationMap(NamedTuple):
    """A column whose names are rows of a relation, this record at one end."""

    relation: RelationType
    #: The relation's column this record's id goes in, and the other's.
    own_column: str
    other_column: str
    other_type: str
    #: The relation's qualifier and the value every row read here carries.
    qualifier: Optional[Tuple[str, str]] = None


class Mapped(NamedTuple):
    rows: Dict[str, List[dict]]
    #: The inventory file each type was read from, for the written file's header.
    origins: Dict[str, str]
    skipped: List[str]
    held: List[str]
    conflicts: List[str]
    #: How many rows the held lines hold back, for a count beside them.
    held_rows: int = 0
    #: Relation name to its rows, read from `relations` columns.
    relations: Optional[Dict[str, List[dict]]] = None


def fold(value: object) -> str:
    """Case and spacing set aside, and nothing else: `Tier  1` is `tier 1`."""
    return " ".join(str(value).split()).casefold()


def slug(value: str) -> str:
    """`Policy Administration` as `POLICY-ADMINISTRATION`; accents dropped,
    anything not a letter or a digit a separator."""
    text = unicodedata.normalize("NFKD", str(value)).encode("ascii", "ignore").decode("ascii")
    return re.sub(r"[^A-Z0-9]+", "-", text.upper()).strip("-")


def source_tag(source: str) -> str:
    """A tool's name as the front of its keys: `LeanIX` as `leanix`."""
    return slug(source).lower()


def is_servicenow(source: str) -> bool:
    return source_tag(source).replace("-", "") == "servicenow"


def code_home(entity_type: EntityType, source: str) -> str:
    """The field a row's code is kept in: a ServiceNow sys_id in
    `cmdb_ci_sys_id` where the kind has one, which is where the reconcile
    reads it, and any other tool's id in `source_key`."""
    if is_servicenow(source) and "cmdb_ci_sys_id" in field_map(entity_type):
        return "cmdb_ci_sys_id"
    return "source_key"


def code_value(entity_type: EntityType, source: str, code: str) -> str:
    """The code as its field keeps it: a sys_id as it is, any other tool's
    id behind the tool's name, `leanix:6c1a...`, so two tools' ids that
    happen to be equal are not one key."""
    if code_home(entity_type, source) == "cmdb_ci_sys_id":
        return code
    return "%s:%s" % (source_tag(source), code)


def _scalar(value: object, where: str, problems: List[str]) -> Optional[str]:
    """A mapping's key or value as text, or a problem when YAML has already
    turned it into something else."""
    if isinstance(value, bool):
        problems.append(
            "%s: %s is read by YAML as %s; quote it (\"Yes\", \"No\", \"On\", \"Off\")"
            % (where, value, "true" if value else "false"))
        return None
    if value is None:
        return ""
    if isinstance(value, (dict, list)):
        problems.append("%s: expected a single value" % where)
        return None
    return str(value).strip()


#: What a mapping's `file` says after this, in every refusal of one.
_OWN_FOLDER = "a source's file sits in the source's own folder"


def _leaves_the_folder(name: str) -> bool:
    """Whether `name`, joined onto a source's folder, could be a file of
    some other: a path from the root, a `..` on the way, a drive, or a
    backslash, which is a separator to Windows and a letter anywhere else.

    A mapping is often someone else's, kept beside an export they sent, and
    `file: ../../x.csv` in one was joined onto the folder and opened. Read
    off the text, so the same mapping is refused on every platform."""
    return (name.startswith("/") or ":" in name or "\\" in name or "\x00" in name
            or ".." in name.split("/"))


def _file_in(source: Path, name: str) -> Optional[Path]:
    """`name` in `source`, or nothing when that is no file of the folder:
    as written, and resolved, so a link out of the folder is caught too."""
    if _leaves_the_folder(name):
        return None
    path = source / name
    try:
        resolved, root = path.resolve(), source.resolve()
    except (OSError, ValueError):
        return None
    return path if resolved == root or root in resolved.parents else None


def _named_list(items: Sequence[str]) -> str:
    items = list(items)
    if len(items) <= 1:
        return "".join(items)
    return "%s or %s" % (", ".join(items[:-1]), items[-1])


#: What YAML 1.1 reads as something other than text. A mapping is mostly
#: other systems' values, and those are exactly the words that do it: an
#: unquoted `Yes:` was the boolean true to PyYAML and the text "Yes" to the
#: bundled reader, so the same mapping was refused locally and accepted in CI.
_BOOLEAN = {"yes", "no", "on", "off", "true", "false"}
_NULL = {"~", "null"}
_NUMBER = re.compile(
    r"^[-+]?(?:0b[01_]+|0x[0-9a-fA-F_]+|[0-9][0-9_]*(?::[0-5]?[0-9])*(?:\.[0-9_]*)?(?:[eE][-+]?[0-9]+)?"
    r"|\.[0-9_]+(?:[eE][-+]?[0-9]+)?|\.(?:inf|Inf|INF)|\.(?:nan|NaN|NAN))$")
#: The one kind of number both readers give back as the digits written.
_PLAIN_INTEGER = re.compile(r"^-?(?:0|[1-9][0-9]*)$")
_QUOTED = re.compile(r"\"(?:[^\"\\]|\\.)*\"|'(?:[^']|'')*'")
_FLOW = re.compile(r"[\[\]{},]|:(?=\s|$)")


def _unmarked(text: str) -> str:
    """A scalar without the `- ` that makes it a list item."""
    text = text.strip()
    while text.startswith("-") and text[1:2] in ("", " "):
        text = text[1:].strip()
    return text


def _unquoted_words(text: str) -> List[str]:
    """Every unquoted word in a mapping that a YAML reader may take for a
    boolean, a null or a number, read off the text so that both readers
    refuse the same file: a mapping that means one thing to one parser and
    another to the next is not one to apply."""
    from .yamlish import _strip_comment

    problems: List[str] = []
    block_indent: Optional[int] = None
    for number, line in enumerate(text.splitlines(), start=1):
        indent = len(line) - len(line.lstrip())
        if block_indent is not None:
            if not line.strip() or indent > block_indent:
                continue
            block_indent = None
        code = _QUOTED.sub('"q"', _strip_comment(line)).strip()
        if not code:
            continue
        if re.search(r"(?:^|:\s|-\s)[|>][-+0-9]*$", code):
            block_indent = indent
        parts = re.split(r":(?=\s|$)", code, maxsplit=1)
        if len(parts) == 2 and not _unmarked(code).startswith(("[", "{")):
            key, value = _unmarked(parts[0]), _unmarked(parts[1])
        else:
            key, value = "", _unmarked(code)
        words = [(key, True)] if key else []
        if value.startswith(("[", "{")):
            words.extend((piece.strip(), False) for piece in _FLOW.split(value) if piece.strip())
        elif value and not re.match(r"^[|>][-+0-9]*$", value):
            words.append((value, False))
        for word, is_key in words:
            if word.lower() in _BOOLEAN:
                problems.append("line %d: %s is a boolean to one YAML reader and text to another; "
                                "quote it (\"%s\")" % (number, word, word))
            elif word.lower() in _NULL and is_key:
                problems.append("line %d: %s is read as nothing; quote it (\"%s\")" % (number, word, word))
            elif _NUMBER.match(word) and not _PLAIN_INTEGER.match(word):
                problems.append("line %d: %s may be read as a number and come back as other digits; "
                                "quote it (\"%s\")" % (number, word, word))
    return problems


def load_mapping(path: Path, default_source: str = "") -> Dict[str, TypeMap]:
    """The mapping file, checked against the metamodel; raises `MappingError`
    naming every problem at once. `default_source` is the tool a mapping
    that names none is read as: the Sources page's, for a mapping it kept
    before a mapping named its tool."""
    path = Path(path)
    if not path.is_file():
        raise MappingError("no mapping file at %s" % path)
    unquoted = _unquoted_words(path.read_text(encoding="utf-8-sig"))
    if unquoted:
        # Read before the structure is checked: what the rest would say
        # depends on which reader read it.
        raise MappingError("%s cannot be applied:\n%s" % (
            path.name, "\n".join("  - %s" % p for p in unquoted)))
    return parse_mapping(read_data_file(path), path.name, default_source)


def parse_mapping(data: object, label: str = "the mapping", default_source: str = "") -> Dict[str, TypeMap]:
    """A mapping given as data, checked as a file's is: the app's Sources
    builds one from what a person chose, and the file it keeps is this
    written out."""
    if not isinstance(data, dict):
        raise MappingError("%s: a mapping is a list of kinds of record, each with its columns" % label)
    problems: List[str] = []
    out: Dict[str, TypeMap] = {}
    source = ""
    for key, spec in data.items():
        key = str(key)
        if key == "description":
            continue
        if key == "source":
            source = _scalar(spec, "source", problems) or ""
            if source and not source_tag(source):
                problems.append("source: %r has no ASCII letter or digit to name the tool by" % source)
            continue
        entity_type = ENTITY_TYPES.get(key)
        if entity_type is None:
            problems.append("%s is not a kind of record the model holds" % key)
            continue
        if not isinstance(spec, dict):
            problems.append("%s: expected file, id, columns, values and the like under it" % key)
            continue
        type_map = _type_map(entity_type, spec, problems)
        if type_map is not None:
            out[key] = type_map
    source = source or default_source
    coded = [k for k, t in out.items() if t.code]
    if coded and not source:
        # Not defaulted: a sys_id kept as another tool's key is a CI the
        # reconcile cannot find, and another tool's id kept as a sys_id is
        # a link to nothing that silences `cmdb.unlinked`.
        problems.append("%s name%s a code column and not the tool the codes are from; say it once at the top: "
                        "`source: ServiceNow` keeps a sys_id in cmdb_ci_sys_id, where the reconcile reads it, "
                        "and any other name (`source: LeanIX`) keeps the tool's ids in source_key"
                        % (" and ".join(coded), "s" if len(coded) == 1 else ""))
    if not out and not problems:
        problems.append("it names no kind of record to import")
    if problems:
        raise MappingError("%s cannot be applied:\n%s" % (
            label, "\n".join("  - %s" % p for p in problems)))
    return {k: t._replace(source=source) for k, t in out.items()}


def _type_map(entity_type: EntityType, spec: dict, problems: List[str]) -> Optional[TypeMap]:
    name = entity_type.name
    fields = field_map(entity_type)
    pk = entity_type.pk
    before = len(problems)
    for key in spec:
        if key not in TYPE_KEYS:
            problems.append("%s: %s is not something a mapping says (%s)"
                            % (name, key, ", ".join(TYPE_KEYS)))

    file_name = _scalar(spec.get("file", "%s.csv" % name), "%s file" % name, problems) or ""
    if _leaves_the_folder(file_name):
        # As it is used: `_scalar` has stripped it, so a space before the
        # `..` hides nothing.
        problems.append("%s file: %r is outside the source's folder; %s" % (name, file_name, _OWN_FOLDER))
    sheet = _scalar(spec.get("sheet"), "%s sheet" % name, problems) or None
    if sheet and not file_name.lower().endswith(".xlsx"):
        problems.append("%s: a sheet is named, and %s is not a workbook" % (name, file_name))
    code = _scalar(spec.get("code"), "%s code" % name, problems) or None

    columns: Dict[str, List[str]] = {}
    claimed: Dict[str, str] = {}
    raw_columns = spec.get("columns") or {}
    if not isinstance(raw_columns, dict):
        problems.append("%s columns: expected `inventory column: field` lines" % name)
        raw_columns = {}
    for column, targets in raw_columns.items():
        column = _scalar(column, "%s columns" % name, problems)
        if not column:
            continue
        targets = targets if isinstance(targets, list) else [targets]
        kept: List[str] = []
        for target in targets:
            target = _scalar(target, "%s columns %s" % (name, column), problems)
            if not target:
                continue
            if target in _DERIVED:
                problems.append("%s columns %s: %s is made by a shape, not imported" % (name, column, target))
            elif target != pk and target not in fields:
                problems.append("%s columns %s: %s is not a field of a %s" % (name, column, target, entity_type.label))
            elif target in claimed:
                problems.append("%s: %s is filled from both %s and %s" % (name, target, claimed[target], column))
            else:
                claimed[target] = column
                kept.append(target)
        if kept:
            columns[column] = kept

    ignore: List[str] = []
    raw_ignore = spec.get("ignore") or []
    for column in raw_ignore if isinstance(raw_ignore, list) else [raw_ignore]:
        column = _scalar(column, "%s ignore" % name, problems)
        if not column:
            continue
        if column in columns or column == code:
            problems.append("%s: %s is both read and ignored" % (name, column))
        ignore.append(column)

    prefix: Optional[str] = None
    id_from: Optional[str] = None
    rule = spec.get("id")
    if rule is not None:
        if not isinstance(rule, dict):
            problems.append("%s id: expected `{prefix: ..., from: name}`" % name)
        else:
            for key in rule:
                if key not in ("prefix", "from"):
                    problems.append("%s id: %s is not part of an id rule (prefix, from)" % (name, key))
            prefix = _scalar(rule.get("prefix"), "%s id prefix" % name, problems) or ""
            id_from = _scalar(rule.get("from", "name"), "%s id from" % name, problems) or "name"
            if not _PREFIX.match(prefix):
                problems.append("%s id: prefix %r is not upper case letters and digits, like SYS-" % (name, prefix))
            prefix = prefix if prefix.endswith("-") else prefix + "-"
            if id_from not in ID_FROM:
                problems.append("%s id: from is name or code, not %s" % (name, id_from))
            elif id_from == "code" and not code:
                problems.append("%s id: from code, and no code column is named" % name)
            elif id_from == "name" and "name" not in claimed:
                problems.append("%s id: from name, and no column is mapped to name" % name)
            if pk in claimed:
                problems.append("%s: %s is both a column (%s) and an id rule; say it once"
                                % (name, pk, claimed[pk]))
    elif pk not in claimed:
        problems.append("%s: no way to make a %s; add `id: {prefix: ..., from: name}` or map a column to it"
                        % (name, pk))

    values: Dict[str, Dict[str, str]] = {}
    raw_values = spec.get("values") or {}
    if not isinstance(raw_values, dict):
        problems.append("%s values: expected a list of fields, each with `inventory value: model value` lines" % name)
        raw_values = {}
    for field_name, table in raw_values.items():
        field_name = str(field_name)
        field = fields.get(field_name)
        if field is None or field_name == pk:
            problems.append("%s values: %s is not a field of a %s whose values can be mapped"
                            % (name, field_name, entity_type.label))
            continue
        if not isinstance(table, dict):
            problems.append("%s values %s: expected `inventory value: model value` lines" % (name, field_name))
            continue
        folded: Dict[str, str] = {}
        for theirs, ours in table.items():
            where = "%s values %s" % (name, field_name)
            theirs = _scalar(theirs, where, problems)
            ours = _scalar(ours, "%s %s" % (where, theirs), problems)
            if theirs is None or ours is None:
                continue
            if ours and field.enum and ours not in field.enum:
                problems.append("%s: %r is mapped to %r, which is not %s"
                                % (where, theirs, ours, _named_list(field.enum)))
                continue
            if ours and field.ref and not ID_PATTERN.match(ours):
                problems.append("%s: %r is mapped to %r, which is not an id" % (where, theirs, ours))
                continue
            key = fold(theirs)
            if key in folded and folded[key] != ours:
                problems.append("%s: %r is mapped twice, to %r and %r"
                                % (where, theirs, folded[key], ours))
                continue
            folded[key] = ours
        values[field_name] = folded

    defaults: Dict[str, str] = {}
    raw_defaults = spec.get("defaults") or {}
    if not isinstance(raw_defaults, dict):
        problems.append("%s defaults: expected `field: value` lines" % name)
        raw_defaults = {}
    for field_name, value in raw_defaults.items():
        field_name = str(field_name)
        field = fields.get(field_name)
        if field is None or field_name == pk or field_name in _DERIVED:
            problems.append("%s defaults: %s is not a field of a %s" % (name, field_name, entity_type.label))
            continue
        value = _scalar(value, "%s defaults %s" % (name, field_name), problems)
        if not value:
            continue
        if field.enum and value not in field.enum:
            problems.append("%s defaults %s: %r is not %s" % (name, field_name, value, _named_list(field.enum)))
            continue
        if field.ref and not ID_PATTERN.match(value):
            problems.append("%s defaults %s: %r is not an id" % (name, field_name, value))
            continue
        defaults[field_name] = value

    separator = _scalar(spec.get("separator", ";"), "%s separator" % name, problems) or ";"
    path_separator = _scalar(spec.get("path_separator"), "%s path_separator" % name, problems) or None
    if path_separator and spec.get("path_separator") != path_separator:
        # Kept as written: LeanIX's is a slash with a space either side, and
        # trimming it would split names that only contain a slash.
        path_separator = str(spec.get("path_separator"))

    skip_rows = 0
    raw_skip = spec.get("skip_rows", 0)
    if isinstance(raw_skip, bool) or not isinstance(raw_skip, int) or raw_skip < 0:
        problems.append("%s skip_rows: expected a count of rows, like 1" % name)
    else:
        skip_rows = raw_skip

    each = _scalar(spec.get("each"), "%s each" % name, problems) or None
    if each:
        targets = columns.get(each, [])
        if len(targets) != 1 or not fields.get(targets[0]) or not fields[targets[0]].ref:
            problems.append("%s each: %s has to be a column read into one reference field" % (name, each))
        if prefix is None:
            problems.append("%s each: a record per name needs an id rule, so each one has an id of its own" % name)

    relations: Dict[str, RelationMap] = {}
    raw_relations = spec.get("relations") or {}
    if not isinstance(raw_relations, dict):
        problems.append("%s relations: expected `inventory column: relation` lines" % name)
        raw_relations = {}
    for column, rule in raw_relations.items():
        column = _scalar(column, "%s relations" % name, problems)
        if not column:
            continue
        where = "%s relations %s" % (name, column)
        if column in columns or column in ignore or column == code:
            problems.append("%s: %s is read twice" % (where, column))
            continue
        rule = rule if isinstance(rule, dict) else {"relation": rule}
        relation_name = _scalar(rule.get("relation"), where, problems) or ""
        relation = RELATION_TYPES.get(relation_name)
        if relation is None:
            problems.append("%s: %r is not a relation the model holds" % (where, relation_name))
            continue
        if relation.left == name and relation.right == name:
            problems.append("%s: %s joins a %s to a %s, so which end this one is cannot be told"
                            % (where, relation_name, entity_type.label, entity_type.label))
            continue
        if relation.left == name:
            own, other, other_type = relation.left_column, relation.right_column, relation.right
        elif relation.right == name:
            own, other, other_type = relation.right_column, relation.left_column, relation.left
        else:
            problems.append("%s: %s joins %s to %s, and neither end is a %s"
                            % (where, relation_name, relation.left, relation.right, entity_type.label))
            continue
        qualifier = None
        for key in rule:
            if key not in ("relation", relation.qualifier):
                problems.append("%s: %s is not part of a relation rule (relation%s)"
                                % (where, key, ", " + relation.qualifier if relation.qualifier else ""))
        if relation.qualifier:
            said = _scalar(rule.get(relation.qualifier), "%s %s" % (where, relation.qualifier), problems)
            if not said:
                # Not defaulted: which way the data goes, or what a process
                # does with a system, is the inventory's to say or the
                # mapping's to decide, never the importer's.
                problems.append("%s: every %s row has a %s; say what these are (%s: ...)"
                                % (where, relation_name, relation.qualifier, relation.qualifier))
                continue
            qualifier = (relation.qualifier, said)
        relations[column] = RelationMap(relation, own, other, other_type, qualifier)

    if len(problems) > before:
        return None
    return TypeMap(entity_type, file_name, code, prefix, id_from, columns, ignore, values, defaults, sheet,
                   relations, each, skip_rows, separator, path_separator)


# ---------------------------------------------------------------------------
# Applying it.
# ---------------------------------------------------------------------------


class _Row(NamedTuple):
    type_name: str
    entity_id: str
    labels: List[str]  # how the report names it: its code, or its file and line
    raw: Dict[str, str]  # field to the inventory's own value, unmapped
    code: str
    #: Relation column to its cell, read after the record is made.
    links: Optional[Dict[str, str]] = None


def _read(path: Path, sheet: Optional[str] = None, skip_rows: int = 0
          ) -> Tuple[List[str], List[Tuple[int, Dict[str, str]]]]:
    """A file's header and its rows, each with the line or row number a
    person would look for it at. A workbook is read a sheet at a time, and
    `skip_rows` rows under the header are passed over, blank or not."""
    header, rows = _read_all(path, sheet, skip_rows)
    return header, rows


def _read_all(path: Path, sheet: Optional[str], skip_rows: int
              ) -> Tuple[List[str], List[Tuple[int, Dict[str, str]]]]:
    if path.suffix.lower() == ".xlsx":
        from .excel_import import ExcelError, sheet_table

        try:
            _name, header, body, _names = sheet_table(path.read_bytes(), sheet)
        except ExcelError as exc:
            raise MappingError("%s: %s" % (path.name, exc)) from exc
        rows = [(number, {h: (values[i] if i < len(values) else "") for i, h in enumerate(header) if h})
                for number, values in body[skip_rows:] if any(v for v in values)]
        return header, rows
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        reader = csv.reader(handle)
        header = [h.strip() for h in next(reader, [])]
        rows = []
        for number, values in enumerate(reader, start=2):
            if number - 2 < skip_rows or not any(v.strip() for v in values):
                continue
            rows.append((number, {h: (values[i].strip() if i < len(values) else "")
                                  for i, h in enumerate(header) if h}))
    return header, rows


def _rows_named(labels: Sequence[str]) -> str:
    labels = sorted(set(labels), key=lambda s: (len(s), s))
    if len(labels) > _NAMED:
        return "%s and %d more" % (", ".join(labels[:_NAMED]), len(labels) - _NAMED)
    return ", ".join(labels)


def apply(mapping: Dict[str, TypeMap], source: Path, model: Model,
          only: Optional[Sequence[str]] = None) -> Mapped:
    """Every row of every file the mapping names, as a metamodel v2 record,
    or reported as held, skipped or in conflict."""
    source = Path(source)
    wanted = {k: v for k, v in mapping.items() if not only or k in only}

    # Keyed by file and sheet: two kinds may read one sheet, or two sheets
    # of one workbook.
    files: Dict[Tuple[str, Optional[str]], Tuple[List[str], List[Tuple[int, Dict[str, str]]]]] = {}
    problems: List[str] = []
    for type_name, type_map in wanted.items():
        key = (type_map.file, type_map.sheet)
        if key not in files:
            path = _file_in(source, type_map.file)
            if path is None:
                # Here as well as where the mapping is read: a mapping made
                # in code has not been read, and a link shows only on disk.
                problems.append("%s: %r is outside %s; %s" % (type_name, type_map.file, source, _OWN_FOLDER))
                continue
            if not path.is_file():
                problems.append("%s: %s is not in %s" % (type_name, type_map.file, source))
                continue
            files[key] = _read(path, type_map.sheet, type_map.skip_rows)
        header = files[key][0]
        missing = [c for c in list(type_map.columns) + list(type_map.relations or {})
                   + ([type_map.code] if type_map.code else []) if c not in header]
        if missing:
            problems.append("%s: %s has no %s column%s (it has %s)" % (
                type_name, type_map.file, _named_list(["%r" % c for c in missing]),
                "s" if len(missing) > 1 else "", ", ".join(h for h in header if h)))
    if problems:
        raise MappingError("the mapping and the inventory do not agree:\n%s"
                           % "\n".join("  - %s" % p for p in problems))

    skipped: List[str] = []
    for (file_name, sheet), (header, _rows) in files.items():
        read = set()
        for type_map in wanted.values():
            if (type_map.file, type_map.sheet) == (file_name, sheet):
                read.update(type_map.columns)
                read.update(type_map.relations or {})
                read.update(type_map.ignore)
                if type_map.code:
                    read.add(type_map.code)
        left = [h for h in header if h and h not in read]
        if left:
            skipped.append("%s: %s %s in neither columns nor ignore, so %s left out" % (
                file_name, ", ".join(left), "is" if len(left) == 1 else "are",
                "it was" if len(left) == 1 else "they were"))

    # Ids first: a reference is resolved against what the whole import holds.
    rows: List[_Row] = []
    for type_name, type_map in wanted.items():
        entity_type = type_map.entity_type
        nameless = 0
        for number, values in files[(type_map.file, type_map.sheet)][1]:
            raw: Dict[str, str] = {}
            for column, targets in type_map.columns.items():
                for target in targets:
                    raw[target] = values.get(column, "")
            code = values.get(type_map.code, "") if type_map.code else ""
            links = {column: values.get(column, "") for column in (type_map.relations or {})}
            if type_map.prefix is not None:
                basis = code if type_map.id_from == "code" else raw.get("name", "")
                tail = slug(basis)
                entity_id = type_map.prefix + tail if tail else ""
            else:
                entity_id = raw.pop(entity_type.pk, "")
            if not entity_id:
                nameless += 1
                continue
            label = code or "%s line %d" % (type_map.file, number)
            if not type_map.each:
                rows.append(_Row(type_name, entity_id, [label], raw, code, links))
                continue
            target = type_map.columns[type_map.each][0]
            names = split_names(values.get(type_map.each, ""), type_map.separator)
            if not names:
                # Left one record, so the empty field is held as any
                # required field is, rather than the row vanishing.
                rows.append(_Row(type_name, entity_id, [label], raw, code, links))
                continue
            for each_name in names:
                own = last_part(each_name, type_map.path_separator)
                copy = dict(raw)
                copy[target] = each_name
                if copy.get("name"):
                    copy["name"] = "%s (%s)" % (copy["name"], own)
                rows.append(_Row(type_name, "%s-%s" % (entity_id, slug(own)),
                                 ["%s for %s" % (label, own)], copy, code, links))
        if nameless and type_map.prefix is None:
            skipped.append("%s: %d row(s) with no %s" % (type_map.file, nameless, entity_type.pk))
        elif nameless:
            skipped.append("%s: %d row(s) with no %s to make a %s from" % (
                type_map.file, nameless, type_map.id_from, entity_type.pk))

    conflicts: List[str] = []
    excluded: Set[str] = set()
    by_id: Dict[Tuple[str, str], List[_Row]] = {}
    for row in rows:
        by_id.setdefault((row.type_name, row.entity_id), []).append(row)
    merged: List[_Row] = []
    for (type_name, entity_id), group in by_id.items():
        distinct = {tuple(sorted(r.raw.items())) + (r.code,) for r in group}
        labels = [label for r in group for label in r.labels]
        if len(distinct) > 1:
            excluded.add(entity_id)
            conflicts.append(
                "%s %s: %d rows make this id and say different things (%s); neither is imported"
                % (ENTITY_TYPES[type_name].label, entity_id, len(group), _rows_named(labels)))
            continue
        merged.append(group[0]._replace(labels=labels))

    # A later export of the same inventory, after an application was renamed
    # there or its id changed here, makes another id for something the model
    # holds. Its code is the sure key: the row is the model's record, it is
    # not made a second time, and what names it finds the record.
    known: List[Tuple[_Row, List[str]]] = []
    # The ids this import makes from each code: a kind read with `each`
    # makes a record per name from one row, all with that row's code, and a
    # later export's new consumer is not its siblings' record.
    made_from: Dict[Tuple[str, str], Set[str]] = {}
    for row in merged:
        made_from.setdefault((row.type_name, fold(row.code)), set()).add(row.entity_id)
    for row in list(merged):
        # A kind read with `each` makes a record per name from one row, so
        # the row's code names them all and is no one record's sure key: a
        # consumer that replaced another was taken for the dropped one's.
        if not row.code or wanted[row.type_name].each:
            continue
        entity_type, source = ENTITY_TYPES[row.type_name], wanted[row.type_name].source
        pk, home = entity_type.pk, code_home(entity_type, source)
        key = fold(code_value(entity_type, source, row.code))
        own = made_from.get((row.type_name, fold(row.code)), set())
        # Until 2026-11-25 every import kept the code in cmdb_ci_sys_id: a
        # record from then, with no source_key, is found by it there.
        legacy = fold(row.code) if home == "source_key" else None
        held_by = sorted(str(r[pk]) for r in model.all_of(row.type_name)
                         if str(r[pk]) not in own
                         and (fold(r.get(home) or "") == key
                              or (legacy and not r.get("source_key")
                                  and fold(r.get("cmdb_ci_sys_id") or "") == legacy)))
        if held_by:
            merged.remove(row)
            known.append((row, held_by))
            conflicts.append("%s %s: %s is already %s in the model, so it is not made a second time" % (
                ENTITY_TYPES[row.type_name].label, row.entity_id, row.code, " and ".join(held_by)))

    index = _index(wanted, merged, model, known)

    # A row held back takes the rows that name it with it, so this runs
    # until nothing more is held; a chain is as long as the references are deep.
    held_ids: Set[str] = set()
    while True:
        out, reasons = _map_rows(wanted, merged, index, excluded, excluded | held_ids)
        newly = {r.entity_id for r in merged
                 if r.entity_id not in excluded and (r.type_name, r.entity_id) not in out} - held_ids
        if not newly:
            break
        held_ids |= newly

    held: List[str] = []
    for (type_name, field_name, text), labels in sorted(reasons.items()):
        held.append("%s %s: %s (%s)" % (
            ENTITY_TYPES[type_name].label, field_name, text, _rows_named(labels)))

    relations, unlinked = _relation_rows(wanted, merged, out, index, excluded | held_ids)
    held.extend(unlinked)

    result: Dict[str, List[dict]] = {}
    for (type_name, _entity_id), record in out.items():
        result.setdefault(type_name, []).append(record)
    origins = {k: v.file for k, v in wanted.items()}
    dated = sorted({"%s %s" % (ENTITY_TYPES[t].label, f) for t, records in result.items()
                    for record in records for f in record.get("_from_day") or ()})
    for records in result.values():
        for record in records:
            record.pop("_from_day", None)
    if dated:
        skipped.append("dates read as the quarter they fall in: %s" % ", ".join(dated))
    return Mapped(result, origins, skipped, held, conflicts, len(held_ids), relations)


def split_names(cell: str, separator: str = ";") -> List[str]:
    """A cell of names as the names, in order, each once."""
    out: List[str] = []
    for part in str(cell or "").split(separator or ";"):
        part = part.strip()
        if part and part not in out:
            out.append(part)
    return out


def last_part(name: str, path_separator: Optional[str]) -> str:
    """A display name's own part: `Sales / Order Management` is `Order
    Management` where the separator is ` / `."""
    if path_separator and path_separator in name:
        return name.split(path_separator)[-1].strip()
    return name.strip()


def _resolve(index, type_name: str, value: str, unavailable: Set[str],
             path_separator: Optional[str]) -> Tuple[Set[str], Set[str]]:
    """The ids a reference could mean, all and live, by the whole name and,
    when that finds nothing, by its last part."""
    ids = index.get(type_name, {}).get(fold(value), set())
    if not ids and path_separator and path_separator in value:
        ids = index.get(type_name, {}).get(fold(last_part(value, path_separator)), set())
    return ids, ids - unavailable


def _relation_rows(wanted, rows, out, index, unavailable):
    """The relation rows the `relations` columns of the records made say,
    and a line for each name that resolved to nothing."""
    found: Dict[str, List[dict]] = {}
    seen: Set[Tuple[str, Tuple[Tuple[str, str], ...]]] = set()
    reasons: Dict[Tuple[str, str, str], List[str]] = {}
    for row in rows:
        if (row.type_name, row.entity_id) not in out:
            continue
        type_map: TypeMap = wanted[row.type_name]
        for column, rule in (type_map.relations or {}).items():
            for name in split_names((row.links or {}).get(column, ""), type_map.separator):
                ids, live = _resolve(index, rule.other_type, name, unavailable, type_map.path_separator)
                target = ENTITY_TYPES[rule.other_type]
                if len(live) != 1:
                    if len(live) > 1:
                        text = "%r names more than one %s (%s)" % (name, target.label, ", ".join(sorted(live)))
                    elif ids:
                        text = "%r is a %s this import holds back" % (name, target.label)
                    else:
                        text = "%r is no %s in the model or in this import" % (name, target.label)
                    reasons.setdefault((row.type_name, column, text), []).extend(row.labels)
                    continue
                record = {rule.own_column: row.entity_id, rule.other_column: next(iter(live))}
                if rule.qualifier:
                    record[rule.qualifier[0]] = rule.qualifier[1]
                key = (rule.relation.name, tuple(sorted(record.items())))
                if key in seen:
                    continue
                seen.add(key)
                found.setdefault(rule.relation.name, []).append(record)
    for rows_of in found.values():
        rows_of.sort(key=lambda r: tuple(sorted(r.items())))
    lines = ["%s %s: %s, so that row of the relation is left out (%s)"
             % (ENTITY_TYPES[t].label, column, text, _rows_named(labels))
             for (t, column, text), labels in sorted(reasons.items())]
    return found, lines


def _index(wanted: Dict[str, TypeMap], rows: Sequence[_Row], model: Model,
           known: Sequence[Tuple[_Row, List[str]]] = ()) -> Dict[str, Dict[str, Set[str]]]:
    """Per kind of record, every key a reference may use -- id, name, an
    inventory code -- to the ids it could mean. A row the model already
    holds under another id is known by its name and code as that id."""
    index: Dict[str, Dict[str, Set[str]]] = {}

    def add(type_name: str, key: object, entity_id: str) -> None:
        if key in (None, ""):
            return
        index.setdefault(type_name, {}).setdefault(fold(key), set()).add(entity_id)

    for type_name, entity_type in ENTITY_TYPES.items():
        for record in model.all_of(type_name):
            entity_id = str(record[entity_type.pk])
            add(type_name, entity_id, entity_id)
            add(type_name, record.get("name"), entity_id)
            add(type_name, record.get("cmdb_ci_sys_id"), entity_id)
            # Any tool's code an earlier import kept: an export's rows name
            # each other by their codes, and the Sources page's Words step
            # finds a name by them too, so the two agree. Two tools' equal
            # codes name more than one record, and resolve to neither.
            code = str(record.get("source_key") or "").partition(":")[2]
            if code:
                add(type_name, code, entity_id)
    for row in rows:
        add(row.type_name, row.entity_id, row.entity_id)
        add(row.type_name, row.raw.get("name"), row.entity_id)
        add(row.type_name, row.code, row.entity_id)
    for row, ids in known:
        for entity_id in ids:
            add(row.type_name, row.raw.get("name"), entity_id)
            add(row.type_name, row.code, entity_id)
    return index


def _map_rows(wanted, rows, index, excluded, unavailable):
    """The rows not `excluded` as records, and the reasons for the rest. A
    reference to an id in `unavailable` -- in conflict, or held -- holds
    the row that makes it."""
    out: Dict[Tuple[str, str], dict] = {}
    reasons: Dict[Tuple[str, str, str], List[str]] = {}

    def hold(row: _Row, field_name: str, text: str) -> None:
        reasons.setdefault((row.type_name, field_name, text), []).extend(row.labels)

    for row in rows:
        if row.entity_id in excluded:
            continue
        type_map: TypeMap = wanted[row.type_name]
        entity_type = type_map.entity_type
        fields = field_map(entity_type)
        record: Dict[str, str] = {entity_type.pk: row.entity_id}
        held: Set[str] = set()
        if type_map.prefix is None and not ID_PATTERN.match(row.entity_id):
            hold(row, entity_type.pk, "%r is not an id in the model's form; give the type an id rule"
                 % row.entity_id)
            continue
        raw = dict(row.raw)
        home = code_home(entity_type, type_map.source)
        if row.code and home not in raw:
            # The inventory's own id: a sys_id where the reconcile reads it,
            # any other tool's under that tool's name, never taken for a CI.
            raw[home] = code_value(entity_type, type_map.source, row.code)
        for field_name in list(raw) + [f for f in type_map.defaults if f not in raw]:
            field = fields[field_name]
            theirs = raw.get(field_name, "")
            value = theirs
            table = type_map.values.get(field_name)
            mapped = bool(theirs) and table is not None and fold(theirs) in table
            if mapped:
                value = table[fold(theirs)]
            if not value:
                value = type_map.defaults.get(field_name, "")
            if not value:
                continue
            if field_name in QUARTER_FIELDS and quarter_of(value):
                value = quarter_of(value)
                record.setdefault("_from_day", []).append(field_name)  # type: ignore[arg-type]
            if field.enum:
                canonical = next((e for e in field.enum if fold(e) == fold(value)), None)
                if canonical is None:
                    hold(row, field_name, "%r is not %s, and the mapping does not say which it is"
                         % (value, _named_list(field.enum)))
                    held.add(field_name)
                    continue
                value = canonical
            elif field.ref:
                target = ENTITY_TYPES[field.ref]
                ids, live = _resolve(index, field.ref, value, unavailable, type_map.path_separator)
                if len(live) == 1:
                    value = next(iter(live))
                else:
                    if len(live) > 1:
                        text = "%r names more than one %s (%s)" % (value, target.label, ", ".join(sorted(live)))
                    elif ids:
                        text = "%r is a %s this import holds back" % (value, target.label)
                    else:
                        text = "%r is no %s in the model or in this import" % (value, target.label)
                    hold(row, field_name, text)
                    held.add(field_name)
                    continue
            record[field_name] = value
        for field in entity_type.fields:
            # A field already reported for its value is not reported empty too.
            if field.required and not record.get(field.name) and field.name not in held:
                hold(row, field.name, "empty, and the mapping gives no default")
                held.add(field.name)
        if not held:
            out[(row.type_name, row.entity_id)] = record
    return out, reasons
