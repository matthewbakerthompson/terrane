"""The company's own roll-up of its capabilities (AAC-10).

A capability map follows BIZBOK, and the frameworks are lenses on it; a
company's leadership often sees the business another way, in a handful of
words of its own (engagement, decisioning, fulfillment), which cut across
the map's domains rather than regroup them. Asked for on 2026-11-29 by an
owner whose CIO draws the company that way, it is kept as simply as it could
be: `company_domain` on a capability is its roll-up, and a capability that
says none takes its parent's. A domain is assigned once and its capabilities
follow; one that sits elsewhere says so itself. Remapping the company is
then editing the domains' values, not every capability's.

`company_domains` in `model.yaml` lists the roll-ups in the order the
company reads them, each a name or a name with a line on what it means.
With the list, a map of capabilities grouped by `company_domain` reads in
that order, the app and the workbook offer the names, and the checks say
when a capability names one that is not there or lands in none. Without
it, a roll-up is whatever the capabilities say.

The inherited value is worked out when a view is drawn and never written
onto a record: a record that carried it would be a second copy, and the
writers would take it for the capability's own.
"""

from __future__ import annotations

from typing import Dict, List, NamedTuple, Optional, Tuple

#: The fields a record takes from its parent when it says none, by type,
#: with the field naming the parent.
INHERITED: Dict[str, Dict[str, str]] = {
    "capabilities": {"company_domain": "parent_capability_id"},
}

#: Where the roll-ups are listed in `model.yaml`.
CONFIG_KEY = "company_domains"


class RollupError(ValueError):
    """`company_domains` in model.yaml is malformed."""


class Rollup(NamedTuple):
    name: str
    description: str = ""
    #: The subdomains the company divides it into, in its order; () when it
    #: names none, and then a record's `company_subdomain` is as written.
    subdomains: Tuple[str, ...] = ()


def is_inherited(entity_type: str, field: str) -> bool:
    return field in INHERITED.get(entity_type, {})


def inherited(model, entity_type: str, record: dict, field: str) -> Tuple[str, str]:
    """A record's value of an inherited field and the id it came from: its
    own, or its nearest ancestor's that says one; ("", "") for none. A loop
    in the parents stops where it closes."""
    parent_field = INHERITED.get(entity_type, {}).get(field)
    value = record.get(field)
    if value not in (None, "") or not parent_field:
        return (str(value or ""), "")
    seen = set()
    current = record
    while True:
        parent_id = str(current.get(parent_field) or "")
        if not parent_id or parent_id in seen:
            return ("", "")
        seen.add(parent_id)
        current = model.get(entity_type, parent_id)
        if current is None:
            return ("", "")
        value = current.get(field)
        if value not in (None, ""):
            return (str(value), parent_id)


def value_of(model, record: dict, field: str):
    """A record's field as a view reads it: an inherited field's value
    through the parents, any other as written."""
    entity_type = str(record.get("_type") or "")
    if model is not None and is_inherited(entity_type, field):
        return inherited(model, entity_type, record, field)[0]
    return record.get(field)


def declared(config: Optional[dict]) -> List[Rollup]:
    """The roll-ups `model.yaml` lists, in its order; [] when it lists none."""
    raw = (config or {}).get(CONFIG_KEY)
    if raw in (None, "", []):
        return []
    if not isinstance(raw, list):
        raise RollupError("%s in model.yaml is a list of the company's domains, each a name or "
                          "{name, description}" % CONFIG_KEY)
    out: List[Rollup] = []
    seen = set()
    for item in raw:
        if isinstance(item, dict):
            name, description = str(item.get("name") or "").strip(), str(item.get("description") or "").strip()
            extra = set(item) - {"name", "description", "subdomains"}
            if extra:
                raise RollupError("%s in model.yaml: %s says %s, where a domain has a name, a description and "
                                  "its subdomains" % (CONFIG_KEY, name or "an entry", ", ".join(sorted(extra))))
            subdomains = _subdomains(name, item.get("subdomains"))
        else:
            name, description, subdomains = str(item or "").strip(), "", ()
        if not name:
            raise RollupError("%s in model.yaml: an entry has no name" % CONFIG_KEY)
        if name.lower() in seen:
            raise RollupError("%s in model.yaml lists %s twice" % (CONFIG_KEY, name))
        seen.add(name.lower())
        out.append(Rollup(name, description, subdomains))
    return out


