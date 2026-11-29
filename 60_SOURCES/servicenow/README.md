# ServiceNow inputs

Read-only. Nothing in this folder is written to ServiceNow, and nothing here is written
back into the model. See [AAC-06](../../00_METHOD/AAC-06_CMDB_RECONCILIATION.md) for
the reasoning.

| File | What it is |
|---|---|
| `sample_cmdb_ci_export.csv` | A sample `cmdb_ci` export of applications, deliberately messy. Print servers, a SharePoint site, a decommissioned tool and a row called `APP-4471` are all in there on purpose, because a clean sample would make the tooling look better than the situation is |
| `sample_business_capability_export.csv` | A sample export of CSDM business capabilities: four loaded from `terrane export csdm`, so carrying their Terrane id as `correlation_id`, one renamed since; one matching by name, one plural that is only a candidate, and two that are nobody's |
| `sample_information_object_export.csv` | The same for information objects, against the business objects: one classified differently in each, and two junk rows |
| `sample_technology_service_export.csv` | Technology service offerings against the technology services, with a business service's offering, a category's technology management service and an application service among them, as an unfiltered export has |
| `field_sot.yaml` | Per-field source of truth. Everything starts on `model`. Flipping a field to `cmdb` is a governance decision recorded here, and needs no code change |
| `csdm.yaml` | How `terrane export csdm` writes the estate as CSDM 5's tables and CI relationships: which table each kind goes to, which column each field fills, which relationship type each relation is. The tables and relationship types are checked against ServiceNow's docs; the column names are the usual ones for the docs' labels, to check against an instance before a first load. An estate may keep its own copy at the same path |

## Getting a real export

A saved list export of each table as CSV: `cmdb_ci_business_app` (or `cmdb_ci` filtered
to the application classes), `cmdb_ci_business_capability`, `cmdb_ci_information_object`
and `service_offering`. Columns read: `sys_id`, `name`, `sys_class_name`,
`correlation_id`, and per kind the ones it compares (`operational_status`,
`business_criticality`, `owned_by`, `environment` and `u_hosting` for an application;
`data_classification` for an information object; `operational_status` and
`service_classification` for an offering, which without that column is taken for a
Technical Service). Extra columns are ignored; missing ones produce no comparison for
that field.

A CI's class says which kind of record it is reconciled against, and a kind the
exports hold no CI of is not reconciled. Filtering an application export to the
application classes is still worth doing: an unfiltered `cmdb_ci` export mostly
produces `CMDB_ONLY` rows for hardware nobody intended to model.

```bash
cd 50_ENGINE && python -m terrane cmdb drift --export ../60_SOURCES/servicenow/your_apps.csv --export ../60_SOURCES/servicenow/your_capabilities.csv
```

Do not commit a real export. It is an inventory of the estate and it does not belong in
version control.
