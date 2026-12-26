# AAC-07 — Metamodel contract

This repository is downstream of a canonical metamodel, version 2, kept outside it.
Field names, primary keys and relation table names are taken from
it so that `terrane export csv` produces the layout the existing CSV validation and
Collibra import already expect, with no translation layer in between.

What this repository adds is listed here in full. The rule is that every extension is
declared: anything not in this document and not in the canonical metamodel is a typo,
and `terrane validate` warns on it as `field.unknown`.

The machine-readable version of all of this is `50_ENGINE/terrane/schema.py`, which is what
the engine enforces and what the JSON Schemas are generated from. This document
explains the reasoning; where the two differ, the file is authoritative.

## The data dictionary

What every column holds is written once, in `50_ENGINE/terrane/dictionary.py`:
each field of each type, each relation's qualifier, the columns the engine works
out (a capability's assessment, its business domain and whence, the levels of its
framework places) and the workbook's own. The estate workbook carries it as its
Columns sheet, every column of every sheet with what it holds, its values and
whether it is read-only, and the app's Model page shows it on each column
heading. The tables below are the contract's view of the same fields;
`tests/test_dictionary.py` fails on a field added without a definition.

## Entities used as-is

| Entity | Primary key |
|---|---|
| `systems` | `system_id` |
| `interfaces` | `interface_id` |
| `data_assets` | `data_asset_id` |
| `tech_services` | `tech_service_id` |
| `capabilities` | `capability_id` |
| `org_units` | `org_unit_id` |
| `value_streams` | `value_stream_id` |
| `policies` | `policy_id` |
| `controls` | `control_id` |
| `roadmaps` | `roadmap_id` |
| `work_packages` | `work_package_id` |
| `architecture_change_requests` | `change_request_id` |

`value_streams` is canonical, not an extension. It arrived here with the
business layer import and uses the canonical primary key; the fields on it
beyond the common set (`value_stream_type`, `stakeholders`,
`value_proposition`) are additions, because the canonical file names the entity
and its key and leaves the field list to the field dictionary.

`policies` and `controls` are canonical too, and were out of scope until the
governance layer ([AAC-13](AAC-13_GOVERNANCE_LAYER.md)). They are still owned
by the register and imported from the business layer rather than authored;
what this repository adds is the relations saying where the estate enforces
them. Three fields on them are extensions: `policy_id` on a control (which
policy it gives effect to), `external_ref` on both, and `cri_ref` on a control.

The metamodel also carries `governance_policy_ids` and `control_ids` as
semicolon-list columns on systems and data assets, and is explicit that those
are compatibility fields rather than the truth. They are declared here so an
import carrying them is not rejected, and nothing reads them: the relation
tables below are what the engine uses and what the export writes.

The three change-management entities are canonical and were out of scope until
the change layer. The metamodel names each entity and its key and leaves the
field list to the field dictionary, so the fields on them are the dictionary's,
including `start_date` and `end_date` as `YYYY-Qn` quarters. Note the key:
`architecture_change_requests` is keyed by `change_request_id`, not by the
table name with `_id` appended, and a consumer joining on the obvious guess
would find nothing.

Two of their fields need the same warning as `control_ids`. `affected_system_ids`
and `affected_process_ids` are semicolon lists on the work package and the
change request; they are declared so a canonical import is not answered with a
page of `field.unknown`, and nothing reads them. What a work package touches is
a relation table, because a list in a cell cannot be joined, filtered or drawn.
What it touches beyond its systems is derived rather than declared:
`change-footprint` reads the data those systems write, the capabilities they
realize and the processes that use either off the model, so the register
answers the business question without a second list to keep in step.

One extension field: `change_request_id` on a work package, which says what
authorized the work. It is a reference field rather than a relation for the
same reason `policy_id` on a control is — a work package proceeds on one
authorization — and without it a change request would have to repeat the system
list its own work package already carries.

## Entities in the metamodel and not modeled here

`steps` and `architecture_principles`.

These are out of scope. Step modeling belongs to a business
architecture capture effort with its own tooling and its own workshop cadence;
duplicating it here would make two copies that can disagree.
Capabilities are modeled because they are the join between the two, and because
a capability with no supporting system is a finding worth surfacing in an
application landscape.

`processes` was in this list until the business layer import brought the
process inventory across. It is modeled now, and registered as an extension
rather than as the canonical entity, because what arrives here is a harvest
rather than the source: the steps, the flows and the BPMN stay upstream, and
what this repository holds is the process and what it touches. See
[AAC-10](AAC-10_BUSINESS_LAYER.md).

