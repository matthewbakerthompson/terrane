# AAC-06 — ServiceNow CMDB reconciliation

## The position

ServiceNow is the intended long-term system of record for the application inventory.
It is not accurate enough to rely on today. The design follows from both facts.

Treating an immature CMDB as authoritative would import its errors into the
architecture model. Ignoring it would build a parallel inventory that has to be
reconciled eventually, at a cost that grows every quarter, and would leave the CMDB's
errors unreported.

So: **the model is authoritative, the CMDB is an input, and the output is a drift
report.** Nothing is written to ServiceNow. Nothing is written to the model. What the
adapter produces is a list of differences for a human.

The drift report also gives the CMDB owner a list of corrections: "Here are eleven CIs
that do not correspond to anything real, here are eight applications missing entirely,
here are nine attributes that disagree".

## Running it

```bash
cd 50_ENGINE && python -m terrane cmdb drift --export ../60_SOURCES/servicenow/sample_cmdb_ci_export.csv
```

Writes `70_ARTIFACTS/cmdb/drift_report.md` and `drift.csv`. `terrane render`
writes the same two from the sample exports whenever it runs, so the committed
report is regenerated with the diagrams and CI's staleness check covers it; it
had said thirty systems when the model held seventy-four before that. The
app's **Drift** panel is the same reconciliation, read-only, off
`/api/cmdb/drift`. `--export` is repeatable: a list export is one table, and
the business applications, capabilities, information objects and offerings
are four. A source kept in a folder of `60_SOURCES/` is its every export:
**Settings > Sources** counts them all, and its Open in Checks reads them all.

The input is CSV exports of the CMDB's tables. Columns read are `sys_id`,
`name`, `sys_class_name` and `correlation_id`, and per kind the ones it
compares: `operational_status`, `business_criticality`, `owned_by`,
`environment` and `u_hosting` for an application, `data_classification` for an
information object, `operational_status` and `service_classification` for an
offering. Extra columns are
ignored; missing ones produce no comparison for that field. There is no live
API call — an export is easier to get approved, easier to reproduce, and cannot
have a side effect.

A CI is reconciled against the kind of record its class says it is: a business
capability (`cmdb_ci_business_capability`) against the capabilities, an
information object (`cmdb_ci_information_object`) against the business objects,
a technology management service or a Technical Service offering
(`cmdb_ci_service_technical`, `service_offering`) against the technology
services, and any other class against the systems, as every CI was before
2026-11-25, since a CMDB files its applications under many classes. A kind the
exports hold no CI of is not reconciled: an export of applications says nothing
about capabilities, and reading its silence as two hundred missing CIs would
bury the findings. Two sorts of CI are compared with no record, and counted
apart: one carrying the id of a row the CSDM export worked out (an application
service, `SYS-X@Production`, or a category's technology management service,
`service_category@AI`: below) and linked to no record by its sys_id, and an
offering of a business service, which no kind of record is; an offering is read
as a Technical Service when its export has no `service_classification` column.
Another integration's correlation id with an `@` in it sets nothing aside.

## Matching

Four passes, weakest last:

1. **The Terrane id the CI carries as its `correlation_id`.** Every row of the
   CSDM export carries one, so a CI that load made is found by it whatever it
   has been renamed since. A record with no `cmdb_ci_sys_id` yet is reported as
   `UNLINKED_MATCH`, so the sys_id comes back into the model; one that names
   another CI is an `ATTR_MISMATCH` on `cmdb_ci_sys_id`.
2. **`cmdb_ci_sys_id` on the record.** Exact and durable. This is the goal state.
3. **Normalized name, exact.** Case, punctuation and noise words (`system`, `service`,
   `application`, `app`, `platform`) removed. Reported as `UNLINKED_MATCH` so somebody
   records the sys_id and makes it durable. A CI whose name is that of a record already
   linked to another CI is not that record's: it is `CMDB_ONLY`, its note naming the
   record and the CI it is linked to, a duplicate or a sign the link is stale, and the
   record keeps its own standing (`MODEL_ONLY` when its own CI is not in the export).
