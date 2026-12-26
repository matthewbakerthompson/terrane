# AAC-06 — Reconciling with ServiceNow and Backstage

Two other catalogs describe the same estate: ServiceNow's CMDB, covered first, and
[Backstage](#backstage-a-second-reconciled-source), after it.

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
terrane cmdb drift --export 60_SOURCES/servicenow/sample_cmdb_ci_export.csv
```

Writes `70_ARTIFACTS/cmdb/drift_report.md` and `drift.csv`. `terrane render`
writes the same two from the sample exports whenever it runs, so the committed
report is regenerated with the diagrams and CI's staleness check covers it.
The app's **Drift** panel is the same reconciliation, read-only, off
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

## Backstage: a second reconciled source

A Backstage software catalog is compared with the model the same way, and for
the same reason: the catalog is what the engineering teams keep, the model is
what the architecture team keeps, and the drift between them is a work list for
both. The drift report writes nothing to Backstage and nothing to the model;
the pull (below) is the one command that writes, and only into the model.
[Terrane and Backstage](../docs/BACKSTAGE.md) is the same subject step by step; this
section is what each step does and why.

```bash
terrane backstage drift --catalog ~/backstage-catalog.json --out ~/backstage-drift
terrane backstage drift --url https://backstage.example.com --out ~/backstage-drift
```

The catalog comes in as a saved file, or is read from Backstage's catalog API
with a token taken from the environment variable `BACKSTAGE_TOKEN` and nowhere
else (`60_SOURCES/backstage/README.md` says how to get either, and how to set
the token without leaving it in the shell's history). Either way the command
writes `drift_report.md` and `drift.csv` into the folder `--out` names.
Without `--out` that folder is `70_ARTIFACTS/backstage/`, where `terrane
render` writes the same two from the sample catalog kept beside the settings,
so the committed report moves with the model; while the estate keeps that
sample, any other catalog needs `--out`, and the command says so and stops.
An entity the catalog lists twice is read once, as first listed, and the
command says how many repeats it left out. **Settings > Sources** lists the
folder as a comparing source beside the CMDB's, counted from that file; the app
never reads from an address, and Checks' Drift tab is still the CMDB's alone.

Entities are matched to records by kind: a System to the systems, a Group to the
org units, a Domain to the products, and an API to the offered interfaces and to
the interfaces (the export writes an API for a connection through no offered
interface). The interfaces are compared only once an API links one of them: an
API per connection is the export's convention, no catalog teams write has one,
and counting every connection as missing from such a catalog buried the
findings. The link is kept in a field of its own, `backstage_ref`, holding the
entity's reference (`system:default/sys-cardsvc-api`), as `cmdb_ci_sys_id` holds the
CI's. Four passes, weakest last, as for the CMDB:

1. **The annotation `architecture-as-code/id`** equals a record's id. Every
   entity Terrane exported carries it, so it is linked already.
2. **The record's `backstage_ref`** equals the entity's reference.
3. **Normalized name, exact**, against the entity's title and then its name.
   Reported as `UNLINKED_MATCH`: annotate the entity, or pull, which writes
   `backstage_ref` on the record. Several records sharing the name are
   `AMBIGUOUS`, as is an entity two records' `backstage_ref` both name.
4. **Name, scored** by the same matcher at the same threshold, only against a
   record nothing links yet: `CANDIDATE_MATCH`, shown and **never applied**.

Several entities claiming one record are weighed by how they claim it. When
exactly one claims it explicitly, by the annotation or by the record's
`backstage_ref`, that one is linked, and an entity that only shares the
record's name is matched as if the name pass had found nothing. Claims of
equal strength, several explicit or several by name, are all `AMBIGUOUS`:
Backstage holding a record twice is the finding. On a linked pair the
name, description, owner (the entity's owning Group through its own link) and
lifecycle are compared, and for a System its Domain against the product that
includes it; `60_SOURCES/backstage/field_sot.yaml` says per kind and per field
which side wins: every field of a record the model authors starts on `model`,
and every field of a software component is Backstage's. An owner or Domain
that resolves to no linked record is not compared: an unlinked Group read as
a disagreement on every system it owned. Text is compared as a record's file
holds it, on one line, so a description Backstage wraps over several lines
agrees with the same words in the model, in the report as in the pull.

A software component is compared as the pull would bring it up to date: on
every field the pull keeps (its system, owner, status, type and the two
addresses as well as its name and description), each difference an
`ATTR_MISMATCH` that Backstage wins. A linked Component the pull would hold
back is one row on the field it is held on, whose note is the pull's own
reason: `UNRESOLVED_REF` when it names a System or Group the model links
nothing to, `UNMAPPED_VALUE` for a lifecycle word with no entry, and
`HELD_BACK` for the rest. So after a pull the report lists nothing for a
software component that the next pull would change by itself.

Five categories are the catalog's own; the rest read as the CMDB's do.

| Category | Meaning | Action |
|---|---|---|
| `BACKSTAGE_ONLY` | In the catalog, not in the model | Either the model is incomplete, or the entity is not architecture. Never created in the model, except a Component, which a pull adds as a software component unless it holds it back, and a Group that owns a software component a pull adds or re-owns, which the pull brings in as an org unit |
| `UNMAPPED_VALUE` | A lifecycle word `source.yaml`'s `lifecycles` has no entry for | Give the word an entry, then run again. A status is never guessed |
| `UNRESOLVED_REF` | An owner or Domain that names no Group or Domain in the catalog, one that links to no record, or an entity of another kind (a user as an owner, for one); for a software component, a System or owning Group the model links nothing to | Link the System, Group or Domain first, unless the note says a pull brings the Group in (it does for a Group that owns a software component the pull adds or re-owns); then the comparison can be made. The pair still counts as linked |
| `HELD_BACK` | A linked Component a pull holds back for another reason: no system, owner or lifecycle, an owner that is a User, a system that is not a System | Put right what the note names, in Backstage or in the model, then pull again |
| `CONNECTION_MISSING` | Two systems whose software components depend on each other in Backstage (`dependsOn`, `consumesApis`), with no connection between them in the model | Ask the teams what the connection is and record it as an interface. A dependency says that two systems talk, not how, so a pull never makes one |

A kind the catalog holds no entity of is not reconciled, as with the CMDB's
tables. Entities in another namespace and of another kind are counted and set
aside. A Component is reconciled against the software components: one the
model lacks is `BACKSTAGE_ONLY`, and its note says what a pull would do with
it, "a pull adds it" or "a pull holds it back" with the reason; a software
component no Component links is `MODEL_ONLY`, and its note says when a pull
would retire it.

### Software components and the pull

A **software component** is a unit of code with a repository and an owner, as
Backstage's Component is: `SWC-` and the Component's name (`payments-api`
gives `SWC-PAYMENTS-API`), with the system it is part of (`system_id`), the
team that owns it (`owner_org_id`), its status, its type as Backstage writes
it (`service`, `website`, `library`), where its code is (`repository_url`)
and its page in Backstage (`catalog_url`). A system's box offers the diagram
of its software components, each in a box for the team that owns it.

They come into the model by a pull, and by nothing else that reads Backstage:

```bash
terrane backstage pull --catalog ~/backstage-catalog.json --dry-run --picture ~/pull.svg
terrane backstage pull --catalog ~/backstage-catalog.json
```

`--url` reads the catalog from Backstage itself, as the drift report does. The
pull matches the catalog by the passes above and makes one plan, which the
dry run prints, `--picture` draws against the estate, and the real run prints
and writes:

* **Adds** a software component for each Component whose system is linked to
  a system of the model and whose owner and lifecycle resolve. An owning
  Group no org unit links to comes in as an org unit (`ORG-` and its name)
  with the first software component it owns, added or re-owned, and only
  then: a directory of
  hundreds of Groups brings in the few that own something.
* **Links**: writes `backstage_ref` on every record the passes link that does
  not carry it yet, systems, org units, products and offered interfaces
  included.
* **Updates** a field of a linked record that differs from the catalog, only
  where `field_sot.yaml` gives the field to Backstage. For a software
  component that is every field; a field Backstage no longer has is taken off
  the record, not written empty. A system's `product` is the exception: it is
  the product that includes the system, set on the product, so a pull never
  writes it, and says so when `field_sot.yaml` gives it to Backstage.
* **Retires** a software component whose Component is gone: `status` set to
  `Retired`, the file left where it is. One that comes back takes its
  lifecycle's status again.

* **Keeps the dependencies**: what each Component says it depends on, and
  which APIs it provides and consumes, as relations of the software
  components in `10_MODEL/relations/backstage.yaml`. The pull writes the
  whole of that file, so a row of your own goes in another file of the
  folder; a file of that name it did not write is left alone, and said. A dependency whose other end the model does not hold, or on
  a Resource, is left out and said. A system's software components diagram
  draws them, and impact analysis follows them.

What the plan never does, whatever the catalog says: create a system, apply
a `CANDIDATE_MATCH`, overwrite a record no Component links to, or delete a
file. Each Component it cannot place is **held back** and listed with a
sentence saying why and what would settle it: no system, a system linked to
no system of the model, an owner that is not a Group, is no Group in the
catalog, could be more than one org unit or is only a close name for one, a
lifecycle word with no entry in `lifecycles`, an id another record already
holds, or several Components with equal claims on one record.

**Retiring is guarded,** since a catalog that is a slice of the real one (a
kind filter, one team's export) reads as most of the estate gone. Only
software components of the namespace read are considered; a catalog holding
no Component retires nothing and says so; a read from `--url` that fails part
way writes nothing; and a pull that would retire more than a fifth of the
software components the model holds prints the whole plan as the dry run
does, so what `--confirm-retire` would also let through is seen, writes
nothing and exits 2 unless `--confirm-retire` is given. A dry run that would
meet the guard says so, with how many it would retire of how many.

**A link cannot always be written where the record is.** A record a shape
makes, a product's system or offered interface, is made again from the shape
each time the model loads; a record in a file an import rewrites whole, the
business layer's org units, would lose the line at the next import. The pull
changes neither: on every run it prints one `cannot link ... in its file`
line with the reason, which names where the line belongs, and says that the
record is matched for this pull all the same, by the annotation or by its
name; it writes the rest and exits 0. The line goes where the reason says,
by hand, once: a `backstage_ref` in the product's `overrides` for the record
its shape makes, beside the `cmdb_ci_sys_id` that sits there for the same
reason, or a `backstage_ref` in the import's source. After that the record
carries the link, and the pull plans nothing for it. A record whose file no
longer reads, or no longer holds it, since the model was loaded is refused
with the reason, never written from the loaded copy.

Each record a pull writes is read back from the text made for it before
anything is written, so a value the YAML writer cannot carry is refused and
named rather than written wrong. Run twice on the same catalog, the second
pull writes no file. `terrane validate` afterward is the gate, and `terrane
diff` shows the change in git's terms.

### Before the first pull

A pull writes what the drift report already shows, so read the report first.

* **Run `terrane backstage drift` and read the System rows.** A Component
  comes in only under a System the model links, and every Component of an
  unlinked System is held back. An exact name is enough to link: a System
  whose title (or name) is the name of one system, and of no other, is
  linked by the pull, which writes the `backstage_ref` itself.
* **A `CANDIDATE_MATCH` is never applied.** If the close name is the record,
  put `backstage_ref` on the record by hand, naming the entity the row
  names, and pull again; if it is not, leave it.
* **Add your organization's lifecycle words to `source.yaml`.** A Component
  whose lifecycle has no entry in `lifecycles` is held back, never given a
  guessed status. A `lifecycles` block replaces the usual words whole, so
  list them all.
* **Expect `cannot link` lines** for records a shape makes or an import
  rewrites. They mean the pull matched the record and could not write the
  link to its file; the reason says where the `backstage_ref` line goes (the
  product's `overrides`, or the import's source), and the line is printed on
  every pull until it is there.
* **Expect the retire guard on a small estate.** With seven software
  components, two gone from the catalog is more than a fifth, and the pull
  stops. `--confirm-retire` is for a catalog known to be whole: it tells the
  pull the Components it no longer finds are gone, not merely left out of a
  slice.
* **A rename in Backstage keeps the record only while the title is
  unchanged.** The new name matches the old record by its title, and the
  pull rewrites its `backstage_ref`. Rename and retitle at once (or rename a
  Component that has no title, whose name is its title), and the old record
  is retired and a new one added under the new name.
* **An entity listed twice is read once**, as first listed, and both
  commands say how many repeats they left out.

### Terrane in Backstage

`terrane export backstage` writes the catalog the other way,
`70_ARTIFACTS/export/backstage/catalog-info.yaml`: the org units as Groups,
the products as Domains, the systems as Systems and the offered interfaces
as APIs, of the kinds `publish` names in `source.yaml`, and never a software
component, which is Backstage's own. One thing stays one entity: a record
linked to an entity of another name than the export would give it is left
out, since Backstage has it already, and whatever points at it names that
entity. With `app_url` set, each entity links to its record and its diagram
in Terrane.

Two settings on Backstage's side are needed. A stock one takes in only
Components, Systems, APIs, Resources and Locations, so its `catalog.rules`
has to allow `Domain`, and `Group` where the export publishes them. And the
file is registered from where Backstage can read it, a repository as a rule;
a file on disk is for trying it out.

**`--docs` puts the diagrams there.** With it the export also writes a
TechDocs site beside the catalog: a page for each product and system, with
its architecture diagram, what it calls and what calls it with links from
page to page, its data and its software components. Each System and Domain
the export writes points at its own page, so its TechDocs tab in Backstage
opens on it, with no plugin to install. For one Backstage keeps under a name
of its own, the site's "Pages to turn on" has the two lines its team adds.
One Component, `terrane-architecture`, holds the
pages; `docs_owner` in `source.yaml` says which team owns it. A pull and the
drift report pass over it. The pictures are as fresh as the last export, so
run it where the model's own checks run and commit or publish what it
writes.

```bash
terrane export backstage --docs --out ../architecture-portal
```

**`terrane backstage check` is for a service's own pipeline.** It holds a
`catalog-info.yaml` against the model and says there what a pull would
otherwise say weeks later: no system, a system the model does not have (with
the one probably meant), no owner, a lifecycle word the estate does not
read, a `dependsOn` Backstage would refuse. Those are errors, and the
command exits 1. A team the model has not met and a connection the model
does not record are warnings. In a service's pipeline, with the estate's
repository checked out beside it:

```bash
pip install terrane
terrane --root ../architecture backstage check catalog-info.yaml
```
