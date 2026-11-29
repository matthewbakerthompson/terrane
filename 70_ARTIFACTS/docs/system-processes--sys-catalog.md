# Governance catalog — Processes and Capabilities

One system, every process that uses it and in what role, and the capabilities those processes support. This shows the business impact of changing the system. A long list against a low criticality rating is worth a second look.

```mermaid
%%{init: {'flowchart': {'curve': 'basis'}} }%%
flowchart LR
  %% Governance catalog — Processes and Capabilities
  %% Generated from the model by `terrane render`. Do not edit by hand.

  subgraph grp_Capability["Capability"]
    direction LR
    CAP_DATA_04{{"Business Intelligence"}}
    CAP_DATA_08{{"Data Architecture<br/>Management"}}
    CAP_DATA_01{{"Data Governance"}}
    CAP_DATA_09{{"Data Model Management"}}
    CAP_DATA_03{{"Data Quality Management"}}
    CAP_SEC_04_01{{"Data-at-Rest Protection"}}
    CAP_STRAT_04{{"Enterprise Architecture<br/>Management"}}
    CAP_TECH_02{{"Infrastructure Management"}}
    CAP_DATA_10{{"Master Data Management"}}
    CAP_DATA_05{{"Metadata Management"}}
    CAP_SEC_05{{"Privacy Management"}}
    CAP_DATA_07{{"Records Management"}}
  end

  subgraph grp_Process["Process"]
    direction LR
    P_EA_005[\"Assess technology<br/>lifecycle and<br/>rationalization"/]
    P_DATAENG_003[\"Build and certify<br/>management reports and<br/>dashboards"/]
    P_INFOSEC_010[\"Confirm encryption at rest<br/>for sensitive data stores"/]
    P_DATAGOV_004[\"Execute records retention<br/>and disposition"/]
    P_DATAGOV_006[\"Extend and approve logical<br/>data model changes"/]
    P_PRIVACY_001[\"Fulfill consumer privacy<br/>request"/]
    P_EA_006[\"Maintain the capability<br/>map and process inventory"/]
    P_DATAGOV_007[\"Match and steward party<br/>master records"/]
    P_DATAGOV_002[\"Measure and remediate data<br/>quality"/]
    P_DATAGOV_001[\"Onboard and classify data<br/>asset"/]
    P_DATAGOV_003[\"Publish metadata and<br/>lineage to catalog"/]
    P_DATAGOV_005[\"Review proposed data flows<br/>against domain standards<br/>and target state"/]
  end

  subgraph grp_System["System"]
    direction LR
    SYS_CATALOG["Governance catalog<br/>[Collibra Data Intelligence]"]
  end

  P_DATAGOV_001 -->|"Primary"| SYS_CATALOG
  P_DATAGOV_002 -->|"Supporting"| SYS_CATALOG
  P_DATAGOV_003 -->|"Primary"| SYS_CATALOG
  P_DATAGOV_004 -->|"Supporting"| SYS_CATALOG
  P_PRIVACY_001 -->|"Supporting"| SYS_CATALOG
  P_EA_005 -->|"Supporting"| SYS_CATALOG
  P_EA_006 -->|"Supporting"| SYS_CATALOG
  P_DATAENG_003 -->|"Supporting"| SYS_CATALOG
  P_DATAGOV_005 -->|"Supporting"| SYS_CATALOG
  P_DATAGOV_006 -->|"Supporting"| SYS_CATALOG
  P_DATAGOV_007 -->|"Supporting"| SYS_CATALOG
  P_INFOSEC_010 -->|"Supporting"| SYS_CATALOG
  P_DATAGOV_001 -->|"supports"| CAP_DATA_01
  P_DATAGOV_002 -->|"supports"| CAP_DATA_03
  P_DATAGOV_003 -->|"supports"| CAP_DATA_05
  P_DATAGOV_004 -->|"supports"| CAP_DATA_07
  P_PRIVACY_001 -->|"supports"| CAP_SEC_05
  P_EA_005 -->|"supports"| CAP_STRAT_04
  P_EA_005 -->|"supports"| CAP_TECH_02
  P_EA_006 -->|"supports"| CAP_STRAT_04
  P_DATAENG_003 -->|"supports"| CAP_DATA_04
  P_DATAGOV_005 -->|"supports"| CAP_DATA_08
  P_DATAGOV_006 -->|"supports"| CAP_DATA_09
  P_DATAGOV_007 -->|"supports"| CAP_DATA_10
  P_INFOSEC_010 -->|"supports"| CAP_SEC_04_01

  classDef s_capabilities__capabilities fill:#ddd6fe,stroke:#6d28d9,color:#0f172a,stroke-width:1.4px;
  classDef s_processes__processes fill:#bae6fd,stroke:#0369a1,color:#0f172a,stroke-width:1.4px;
  classDef s_systems__systems fill:#c7d6ff,stroke:#4338ca,color:#0f172a,stroke-width:1.4px;
  class CAP_DATA_01,CAP_DATA_03,CAP_DATA_04,CAP_DATA_05,CAP_DATA_07,CAP_DATA_08,CAP_DATA_09,CAP_DATA_10,CAP_SEC_04_01,CAP_SEC_05,CAP_STRAT_04,CAP_TECH_02 s_capabilities__capabilities;
  class P_DATAENG_003,P_DATAGOV_001,P_DATAGOV_002,P_DATAGOV_003,P_DATAGOV_004,P_DATAGOV_005,P_DATAGOV_006,P_DATAGOV_007,P_EA_005,P_EA_006,P_INFOSEC_010,P_PRIVACY_001 s_processes__processes;
  class SYS_CATALOG s_systems__systems;
  classDef boundary1 fill:#f3f5fb,stroke:#8f9bb5,color:#3b4a6b;
  class grp_Capability,grp_Process,grp_System boundary1;
```

The same view as the app draws it, written beside the Mermaid by `terrane render`:

![Governance catalog — Processes and Capabilities](../svg/system-processes--sys-catalog.svg)

**Hue is the entity type.**

| | Entity type |
|---|---|
| `#6d28d9` | capabilities |
| `#0369a1` | processes |
| `#4338ca` | systems |

25 entities, 25 relationships. Generated from the model; edit the model, not this file.
