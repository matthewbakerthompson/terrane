"""Framework outlines: a framework's own structure, read from `22_FRAMEWORKS/`.

A capability is placed in a framework by a path in the framework's terms,
"Operations and Execution > Cards > Card Authorization / Fraud Check" or
"Protect > Data Security (PR.DS) > PR.DS-01", held in the `ref` of a
`capability_references_framework` row. Until 2026-11-24 nothing held the
framework itself, so a path could name a service domain BIAN does not have
and nothing could say how much of BIAN the map reaches. An outline is that
structure: a tree of nodes, each with an identifier, a name or both, and a
framework record names the one it is read against in `outline`.

Outlines are a library layer, read like the others: the shipped ones first,
then an organization's own, and a newer release is a new `outline_id` an
estate moves to by changing one field.

A path is read loosely on purpose. Its elements are compared without case,
spaces or punctuation, so "Productand Service Planning" (how BIAN's API files
spell a qualifier) finds "Product and Service Planning", and an element may
be a node's identifier, its name, or both in either order. Levels may be
skipped: "PR.DS-01" alone and "Protect > PR.DS-01" both find the statement,
since a capability placed before categories were written into CRI paths is
not wrong. What a path may not do is name an ancestor the node does not
have: "Detect > PR.DS-01" is wrong, and the check says where it sits.
"""

from __future__ import annotations

import re
from pathlib import Path
from typing import Dict, FrozenSet, Iterable, List, NamedTuple, Optional, Sequence, Tuple

from .library import LibraryError, library_roots, load_layer
from .style import americanize

#: The layer folder.
OUTLINES_DIR = "22_FRAMEWORKS"

#: The field on a framework record that names its outline.
OUTLINE_FIELD = "outline"

#: Between the levels of a placement's path, and below a BIAN service domain.
_SEPARATORS = re.compile(r"\s+>\s+|\s+/\s+")


class OutlineError(ValueError):
    """An outline file is malformed."""


def norm(text: str) -> str:
    """What a path element is compared by: letters and digits, lowercased,
    in American spelling. The outlines are written in it, as the importer
    writes the business layer, so a service domain BIAN spells the British
    way is found by a placement in either spelling."""
    return re.sub(r"[^a-z0-9]", "", americanize(str(text or "")).lower())


def split_path(ref: str) -> List[str]:
    """A placement's elements, outermost first."""
    return [part.strip() for part in _SEPARATORS.split(str(ref or "").strip()) if part.strip()]


class OutlineNode:
    """One node of an outline. A service operation of BIAN's is a node too,
    of kind `operation`, so a path that ends on one is read like any other."""

    __slots__ = ("id", "name", "description", "control_record", "depth", "parent", "children", "kind")

    def __init__(self, id: str, name: str, depth: int, parent: Optional["OutlineNode"],
                 description: str = "", control_record: str = "", kind: str = "node") -> None:
        self.id = id
        self.name = name
        self.description = description
        self.control_record = control_record
        self.depth = depth
        self.parent = parent
        self.children: List["OutlineNode"] = []
        self.kind = kind

    @property
    def label(self) -> str:
        """How the node is shown: its name, and its identifier after it when
        it has both, as NIST writes a category: "Data Security (PR.DS)"."""
        if self.id and self.name:
            return "%s (%s)" % (self.name, self.id)
        return self.name or self.id

    def keys(self) -> Tuple[str, ...]:
        found = [norm(self.id), norm(self.name), norm(self.id + self.name), norm(self.name + self.id)]
        return tuple(dict.fromkeys(k for k in found if k))

    def ancestors(self) -> List["OutlineNode"]:
        """Root first, the node itself not among them."""
        chain: List[OutlineNode] = []
        node = self.parent
        while node is not None:
            chain.append(node)
            node = node.parent
        return chain[::-1]

    def path(self) -> str:
        return " > ".join(n.label for n in self.ancestors() + [self])

    def __repr__(self) -> str:
        return "OutlineNode(%r)" % self.path()


