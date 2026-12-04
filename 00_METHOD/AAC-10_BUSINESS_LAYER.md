# AAC-10 — The business layer

The capability map, the value streams and the org structure are not authored
here. They are authored in the business architecture repository, in workshops
with the people who own the work, and imported.

## Why it is imported and not owned

Two repositories held capabilities. This one had nine, written to make the
application landscape draw; that one has a hundred and ninety-four, agreed with
the business. Both were called `capabilities`, and a system here realized a
capability the business had never heard of.

A shared metamodel did not prevent that; shared ids do. So the ids are taken
verbatim: `CAP-CRED` means Credit Decisioning & Portfolio Management on both
sides, and a sentence about it means the same thing in either repository.

```
python 50_ENGINE/tools/import_business_layer.py --from ../process-studio
```

It runs one way, by hand rather than on every build. The business layer changes
after workshops rather than with commits, and a build should not rewrite the
model whenever a sibling repository changes.

Nothing about the application or technology estate is touched. What the import
rewrites is `10_MODEL/capabilities/`, `10_MODEL/value_streams/`,
`10_MODEL/value_stream_stages/`, `10_MODEL/org_units/`, `10_MODEL/policies/`,
`10_MODEL/controls/`, `10_MODEL/business_objects/`, and the relation files it
owns. Which store holds each business object stays here: the stores are this
estate's.

## What arrived, and what it cost

| | |
|---|---|
| Capabilities | 194 — 22 level-0 domains, 136 level-1, 36 level-2 |
| Value streams | 9, with 60 stages between them |
| Org units | 40 |
| Stage-to-capability links | 139 |
| Policies and controls | 10 and 40, the governance register. See [AAC-13](AAC-13_GOVERNANCE_LAYER.md) |
| Capability-to-control and -policy links | 237, derived through the processes the business layer holds (the processes themselves came across later, with the estate side, below) |

The nine capabilities and eight org units authored here were replaced, and
every reference to them re-pointed. That mapping is a judgment and is worth
recording, because it was made from the descriptions rather than the names —
the two sets were written independently and the names do not line up:

| Was | Now | |
|---|---|---|
| `CAP-ACCOUNT-SERVICING` | `CAP-SERV` | Customer Servicing & Care |
| `CAP-CARD-ISSUING` | `CAP-ORIG-06` | Account Establishment & Card Issuance |
| `CAP-COLLECTIONS` | `CAP-COLL` | Collections & Recovery |
| `CAP-CREDIT-DECISIONING` | `CAP-CRED` | Credit Decisioning & Portfolio Management |
| `CAP-CUSTOMER-ANALYTICS` | `CAP-DATA-04` | Analytics, Reporting & BI |
| `CAP-CUSTOMER-IDENTITY` | `CAP-SEC-01` | Identity & Access Management |
| `CAP-DISPUTE-MGMT` | `CAP-FRAUD` | Fraud, Disputes & Chargeback Management |
| `CAP-PAYMENT-PROCESSING` | `CAP-PAY` | Payments & Transaction Processing |
| `CAP-REGULATORY-REPORTING` | `CAP-FIN-04` | Regulatory & Financial Reporting |

Card issuing landed under originations rather than staying a domain of its
own, because in this capability model issuing a card is a step in establishing
an account. An organization that treats issuing as a business in itself changes
the map.

Org units resolve to the accountable business unit rather than to a technology
team — `ORG-PAYMENTS-ENG` became `ORG-PAYMENTS`, Payments Operations — because
`owner_org_id` answers "who do I call", and in an incident that is not the
build team. One exception is stated in the mapping script rather than inferred:
a credit underwriter reports to credit risk, not to compliance.

## The estate side of the business layer

The second import brings across what the business layer records about the
estate: the process inventory, the systems and data the processes were mapped
against in workshops, and what each process touches.

