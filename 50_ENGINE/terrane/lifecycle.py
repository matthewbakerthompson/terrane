"""When a record is: the quarters a timeline places it by.

Roadmaps and work packages carry `start_date` and `end_date`. A system carries
its lifecycle instead, five quarters under the names LeanIX gives its phases:
planned, phasing in, live, phasing out, end of life. On a timeline a system's
bar runs from the first it records of phase-in, live, planned and phase-out
to the first of end of life, phase-out and live. With both ends recorded
that is its whole life; with only the leaving recorded it is the departure,
phase-out to end of life; with only the arriving, the arrival, phase-in to
go-live. A migration is read off the overlap: the old ERP's departure beside
the new one's arrival.

Recording a go-live from twenty years ago is not required to be drawn, and
would be unkind: a grid of quarters from 2004 is a picture of 2004. A system
with nothing that makes a beginning and an end is listed under the timeline
as undated, the way a system a work package reaches is.

A lifecycle places a system only on a timeline that includes systems by
name. The Roadmap reaches the systems its work packages build and lists them
under each bar; had their lifecycles made them bars of their own, the
systems would have left the packages that deliver them for a section of
their own, and the picture would no longer say which work lands what.

The app's timeline, the committed SVG and the Mermaid gantt all read
`placed`, which is what keeps the three from placing a system differently.
"""

from __future__ import annotations

import re
from typing import FrozenSet, Mapping, Tuple

#: A planning quarter, the only date shape the model uses. Written this way it
#: also sorts, so comparing two is sound rather than lucky.
QUARTER = re.compile(r"^\d{4}-Q[1-4]$")

#: A system's lifecycle in the order its phases come.
LIFECYCLE_FIELDS = (
    "lifecycle_plan",
    "lifecycle_phase_in",
    "lifecycle_active",
    "lifecycle_phase_out",
    "lifecycle_end_of_life",
)

#: Where a system's bar starts and ends, first recorded wins.
_STARTS = ("lifecycle_phase_in", "lifecycle_active", "lifecycle_plan", "lifecycle_phase_out")
_ENDS = ("lifecycle_end_of_life", "lifecycle_phase_out", "lifecycle_active")


def _first(record: Mapping[str, object], names: Tuple[str, ...]) -> str:
    for name in names:
        value = str(record.get(name) or "")
        if QUARTER.match(value):
            return value
    return ""


def span(record: Mapping[str, object], by_lifecycle: bool = True) -> Tuple[str, str]:
    """The record's first and last quarter, or blanks.

    A record with `start_date` or `end_date` is placed by those, whatever
    its type, and they are passed on as written: the timeline skips what is
    not a quarter and the validator names it (`change.quarter`), as before
    systems had a lifecycle. Anything else is placed by its lifecycle, where
    only a quarter is taken."""
    start, end = str(record.get("start_date") or ""), str(record.get("end_date") or "")
    if start or end or not by_lifecycle:
        return (start, end)
    start, end = _first(record, _STARTS), _first(record, _ENDS)
    # Out of order is `lifecycle.order` to report; a bar drawn backwards
    # would be a second, louder way of saying it wrongly.
    if not start or not end or end < start:
        return ("", "")
    return (start, end)


def included_types(view) -> FrozenSet[str]:
    """The types a view includes by name, as opposed to reaching by expand."""
    include = (getattr(view, "scope", None) or {}).get("include") or []
    return frozenset(str(item.get("type")) for item in include if isinstance(item, dict) and item.get("type"))


def placed(view, entity_type: str, record: Mapping[str, object]) -> Tuple[str, str]:
    """Where a node of this view sits on its timeline: `span`, with a
    lifecycle counted only for a type the view includes by name."""
    return span(record, by_lifecycle=entity_type in included_types(view))