class Outline(NamedTuple):
    outline_id: str
    name: str
    version: str
    publisher: str
    url: str
    terms: str
    #: The list is the publisher's own, fetched whole, so a placement it
    #: lacks is wrong. A names-only list typed from a table of contents is
    #: not checked: a placement it lacks is counted as placed nowhere.
    checked: bool
    #: What each depth is called, outermost first.
    levels: Tuple[str, ...]
    #: The level coverage is counted at: the one a capability answers to.
    counted: str
    roots: Tuple[OutlineNode, ...]
    source_file: Optional[Path] = None
    library: str = ""
    replaced: str = ""
    #: The identifiers are hierarchical numbers, as APQC's are: 9.2 is under
    #: 9.0 whether the outline lists 9.2 or not, so a placement deeper than
    #: the outline goes is read as under the node its number falls in.
    numbered: bool = False
    #: How a node at each depth is written in a path and on a landscape,
    #: "{name} ({id})" or "{id} {name}"; a depth with none takes the name
    #: and the identifier as NIST writes a category, and a node lacking a
    #: field the form names is written by what it has.
    written: Tuple[str, ...] = ()

    @property
    def title(self) -> str:
        """The name with its release, said once: "COBIT 2019", not twice."""
        if not self.version or re.search(r"(^|\s)%s($|\s)" % re.escape(self.version), self.name):
            return self.name
        return "%s %s" % (self.name, self.version)

    @property
    def counted_depth(self) -> int:
        return self.levels.index(self.counted) + 1

    def walk(self) -> Iterable[OutlineNode]:
        stack = list(reversed(self.roots))
        while stack:
            node = stack.pop()
            yield node
            stack.extend(reversed(node.children))

    def written_label(self, node: OutlineNode) -> str:
        form = self.written[node.depth - 1] if node.depth - 1 < len(self.written) else ""
        if form and (node.id or "{id}" not in form) and (node.name or "{name}" not in form):
            return form.format(id=node.id, name=node.name)
        return node.label if not form else (node.name or node.id)

    def written_path(self, node: OutlineNode) -> str:
        """The node as a placement's path writes it, outermost first."""
        return " > ".join(self.written_label(n) for n in node.ancestors() + [node])

    def counted_nodes(self) -> List[OutlineNode]:
        """Every node at the counted level, in the outline's order."""
        return [n for n in self.walk() if n.depth == self.counted_depth and n.kind == "node"]

    def candidates(self, element: str) -> List[OutlineNode]:
        key = norm(element)
        return [n for n in _index(self).get(key, [])] if key else []

    def resolve(self, ref: str) -> Optional[OutlineNode]:
        """The node a placement's path names, or None."""
        elements = [norm(e) for e in split_path(ref)]
        elements = [e for e in elements if e]
        if not elements:
            return None
        for candidate in _index(self).get(elements[-1], []):
            if _under(candidate, elements[:-1]):
                return candidate
        return self._by_number(split_path(ref)) if self.numbered else None

    def _by_number(self, parts: List[str]) -> Optional[OutlineNode]:
        """A numbered outline's node for a placement below it: "9.2 Perform
        revenue accounting" falls in 9.0 when the outline stops at 9.0. A
        number the outline holds is not climbed: "6.0 Develop and Manage
        Human Capital" names APQC 7.4's 6.0, Manage Customer Service, by a
        name it does not have, and is wrong, not deeper."""
        found = re.match(r"\s*(\d+(?:\.\d+)+)\b", parts[-1]) if parts else None
        if found is None:
            return None
        number = found.group(1).split(".")
        ids = {norm(n.id): n for n in self.walk() if n.id and n.kind == "node"}
        if norm(".".join(number)) in ids:
            return None
        wanted = [norm(e) for e in parts[:-1] if norm(e)]
        for k in range(len(number) - 1, 0, -1):
            prefix = ".".join(number[:k])
            node = ids.get(norm(prefix)) or ids.get(norm(prefix + ".0"))
            if node is not None and _under(node, wanted, include_self=True):
                return node
        return None

    def counted_under(self, node: Optional[OutlineNode]) -> Optional[OutlineNode]:
        """The node at the counted level a placement counts toward: itself,
        or its ancestor there. None for a placement above that level."""
        if node is None or node.depth < self.counted_depth:
            return None
        while node is not None and node.depth > self.counted_depth:
            node = node.parent
        return node