4. **Name, scored**, 0.86 or more by the engine's matcher (`terrane.match`), and
   only against a record with no sys_id yet. The matcher reads a name as words,
   weighs each by how rare it is among the systems, counts an abbreviation (`gen`,
   `general`) as most of a shared word, adds Jaro-Winkler and the cosine of
   three-letter pieces, and holds two names with different numbers apart
   (`prd-lon-web-01` is not `prd-lon-web-02`). Distinct systems of the sample
   estate score at most 0.825 against each other. Reported as `CANDIDATE_MATCH`
   and **never applied**. A human confirms and records the sys_id.

If two systems normalize to the same name, that is `AMBIGUOUS` and no match is made.
The finding is in the model naming, not in the CMDB.

## Reading the report

| Category | Meaning | Action |
|---|---|---|
| `LINKED_OK` | Linked and agreeing | None |
| `ATTR_MISMATCH` | Linked, one or more fields disagree | Decide per field, per `field_sot.yaml` |
| `UNLINKED_MATCH` | Matched on name or on its correlation id, no sys_id recorded | Record `cmdb_ci_sys_id` |
| `CANDIDATE_MATCH` | Probable match, not applied | Confirm, then record the sys_id |
| `AMBIGUOUS` | Several systems share a normalized name | Disambiguate the model names |
| `MODEL_ONLY` | In the model, not in the export | Either the CI is missing, or the system is stale |
| `CMDB_ONLY` | In the export, not in the model | Either the model is incomplete, or the CI is junk |

**A high `CMDB_ONLY` count is expected and is not a defect in the model.** A CMDB
accumulates print servers, SharePoint sites, decommissioned tools and rows called
`APP-4471`. The sample export in `60_SOURCES/` contains such rows, so the sample
report shows what a real export produces.

Two numbers are worth tracking:

- **Model coverage** — the share of modeled records linked to a CI by sys_id,
  kind by kind. It should climb. It measures how far the two inventories have
  converged. A record counts once however many of its fields disagree; until
  2026-11-25 the figure added the mismatch rows to the agreeing ones, and the
  sample's eight linked systems read as fourteen.
- **`ATTR_MISMATCH` on fields the CMDB is supposed to own.** That is the escalation
  number.

## Per-field source of truth

`60_SOURCES/servicenow/field_sot.yaml` records who wins per field:

```yaml
fields:
  name: model
  status: model
  criticality: model
  environment: model
  cmdb_ci_class: cmdb
```

This file is the migration mechanism. Everything starts on `model` because nothing in
the CMDB is trusted yet. As a field becomes reliable, flip it — one field, as a recorded
governance decision, with no code change. The drift report then reads every difference
on that field as a gap in the model rather than drift in the CMDB.

A sequence for flipping fields:

1. **`cmdb_ci_class` first**, and it already is. It is ServiceNow taxonomy, which the
   model has no reason to own.
2. **`environment` next.** Discovery is usually right about where something runs even
   when it is wrong about what the thing is for.
3. **`status` after discovery is trusted**, because at that point the CMDB knows about
   decommissioning before the architecture team does.
4. **`owner_org_id` only once CMDB ownership is maintained**, which is a
   process question and not a data one.
5. **`criticality` last, if ever.** Business criticality in a CMDB is typically an
   unreviewed default from whoever created the CI.

## Getting to the point where this matters

The reconciliation runs now; the destination — ServiceNow owning the inventory — needs
three things that are not code:

**A shared key.** `cmdb_ci_sys_id` on every system, populated. The drift report gives
you a work list, and `UNLINKED_MATCH` plus `CANDIDATE_MATCH` are the quickest to close.

