"""A capability's business domain and its places in the frameworks, laid out
for a table a person reads (AAC-10, AAC-12).

On 2026-11-30 the owner exported the sample's capabilities and found
neither the BIAN roll-up nor the company's mapping in the file. Both were in
the model: the business domain is inherited from the parent where a
capability names none, and a placement in BIAN is a path, but the workbook
wrote a capability's own fields and its placements as one cell, so 224 of
266 rows had no business domain and BIAN read "BIAN: Customer Offer" with
nothing above it. These are the columns and sheets that say it:

- `domain_cells`: each capability's business domain, its own or its
  parent's, and the capability it comes from when inherited.
- `lens_cells`: for each framework a view opens its map on (`style.lens`),
  the levels of each capability's placements down to the level the
  framework is counted at: BIAN's business area, business domain and
  service domain, aligned across a capability's several placements.
- `framework_sheet`: one framework's own shape as rows, in the outline's
  order, every node at the counted level listed once per capability placed
  in it and once alone when nothing is, so the gaps show; what is placed
  below the counted level (a BIAN behavior qualifier, a CRI subcategory)
  in the columns after, and each row's capability with its map domain and
  its business domain.

Everything here is read-only. The workbook's reader drops it: a column
named with a dot whose first part is no field (`bian.service_domain`), and
`company_domain_from` by name (`excel_import`); and a `company_domain` cell
that says what the capability already inherits is no correction (`join`).
"""

from __future__ import annotations

import re
from typing import Dict, List, NamedTuple, Optional, Sequence, Tuple

from .outlines import Outline, OutlineError, load_outlines, outline_of, split_path

#: The read-only column beside `company_domain` naming where an inherited
#: business domain comes from.
DOMAIN_FROM = "company_domain_from"
#: What a level of the framework sheet says where nothing is placed.
NOTHING = "Nothing placed"
#: The section after the outline's own rows, for a placement it cannot read.
OUTSIDE = "Not in the outline"


def domain_cells(model) -> Dict[str, Tuple[str, str]]:
    """Each capability's business domain and, when it is inherited, the name
    of the capability it comes from; ("", "") where it has none."""
    from .rollup import inherited

    out: Dict[str, Tuple[str, str]] = {}
    for record in model.all_of("capabilities"):
        value, source = inherited(model, "capabilities", record, "company_domain")
        named = ""
        if source:
            found = model.get("capabilities", source)
            named = str((found or {}).get("name") or source)
        out[str(record.get("capability_id") or "")] = (value, named)
    return out


def _outlines(model) -> Dict[str, Outline]:
    try:
        found = load_outlines(model.root)
    except OutlineError:
        return {}
    out: Dict[str, Outline] = {}
    for record in model.all_of("frameworks"):
        outline = outline_of(record, found)
        if outline is not None:
            out[str(record.get("framework_id") or "")] = outline
    return out


def lens_frameworks(model, views: Optional[Sequence] = None) -> List[str]:
    """The frameworks the estate's views open a map on (`style.lens`), in
    the order the views name them, each once, and only those with an
    outline to read a placement's levels from."""
    if views is None:
        from .estate import views_of
        try:
            views = views_of(model.root)
        except Exception:  # an estate whose views do not load still exports
            views = []
    outlines = _outlines(model)
    out: List[str] = []
    for view in views:
        lens = str((getattr(view, "style", None) or {}).get("lens") or "").strip()
        if lens and lens in outlines and lens not in out:
            out.append(lens)
    return out


def slug(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "_", str(text or "").lower()).strip("_")


def short_name(record: dict) -> str:
    """A framework's name short enough for a sheet tab: its id without the
    `FW-` and its version, "BIAN 14", unless the id says the version."""
    base = re.sub(r"^FW-", "", str(record.get("framework_id") or ""))
    version = str(record.get("version") or "").strip()
    name = str(record.get("name") or "")
    if version and re.search(r"(^|\s)%s($|\s)" % re.escape(version), name) and len(name) <= 20:
        return name
    return ("%s %s" % (base, version)).strip()


class _Place(NamedTuple):
    """One placement read against the outline: the labels from the top down
    to the counted level, those below it, and the counted node."""
    above: Tuple[str, ...]
    below: Tuple[str, ...]
    counted: object


def _read(outline: Outline, ref: str) -> Optional[_Place]:
    node = outline.resolve(ref)
    counted = outline.counted_under(node)
    if node is None or counted is None:
        return None
    chain = [n for n in node.ancestors() + [node]]
    top = [outline.written_label(n) for n in chain if n.depth <= outline.counted_depth and n.kind == "node"]
    below = [outline.written_label(n) if n.kind == "node" else n.name for n in chain
             if n.depth > outline.counted_depth]
    return _Place(tuple(top), tuple(below), counted)


