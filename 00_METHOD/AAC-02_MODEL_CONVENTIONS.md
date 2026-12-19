# AAC-02 — Model conventions

## Layout

```
10_MODEL/
  model.yaml                  model-level config: name, palette overrides
  systems/SYS-CORE-LEDGER.yaml       one file per system
  interfaces/*.yaml                  grouped by theme
  data_assets/*.yaml
  tech_services/tech_services.yaml   reference set, one file
  capabilities/capability_map.yaml   the capability map, imported; one file
  org_units/org_units.yaml           reference set, one file
  policies/policies.yaml             the register, imported; one file
  controls/controls.yaml             the register, imported; one file
  products/PRD-CARD-SERVICING.yaml   one file per product
  relations/*.yaml                   relation rows, grouped by theme
  relations/governance.yaml          where the estate enforces the register; hand-authored
  relations/governance_from_business_layer.yaml   derived at import; never edited
```

Beside the model sit the shapes it is built from: `20_ARCHETYPES/` (a product
from a handful of answers), `26_BLOCKS/` (the components that arrive
together), `27_PATTERNS/` (a block plus the decision), and `25_COMPONENTS/`
(the vocabulary underneath). None of them is the model; the model's records are
built from them.

A file may hold one record or a list of records. The rule of thumb: **one file per
thing that changes on its own schedule, one file per set that changes together.**
Systems get their own files because they are added, retired and reviewed
individually, and because a per-file layout gives you code ownership and a clean diff.
Org units and capabilities change rarely and as a set, so they live in one file each.

## Identity

Ids have one shape: upper case, hyphen separated, prefixed by type.

| Type | Prefix | Example |
|---|---|---|
| System | `SYS-` | `SYS-CORE-LEDGER` |
| Interface | `INT-` | `INT-CARDSVC-API-LEDGER` |
| Software component | `SWC-` | `SWC-PAYMENTS-API` |
| Data asset | `DA-` | `DA-CARD-ACCOUNT` |
| Business object | `BO-` | `BO-CARD-ACCOUNT` |
| Technology service | `TS-` | `TS-AZURE-APIM` |
| Capability | `CAP-` | `CAP-ACCOUNT-SERVICING` |
| Org unit | `ORG-` | `ORG-DIGITAL-CHANNELS` |
| Product | `PRD-` | `PRD-CARD-SERVICING` |

Three rules, all enforced:

- **Ids are unique across every type**, not only within a type. This
  means a reference can be resolved without knowing what it points at, which is what
  makes `expand: {relation: any}` in a view possible.
- **Ids are immutable.** They are business keys. A system that gets renamed keeps its
  id. If the id becomes misleading, retire the entity and create a new one
  rather than rewriting history that other systems, exports and CMDB links point at.
- **Ids are never reused.** Leave gaps.

The prefix rule is a warning rather than an error, because there are legitimate
exceptions to it. The format rule is an error, because a malformed id breaks the exports.

## Required fields

Errors, per type:

| Type | Required |
|---|---|
| All | `name`, `status` |
| Systems | `owner_org_id`, `criticality` |
| Interfaces | `source_system_id`, `target_system_id` |
| Products | `owner_org_id` |

`status` is one of `Proposed`, `Planned`, `Active`, `Deprecated`, `Retired`.
Proposed is drafted and not agreed; Planned is agreed and not built. Planned entities live
in the same model as live ones, so a target-state view is a filter over the same
records rather than a second diagram.

`owner_org_id` is required on systems and has no default, so every system names the
org unit responsible for correcting its record. If the owner is not known, that is a
finding to resolve.

A relation whose qualifier is a closed list holds one of its values, or the row is an
error, `relation.enum`: a capability follows a framework Governed by, Aligned to or
Informed by, and nothing else. A framework that names an outline no `22_FRAMEWORKS/`
folder holds is `framework.outline_unknown`, and an outline file that cannot be read
is `framework.outline_invalid` (AAC-12).

A capability's `maturity_level` is a whole number from 0 (None) to 5
(Optimized), or the row is an error, `capability.maturity_scale`: neither the
maturity heat map nor the grid that reads it against importance can place
anything else (AAC-10).

## Warnings and what they mean

These do not fail the build. They are the governance backlog, and the counts are worth
tracking over time.