## Extension: the `value_stream_stages` entity

**Primary key:** `stage_id`. **Fields:** the common set plus `value_stream_id`,
`stage_order`, `exit_criterion`, `owner_org_id`.

The canonical metamodel decomposes a value stream through `processes` and
`steps`, which is the right granularity for a process capture effort and the
wrong one for saying what the stages of a stream are. A stage is a chunk of a
stream with an exit criterion; a step is a unit of work. Both are useful and
they are not the same thing, so this sits alongside the canonical pair rather
than replacing it.

## Extension: the `products` entity

**Primary key:** `product_id`. **Fields:** the common set, plus `owner_org_id`
(required), `criticality`, `product_category`, `launch_date`.

The canonical metamodel has no entity that groups systems under a business offering.
That grouping is what an archetype instance attaches to, and what a product-scoped
view filters on.

**Proposed upstream.** This is the extension most worth folding into the canonical
metamodel, because any model that relates the application layer to the product
portfolio needs the same grouping.

## Extension: fields

Carried on every entity type:

| Field | Purpose |
|---|---|
| `company_domain` | Organizational grouping, distinct from `architecture_domain`. Already canonical on `capabilities`; extended to the other types for consistent `group_by` |
| `company_subdomain` | As above |
| `tags` | Free-form list or semicolon string. Drives `tags_any` / `tags_all` filters |
| `archetype` | Set by expansion. The archetype this entity came from |
| `archetype_instance` | Set by expansion. The instance that produced it |
| `source` | Provenance, where an entity was imported rather than authored |
| `source_key` | The entity's id in the tool it was imported from, written `tool:id` (`leanix:6c1a...`, `portfolio:APP001`), so a later export from the same tool finds it. A ServiceNow sys_id is kept in `cmdb_ci_sys_id` on the types that have it (systems, technology services, capabilities, business objects), and here, as `servicenow:<sys_id>`, on the rest |

On `systems` and `tech_services`, and the first of the two on `capabilities`
and `business_objects`, whose CSDM tables hold one class each:

| Field | Purpose |
|---|---|
| `cmdb_ci_sys_id` | The ServiceNow `sys_id` link: a system's business application, a technology service's management service or offering, a capability's business capability, a business object's information object. See [AAC-06](AAC-06_CMDB_RECONCILIATION.md) |
| `cmdb_ci_class` | The ServiceNow `sys_class_name`. Source of truth is the CMDB |

Lifecycle and rationalization, on `systems`. The canonical metamodel has
`status`, which says where a system is today and not when it moves, and nothing
for what was decided about it. The names follow LeanIX's fact sheet fields,
where most portfolios that record these are kept, so a LeanIX export maps a
column to a field (AAC-15):

| Field | Purpose |
|---|---|
| `lifecycle_plan`, `lifecycle_phase_in`, `lifecycle_active`, `lifecycle_phase_out`, `lifecycle_end_of_life` | LeanIX's five phases, each a `YYYY-Qn` quarter like the change entities' dates. A timeline places a system by them; out of order is `lifecycle.order`, not a quarter is `lifecycle.quarter` |
| `functional_fit` | Perfect, Appropriate, Insufficient, Unreasonable: LeanIX's `functionalSuitability` |
| `technical_fit` | Fully appropriate, Adequate, Unreasonable, Inappropriate: LeanIX's `technicalSuitability` |
| `time_disposition` | Invest, Tolerate, Migrate, Eliminate: Gartner's TIME model. Recorded, not derived from the fits as LeanIX's own tag is, because a decision that differs from what the fits suggest is still the decision |
| `successor_system_id` | What takes over. A Migrate or Eliminate with no successor and no work package touching it is `rationalization.no_exit` |
| `extends_system_id` | The system this one extends: a custom enhancement of a bought core, LeanIX's Extension subtype linked to its host. Whether it was built beside the core or inside it is read off whether it reaches the host through an interface, not recorded a second time (AAC-11, clean core) |

On `work_packages`:

| Field | Purpose |
|---|---|
| `change_request_id` | Which decision authorized the work. A reference field for the same reason as `policy_id` on a control: work proceeding on two decisions is two work packages that were funded together |

Placement, on `systems` and `tech_services`. The canonical metamodel records
`hosting` as a single enum, which answers "cloud or not" and nothing else.
Operating or securing a workload needs its provider, account, region, zone and
network tier as well, which are what the nested infrastructure views group by;
`cidr`, `deployment_unit` and `resilience` say how it is addressed, shipped and
kept running:

