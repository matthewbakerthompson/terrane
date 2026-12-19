# AAC-18 — How the model is built, and why

The other chapters each take one part of the model. This one is the map of
the whole: what the model is made of, how the parts join, where each part comes
from, and why it is built that way. Each section ends with the chapter that has
the detail.

On 2026-11-25 the card issuer's estate holds 1,262 records of 20 types and
3,528 relation rows in 27 of the 29 relations.

## Records, fields and relations

The model is records and relations, kept as YAML files under `10_MODEL/` and
reviewed like code.

- A **record** is one thing the organization has: a capability, a system, a
  business object, a control. Each has an id in the model's own form
  (`CAP-TECH-03`, `SYS-CORE-LEDGER`). The id does not change, and every
  repository that talks about the thing uses the same one.
- A **field** is a fact about that one thing: its name, its status, the team
  that owns it, the domain it belongs to.
- A **relation** is a fact about two things: this system realizes that
  capability; this capability is placed in BIAN at this path; this store holds
  that business object. A relation row names both ends, and some relations
  carry one qualifier as well: the path in the framework, how firmly a domain
  follows it, whether a system reads or writes a store.

Why the line is drawn there: a fact about two things, written on one of them,
cannot be seen from the other, cannot be counted from either side, and goes
stale on whichever side nobody edits. As a relation it is drawn on every
diagram whose filter reaches both ends and counted in every report, and it is
checked: a row that names a record the model does not hold is an error.

What follows from it: a table of one type's fields does not show that type's
relations. The Model page lists each relation as a table of its own. Because a
capability's frameworks are what people look for in that list, the
capabilities table and the workbook's capabilities sheet write them out in a
read-only `frameworks` column (`ITIL 4: Incident Management; Aligned to
BIAN`), worked out from the relations each time. Nothing reads that column
back: the relations are the model. ([AAC-02](AAC-02_MODEL_CONVENTIONS.md),
[AAC-07](AAC-07_METAMODEL_CONTRACT.md))

## What the model holds

| Part | Types | How it joins the rest |
|---|---|---|
| The business | value streams and their stages, capabilities, processes, business objects | a stage crosses capabilities; a process supports a capability; a capability manages business objects |
| The applications | systems, interfaces, offered interfaces, software components | a system realizes capabilities; an interface joins two systems; a software component is part of one system |
| The data | data assets, the stores | a system reads or writes a store; a store holds business objects; an interface carries a store's data |
| The technology | technology services | a system uses them; they connect to one another |
| Governance | frameworks, policies, controls | a capability is placed in a framework; policies and controls apply to capabilities, processes, systems and data |
| Change | products, roadmaps, work packages, change requests | a product includes systems; work packages and change requests affect systems |
| People | org units, actors | an org unit owns records; an actor uses systems |

The spine is capability, then system, then technology service: what the
business does, what does it, and what that runs on. Most questions the model
answers walk along it. Impact analysis, for one, follows it in both
directions from whatever is about to change. ([AAC-08](AAC-08_IMPACT_ANALYSIS.md),
[AAC-09](AAC-09_ACTORS_AND_FLOWS.md))

## What a capability is about: three answers

A capability carries three classifications, and each answers a different
question.

| Field | The question | On the card issuer |
|---|---|---|
| `togaf_layer` | Which TOGAF layer the record belongs to | Business for every capability: a capability map is business architecture, Technology Management's included. A system's layer is Application, or Data for a product's datastores and pipelines; a technology service's is Technology |
| `architecture_domain` | Which domain the capability's subject is in | Technology for Technology Management and Information Security, Data for Data Management, Business for the rest |
| `company_domain`, `company_subdomain` | How the organization groups itself | Servicing, Lending, Technology, Cross-Functional Services and the like |

Until 2026-11-25 every capability's `architecture_domain` said Business, so a
list of the whole map could not say which capabilities were technology's.
The source now says it, and the import reads it.

The map's own shape gives one more: `capability_level` (L0 for a domain, L1
and L2 beneath it, as the tree places it). The source's three tiers above
the domains are not carried: no framework defines them, and what they meant
to show is `strategic_importance`, said of each capability. ([AAC-10](AAC-10_BUSINESS_LAYER.md),
[AAC-12](AAC-12_FRAMEWORKS.md))

Maturity is the one judgment the map leaves empty on purpose: each owner rates
it, 0 to 5, on evidence written beside the rating, and until then the maturity
heat map is gray. Coverage, process risk, duplication and investment are not
stored at all; they are worked out from the processes, systems and work
packages each time a heat map is drawn, so they cannot drift from them.
([AAC-10](AAC-10_BUSINESS_LAYER.md))

## Frameworks: one map, many lenses

No single framework describes a card issuer end to end. BIAN names the
banking services well and gives the whole of IT one business domain, IT
Management, of thirteen service domains; ITIL describes IT and nothing about
cards. So there is one capability map, and
each part of it answers to the framework that governs that part:

| Part of the map | Framework |
|---|---|
| The banking core: cards, accounts, payments, lending, servicing | BIAN v14 |
| Technology Management | ITIL 4, with COBIT 2019 |
| Information Security, and the capabilities of Vendor Management | the CRI Profile v2.0, the financial sector's overlay of NIST CSF 2.0 (the Vendor Management domain itself follows APQC) |
| Data Management | DAMA-DMBOK 2 |
| Workforce, legal and facilities | the APQC Process Classification Framework 7.4 |
| Payments and cards, as an obligation | PCI DSS |

The map's own shape is BIZBOK's: a capability is named for a business
object and what is done to it, and its name joins no two things. Frameworks
annotate the map; they never reshape it.

