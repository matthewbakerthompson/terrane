"""A report drawn as a grid: one kind of thing down the side, another across
the top, and in each cell what joins them.

The frameworks matrix is the case that asked for it: every capability domain
against every framework, in one view, so that where each framework lands can
be seen at once rather than in a landscape per framework. A cell carries two
things, kept apart because they answer different questions. The **mark** is a
link between the row and the column themselves, with its qualifier: Payments
is governed by PCI DSS. The **count** is how many things under the row are
linked to the column by another relation: eighteen of the capabilities inside
Payments are placed in BIAN. A row counts what sits under it by walking a
reference field up, so the domains need not repeat their children's links.

Declared on a report view under `style.matrix`:

    style:
      matrix:
        rows: {capability_level: L0}       # which of the view's things are rows
        group: architecture_domain         # rows are sectioned by this field
        columns: frameworks                # the entity type across the top
        roll_up: parent_capability_id      # what a row counts under it
        mark: capability_aligns_to_framework
        count: capability_references_framework
        column_coverage: outline           # the field naming each column's outline

A count says how much of the map a framework reaches; `column_coverage`
says how much of the framework the map reaches, which is the other half and
was the question the owner asked of the card issuer's map on 2026-11-20:
seventy-six of BIAN's 341 service domains have a capability placed in them,
seventeen of the CRI Profile's twenty-six categories. It is counted from the
counted relation's qualifiers, each read as a path in the column's outline
from `22_FRAMEWORKS/`.

Computed from the resolved graph alone, and the outlines of the estate it
was resolved against, so the app, the SVG drawing and the Markdown table are
the same grid.
"""

from __future__ import annotations

from typing import Dict, List, NamedTuple, Optional, Sequence, Tuple

from .outlines import OutlineError, coverage, load_outlines
from .palette import ORDINAL
from .schema import ENTITY_TYPES, RELATION_TYPES


class Column(NamedTuple):
    key: str
    label: str
    #: A second line under the name, from the column's `kind_field`.
    detail: str
    total: int
    #: How much of the column's outline something is placed in, "76 of 341
    #: service domains"; blank for a column with no outline.
    coverage: str = ""
    #: The outline it is counted against, "BIAN Service Landscape 14.0.0".
    outline: str = ""


class Row(NamedTuple):
    key: str
    label: str
    #: How many things sit under the row, for the reader to weigh a count by.
    size: int
    total: int


class Group(NamedTuple):
    name: str
    rows: Sequence[Row]


class Cell(NamedTuple):
    #: The qualifier on the link between the row and the column, or "".
    mark: str
    #: How many things under the row are linked to the column.
    count: int


class Matrix(NamedTuple):
    columns: Sequence[Column]
    groups: Sequence[Group]
    cells: Dict[Tuple[str, str], Cell]
    #: The relation kinds, for a legend: what a mark is and what is counted.
    mark: str
    count: str
    #: The grid's own words: its row head, total head, foot, count key and
    #: what its marks mean, said once here for the sheet, the app and the
    #: Markdown (`words_of`).
    words: Dict[str, str]

    def as_dict(self) -> dict:
        return {
            "columns": [c._asdict() for c in self.columns],
            "groups": [{"name": g.name, "rows": [r._asdict() for r in g.rows]} for g in self.groups],
            "cells": [{"row": r, "column": c, "mark": cell.mark, "count": cell.count}
                      for (r, c), cell in sorted(self.cells.items())],
            "mark": self.mark,
            "count": self.count,
            "words": dict(self.words),
            "marks": sorted({cell.mark for cell in self.cells.values() if cell.mark}),
        }


def spec_of(view) -> Optional[dict]:
    spec = (getattr(view, "style", None) or {}).get("matrix")
    return spec if isinstance(spec, dict) else None