| | |
|---|---|
| Processes | 264, every one Proposed, with its value stream, owner, criticality, trigger and frequency: 210 at the second import, and 54 drafted on 2026-11-25 so every capability below the domains has one. The steps, the flows and the BPMN stay in the business repository |
| Harvested systems | 43 that this estate did not hold, Proposed and Medium until someone who owns one says otherwise; on 2026-11-25 they and the thirteen role slots the new processes named were promoted into files of their own, each with a company domain and an environment, still Proposed. Seventeen more are the same thing under another id and are mapped instead, eleven of them roles the layer named for a product the estate had already built or bought |
| Harvested data assets | 18, each naming the system that is its source of truth |
| What a process touches | 1,441 rows: the capabilities it supports, the systems it uses and in what role, the data it uses and how, the controls and policies on it |
| Realizations | 296 derived: a system a process uses in the Primary role realizes what that process supports, unless the estate already says so by hand |
| Framework placements | 288: where in BIAN, ITIL, CRI, DMBOK or APQC each capability sits, as a path in the framework's own terms, read against the framework's outline (AAC-12) |

Two rules apply. **Aliases, not duplicates:** where the two
repositories name the same system differently, `60_SOURCES/business_layer/aliases.yaml`
says so, and a process lands on the id this estate uses; `SYS-CORE` in the
business layer is `SYS-CORE-LEDGER` here, and it arrives once. A
placeholder that is not a system, "manual, no system", is excluded with
every row that names it. **Harvested is a status:** a harvested system
carries `source: Business architecture repository`, sits in
`10_MODEL/systems/from_business_layer.yaml`, and is promoted by moving it
into its own file with a hosting, an account and a tier. The import will
not write it again once it is held.

With it the model records reach: a system's reach across the organization is
the processes that use it and the capabilities those support. The
`system-processes` view draws it, `process-systems` draws a process against
the estate, and the capability alignment diagrams carry the processes and the
framework references.

## Two fields, not one

`abstraction_level` is the TOGAF one and already meant something here.
`capability_level` is the map level: L0, L1, L2. They answer different
questions, and a capability map is conceptual at every level of itself, so the
map level needs a field of its own.

`Proposed` was added to the status vocabulary for the same reason. Proposed is
drafted and not agreed; planned is agreed and not built. Every capability in
this map is proposed — it is a straw man drafted for a workshop, not a ratified
model.

## Why the map has no tiers

The business architecture repository bands the top of its map in three
tiers, Direct, Core and Enable, and until 2026-11-28 Terrane carried them as
`capability_tier` (renamed Strategic, Core and Supporting on 2026-11-23) and
drew the capability map in those three bands. The owner dropped them on
2026-11-28, and the field with them; the import no longer reads the column.

The business architecture repository's method document describes it:

> The tiering is a communication device: it lets an executive see at a glance
> which capabilities are differentiating and which are table stakes. It carries
> no structural meaning in the metamodel beyond ordering.

It is a practitioner convention, not a standard. TOGAF does not define it.
BIZBOK defines no tiers. BIAN does not use it: its own levels are business
areas, business domains and service domains. The nearest formal antecedent is
Porter's value chain, a two-way split of primary and support activities
rather than a three-way one. Three things decided it: it carried no meaning
the model used, by its own method's account; what it set out to show, which
capabilities are differentiating and which are table stakes, is what
`strategic_importance` says of each capability, which the map is colored by,
where a tier said it coarsely of a whole domain and the two could disagree;
and as the map's top band it read as a framework level and stood where none
is. The map now draws the 29 domains directly, and the frameworks report
sections its rows by `architecture_domain`, Business, Data and Technology,
which follows which frameworks cover what.

`strategic_importance` is a judgment too, recorded in a straw-man model
drafted for a workshop, and no assessment has been made of it; the grid below
reads importance against maturity, so its guidance is only as good as the two
ratings it is given.

## The company's own business domains

A company's leadership often sees the business in a handful of words of its
own, engagement, decisioning, fulfillment and the like, that cut across the
map's domains rather than regroup them: credit decisioning in one, credit
line servicing in another. The map stays as BIZBOK shapes it, and auditors
and other technology groups keep reading it through BIAN and the other
frameworks; the company's words go over it.