Two links say how a capability meets a framework. A domain **follows** one
(`capability_aligns_to_framework`, with Governed by, Aligned to or Informed
by), and a capability is **placed in** one at a path in the framework's own
words (`capability_references_framework`: `Service management > Incident
Management`). On the card issuer, all 237 capabilities below the domains are
placed 288 times, and 28 of the 29 domains follow a framework.

`22_FRAMEWORKS/` holds outlines of six frameworks: BIAN v14 and CRI v2.0 in
structure, and ITIL 4, DMBOK, APQC and COBIT as names. Against BIAN's and
CRI's, the publishers' own lists, a placement the outline lacks is a warning;
against the names-only four it is counted as placed nowhere. Every outline
lets a framework's landscape draw the whole framework, with what the map
covers and what it does not. Five have no outline: ISO 27001 and PCI DSS
because their text is sold or licensed, BIZBOK because it is a practice for
building a map rather than a map (its rules are checks), TOGAF because it is
a method and nothing is placed in it, and NIST CSF because the CRI Profile's
outline carries it.
([AAC-12](AAC-12_FRAMEWORKS.md))

## Business objects: the thread between frameworks

A business object is what the business keeps records about: a customer, a
card account, a payment. It is not where the records are kept; a store, a
data asset, holds one or more of them. Three frameworks meet at the business
object, which is why the type exists: BIZBOK anchors a capability on one, a
BIAN service domain keeps its control record on one, and ServiceNow's CSDM
calls it an Information Object, which a business application uses. A system
can be linked to a business object directly, and the CSDM export also counts
it as using the objects held by the stores it reads and writes.
([AAC-07](AAC-07_METAMODEL_CONTRACT.md))

## Where each part comes from

- **The business layer** — capabilities, value streams and stages,
  processes, org units, policies, controls and business objects — is written
  in process-studio, the business architecture repository, and imported one
  way, by hand, with its ids taken unchanged. Change it there: the import
  rewrites its files here. ([AAC-10](AAC-10_BUSINESS_LAYER.md),
  [AAC-13](AAC-13_GOVERNANCE_LAYER.md))
- **The estate** — systems, interfaces, data assets, technology services,
  products and change — is written here: by hand, in the app, or brought in
  from an inventory (a LeanIX export, a portfolio spreadsheet) through a
  mapping. Each tool's own id is kept under the tool's name in `source_key`,
  and a ServiceNow sys_id in `cmdb_ci_sys_id`. The business-layer import
  brings part of it too: the systems and data assets its processes were
  mapped against, which arrive Proposed in its `from_business_layer.yaml`
  files until someone moves one into a file of its own (on 2026-11-25 all 56
  systems were, each with a company domain and an environment; 18 data assets
  are still harvested), and the realizations it works out from the
  processes.
  ([AAC-10](AAC-10_BUSINESS_LAYER.md), [AAC-15](AAC-15_ADOPTING.md))
- **The library**, `20_ARCHETYPES/` to `29_TYPES/` — archetypes, components,
  patterns, modules — holds reusable shapes that expand into records, so a
  standard deployment is written once. ([AAC-03](AAC-03_ARCHETYPES.md),
  [AAC-16](AAC-16_EXTENDING_THE_LIBRARY.md))
- **The views**, `30_VIEWS/`, are filters that name properties rather than
  records, so a new record appears on every diagram whose filter it matches.
  ([AAC-04](AAC-04_VIEWS.md))
- **ServiceNow** is an input and a destination, and not the authority while
  the CMDB cannot be relied on. The drift report says where the CMDB and the
  model disagree; `field_sot.yaml` hands a field to the CMDB once it can be
  trusted (the CI class already has been), the way toward ServiceNow owning
  the inventory; and `terrane export csdm` writes the model as CSDM's tables
  for an import set. Nothing writes to ServiceNow. ([AAC-06](AAC-06_CMDB_RECONCILIATION.md))

## Why it is built this way

- **A fact is written once; the rest is worked out.** Diagrams, reports, the
  CSDM export and a column like a capability's frameworks are derived from
  the facts, so they cannot disagree with them, and nobody edits a derived
  thing.
- **Shared ids rather than a shared vocabulary.** Two repositories once held
  capabilities under the same type name, and a system here realized a
  capability the business had never heard of. The same id means the same
  thing everywhere, which is why the business layer's ids are taken
  unchanged.
- **The model is authoritative.** Inventories feed it and the CMDB is
  compared with it; neither overrides it quietly, and a field moves to the
  CMDB only by a recorded decision.
- **It is checked like code.** `terrane validate` runs on every change: a
  reference to nothing, a value off its list, a capability named for two
  things is found before it lands. ([AAC-02](AAC-02_MODEL_CONVENTIONS.md),
  [AAC-05](AAC-05_CHANGE_FLOW.md))
- **A gap is shown as a gap.** An empty cell, an uncovered part of a framework
  or a record the CMDB lacks says what is not known, rather than filling it
  with something plausible.

## Where to read more

| For | Read |
|---|---|
| Why diagrams come from a model | [AAC-01](AAC-01_OVERVIEW.md) |
| Ids, required fields, warnings | [AAC-02](AAC-02_MODEL_CONVENTIONS.md) |
| Every type and field, and what extends the shared metamodel | [AAC-07](AAC-07_METAMODEL_CONTRACT.md) |
| The business layer and its import | [AAC-10](AAC-10_BUSINESS_LAYER.md) |
| Frameworks, outlines and BIZBOK's rules | [AAC-12](AAC-12_FRAMEWORKS.md) |
| Policies, controls and what they govern | [AAC-13](AAC-13_GOVERNANCE_LAYER.md) |
| Bringing in an existing inventory | [AAC-15](AAC-15_ADOPTING.md) |
| ServiceNow: drift and the CSDM export | [AAC-06](AAC-06_CMDB_RECONCILIATION.md) |