def _wanted(record: dict, rows: dict) -> bool:
    for field, expected in (rows or {}).items():
        allowed = expected if isinstance(expected, (list, tuple)) else [expected]
        if str(record.get(field) or "") not in [str(v) for v in allowed]:
            return False
    return True


def _group_order(field: str, values: Sequence[str]) -> List[str]:
    order = list(ORDINAL.get(field, ()))
    for entity_type in ENTITY_TYPES.values():
        for spec in entity_type.fields:
            if spec.name == field and getattr(spec, "enum", None):
                order = order or list(spec.enum)
    known = [v for v in order if v in values]
    return known + sorted(v for v in values if v not in known)


def matrix_of(graph) -> Optional[Matrix]:
    """The grid a view's `style.matrix` asks for, or None when it asks for
    none."""
    spec = spec_of(graph.view)
    if spec is None:
        return None
    columns_type = str(spec.get("columns") or "")
    roll_up = str(spec.get("roll_up") or "")
    mark_kind = str(spec.get("mark") or "")
    count_kind = str(spec.get("count") or "")
    group_field = str(spec.get("group") or "")
    by_key = {node.key: node for node in graph.nodes}
    column_nodes = [n for n in graph.nodes if n.entity_type == columns_type]
    row_nodes = [n for n in graph.nodes if n.entity_type != columns_type and _wanted(n.record, spec.get("rows"))]
    row_keys = {n.key for n in row_nodes}

    def row_of(key: str) -> Optional[str]:
        """The row a thing counts toward: itself when it is one, else the
        first row up its chain of `roll_up`."""
        seen = set()
        while key and key not in seen:
            if key in row_keys:
                return key
            seen.add(key)
            node = by_key.get(key)
            key = str(node.record.get(roll_up) or "") if node is not None and roll_up else ""
        return None

    marks: Dict[Tuple[str, str], str] = {}
    counted: Dict[Tuple[str, str], set] = {}
    column_keys = {n.key for n in column_nodes}
    for edge in graph.edges:
        a, b = edge.source, edge.target
        if b in row_keys and a in column_keys:
            a, b = b, a
        if a in column_keys and b not in column_keys:
            a, b = b, a
        if b not in column_keys:
            continue
        if str(edge.kind) == mark_kind and a in row_keys:
            marks[(a, b)] = str(edge.label or "")
        elif str(edge.kind) == count_kind:
            row = row_of(a)
            if row is not None:
                counted.setdefault((row, b), set()).add(a)

    cells: Dict[Tuple[str, str], Cell] = {}
    for key in set(marks) | set(counted):
        cells[key] = Cell(marks.get(key, ""), len(counted.get(key, ())))
    size: Dict[str, int] = {}
    for node in graph.nodes:
        row = row_of(node.key) if node.key not in row_keys else None
        if row is not None:
            size[row] = size.get(row, 0) + 1

    def column_total(key: str) -> int:
        return sum(cell.count for (r, c), cell in cells.items() if c == key)

    kind_field = str(spec.get("column_detail") or "")
    outline_field = str(spec.get("column_coverage") or "")
    outlines = {}
    paths: Dict[str, List[str]] = {}
    model = getattr(graph, "model", None)
    if outline_field and model is not None and count_kind in RELATION_TYPES:
        try:
            outlines = load_outlines(model.root)
        except OutlineError:
            # validate says why; the grid is still worth drawing without it.
            outlines = {}
        # Every placement, not the edges: the graph keeps one edge per
        # capability and framework, and a capability in two of BIAN's
        # service domains covers both. Only what the view drew is counted.
        relation = RELATION_TYPES[count_kind]
        drawn = {n.key for n in graph.nodes}
        for row in model.relation_rows(count_kind):
            left, right = str(row.get(relation.left_column) or ""), str(row.get(relation.right_column) or "")
            if left in drawn and right in column_keys and relation.qualifier:
                paths.setdefault(right, []).append(str(row.get(relation.qualifier) or ""))

    def covered(node) -> Tuple[str, str]:
        outline = outlines.get(str(node.record.get(outline_field) or "").strip()) if outline_field else None
        if outline is None:
            return "", ""
        return coverage(outline, paths.get(node.key, [])).phrase, outline.title

    columns = [Column(n.key, n.label, str(n.record.get(kind_field) or "") if kind_field else "", column_total(n.key),
                      *covered(n))
               for n in column_nodes]
    # The most used first, then the ones only committed to, by name: the
    # left of the grid is where the estate's vocabulary actually comes from.
    columns.sort(key=lambda c: (-c.total, -sum(1 for (r, k) in cells if k == c.key), c.label.lower()))

    grouped: Dict[str, List[Row]] = {}
    for node in row_nodes:
        value = node.record.get(group_field) if group_field else None
        # `or ""` read a rating of 0 as no rating at all.
        name = "" if value in (None, "") else str(value)
        total = sum(cell.count for (r, c), cell in cells.items() if r == node.key)
        grouped.setdefault(name, []).append(Row(node.key, node.label, size.get(node.key, 0), total))
    groups = [Group(name, sorted(grouped[name], key=lambda r: r.label.lower()))
              for name in _group_order(group_field, list(grouped))]
    return Matrix(columns, groups, cells, mark_kind, count_kind,
                  words_of(columns_type, row_nodes[0].entity_type if row_nodes else ""))


