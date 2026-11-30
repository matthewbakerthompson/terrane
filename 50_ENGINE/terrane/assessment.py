"""What the model already says about each capability, worked out, never written.

The business repository's method assesses a capability on separate axes and
draws a heat map of one at a time (BA-03 sections 4 and 6). Maturity is a
judgment its owner makes on evidence and is stored, as `maturity_level`; the
other axes are facts the model holds already, through the processes that
support a capability, the systems that realize it and the work packages that
change those systems. Writing them onto the record would be a second copy
nobody updates, so they are worked out here each time a view or a workbook
asks, for the whole table at once, the way `outlines.framework_cells` is.

Each dimension's words are closed and include the word for "nothing to read"
(Unmodeled, Not rated), so a capability always lands in a band and is never
drawn loose. The order is highest first, as `palette.ORDINAL` keeps it, and a
test holds the two equal.

A derived name can be colored by (`style.color_by`) and grouped by
(`group_by`); it cannot be filtered on (`where:`), which would work the whole
table out once per record. Nothing writes these values: a record never
carries them, so the writers, the workbook reader and regroup never see them.
"""

from __future__ import annotations

from typing import Callable, Dict, Iterable, List, NamedTuple, Sequence, Set

from .schema import maturity_of

#: BA-05 section 2.1's convention for "done by hand": a process whose only
#: system is this one is performed manually. The card issuer holds no such
#: system, so Manual never shows there; the word stays for an estate that does.
MANUAL_SYSTEM = "SYS-MANUAL"

#: A work package that has not finished: the statuses before Deprecated and
#: Retired, as the timeline treats them.
OPEN_STATUSES = ("Proposed", "Planned", "Active")

#: BA-03 section 4.3's rows. Its three ratings of importance, and the two the
#: schema also allows from other methods, read as the nearer of its rows: an
#: advantage is competed on, parity is matched rather than won.
IMPORTANCE_ROW = {
    "Differentiating": "Differentiating",
    "Advantage": "Differentiating",
    "Essential": "Essential",
    "Parity": "Essential",
    "Commodity": "Commodity",
}
#: The grid itself: (row, low maturity 0-2 or high 3-5) to the guidance.
GRID = {
    ("Differentiating", False): "Invest",
    ("Differentiating", True): "Protect",
    ("Essential", False): "Remediate",
    ("Essential", True): "Sustain",
    ("Commodity", False): "Buy or outsource",
    ("Commodity", True): "Rationalize",
}


class Dimension(NamedTuple):
    name: str
    #: How a legend and a column heading say it.
    label: str
    #: The words, highest first, ending with the word for nothing to read.
    words: Sequence[str]
    #: What it means, for a column's note and a view's description.
    gloss: str
    compute: Callable[[object], Dict[str, str]]


def _supporting(model) -> Dict[str, List[str]]:
    """Each capability's supporting processes, live ones only."""
    live = {str(p["process_id"]) for p in model.all_of("processes") if str(p.get("status") or "") != "Retired"}
    found: Dict[str, List[str]] = {}
    for row in model.relation_rows("process_supports_capability"):
        process, capability = str(row.get("process_id") or ""), str(row.get("capability_id") or "")
        if process in live and process not in found.setdefault(capability, []):
            found[capability].append(process)
    return found


def _realizing(model) -> Dict[str, Set[str]]:
    """Each capability's realizing systems, retired ones left out."""
    live = {str(s["system_id"]) for s in model.all_of("systems") if str(s.get("status") or "") != "Retired"}
    found: Dict[str, Set[str]] = {}
    for row in model.relation_rows("system_realizes_capability"):
        system, capability = str(row.get("system_id") or ""), str(row.get("capability_id") or "")
        if system in live:
            found.setdefault(capability, set()).add(system)
    return found


def _capability_ids(model) -> List[str]:
    return [str(c["capability_id"]) for c in model.all_of("capabilities")]


def _subtrees(model) -> Dict[str, List[str]]:
    """Each capability with the capabilities beneath it, itself first. A
    level-1 tile answers for the level-2 capabilities inside it: BA-05
    section 5.2 counts systems per L1, and a system that realizes only a
    child still realizes part of it. Read direct, Vulnerability Management
    showed two systems where four realize it and its children."""
    children: Dict[str, List[str]] = {}
    for record in model.all_of("capabilities"):
        parent = str(record.get("parent_capability_id") or "")
        if parent:
            children.setdefault(parent, []).append(str(record["capability_id"]))
    out: Dict[str, List[str]] = {}
    for capability in _capability_ids(model):
        found, todo = [], [capability]
        while todo:
            at = todo.pop()
            if at in found:
                continue
            found.append(at)
            todo.extend(children.get(at, []))
        out[capability] = found
    return out


def _rolled(direct: Dict[str, Iterable[str]], subtrees: Dict[str, List[str]]) -> Dict[str, Set[str]]:
    """A capability's own links and its descendants', together."""
    return {capability: {item for under in tree for item in direct.get(under, ())}
            for capability, tree in subtrees.items()}