| Code | Meaning |
|---|---|
| `id.prefix` | Id does not use the conventional prefix for its type |
| `field.unknown` | A field the metamodel does not define. Usually a typo |
| `graph.orphan` | A live system with no recorded interfaces, services, data or capabilities. Usually an incomplete record rather than an isolated system |
| `graph.self_loop` | An interface connecting a system to itself |
| `cmdb.unlinked` | No `cmdb_ci_sys_id`. See AAC-06 |
| `governance.tier` | High criticality with no service tier |
| `governance.classification` | Holds personal data with no classification |
| `capability.name_joins_two` | A capability name joins two things with `&`, `and` or a comma. See AAC-12 |
| `capability.name_verb` | A capability name starts with a verb, reads as a sentence, or is an activity standing alone (`Marketing`). See AAC-12 |
| `capability.no_business_object` | A domain at the top of the map manages no business object. See AAC-12 |
| `capability.object_twice` | A business object is managed in two branches of the capability map. See AAC-12 |
| `capability.realized_at_domain` | A live system realizes a domain at the top of the capability map and none of the capabilities beneath it. The capability maps draw a domain only as a heading, so that link counts on none of them. See AAC-10 |
| `capability.maturity_no_basis` | A capability is rated and `maturity_basis` says nothing of the evidence the rating rests on. An unrated capability is not a finding. See AAC-10 |
| `company_domain.unknown` | A capability names a business domain that `company_domains` in model.yaml does not list. Asked only when the estate lists them. See AAC-10 |
| `capability.no_company_domain` | A level-1 capability is in none of the company's business domains, by its own value or its parent's. Asked only when the estate lists them. See AAC-10 |
| `company_subdomain.unknown` | A capability or a system names a subdomain its business domain does not list under it in `company_domains`. Asked only of a domain that lists subdomains. See AAC-10 |
| `framework.ref_unknown` | A capability is placed at a path its framework's checked outline does not have; the message says where the last element actually sits. See AAC-12 |
| `view.no_edges` | A view rendering nodes and no relationships. Usually a wrong `edges` clause |
| `view.truncated` | A diagram, map or timeline hit `limits.max_nodes` and is drawn cut |
| `view.past_limit` | A report lists more than `limits.max_nodes`. It is listed whole; the limit says its scope may have stopped filtering |
| `view.lens` | A view's `style.lens` names a mark nothing in the estate is placed in, or the view carries no marks to open on. The map opens on all of them |
| `model.load` | Something was dropped during archetype expansion. See AAC-03 |

## Relations

Relationship truth lives in relation rows, not in semicolon-separated columns on the
entity. This follows metamodel v2, where the legacy list columns are explicitly marked
non-authoritative.

```yaml
# 10_MODEL/relations/imported_relations.yaml
system_realizes_capability:
  - system_id: SYS-CORE-LEDGER
    capability_id: CAP-ORIG-06
```

Two relationships are expressed as fields rather than rows, because they are functional
rather than many-to-many, and splitting them out would make the common case worse:

- `interfaces.source_system_id` / `target_system_id` — an interface has one of each.
- `data_assets.source_of_truth` — an asset has one system of record. If it appears to
  have two, that is the finding.

Duplicate relation rows are dropped with a warning rather than an error, because the
same fact arriving from an archetype and from a hand-written file is a normal
consequence of refactoring a shape.

## Extension fields

Fields this repository adds beyond metamodel v2 are listed in
[AAC-07](AAC-07_METAMODEL_CONTRACT.md). The ones you will meet while authoring:

| Field | Purpose |
|---|---|
| `company_domain` | Grouping in views. The organizational cut, not the TOGAF one |
| `tags` | Free-form, list or semicolon string. Used by `tags_any` / `tags_all` filters. Two carry meaning for the engine: `network-fabric` on a service keeps it off the application views, and `landing-zone` on a shared service says a part may resolve to it by kind (see AAC-03) |
| `archetype` / `archetype_instance` | Set by expansion. Do not set by hand |
| `cmdb_ci_sys_id` / `cmdb_ci_class` | The ServiceNow link. See AAC-06 |
| `source_key` | The record's id in the tool it was imported from, behind the tool's name: `leanix:6c1a...`. Written by an import (AAC-15). A ServiceNow sys_id goes in `cmdb_ci_sys_id` where the type has it, and here as `servicenow:<sys_id>` where it does not |

## Editor support

```bash
cd 50_ENGINE && python -m terrane schema
```

writes JSON Schemas into `40_SCHEMAS/`. Point the YAML language server at them and you
get field completion and enum checking while typing, rather than at validate time. The
schemas are generated from the same definitions the engine enforces, so they cannot
drift from it.
