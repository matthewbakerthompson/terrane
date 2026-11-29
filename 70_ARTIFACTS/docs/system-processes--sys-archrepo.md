# Architecture repository — Processes and Capabilities

One system, every process that uses it and in what role, and the capabilities those processes support. This shows the business impact of changing the system. A long list against a low criticality rating is worth a second look.

```mermaid
%%{init: {'flowchart': {'curve': 'basis'}} }%%
flowchart LR
  %% Architecture repository — Processes and Capabilities
  %% Generated from the model by `terrane render`. Do not edit by hand.

  subgraph grp_Capability["Capability"]
    direction LR
    CAP_TECH_11{{"Availability Management"}}
    CAP_SEC_06{{"Cyber Risk Management"}}
    CAP_DATA_08{{"Data Architecture<br/>Management"}}
    CAP_DATA_09{{"Data Model Management"}}
    CAP_SEC_04_02{{"Data-in-Transit Protection"}}
    CAP_STRAT_04{{"Enterprise Architecture<br/>Management"}}
    CAP_TECH_02{{"Infrastructure Management"}}
    CAP_STRAT_02{{"Investment Planning"}}
    CAP_RGOV_04{{"Issue Management"}}
    CAP_SEC_09{{"Network Security"}}
    CAP_DATA_07{{"Records Management"}}
    CAP_TECH_01_02{{"Secure Development"}}
    CAP_TECH_09{{"Service Configuration<br/>Management"}}
    CAP_TECH_01_01{{"Software Development"}}
    CAP_TECH_01{{"Solution Delivery"}}
    CAP_TECH_04{{"Technology Change<br/>Management"}}
    CAP_TPRM_01{{"Vendor Due Diligence"}}
    CAP_SEC_03_01{{"Vulnerability<br/>Identification"}}
    CAP_TECH_07{{"Workplace Technology<br/>Management"}}
  end

  subgraph grp_Process["Process"]
    direction LR
    P_EA_007[\"Assess change impact of a<br/>proposed system change"/]
    P_INFOSEC_013[\"Assess cyber risk<br/>scenarios against the<br/>board's appetite"/]
    P_EA_005[\"Assess technology<br/>lifecycle and<br/>rationalization"/]
    P_APPDEV_009[\"Decommission an<br/>application"/]
    P_EA_008[\"Evaluate and select a<br/>technology or platform"/]
    P_DATAGOV_006[\"Extend and approve logical<br/>data model changes"/]
    P_EA_003[\"Grant or decline an<br/>architecture exception"/]
    P_INFOSEC_011[\"Issue and renew TLS<br/>certificates for internal<br/>and partner connections"/]
    P_EA_004[\"Maintain architecture<br/>standards and reference<br/>models"/]
    P_EA_001[\"Maintain target-state<br/>architecture and roadmap"/]
    P_EA_009[\"Maintain the application<br/>and technology inventory"/]
    P_EA_006[\"Maintain the capability<br/>map and process inventory"/]
    P_APPDEV_006[\"Manage technical debt"/]
    P_TECH_018[\"Map business services to<br/>their configuration items"/]
    P_INFOSEC_016[\"Recertify firewall and<br/>segmentation rules"/]
    P_TECH_020[\"Review critical services<br/>against availability<br/>targets"/]
    P_DATAGOV_005[\"Review proposed data flows<br/>against domain standards<br/>and target state"/]
    P_EA_002[\"Review solution<br/>architecture for an<br/>initiative"/]
    P_INFOSEC_009[\"Scan the estate and<br/>risk-rate vulnerability<br/>findings"/]
    P_APPDEV_011[\"Threat-model a design<br/>before build"/]
    P_APPDEV_010[\"Upgrade application<br/>runtimes and frameworks"/]
  end

  subgraph grp_System["System"]
    direction LR
    SYS_ARCHREPO["Architecture repository<br/>[SaaS]"]
  end

  P_EA_001 -->|"Primary"| SYS_ARCHREPO
  P_EA_002 -->|"Primary"| SYS_ARCHREPO
  P_EA_003 -->|"Primary"| SYS_ARCHREPO
  P_EA_004 -->|"Primary"| SYS_ARCHREPO
  P_EA_005 -->|"Primary"| SYS_ARCHREPO
  P_EA_006 -->|"Primary"| SYS_ARCHREPO
  P_EA_007 -->|"Primary"| SYS_ARCHREPO
  P_EA_008 -->|"Primary"| SYS_ARCHREPO
  P_EA_009 -->|"Primary"| SYS_ARCHREPO
  P_APPDEV_006 -->|"Supporting"| SYS_ARCHREPO
  P_APPDEV_009 -->|"Primary"| SYS_ARCHREPO
  P_APPDEV_010 -->|"Supporting"| SYS_ARCHREPO
  P_APPDEV_011 -->|"Primary"| SYS_ARCHREPO
  P_DATAGOV_005 -->|"Primary"| SYS_ARCHREPO
  P_DATAGOV_006 -->|"Primary"| SYS_ARCHREPO
  P_INFOSEC_009 -->|"Supporting"| SYS_ARCHREPO
  P_INFOSEC_011 -->|"Supporting"| SYS_ARCHREPO
  P_INFOSEC_013 -->|"Supporting"| SYS_ARCHREPO
  P_INFOSEC_016 -->|"Supporting"| SYS_ARCHREPO
  P_TECH_018 -->|"Supporting"| SYS_ARCHREPO
  P_TECH_020 -->|"Supporting"| SYS_ARCHREPO
  P_EA_001 -->|"supports"| CAP_STRAT_04
  P_EA_001 -->|"supports"| CAP_STRAT_02
  P_EA_002 -->|"supports"| CAP_STRAT_04
  P_EA_003 -->|"supports"| CAP_STRAT_04
  P_EA_003 -->|"supports"| CAP_RGOV_04
  P_EA_004 -->|"supports"| CAP_STRAT_04
  P_EA_005 -->|"supports"| CAP_STRAT_04
  P_EA_005 -->|"supports"| CAP_TECH_02
  P_EA_006 -->|"supports"| CAP_STRAT_04
  P_EA_007 -->|"supports"| CAP_STRAT_04
  P_EA_007 -->|"supports"| CAP_TECH_04
  P_EA_008 -->|"supports"| CAP_STRAT_04
  P_EA_008 -->|"supports"| CAP_TPRM_01
  P_EA_009 -->|"supports"| CAP_STRAT_04
  P_EA_009 -->|"supports"| CAP_TECH_07
  P_APPDEV_006 -->|"supports"| CAP_TECH_01
  P_APPDEV_006 -->|"supports"| CAP_STRAT_04
  P_APPDEV_009 -->|"supports"| CAP_TECH_01
  P_APPDEV_009 -->|"supports"| CAP_STRAT_04
  P_APPDEV_009 -->|"supports"| CAP_DATA_07
  P_APPDEV_010 -->|"supports"| CAP_TECH_01_01
  P_APPDEV_011 -->|"supports"| CAP_TECH_01_02
  P_DATAGOV_005 -->|"supports"| CAP_DATA_08
  P_DATAGOV_006 -->|"supports"| CAP_DATA_09
  P_INFOSEC_009 -->|"supports"| CAP_SEC_03_01
  P_INFOSEC_011 -->|"supports"| CAP_SEC_04_02
  P_INFOSEC_013 -->|"supports"| CAP_SEC_06
  P_INFOSEC_016 -->|"supports"| CAP_SEC_09
  P_TECH_018 -->|"supports"| CAP_TECH_09
  P_TECH_020 -->|"supports"| CAP_TECH_11

  classDef s_capabilities__capabilities fill:#ddd6fe,stroke:#6d28d9,color:#0f172a,stroke-width:1.4px;
  classDef s_processes__processes fill:#bae6fd,stroke:#0369a1,color:#0f172a,stroke-width:1.4px;
  classDef s_systems__systems fill:#c7d6ff,stroke:#4338ca,color:#0f172a,stroke-width:1.4px;
  class CAP_DATA_07,CAP_DATA_08,CAP_DATA_09,CAP_RGOV_04,CAP_SEC_03_01,CAP_SEC_04_02,CAP_SEC_06,CAP_SEC_09,CAP_STRAT_02,CAP_STRAT_04,CAP_TECH_01,CAP_TECH_01_01,CAP_TECH_01_02,CAP_TECH_02,CAP_TECH_04,CAP_TECH_07,CAP_TECH_09,CAP_TECH_11,CAP_TPRM_01 s_capabilities__capabilities;
  class P_APPDEV_006,P_APPDEV_009,P_APPDEV_010,P_APPDEV_011,P_DATAGOV_005,P_DATAGOV_006,P_EA_001,P_EA_002,P_EA_003,P_EA_004,P_EA_005,P_EA_006,P_EA_007,P_EA_008,P_EA_009,P_INFOSEC_009,P_INFOSEC_011,P_INFOSEC_013,P_INFOSEC_016,P_TECH_018,P_TECH_020 s_processes__processes;
  class SYS_ARCHREPO s_systems__systems;
  classDef boundary1 fill:#f3f5fb,stroke:#8f9bb5,color:#3b4a6b;
  class grp_Capability,grp_Process,grp_System boundary1;
```

The same view as the app draws it, written beside the Mermaid by `terrane render`:

![Architecture repository — Processes and Capabilities](../svg/system-processes--sys-archrepo.svg)

**Hue is the entity type.**

| | Entity type |
|---|---|
| `#6d28d9` | capabilities |
| `#0369a1` | processes |
| `#4338ca` | systems |

41 entities, 51 relationships. Generated from the model; edit the model, not this file.

> 41 entities on an architecture diagram. Past about 40 this has become a landscape: narrow the scope, or mark it `kind: map`.