It is one field. `company_domain` on a capability is its business domain,
and a capability that names none takes its parent's. A domain of the map is
assigned once and its capabilities follow; a capability that sits elsewhere
says so itself, which is how one domain of the map comes to stand in two of
the company's. Remapping the company is editing the domains' values, not
every capability's, in the app's form, in the workbook or in the YAML. The
inherited value is worked out when a view is drawn and never written onto
the record (`50_ENGINE/terrane/rollup.py`).

`company_domains` in `10_MODEL/model.yaml` lists them in the order the
company reads them, each a name or a name with a line on what it means:

```yaml
company_domains:
  - Engagement
  - name: Decisioning
    description: Who gets credit, on what terms, and when it changes
  - Fulfillment
```

With the list, Capability Map by Business Domain reads in that order, and
the capability map and its heat maps put their domains in that order too,
by the business domain each one carries and then by name, so related domains
sit together; the order is the only change, the map drawing no business-domain
headings as Capability Map by Business Domain does, and without the list the
domains go by name. The form and the workbook offer the names rather than take one typed, and two
warnings say what a remap left behind: `company_domain.unknown`, a
capability naming a domain the list lacks, and
`capability.no_company_domain`, a level-1 capability in none, by its own
value or a parent's. Without the list, a business domain is whatever the
capabilities say, and nothing is asked.

A domain may list the subdomains the company divides it into, and then a
record's `company_subdomain` is one of its domain's:

```yaml
company_domains:
  - name: Servicing
    subdomains: [Payments, Disputes, Statements]
```

A third warning, `company_subdomain.unknown`, says a capability or a system
names a subdomain its domain does not list. The systems carry both fields
too, each its own: that is the crosswalk from what runs to how the company
is cut. The canvas sets them on a system from the two lists, the subdomain
from its domain's, and Systems by Company Domain draws every system under
its domain and subdomain. In the card issuer a system's are those of the
capabilities it realizes, the most of them, and a system that realizes none
keeps the company's word for the domain it was filed under; a system a
product's shape makes takes its product's domain, and no subdomain yet.

In the card issuer the field arrives with the business layer, written on
every capability in the source; the import writes it only where a
capability differs from its parent, so 42 of the 266 say one: the 29 domains
and 13 that sit elsewhere, Account Maintenance in Servicing while its
domain, Card Account Management, is in Card Operations. Twelve domains are
listed. Eleven of the thirteen sit under Card Operations' four domains, which
hold no other level-1 capability, so the map draws eleven bands; that is a
finding about the source's assignment, not a gap in the drawing.

The editable exports (ArchiMate, draw.io, C4-PlantUML) write the business
domain a capability names itself, not the one it takes, so a round trip
leaves the record as thin as it was; Structurizr's groups, search and the
drawings use the inherited one.

## Assessing a capability

The business repository's method (BA-03 sections 4 and 6) keeps two axes apart
and draws a heat map of one thing at a time. Terrane follows it.

**Maturity is rated by the capability's owner, on evidence, and the map is
unrated until they do.** `maturity_level` runs from 0 None (not performed)
through 1 Initial, 2 Repeatable, 3 Defined and 4 Managed to 5 Optimized, each
level with the evidence BA-03 section 4.1 asks for, and `maturity_basis` says
what the rating rests on. Nothing here drafts a rating: a rating needs evidence
the model does not hold (whether a procedure is followed, measured, improved),
and a plausible number in every box is worse than an honest gray map. A rating
is set one capability at a time, in the record editor or a reviewer's workbook,
never on many at once. The checks are `capability.maturity_scale` (an error)
and `capability.maturity_no_basis` (AAC-02).

**The other axes are facts the model already holds**, worked out each time a
view or workbook asks (AAC-04): system coverage through the processes that
support a capability (BA-05 section 2.1; a process whose only system is
SYS-MANUAL is done by hand and reads Manual; Full says a system is present, not
that it serves well, which is fit and is assessed), process risk, duplication
(how many systems realize it; BA-05 section 5.2 warns that two systems serving
different clients under contract are a boundary, not a duplicate) and
investment (open work packages building or changing a system that realizes
it). Each counts upward: a capability reads what it and the capabilities
beneath it hold, and a domain at the top of the map is drawn as a heading, not
a tile, so a system's link to a whole domain, with nothing beneath it in that
domain, counts on none of these maps; `capability.realized_at_domain` (AAC-02)
says so, and asks for the capabilities it realizes instead. On the
card issuer coverage reads Full on every level-1 capability, because every
process the business repository imports names the system that performs it;
the view says so rather than claiming the business is covered.