def _under(node: OutlineNode, wanted: List[str], include_self: bool = False) -> bool:
    """Whether the elements a path names above its last are the node's
    ancestors, in order, skipping any."""
    chain = node.ancestors() + ([node] if include_self else [])
    for ancestor in chain:
        if wanted and wanted[0] in ancestor.keys():
            wanted = wanted[1:]
    return not wanted


_INDEXES: Dict[int, Tuple[tuple, Dict[str, List[OutlineNode]]]] = {}


def _index(outline: Outline) -> Dict[str, List[OutlineNode]]:
    """Every node by each of its keys, in the outline's order, built once.
    The entry holds the roots it was built from, so an id is never reused
    for another outline's while the entry stands."""
    entry = _INDEXES.get(id(outline.roots))
    if entry is None or entry[0] is not outline.roots:
        found: Dict[str, List[OutlineNode]] = {}
        for node in outline.walk():
            for k in node.keys():
                found.setdefault(k, []).append(node)
        entry = (outline.roots, found)
        _INDEXES[id(outline.roots)] = entry
    return entry[1]


def _text(data: dict, key: str) -> str:
    value = data.get(key)
    return "" if value is None else str(value).strip()


def parse_outline(data, source: Optional[Path] = None) -> Outline:
    if not isinstance(data, dict):
        raise OutlineError("%s: an outline is a mapping" % source)
    outline_id = _text(data, "outline_id")
    if not outline_id:
        raise OutlineError("%s: an outline needs an outline_id" % source)
    name = _text(data, "name")
    if not name:
        raise OutlineError("outline %s needs a name" % outline_id)
    levels = data.get("levels")
    if not isinstance(levels, list) or not levels or not all(str(l).strip() for l in levels):
        raise OutlineError("outline %s: levels is a list naming each depth, outermost first" % outline_id)
    levels_t = tuple(str(l).strip() for l in levels)
    counted = _text(data, "counted")
    if counted not in levels_t:
        raise OutlineError("outline %s: counted is %r, which is not one of its levels (%s)"
                           % (outline_id, counted, ", ".join(levels_t)))
    checked = data.get("checked", False)
    if not isinstance(checked, bool):
        raise OutlineError("outline %s: checked is true or false" % outline_id)
    numbered = data.get("numbered", False)
    if not isinstance(numbered, bool):
        raise OutlineError("outline %s: numbered is true or false" % outline_id)
    written = data.get("written") or []
    if not isinstance(written, list) or len(written) > len(levels_t):
        raise OutlineError("outline %s: written is a list of how each level is written, at most one per level"
                           % outline_id)
    for form in written:
        leftover = str(form).replace("{id}", "").replace("{name}", "")
        if "{" in leftover or "}" in leftover or ("{id}" not in str(form) and "{name}" not in str(form)):
            raise OutlineError("outline %s: written form %r names {id}, {name} or both, and nothing else"
                               % (outline_id, form))
    seen: Dict[str, str] = {}

    def build(items, depth: int, parent: Optional[OutlineNode]) -> List[OutlineNode]:
        if items is None:
            return []
        if not isinstance(items, list):
            raise OutlineError("outline %s: nodes is a list" % outline_id)
        if depth > len(levels_t):
            raise OutlineError("outline %s: a node at depth %d, below its last level (%s)"
                               % (outline_id, depth, levels_t[-1]))
        out: List[OutlineNode] = []
        for item in items:
            if not isinstance(item, dict):
                raise OutlineError("outline %s: a node is a mapping" % outline_id)
            node_id, node_name = _text(item, "id"), _text(item, "name")
            if not node_id and not node_name:
                raise OutlineError("outline %s: a node under %s has neither an id nor a name"
                                   % (outline_id, parent.path() if parent else "the top"))
            if node_id:
                if node_id in seen:
                    raise OutlineError("outline %s: id %s twice, under %s and %s"
                                       % (outline_id, node_id, seen[node_id], parent.path() if parent else "the top"))
                seen[node_id] = parent.path() if parent else "the top"
            node = OutlineNode(node_id, node_name, depth, parent, _text(item, "description"),
                               _text(item, "control_record"))
            node.children = build(item.get("nodes"), depth + 1, node)
            operations = item.get("operations") or []
            if not isinstance(operations, list):
                raise OutlineError("outline %s: operations of %s is a list" % (outline_id, node.path()))
            node.children += [OutlineNode("", str(op).strip(), depth + 1, node, kind="operation")
                              for op in operations if str(op).strip()]
            out.append(node)
        return out

    roots = tuple(build(data.get("nodes"), 1, None))
    if not roots:
        raise OutlineError("outline %s has no nodes" % outline_id)
    return Outline(
        outline_id=outline_id,
        name=name,
        version=_text(data, "version"),
        publisher=_text(data, "publisher"),
        url=_text(data, "url"),
        terms=_text(data, "terms"),
        checked=checked,
        levels=levels_t,
        counted=counted,
        roots=roots,
        source_file=source,
        numbered=numbered,
        written=tuple(str(form) for form in written),
    )