def words_of(columns_type: str, row_type: str) -> Dict[str, str]:
    """What a grid's heads, foot and key say. The frameworks report's words
    are about capabilities placed in frameworks; another grid had them too,
    hard-coded in the renderer (the review of 2026-11-30), so a grid of
    anything else says plain totals."""
    if columns_type == "frameworks" and row_type == "capabilities":
        return {
            "rows": "Capability domain (capabilities)",
            "total": "Placements",
            "total_why": "A capability counts once per framework it is placed in, so this can pass the "
                         "domain's size",
            # A column's total is a set of capabilities, each rolled up to
            # one row, so it counts capabilities, not placements; only the
            # row total counts a capability once per framework.
            "foot": "Capabilities placed",
            # The head counts what the rows and columns are: "29 rows · 11
            # columns" was the tool's words, as "29 groups" was the map's.
            "facts": ("domain", "framework"),
            "reach": "Framework covered",
            # Under a framework whose outline is not held here (PCI DSS,
            # BIZBOK): the blank had read as nothing reached (the audit of
            # 2026-11-30), and "No outline held" was the method's word.
            "no_outline": "Not counted",
            "no_outline_why": "Not counted is a framework whose structure is not recorded here, so how much of it "
                              "the map reaches can't be counted.",
            "count": "capabilities placed in it",
            "key": "A word is how firmly the domain follows the framework (%(mark)s). A number is how many "
                   "capabilities under the domain are placed in it (%(count)s).",
            "explain": "A ring is the domain's stated stance toward the framework; a number is how many of its "
                       "capabilities are placed in the framework's own structure, so either can stand without "
                       "the other. Beside a domain's name, how many capabilities it has. Placements count a "
                       "capability once per framework it is placed in, so they can pass the domain's size.",
        }
    label = ENTITY_TYPES[row_type].label if row_type in ENTITY_TYPES else ""
    return {"rows": label[:1].upper() + label[1:], "total": "Total", "total_why": "", "foot": "Total in each",
            "reach": "Covered", "no_outline": "", "no_outline_why": "", "facts": ("row", "column"),
            "count": "counted in it", "explain": "",
            "key": "A word is the row's mark against the column (%(mark)s). A number is how many are counted "
                   "(%(count)s)."}


#: How a mark reads in a key, strongest first. A mark the model holds that is
#: not here reads as itself, after these.
MARK_ORDER = ("Governed by", "Aligned to", "Informed by")


def mark_rank(mark: str) -> int:
    return MARK_ORDER.index(mark) if mark in MARK_ORDER else len(MARK_ORDER)