def system_coverage(model) -> Dict[str, str]:
    """BA-05 section 2.1: whether the processes that support a capability
    name a system. Full when every one does, Partial when some do, Manual
    when the only system any names is the manual one, None when none names
    any, Unmodeled when no process supports it, which is a gap in the model
    and not in the technology. It says a system is present, not how well it
    serves: that is fit, which is assessed."""
    # A retired system covers nothing: a process left on switched-off
    # technology read Full while the same capability's duplication said None.
    live = {str(s["system_id"]) for s in model.all_of("systems") if str(s.get("status") or "") != "Retired"}
    systems: Dict[str, Set[str]] = {}
    for row in model.relation_rows("process_uses_system"):
        system = str(row.get("system_id") or "")
        if system in live or system == MANUAL_SYSTEM:
            systems.setdefault(str(row.get("process_id") or ""), set()).add(system)
    supporting = _rolled(_supporting(model), _subtrees(model))
    out: Dict[str, str] = {}
    for capability in _capability_ids(model):
        processes = sorted(supporting.get(capability, ()))
        if not processes:
            out[capability] = "Unmodeled"
            continue
        named = [p for p in processes if systems.get(p, set()) - {MANUAL_SYSTEM}]
        manual = [p for p in processes if systems.get(p) == {MANUAL_SYSTEM}]
        if len(named) == len(processes):
            out[capability] = "Full"
        elif named:
            out[capability] = "Partial"
        elif manual:
            out[capability] = "Manual"
        else:
            out[capability] = "None"
    return out


def process_risk(model) -> Dict[str, str]:
    """The highest risk level among the processes that support a capability:
    where exposure concentrates. Not rated when its processes carry no risk
    level, Unmodeled when none supports it."""
    rank = {"High": 0, "Medium": 1, "Low": 2}
    risk = {str(p["process_id"]): str(p.get("risk_level") or "") for p in model.all_of("processes")}
    supporting = _rolled(_supporting(model), _subtrees(model))
    out: Dict[str, str] = {}
    for capability in _capability_ids(model):
        processes = supporting.get(capability, ())
        if not processes:
            out[capability] = "Unmodeled"
            continue
        rated = sorted((risk.get(p, "") for p in processes if risk.get(p, "") in rank), key=rank.get)
        out[capability] = rated[0] if rated else "Not rated"
    return out


def duplication(model) -> Dict[str, str]:
    """How many systems realize a capability (BA-05 section 5.2): two or more
    is a candidate for duplication, unless the two serve different clients
    under contract, which the model does not say. A capability counts the
    systems that realize the capabilities beneath it too."""
    realizing = _rolled(_realizing(model), _subtrees(model))
    out: Dict[str, str] = {}
    for capability in _capability_ids(model):
        count = len(realizing.get(capability, ()))
        out[capability] = ("None", "One", "Two", "Three or more")[min(count, 3)]
    return out


def investment_packages(model) -> Dict[str, Set[str]]:
    """The open work packages that build or change a system realizing each
    capability, or one beneath it, by id: what `investment` counts, kept so a
    tile can name them (the audit of 2026-11-30: a reader saw "Two or more"
    and had to open each realizing system to learn which). A package that
    builds new systems reaches a capability only once those systems are said
    to realize it."""
    open_packages = {str(w["work_package_id"]) for w in model.all_of("work_packages")
                     if str(w.get("status") or "") in OPEN_STATUSES}
    packages_of: Dict[str, Set[str]] = {}
    for row in model.relation_rows("work_package_affects_system"):
        package = str(row.get("work_package_id") or "")
        if package in open_packages:
            packages_of.setdefault(str(row.get("system_id") or ""), set()).add(package)
    realizing = _rolled(_realizing(model), _subtrees(model))
    out: Dict[str, Set[str]] = {}
    for capability in _capability_ids(model):
        packages: Set[str] = set()
        for system in realizing.get(capability, ()):
            packages |= packages_of.get(system, set())
        out[capability] = packages
    return out


def investment(model) -> Dict[str, str]:
    """How many open work packages build or change a system that realizes a
    capability: where the money is going."""
    return {capability: "Two or more" if len(packages) >= 2 else ("One" if packages else "None")
            for capability, packages in investment_packages(model).items()}


def assessment(model) -> Dict[str, str]:
    """BA-03 section 4.3: strategic importance read against maturity, the two
    axes kept apart and placed on a grid rather than merged into one score.
    Not rated until both are: the map's maturity is its owners' to rate, and
    its importance is a straw man until leadership confirms it."""
    out: Dict[str, str] = {}
    for record in model.all_of("capabilities"):
        row = IMPORTANCE_ROW.get(str(record.get("strategic_importance") or ""))
        level = maturity_of(record.get("maturity_level"))
        out[str(record["capability_id"])] = "Not rated" if row is None or level is None else GRID[(row, level >= 3)]
    return out


