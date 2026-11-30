# The estate in CSDM 5

Written by `terrane export csdm` from `60_SOURCES/servicenow/csdm.yaml`. Files out: nothing was written to ServiceNow. Each file loads through an import set and a transform map, coalescing on `correlation_id`, the record's Terrane id, unless the table below says otherwise; through the IRE, the same value is the source native key under a data source named Terrane (AAC-06).

| File | CSDM table | Rows | Coalesce on |
|---|---|---:|---|
| `sys_user_group.csv` | Group, `sys_user_group` | 53 | `name` |
| `cmdb_ci_business_capability.csv` | Business Capability, `cmdb_ci_business_capability` | 266 | `correlation_id` |
| `cmdb_ci_business_app.csv` | Business Application, `cmdb_ci_business_app` | 111 | `correlation_id` |
| `application_services.csv` | Application Service, `cmdb_ci_service_discovered` | 111 | `correlation_id` |
| `cmdb_ci_information_object.csv` | Information Object, `cmdb_ci_information_object` | 51 | `correlation_id` |
| `technology_management_services.csv` | Technology Management Service, `cmdb_ci_service_technical` | 9 | `correlation_id` |
| `technology_service_offerings.csv` | Technology Management Service Offering, `service_offering` | 85 | `correlation_id` |
| `cmdb_rel_ci.csv` | CI relationships, `cmdb_rel_ci` | 769 | `parent`, `type` and `child` |

Load them in this order, each after the files its references name: `sys_user_group.csv`, `cmdb_ci_business_capability.csv`, `cmdb_ci_business_app.csv`, `application_services.csv`, `cmdb_ci_information_object.csv`, `technology_management_services.csv`, `technology_service_offerings.csv`, and `cmdb_rel_ci.csv` last. In `cmdb_rel_ci.csv`, `parent` and `child` are correlation ids: map them with `correlation_id` as the referenced value field, each scoped by its `_class` column.

These columns hold another row's correlation id, mapped with `correlation_id` as the referenced value field: `parent` in `cmdb_ci_business_capability.csv`, `parent` in `technology_service_offerings.csv`.

These hold another row's name: `parent` in `sys_user_group.csv`, `managed_by_group` in `cmdb_ci_business_app.csv`, `managed_by_group` in `application_services.csv`, `managed_by_group` in `technology_service_offerings.csv`.

A reference to another row of the same file (`parent` in `sys_user_group.csv`, `parent` in `cmdb_ci_business_capability.csv`) resolves once that row is loaded: run that file's transform map a second time.

## Left out

- 52 technology services tagged network-fabric are not technology management service offerings: infrastructure a CMDB discovers as CIs of its own, not offerings a team provides.
- Products: CSDM's nearest is a business service and its offerings, and a product is not one; a later cut maps them.
- Interfaces: CSDM has one application service depend on another, and which way an interface's dependency runs is not something the model records.
- Data assets: a store is a CI of its own class (a database, a bucket) that discovery finds, not a CSDM design record.
- Lifecycle quarters: CSDM keeps the stage a record is in, not the dates it moves; the stage comes from the status.
- Owners as people: owned_by and it_application_owner name people, and the model names teams.
- Processes, value streams, controls, policies and frameworks: CSDM has no table for them.