**A CI creation path that runs at the same time as the model entry.** As long as CIs
are created by a separate process at a different time, the two inventories diverge
faster than reconciliation closes the gap. This is the most important of the three.

**An agreed granularity.** A CMDB models runtime configuration items. This model holds
applications and services. `SYS-CARDSVC-API` is one entity here and could be forty CIs
there. Reconciliation is at the application layer, and the `sys_class_name` filter is
where that boundary gets drawn. Agree it in advance, including whether a load balancer
counts as an application.

## CSDM: the estate written out

`terrane export csdm` writes the estate as ServiceNow's Common Service Data
Model holds it: a CSV per CSDM table and one of CI relationships in
`70_ARTIFACTS/export/csdm/`, for an import set and a transform map per file.
Files out, never a write in; the Safety section below holds for it word for
word. `terrane refresh` writes it with the other seven exports.

| Terrane | CSDM 5 | Joined by |
|---|---|---|
| capabilities | Business Capability, `cmdb_ci_business_capability`, the tree in its Parent field | Provided by::Provides a business application |
| systems | Business Application, `cmdb_ci_business_app` | Uses::Used by an information object |
| a system that names its environment | Application Service, `cmdb_ci_service_discovered`, named for both | Consumes::Consumed by, from the business application |
| business_objects | Information Object, `cmdb_ci_information_object` | — |
| tech_services, by `service_category` | Technology Management Service, `cmdb_ci_service_technical` | its offerings' Parent field |
| tech_services | Technology Management Service Offering, `service_offering`, classed Technical Service | Contains::Contained by the application services of the systems that use it |
| org_units | Group, `sys_user_group`, as the managing group | — |

Which table, column and relationship type each thing becomes is data, not code:
`60_SOURCES/servicenow/csdm.yaml`, which an estate may copy and change. It was
checked on 2026-11-25 against the CSDM 5 white paper and the Brazil release's
docs. The tables and relationship types are confirmed there; the column names
are not, since the docs show forms' labels, so the mapping gives ServiceNow's
usual name for each, to check against an instance's dictionary before a first
load.
The docs disagree on one relationship: the white paper's figure has a business
application Uses::Used by its application service, while its prose, the
product's docs and its Enterprise Architecture timelines still expect
Consumes::Consumed by. The mapping writes Consumes, and the change is a word.

Every row carries the record's Terrane id as `correlation_id`, the column a CI
keeps for another system's key. A transform map coalesces on it, so a second
load updates what the first made rather than doubling it; through the IRE the
same value is the source native key under a data source named Terrane. In the
relationships file, `parent` and `child` are correlation ids, resolved with
`correlation_id` as the referenced value field. When the CIs come back in an
export, the reconcile's first pass finds each by it.

Some rows are worked out, each from facts the model holds: the application
services; a technology management service per service category ("Network
services"), which the technology services in it are offerings of; and a
business application's use of the business objects held by the stores it reads
and writes, beside the ones it is said to use. A technology service tagged
`network-fabric` (a subnet, a VPC, a gateway) is not an offering: it is
infrastructure a CMDB discovers as a CI of its own class.

Left out of this first cut, and said in the export's README: products, whose
nearest CSDM record is a business service and a product is not one; interfaces,
since CSDM draws one application service depending on another and the model
does not record which way an interface's dependency runs; data assets, which
are discovered CIs of their own classes; the lifecycle quarters, since CSDM
keeps the stage a record is in and not the dates it moves (the stage comes from
the status); and owners as people, since the model names teams.

## Safety

The adapter is read-only by construction. It takes a file path, opens it for reading,
and writes only into `70_ARTIFACTS/`. There is no ServiceNow credential, no client and
no write path anywhere in `50_ENGINE/terrane/cmdb.py`, and a test asserts that
reconciliation does not mutate the loaded model.

Keep it that way. A write-back to ServiceNow is a different project with a different
approval, and once this becomes bidirectional nothing in the code enforces the "model
is authoritative" position.