def maturity_band(model) -> Dict[str, str]:
    """The grid's maturity axis, BA-03 section 4.3's split: Low for a rating
    of 0 to 2, High for 3 to 5, Not rated until its owner rates it. Drawn as
    the grid's columns beside importance's rows, so a capability is seen on
    both axes and the advice is each cell's, not a merged score. Blank
    until its owner rates it: an unrated capability sits in its importance
    band below the cells, many to a row, where a cell of its own listed 115
    one under another and drew a page nine thousand pixels tall."""
    out: Dict[str, str] = {}
    for record in model.all_of("capabilities"):
        level = maturity_of(record.get("maturity_level"))
        out[str(record["capability_id"])] = "" if level is None else BANDS[level >= 3]
    return out


#: The maturity axis's words, low then high.
BANDS = {False: "Low maturity (0-2)", True: "High maturity (3-5)"}
#: The grid's row for a capability whose importance nobody has recorded.
NOT_SET = "Importance not set"


def importance_row(model) -> Dict[str, str]:
    """The grid's importance axis: the row BA-03 section 4.3 reads a
    capability's strategic importance as, Advantage as Differentiating and
    Parity as Essential, and a word for none. Grouped on the stored word,
    the grid drew Thurman Health's and Halbrook's Advantage and Parity as
    bands of their own after the grid, with no cells, and a capability with
    no importance under a band named for its maturity (the review of
    2026-11-30)."""
    return {str(record["capability_id"]): IMPORTANCE_ROW.get(str(record.get("strategic_importance") or ""), NOT_SET)
            for record in model.all_of("capabilities")}


def grid_word(importance: str, band: str) -> str:
    """The advice of one cell of the grid, or why a cell gives none."""
    row = IMPORTANCE_ROW.get(str(importance or ""))
    if band == "Not rated":
        return "Rate its maturity to place it"
    high = {BANDS[False]: False, BANDS[True]: True}.get(band)
    if row is None or high is None:
        return ""
    return GRID[(row, high)]


DIMENSIONS: Dict[str, Dimension] = {d.name: d for d in (
    Dimension("system_coverage", "System coverage",
              ("Full", "Partial", "Manual", "None", "Unmodeled"),
              "whether the processes that support it name a system (BA-05 2.1)", system_coverage),
    Dimension("process_risk", "Process risk",
              ("High", "Medium", "Low", "Not rated", "Unmodeled"),
              "the highest risk level of the processes that support it", process_risk),
    Dimension("duplication", "Systems realizing it",
              ("Three or more", "Two", "One", "None"),
              "how many systems realize it (BA-05 5.2)", duplication),
    Dimension("investment", "Open work packages",
              ("Two or more", "One", "None"),
              "open work packages changing a system that realizes it", investment),
    Dimension("assessment", "Importance against maturity",
              ("Invest", "Protect", "Remediate", "Sustain", "Buy or outsource", "Rationalize", "Not rated"),
              "strategic importance read against maturity (BA-03 4.3)", assessment),
    Dimension("importance_row", "Importance, as the grid's row",
              ("Differentiating", "Essential", "Commodity", "Importance not set"),
              "strategic importance as the grid's row, Advantage read as Differentiating and Parity as Essential",
              importance_row),
    Dimension("maturity_band", "Maturity, low or high",
              ("High maturity (3-5)", "Low maturity (0-2)", ""),
              "maturity read as the grid reads it, low for 0 to 2 and high for 3 to 5", maturity_band),
)}

#: The dimensions as a workbook's and the Model page's read-only columns, in
#: this order after Frameworks; a workbook reader drops them coming back.
COLUMNS = tuple(DIMENSIONS)

#: The grid's guidance in its reading order, for the bands of a view that
#: groups by it. Not an ordered scale: BA-03 keeps the two axes apart, and a
#: ramp from Invest to Rationalize would rank six pieces of advice as one
#: score, with Rationalize, "the one worth staring at", palest of all.
CATEGORICAL = ("assessment", "importance_row", "maturity_band")

#: The word each dimension uses for "nothing to read here".
EMPTY_WORDS = {name: d.words[-1] for name, d in DIMENSIONS.items() if d.words[-1] in ("Unmodeled", "Not rated")}


def is_derived(name) -> bool:
    return name in DIMENSIONS


def tables(model, names: Sequence[str]) -> Dict[str, Dict[str, str]]:
    """The derived dimensions among `names`, each worked out for every capability."""
    return {name: DIMENSIONS[name].compute(model) for name in dict.fromkeys(names) if name in DIMENSIONS}


def cells(model) -> Dict[str, Dict[str, str]]:
    """Every capability's derived values, by capability and dimension: the
    read-only columns of a workbook and of the Model page's table."""
    worked = tables(model, list(DIMENSIONS))
    return {capability: {name: worked[name].get(capability, "") for name in DIMENSIONS}
            for capability in _capability_ids(model)}