def _subdomains(domain: str, raw) -> Tuple[str, ...]:
    """A domain's subdomains as listed: names, none blank, none twice."""
    if raw in (None, "", []):
        return ()
    if not isinstance(raw, list):
        raise RollupError("%s in model.yaml: the subdomains of %s are a list of names" % (CONFIG_KEY, domain))
    names = [str(s or "").strip() for s in raw]
    if not all(names):
        raise RollupError("%s in model.yaml: a subdomain of %s has no name" % (CONFIG_KEY, domain))
    if len({n.lower() for n in names}) != len(names):
        raise RollupError("%s in model.yaml lists a subdomain of %s twice" % (CONFIG_KEY, domain))
    return tuple(names)


def subdomains(model) -> Dict[str, List[str]]:
    """The subdomains of each domain that lists some, by the domain's name,
    in the company's order; {} when none does or the list cannot be read."""
    try:
        return {r.name: list(r.subdomains) for r in declared(getattr(model, "config", None)) if r.subdomains}
    except RollupError:
        return {}


def order(model) -> List[str]:
    """The roll-ups' names in the company's order, or [] when none are
    listed or the list cannot be read (validate says why)."""
    try:
        return [r.name for r in declared(getattr(model, "config", None))]
    except RollupError:
        return []


def domain_order(model, view, nodes) -> Dict[str, List[str]]:
    """The order of a capability map's domains, for a view of capabilities
    alone whose outermost boxes are the parents and that names no order of
    its own: by the business domain each one carries, in the company's
    order, then by name. In name order the map read Campaign, Card Account,
    Card, Client Program, Collection, Compliance, and related domains were
    pages apart (the audit of 2026-11-30). With no business domains listed
    it stays in name order. An order only, not lanes: lanes would band the
    tiles into one long column (`tiles.is_banded`)."""
    if [str(f) for f in (view.group_by or ())][:1] != ["parent_capability_id"]:
        return {}
    if "parent_capability_id" in (view.lanes or {}):
        return {}
    types = {str(i.get("type") or "") for i in (view.scope or {}).get("include") or [] if isinstance(i, dict)}
    names = order(model)
    if types != {"capabilities"} or not names:
        return {}
    rank = {name: i for i, name in enumerate(names)}
    domains: Dict[str, int] = {}
    for node in nodes:
        if not node.group_fields or node.group_fields[0] != "parent_capability_id":
            continue
        parent = model.get("capabilities", str(node.record.get("parent_capability_id") or ""))
        if parent is not None:
            # The domain's own business domain, or what it inherits.
            said = str(value_of(model, parent, "company_domain") or "")
            domains.setdefault(node.groups[0], rank.get(said, len(names)))
    return {"parent_capability_id": sorted(domains, key=lambda name: (domains[name], name))}


def lanes(model, view) -> Dict[str, List[str]]:
    """The view's lanes, with the company's order for `company_domain` on a
    view of capabilities alone that groups by it and names no order of its
    own. Only capabilities: a data landscape grouped by the same field is a
    different vocabulary in the shipped estate, and lanes would band it."""
    own = dict(view.lanes or {})
    if "company_domain" not in (view.group_by or ()) or "company_domain" in own:
        return own
    types = {str(i.get("type") or "") for i in (view.scope or {}).get("include") or [] if isinstance(i, dict)}
    if types != {"capabilities"}:
        return own
    names = order(model)
    if names:
        own["company_domain"] = names
    return own