def lens_cells(model, frameworks: Sequence[str]) -> Tuple[List[str], Dict[str, Dict[str, str]]]:
    """The read-only columns for the frameworks given and each capability's
    cells in them: `bian.business_area`, `bian.business_domain`,
    `bian.service_domain`, the levels down to the counted one, each
    placement's in the same position in every column, joined with "; "."""
    outlines = _outlines(model)
    names = {str(f.get("framework_id")): f for f in model.all_of("frameworks")}
    columns: List[str] = []
    cells: Dict[str, Dict[str, str]] = {}
    for framework_id in frameworks:
        outline = outlines.get(framework_id)
        if outline is None:
            continue
        prefix = slug(re.sub(r"^FW-", "", framework_id)) or slug(names.get(framework_id, {}).get("name"))
        levels = ["%s.%s" % (prefix, slug(level)) for level in outline.levels[:outline.counted_depth]]
        columns.extend(levels)
        placed: Dict[str, List[Tuple[str, ...]]] = {}
        for row in model.relation_rows("capability_references_framework"):
            if str(row.get("framework_id")) != framework_id:
                continue
            capability = str(row.get("capability_id") or "")
            place = _read(outline, str(row.get("ref") or ""))
            # A path the outline cannot read is said as written, down to the
            # levels there are, rather than dropped.
            path = place.above if place is not None else tuple(split_path(str(row.get("ref") or "")))
            path = tuple(path[:len(levels)]) + ("",) * (len(levels) - len(path[:len(levels)]))
            listed = placed.setdefault(capability, [])
            if path not in listed:
                listed.append(path)
        for capability, paths in placed.items():
            mine = cells.setdefault(capability, {})
            for i, column in enumerate(levels):
                said = [p[i] for p in paths]
                # Once where every placement shares the level ("Sales and
                # Service"), each in its place where they differ, so a
                # column still lines up with the one beside it.
                mine[column] = said[0] if len(set(said)) == 1 else "; ".join(said)
    return columns, cells


def _map_domain(model, record: dict) -> str:
    """The capability at the top of a capability's own branch of the map."""
    seen = set()
    current = record
    while current.get("parent_capability_id") and str(current["parent_capability_id"]) not in seen:
        seen.add(str(current["parent_capability_id"]))
        parent = model.get("capabilities", str(current["parent_capability_id"]))
        if parent is None:
            break
        current = parent
    return str(current.get("name") or current.get("capability_id") or "")


class FrameworkSheet(NamedTuple):
    name: str
    rows: List[List[str]]
    #: The rows (1-based, the header being 1) that say nothing is placed.
    gaps: List[int]
    #: How many leading columns are the framework's own levels down to the
    #: counted one, frozen on the sheet.
    frozen: int
    #: The total levels of the outline, the first columns of every row.
    levels: int


def framework_sheet(model, framework_id: str) -> Optional[FrameworkSheet]:
    """One framework as rows in its own order, every node at the counted
    level once per capability placed in it and once alone when none is;
    None when the framework has no outline or nothing placed in it."""
    outline = _outlines(model).get(framework_id)
    record = model.get("frameworks", framework_id)
    if outline is None or record is None:
        return None
    rows_of = [r for r in model.relation_rows("capability_references_framework")
               if str(r.get("framework_id")) == framework_id]
    if not rows_of:
        return None
    domains = domain_cells(model)
    width = len(outline.levels)
    # "Company domain", not "Business domain": BIAN's own second level is
    # headed Business domain on the same sheet, and the two are unrelated.
    header = list(outline.levels) + ["Capability ID", "Capability", "Level", "Map domain", "Company domain"]
    by_counted: Dict[int, List[Tuple[Tuple[str, ...], str]]] = {}
    outside: List[Tuple[str, str]] = []
    for row in rows_of:
        capability = str(row.get("capability_id") or "")
        ref = str(row.get("ref") or "")
        place = _read(outline, ref)
        if place is None:
            outside.append((ref, capability))
            continue
        by_counted.setdefault(id(place.counted), []).append((place.below, capability))

    def capability_cells(capability: str) -> List[str]:
        found = model.get("capabilities", capability) or {}
        return [capability, str(found.get("name") or capability), str(found.get("capability_level") or ""),
                _map_domain(model, found) if found else "", domains.get(capability, ("", ""))[0]]

    rows: List[List[str]] = [header]
    gaps: List[int] = []
    for node in outline.counted_nodes():
        top = [outline.written_label(n) for n in node.ancestors() + [node] if n.kind == "node"]
        placed = sorted(set(by_counted.get(id(node), [])), key=lambda pair: (pair[0], pair[1]))
        if not placed:
            rows.append(top + [""] * (width - len(top)) + ["", NOTHING, "", "", ""])
            gaps.append(len(rows))
            continue
        for below, capability in placed:
            levels = top + list(below)
            rows.append(levels[:width] + [""] * (width - len(levels[:width])) + capability_cells(capability))
    for ref, capability in sorted(set(outside)):
        rows.append(["%s: %s" % (OUTSIDE, ref)] + [""] * (width - 1) + capability_cells(capability))
    return FrameworkSheet(short_name(record), rows, gaps, outline.counted_depth, width)


def framework_sheets(model, views: Optional[Sequence] = None) -> List[FrameworkSheet]:
    """A sheet for every framework with an outline and something placed in
    it, the ones a map opens on first."""
    first = lens_frameworks(model, views)
    rest = sorted(f for f in _outlines(model) if f not in first)
    out = []
    for framework_id in first + rest:
        sheet = framework_sheet(model, framework_id)
        if sheet is not None:
            out.append(sheet)
    return out