_LOADED: Dict[Tuple, Dict[str, Outline]] = {}


def _signature(root: Path) -> Tuple:
    """What the outlines of an estate are read from, with each file's time,
    so a second read in one process costs nothing until a file changes."""
    parts: List[Tuple[str, int]] = []
    for base in library_roots(root):
        folder = base.path / OUTLINES_DIR
        if folder.is_dir():
            for path in sorted(folder.rglob("*.y*ml")):
                parts.append((str(path), path.stat().st_mtime_ns))
    return (str(Path(root).resolve()), tuple(parts))


def load_outlines(root: Path) -> Dict[str, Outline]:
    """Every outline an estate can name, by id. An estate whose libraries
    hold none has none, and nothing that reads them minds."""
    try:
        key = _signature(Path(root))
    except LibraryError as exc:
        raise OutlineError(str(exc))
    found = _LOADED.get(key)
    if found is None:
        found = load_layer(Path(root), OUTLINES_DIR, parse_outline, lambda o: o.outline_id,
                           "framework outline", OutlineError)
        if len(_LOADED) > 8:
            _LOADED.clear()
        _LOADED[key] = found
    return found


class Coverage(NamedTuple):
    outline: Outline
    #: The nodes at the counted level with something placed at or below.
    placed: Sequence[OutlineNode]
    #: Every node at the counted level.
    total: int
    #: Placements the outline does not have, or that sit above the counted
    #: level, by path.
    elsewhere: Sequence[str]

    @property
    def phrase(self) -> str:
        """"113 of 341 service domains"."""
        return "%d of %d %s" % (len(self.placed), self.total, plural(self.outline.counted.lower()))


def plural(noun: str) -> str:
    if noun.endswith("y") and noun[-2:-1] not in "aeiou":
        return noun[:-1] + "ies"
    return noun if noun.endswith("s") else noun + "s"


#: The column a table of capabilities writes their frameworks in.
FRAMEWORKS_COLUMN = "frameworks"