| Field | Purpose |
|---|---|
| `cloud_provider` | AWS, Azure, GCP, On-prem, SaaS. Provider-neutral on purpose |
| `cloud_account` | Vended account or subscription the workload runs in |
| `region` | Cloud region, or `global` for edge services |
| `network_zone` | Edge, Public, Private-App, Private-Data, Shared-Services, On-prem |
| `availability_zone` | The zone a subnet or zonal resource sits in. Systems that span zones leave it blank, so a multi-AZ diagram does not place them in one zone |
| `cidr` | Address range, on VPCs, subnets and the data center |
| `deployment_unit` | How it is shipped: terraform, helm, and so on |
| `resilience` | Multi-region, Multi-AZ, Single-AZ, Single-node |

**Proposed upstream, second only to `products`.** The canonical metamodel has
`hosting` alone where these fields stand, and an estate in more than one account
needs them apart.

On `interfaces`:

| Field | Purpose |
|---|---|
| `integration_style` | Request-response, Event or Batch. Decides which end depends on which: a caller depends on what it calls, a consumer depends on what feeds it. Modeled rather than inferred from protocol, because protocol is a bad proxy — MQ carries both, and Kafka is realtime but still a feed. See [AAC-08](AAC-08_IMPACT_ANALYSIS.md) |
| `patterns` | The patterns from `27_PATTERNS/` this interface applies, the same field a product carries. Three of the method's reference patterns are about how two systems talk, so adoption is asked of the connection rather than of a product that may own neither end. See [AAC-11](AAC-11_DIAGRAM_KINDS_AND_BUILDING_BLOCKS.md) |
| `offered_interface_id` | The interface one end offers that this connection goes through: the API it calls, the topic it reads. Both ends are still written, since every reader of a connection asks for both; the offered interface's own system has to be one of them (`interface.offered_by`, an error), and a protocol that differs from the interface's is a warning (`interface.unlike_offered`) |

On `org_units`:

| Field | Purpose |
|---|---|
| `parent_org_unit_id` | Org hierarchy, for rolling ownership up |

On `systems`, `org_units`, `products`, `offered_interfaces`, `interfaces`
and `software_components`, the kinds a Backstage catalog has an entity for:

| Field | Purpose |
|---|---|
| `backstage_ref` | The Backstage entity the record stands for, as Backstage writes a reference: `<kind>:<namespace>/<name>` in lower case (`component:default/payments-api`). A system is a Backstage System, an org unit a Group, a product a Domain, an offered interface or an interface an API, a software component a Component. The drift report and the pull find a record by it before they try its name (AAC-06) |

On `capabilities`:

| Field | Purpose |
|---|---|
| `maturity_basis` | The evidence a maturity rating rests on, under the business repository's own name for it, whose schema refuses a rating without one. A rating with nothing here is `capability.maturity_no_basis`. The canonical `maturity_level` beside it is an integer from 0 to 5 with the words None, Initial, Repeatable, Defined, Managed and Optimized (`capability.maturity_scale`, an error, for anything else), written unquoted by every writer |

## Extension: the `offered_interfaces` entity

**Primary key:** `offered_interface_id`, ids `OI-...`. **Fields:** the common
set plus `system_id` (required: the system that offers it), `owner_org_id`,
`protocol`, `integration_style`, `auth_method`, `data_classification`,
`frequency`, `specification` (where its contract is written down: an OpenAPI
or AsyncAPI file, a schema registry subject) and `patterns`.

What a system offers for others to connect to: an API, a topic, a file drop.
The canonical `interfaces` are connections between two systems, nearer
ArchiMate's flow than its application interface, so a service with forty
consumers was forty records and nothing the forty were connections to, and a
product's API was a system of its own, named for the door rather than for the
service behind it. In ArchiMate, and in TOGAF's content metamodel, what is
deployed and runs is the application component; the interface is its point of
access. The ArchiMate export writes one as an ApplicationInterface composed in
its component (the exchange format allows a component composition, aggregation
or serving to an interface, not assignment), a connection through it as a flow
ending at it, and Backstage gets it as the `API` its system provides.

A connection names the one it goes through with `offered_interface_id`, and
keeps both its ends. On a diagram its line ends at the interface, which is
drawn on its owner (see [AAC-14](AAC-14_DIAGRAM_CONVENTIONS.md)).

## Extension: the `business_objects` entity

**Primary key:** `business_object_id`, ids `BO-...`. **Fields:** the common
set plus `owner_org_id`, `parent_business_object_id` (a concept under a
broader one: a card account under an account), `classification` (the most
sensitive data recorded about it, wherever it is kept) and
`bian_control_record` (the BIAN control record it answers to, when one does).