**Importance against maturity** places each capability on BA-03 section 4.3's
grid: Invest and Protect for what the business competes on, Remediate and
Sustain for what it must do well, Buy or outsource and Rationalize for what
must simply work, low maturity being 0 to 2 and high 3 to 5. Importance's two
values from other methods read as the nearer row, Advantage as
Differentiating and Parity as Essential. A capability is Not rated until both
axes are. The view draws it as a grid, importance as the rows and maturity's
low and high as the cells, every cell drawn and saying its guidance when
nothing sits in it; a capability whose maturity is not yet rated sits below
the cells of its row.

The workbook `terrane export excel` writes and the one `terrane pack --excel`
sends carry the rating and its basis as columns to fill, the rating offered as
a list of the six levels, and the worked-out axes beside each capability's
frameworks, read-only and dropped when the workbook comes back.

The estate workbook and the Model page's table also say what the map says of
each capability. `company_domain` is the business domain it is in, its own or
its parent's, with `company_domain_from` beside it naming the capability an
inherited one comes from; read back, a cell that says what the capability
already inherits is no change, so a domain remapped in Excel carries its
capabilities instead of pinning them. For the framework the capability map
opens on, the levels of each capability's places down to the level the
framework is counted at are columns: `bian.business_area`,
`bian.business_domain`, `bian.service_domain`, one per placement in the same
order in each, said once where all share a level. And each framework with an
outline and something placed in it has a sheet of its own in its own levels
and order (`BIAN 14`, `CRI 2.0`, `ITIL 4` and the rest): every service
domain, category or practice once per capability placed in it with the
capability's map domain and business domain, and once alone, in gray, when
nothing is, so the gaps show (`50_ENGINE/terrane/placements.py`). Written out
its own values only, the workbook had shown 224 of the sample's 266
capabilities with no business domain, and BIAN as one cell with nothing
above the service domain.

## The views

| View | What it answers |
|---|---|
| `capability-map` | All 169 level-1 capabilities in their 29 domains, on one page |
| `capability-rollup` | The same capabilities as the company sees itself: a band for each of its business domains, in its order, the map's domains in each |
| `frameworks` | Every framework against every domain: how firmly each domain follows it, and how many of its capabilities are placed in it |
| `value-streams` | The nine streams and their stages, in order, each with its exit criterion |
| `value-stream-capabilities` | One stream, its stages, and what each stage depends on |
| `capability-realization` | Which systems realize which capabilities, every system but a retired one — drawn from the systems outward, so only realized capabilities appear; one no system realizes reads None on Capability Duplication |
| `capability-maturity` | The map colored by maturity, gray while unrated |
| `capability-coverage` | The map colored by system coverage |
| `capability-risk` | The map colored by the highest risk of each capability's processes |
| `capability-duplication` | The map colored by how many systems realize each capability |
| `capability-investment` | The map colored by the open work packages reaching each capability |
| `capability-assessment` | Each capability in its cell of the importance-against-maturity grid, all six cells drawn, the empty ones saying their guidance; the unrated below the cells of their row |

A capability map has no arrows on it. The nesting is the structure, and
dependencies between capabilities belong in a process model rather than on
the map.

The opposite question — capabilities nothing realizes — is answered by
**Coverage** as a list rather than a diagram: a diagram shows what is there,
and a report shows what is not.

## Two engine changes it forced

**Grouping by a reference field labels the boundary with the name.**
`group_by: value_stream_id` drew boxes labeled `VS-ACQUIRE-CUSTOMER`. It now
resolves the reference and uses the name, which labels the ownership view's
boundaries by name as well.

**`order_by` on a view.** Nodes inside a boundary were always sorted by label,
which is right for a landscape and wrong for anything with a sequence in it: a
value stream came out alphabetically, so *Configure Platform* preceded *Qualify
Opportunity*. `order_by` names the field the nodes are sorted by instead.