def framework_cells(model) -> Dict[str, str]:
    """Each capability's frameworks as one cell, for a table a person reads:
    every placement as the framework's name and the place's own name
    (`ITIL 4: Incident Management`), then how the capability answers to a
    framework as a whole (`Aligned to BIAN`). Placements are relations, so
    the Model page's table and the workbook's capabilities sheet, which
    show a record's fields, showed no framework for any capability (the
    owner's question of 2026-11-25). Nothing reads the cell back: the
    relations are the model."""
    names = {str(f["framework_id"]): str(f.get("name") or f["framework_id"]) for f in model.all_of("frameworks")}
    placed: Dict[str, List[Tuple[str, str]]] = {}
    for row in model.relation_rows("capability_references_framework"):
        parts = split_path(row.get("ref") or "")
        name = names.get(str(row["framework_id"]), str(row["framework_id"]))
        placed.setdefault(str(row["capability_id"]), []).append(
            (name, "%s: %s" % (name, parts[-1]) if parts else name))
    aligned: Dict[str, List[Tuple[str, str]]] = {}
    for row in model.relation_rows("capability_aligns_to_framework"):
        name = names.get(str(row["framework_id"]), str(row["framework_id"]))
        aligned.setdefault(str(row["capability_id"]), []).append(
            (name, "%s %s" % (row.get("alignment") or "Aligned to", name)))
    out: Dict[str, str] = {}
    for capability_id in set(placed) | set(aligned):
        said = [text for _name, text in sorted(set(placed.get(capability_id, [])))]
        said += [text for _name, text in sorted(set(aligned.get(capability_id, [])))]
        out[capability_id] = "; ".join(said)
    return out


def place_name(outline: Optional[Outline], ref: str) -> str:
    """A placement said in a few words, as a tile shows it: the node at the
    level the framework is counted at, written as its outline writes it (a
    BIAN service domain, a CRI category, an ITIL practice), so a placement
    on a qualifier of BIAN's reads as its service domain and a tile is not
    one domain three times. A placement the outline cannot read, or none to
    read it with, is its path's last step before any qualifier."""
    if outline is not None:
        node = outline.counted_under(outline.resolve(ref))
        if node is not None:
            return outline.written_label(node)
    steps = re.split(r"\s+>\s+", str(ref or "").strip())
    return re.split(r"\s+/\s+", steps[-1])[0].strip() if steps else ""


def coverage(outline: Outline, refs: Iterable[str]) -> Coverage:
    placed: Dict[int, OutlineNode] = {}
    elsewhere: List[str] = []
    for ref in refs:
        node = outline.counted_under(outline.resolve(ref))
        if node is None:
            elsewhere.append(ref)
        else:
            placed[id(node)] = node
    order = {id(n): i for i, n in enumerate(outline.counted_nodes())}
    return Coverage(outline, sorted(placed.values(), key=lambda n: order.get(id(n), 0)),
                    len(order), sorted(set(elsewhere)))


def place_namer(model, spec):
    """How a placement at a relation's framework end is said: by the
    framework's outline where it has one, else by its path's last step. A
    tile's line under its name and a line's `{place}` text both say it so
    (the line had repeated BIAN's whole path, three times on one drawing:
    the audit of 2026-11-30)."""
    outlines: Dict[str, Optional[Outline]] = {}
    if "frameworks" in (spec.left, spec.right):
        try:
            found = load_outlines(model.root)
        except OutlineError:
            found = {}
        for record in model.all_of("frameworks"):
            outlines[str(record.get("framework_id") or "")] = outline_of(record, found)
    return lambda framework, where: place_name(outlines.get(framework), where)


def outline_of(framework: dict, outlines: Dict[str, Outline]) -> Optional[Outline]:
    """The outline a framework record names, when it names one there is."""
    return outlines.get(str(framework.get(OUTLINE_FIELD) or "").strip())


#: Where a landscape draws a capability whose placements its outline has no
#: node for: in a box of its own after the outline's, said plainly, rather
#: than in a box named for its path as if the framework had one.
OUTSIDE = "Not in the outline"