What the business keeps records about, in its own words: a customer, an
agreement, a payment, a claim. Not where it is kept: a data asset is a store
and says which of these it holds. The canonical metamodel has the store
alone, so a drawing's business object and a portfolio tool's data object came
in as data assets, and a store and its subject were one record. Three
frameworks meet on this one thing. BIZBOK anchors each capability on a
business object and calls the set the information map; each BIAN service
domain keeps its control record on one; CSDM's Information Object is what a
business application uses. ArchiMate's Business Object is the same thing, and
the ArchiMate export writes it as one, with a data asset realizing what it
holds. A system's use of a business object is usually reached through the
stores it reads and writes rather than written, since the store already says
what it holds; `system_uses_business_object` is for a source that records
the use directly, as a portfolio tool's application-to-data-object link does.

## Extension: the `software_components` entity

**Primary key:** `software_component_id`, ids `SWC-...`. **Fields:** the
common set plus `system_id` (required: the system it is part of),
`owner_org_id` (required: the team that owns it), `software_type`
(Backstage's `spec.type` as written: `service`, `website`, `library`; free
text, as Backstage's is), `repository_url` (where its code is),
`catalog_url` (its page in Backstage) and `backstage_ref`.

What a system is built from, as the teams that build it count it: the
services, websites and libraries a developer portal lists, each with a
repository and an owner. A system is what the architecture names, governs
and draws on a landscape; a software component is one part under it, which
the portal keeps and the model reads, so a system's diagram can go one level
down to what its teams ship. It is the kind a Backstage Component comes in
as. Called a software component wherever a person reads it, never a
component alone: a component here is already a component type from
`25_COMPONENTS/`, and in ArchiMate an application component, which is what
a system is. The ArchiMate export writes it as an ApplicationComponent too,
with its type in the element's `Type` property, which the reader takes it
back by. On a diagram it is a square box where a system's is rounded, in a
hue beside its system's, with a code mark in its corner, so it never reads
as a system.

## Extension: the `frameworks` entity

**Primary key:** `framework_id`. **Fields:** the common set plus
`publisher`, `framework_type`, `scope`, `version`, `url` and `outline`.

A body of practice the capability map answers to: BIAN, ITIL, PCI DSS.
`scope` says what it is for, so a mapping claims no coverage it does not
give. `outline` names the framework's own structure in `22_FRAMEWORKS/`,
a library layer shipped with the engine and added to by an organization,
which a placement's path is read against and coverage is counted by; a
framework with none is followed and not placed in. Two relations join a
capability to one, below. See [AAC-12](AAC-12_FRAMEWORKS.md).

## Extension: the `actors` entity

**Primary key:** `actor_id`. **Fields:** the common set plus `actor_kind`,
`internal`, `owner_org_id`, `volume`.

None of the canonical metamodel's fifteen entities records the people and
organizations outside the estate, and a system context diagram cannot be
drawn without them.

The concept is not invented here even though the entity is. Something outside
the boundary that interacts with what is inside it appears as **actor** in UML
use case diagrams, which is where the word comes from; as **Business Actor**
(with **Business Role** beside it) in ArchiMate; as **Actor** in TOGAF's
content metamodel; and as **Person** on a C4 system context diagram. The
Person / Role split here follows ArchiMate's actor-and-role distinction.

The `actor_kind` list is a synthesis rather than a quotation: no standard
supplies exactly Person, Role, Organization, External system, Regulator,
Device. It is six buckets chosen because each one changes how the thing is
drawn and what questions get asked about it, and few enough that a context
diagram stays readable.

## Extension: the `flows` entity

**Primary key:** `flow_id`. **Fields:** the common set plus `trigger`,
`criticality`, `target_latency`, `owner_org_id`.

Not `processes` and `steps`, which the canonical metamodel already
has and which belong to a business architecture capture effort at a different
granularity. This is the technology question: which interfaces one transaction
traverses, in what order.

## Extension: relations

| Relation | Columns | Why |
|---|---|---|
| `system_realizes_capability` | `system_id`, `capability_id` | The canonical metamodel routes system-to-capability through `processes`. Correct for process modeling, but it leaves an application landscape unable to answer "what capability does this system realize" without a join through processes. The business-layer import now brings the processes and writes most realizations from them (AAC-10); a realization can also be written directly |
| `system_reads_writes` | `system_id`, `data_asset_id`, `operation` | Mirrors the canonical `step_reads_writes` at system granularity, for the same reason |
| `capability_manages_business_object` | `capability_id`, `business_object_id` | BIZBOK's anchor: a capability is about one business object and is named for it |
| `capability_aligns_to_framework` | `capability_id`, `framework_id`, `alignment` | How firmly a domain follows a framework: Governed by, Aligned to or Informed by, a closed list (`relation.enum`) |
| `capability_references_framework` | `capability_id`, `framework_id`, `ref` | Where in a framework a capability sits, as a path in its terms, read against the framework's outline |
| `system_uses_business_object` | `system_id`, `business_object_id` | CSDM's Uses / Used By between a business application and an information object, for a source that records it directly |
| `data_asset_holds_business_object` | `data_asset_id`, `business_object_id` | Which store keeps the object. ArchiMate's data object realizing a business object |
| `interface_carries_business_object` | `interface_id`, `business_object_id` | What a connection carries, in the business's words, as a portfolio tool records an interface's data objects |
| `product_includes_system` | `product_id`, `system_id` | Follows from the `products` extension |
| `product_realizes_capability` | `product_id`, `capability_id` | Follows from the `products` extension |
| `actor_uses_system` | `actor_id`, `system_id`, `interaction` | Entry points only. Recording everything an actor transitively touches turns a context diagram back into a landscape |
| `flow_step` | `flow_id`, `interface_id`, `sequence` | A step is an **interface traversal**, not a system visit, so a hop that is not in the model cannot be written down |
| `tech_service_connects_to` | `from_tech_service_id`, `to_tech_service_id`, `connection` | Infrastructure to infrastructure. The canonical metamodel can say what a system runs on, but not how a VPC reaches a data center, which is what a network topology diagram draws |
| `software_component_depends_on` | `from_software_component_id`, `to_software_component_id` | What a team says its software needs, Backstage's `dependsOn`. Not an interface: it says two things talk and never how, so it is evidence of a connection between their systems and not one |
| `software_component_uses_interface` | `software_component_id`, `offered_interface_id`, `part` | Provides or Consumes, a closed list: Backstage's `providesApis` and `consumesApis`, which say whose code is behind an interface and whose calls it |
| `capability_governed_by_control` | `capability_id`, `control_id`, `basis` | Derived at import from the canonical `process_governed_by_control` × `process_supports_capability`, so a capability's controls are read without a join through processes. `basis` says whether the pair came from a process directly or was rolled up from a descendant capability. See [AAC-13](AAC-13_GOVERNANCE_LAYER.md) |
| `capability_subject_to_policy` | `capability_id`, `policy_id`, `basis` | The same join, for policies |
| `work_package_affects_system` | `work_package_id`, `system_id`, `effect` | The canonical metamodel carries this as `affected_system_ids`, a semicolon list on the record, which cannot be joined, filtered or drawn. `effect` separates Builds from Changes, because a package that only builds new systems can slip and one that changes a live system is a release |
| `change_request_affects_system` | `change_request_id`, `system_id` | The same, for a decision. An approved request reaches its systems through the work package it authorized; this is for the ones with no delivery behind them, which is what a deferred decision is |

Relations used as-is: `system_uses_tech_service`,
`interface_transports_data_asset`, `system_governed_by_control`,
`system_subject_to_policy`, `data_governed_by_control`,
`data_subject_to_policy`.

## A discrepancy in the upstream metamodel

`architecture_method_field_dictionary.v1.csv` names the interface endpoint columns
`from_system` and `to_system`. `architecture_method_metamodel.v2.canonical.json` names
them `source_system_id` and `target_system_id`.

v2 is canonical, so this repository uses `source_system_id` / `target_system_id`.
`from_system` and `to_system` are accepted on load and normalized, so a file or import
written against the v1 dictionary still works.

**This is worth fixing upstream.** A pipeline that picks the wrong pair gets an
empty column and no error.

## Keeping the two in step

The dependency is a pinned copy rather than a live one, so a change in the upstream
repository does not reach the build here until the copy is updated.

When the canonical metamodel changes:

1. Diff `architecture_method_metamodel.v2.canonical.json` against
   `50_ENGINE/terrane/schema.py`.
2. Update `schema.py` for anything added or renamed.
3. Re-run `terrane schema` to regenerate the JSON Schemas.
4. Run the tests and `terrane validate`.
5. Update this document if the extension set changed.

A field removed upstream that this repository still writes will surface as an unknown
column on the CSV import side rather than as a validation error here. That is the
weakest point in the arrangement: nothing here reports it, so it needs a periodic check.
