# A LeanIX inventory, as exported

Halbrook Flow Controls' LeanIX inventory, in the shape LeanIX's Inventory
exports it, and the mapping that brings it into the model. Halbrook is made up:
a maker of industrial pumps, valves and actuators on SAP ECC, and the third
estate's company ([`90_EXAMPLE/halbrook-flow`](../../90_EXAMPLE/halbrook-flow/README.md)).
Every value is invented, and the workbooks are **illustrative**, not a real
workspace's export.

| File | What it is |
|---|---|
| `applications.xlsx` | Nineteen applications: criticality, functional and technical fit, the capabilities each realizes, the IT components it runs on, the data objects it uses, and, for the two ECC enhancements, the parent they are deployed in |
| `interfaces.xlsx` | Twelve interfaces, each with its provider application, its consumers and the data objects it carries |
| `business_capabilities.xlsx` | Twenty-nine capabilities in two levels, each child naming its parent |
| `it_components.xlsx` | Eight IT components: the SAP application server, the databases, the platforms |
| `data_objects.xlsx` | Nine data objects |
| `mapping.yaml` | Which column is which field, which value is which of the model's, and which columns are rows of a relation |

Each workbook is laid out the way LeanIX documents its Excel export: one fact
sheet type per file, the attribute's technical key in row 1 and its translation
in row 2, records from row 3, and a relation as a column headed by its key whose
cells hold the targets' display names separated by `;` (a child's display name is
its parents' names and its own joined by ` / `). The keys used -- `id`, `type`,
`name`, `displayName`, `description`, `businessCriticality`,
`functionalSuitability`, `technicalSuitability`, `relToParent`,
`relApplicationToITComponent`, `relApplicationToBusinessCapability`,
`relApplicationToDataObject`, `relInterfaceToDataObject`,
`relProviderApplicationToInterface`, `relConsumerApplicationToInterface` -- and
the values of the criticality and fit fields are taken from LeanIX's own
documentation, now at help.sap.com/docs/leanix/ea. Three things that
documentation does not show are left out rather than guessed: the columns of the
five lifecycle phases, the relation to the owning organization, and an IT
component's provider. The mapping has a commented line for each, to fill from a
workspace's own export (its first row, or `Get Data Model` on the Integration
API's processor page). LeanIX's ids are random; these are made from the names,
so that `50_ENGINE/tools/make_leanix_sample.py`, which writes the workbooks,
writes the same bytes every time, and the tests hold it to them.

Into an empty model, after giving it the one owner the mapping assigns
everything until the organization column is mapped (`ORG-IT`):

```bash
cd 50_ENGINE && python -m terrane import csv --from ../60_SOURCES/leanix --map ../60_SOURCES/leanix/mapping.yaml
```

It makes nineteen systems, twenty-nine capabilities, nine business objects, eight
technology services, twelve offered interfaces and fifteen interfaces through
them, and seventy-seven relation rows. Nothing is held back and no column is left
out. What LeanIX calls an interface is owned by one provider application and used
by any number of consumers, which is what the model calls an offered interface;
each consumer is an interface through it, named for the consumer --
`ECC Sales Order Service (Salesforce CPQ)` -- and running from the consumer to
the provider. Provider and consumer are ownership in LeanIX, not the way the data
goes, so no integration style is set; that, the connection kind and the
lifecycle quarters are what the third estate added by hand.

LeanIX stays the inventory of record. Terrane draws from it and governs what it
draws, and a later export comes in through the same mapping: a fact sheet's id is
kept on the record it made, so an application renamed in LeanIX is found as the
record the model already holds rather than made a second time.