class Landscape(NamedTuple):
    """A framework's landscape as its outline lays it out."""

    #: Each capability's box, by its first placement the outline reads.
    homes: Dict[str, Tuple[str, ...]]
    #: Every box, outermost first, in the outline's order; the outline's
    #: nodes down to the depth drawn, whether anything is in them or not.
    groups: List[Tuple[str, ...]]
    #: The boxes with nothing placed in or under them.
    gaps: FrozenSet[Tuple[str, ...]]
    #: Above the counted level, how much of each box is reached: "3 of 6
    #: categories".
    covers: Dict[Tuple[str, ...], str]
    #: How much of the framework the drawn capabilities reach.
    coverage: str
    #: Why some boxes go by their code where the rest read a name.
    notes: Tuple[str, ...] = ()


def landscape(outline: Outline, placements: Dict[str, Sequence[str]], depth: int) -> Landscape:
    """The boxes a framework's landscape is drawn in, `depth` levels of the
    outline, and which capability goes in which. A capability is drawn at its
    first placement, alphabetically, that the outline reads; an operation of
    BIAN's at the service domain or qualifier it is on. Every placement
    counts toward coverage, as the frameworks grid counts it."""

    def written(node: OutlineNode) -> Tuple[str, ...]:
        chain = [n for n in node.ancestors() + [node] if n.kind == "node"][:depth]
        return tuple(outline.written_label(n) for n in chain)

    homes: Dict[str, Tuple[str, ...]] = {}
    every: List[str] = []
    for key, refs in placements.items():
        home = None
        for ref in sorted(refs):
            every.append(ref)
            node = outline.resolve(ref) if home is None else None
            if node is not None:
                home = node if node.kind == "node" else node.parent
        homes[key] = written(home) if home is not None else (OUTSIDE,)
    reached = {id(n) for n in coverage(outline, every).placed}
    occupied = {path[:d] for path in homes.values() for d in range(1, len(path) + 1)}
    counted = outline.counted_nodes()
    groups: List[Tuple[str, ...]] = []
    covers: Dict[Tuple[str, ...], str] = {}
    noun = plural(outline.counted.lower())
    for node in outline.walk():
        if node.kind != "node" or node.depth > depth:
            continue
        path = written(node)
        groups.append(path)
        if node.depth < outline.counted_depth:
            under = [c for c in counted if node in c.ancestors()]
            covers[path] = "%d of %d %s" % (sum(1 for c in under if id(c) in reached), len(under), noun)
    if (OUTSIDE,) in occupied:
        groups.append((OUTSIDE,))
    gaps = frozenset(path for path in groups if path not in occupied)
    return Landscape(homes, groups, gaps, covers, coverage(outline, every).phrase, _unnamed(outline, depth))


def _unnamed(outline: Outline, depth: int) -> Tuple[str, ...]:
    """A note for each box whose children, drawn, go by their code where
    their level reads a name: CRI's Extend categories, whose names are the
    Profile's own text and are not copied. Bare "EX.CN" beside "Data
    Security (PR.DS)" read as a fault, with nothing on the page to say why
    (the audit of 2026-11-30). Names are not invented for them: a label of
    ours there would read as the publisher's."""
    notes: List[str] = []
    for node in outline.walk():
        if node.kind != "node" or node.depth > depth or node.parent is None:
            continue
        form = outline.written[node.depth - 1] if node.depth - 1 < len(outline.written) else ""
        if "{name}" not in form or node.name:
            continue
        level = outline.levels[node.depth - 1] if node.depth - 1 < len(outline.levels) else "part"
        note = "%s's %s go by their codes: the %s names them in its own text, which is not copied here." % (
            outline.written_label(node.parent), plural(level.lower()), outline.name)
        if note not in notes:
            notes.append(note)
    return tuple(notes)
