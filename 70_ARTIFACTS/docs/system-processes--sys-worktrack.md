# Work and change tracking — Processes and Capabilities

One system, every process that uses it and in what role, and the capabilities those processes support. This shows the business impact of changing the system. A long list against a low criticality rating is worth a second look.

```mermaid
%%{init: {'flowchart': {'curve': 'basis'}} }%%
flowchart LR
  %% Work and change tracking — Processes and Capabilities
  %% Generated from the model by `terrane render`. Do not edit by hand.

  subgraph grp_Capability["Capability"]
    direction LR
    CAP_DATA_04{{"Business Intelligence"}}
    CAP_TECH_04_01{{"Change Enablement"}}
    CAP_TPS_01{{"Client Program Setup"}}
    CAP_TPS_06{{"Client-Directed Change<br/>Management"}}
    CAP_DATA_08{{"Data Architecture<br/>Management"}}
    CAP_STRAT_04{{"Enterprise Architecture<br/>Management"}}
    CAP_TECH_06{{"Enterprise Integration<br/>Management"}}
    CAP_RGOV_04{{"Issue Management"}}
    CAP_TECH_03_03{{"Problem Management"}}
    CAP_PROD_01{{"Product Design"}}
    CAP_PROD_05{{"Product Lifecycle<br/>Management"}}
    CAP_PROD_02{{"Product Pricing"}}
    CAP_TECH_08{{"Quality Engineering"}}
    CAP_RGOV_02{{"Regulatory Change<br/>Management"}}
    CAP_TECH_04_02{{"Release Management"}}
    CAP_TECH_01_02{{"Secure Development"}}
    CAP_SEC_11{{"Security Assessment"}}
    CAP_TECH_01_01{{"Software Development"}}
    CAP_TECH_01{{"Solution Delivery"}}
    CAP_TECH_04{{"Technology Change<br/>Management"}}
    CAP_TPRM_02{{"Vendor Contract Management"}}
    CAP_TPRM_01{{"Vendor Due Diligence"}}
    CAP_TPRM_04{{"Vendor Exit Planning"}}
  end

  subgraph grp_Process["Process"]
    direction LR
    P_TECH_013[\"Assess and authorize a<br/>normal change"/]
    P_COMPLIANCE_001[\"Assess and land regulatory<br/>change"/]
    P_DATAENG_003[\"Build and certify<br/>management reports and<br/>dashboards"/]
    P_INFOSEC_017[\"Commission penetration<br/>tests and track findings<br/>to closure"/]
    P_TPS_001[\"Configure client program"/]
    P_TECH_001[\"Deliver software change"/]
    P_PRODUCT_001[\"Design and approve product<br/>change"/]
    P_APPDEV_002[\"Design and build a<br/>software increment"/]
    P_VENDORMGMT_003[\"Execute supplier exit"/]
    P_TPS_008[\"Intake and deliver<br/>client-directed change"/]
    P_TECH_012[\"Investigate root cause and<br/>track the permanent fix"/]
    P_PRODUCT_003[\"Launch product to market"/]
    P_QE_006[\"Manage defects to closure"/]
    P_RISK_001[\"Manage issue and<br/>remediation to closure"/]
    P_APPDEV_006[\"Manage technical debt"/]
    P_VENDORMGMT_001[\"Onboard and diligence<br/>supplier"/]
    P_TECH_004[\"Onboard and operate<br/>integration"/]
    P_QE_001[\"Plan the test strategy for<br/>a release"/]
    P_APPDEV_001[\"Refine and prioritize the<br/>product backlog"/]
    P_DATAGOV_005[\"Review proposed data flows<br/>against domain standards<br/>and target state"/]
    P_EA_002[\"Review solution<br/>architecture for an<br/>initiative"/]
    P_TECH_014[\"Set the release calendar<br/>and freeze windows"/]
    P_APPDEV_011[\"Threat-model a design<br/>before build"/]
    P_APPDEV_010[\"Upgrade application<br/>runtimes and frameworks"/]
  end

  subgraph grp_System["System"]
    direction LR
    SYS_WORKTRACK["Work and change tracking<br/>[SaaS]"]
  end

  P_TPS_001 -->|"Supporting"| SYS_WORKTRACK
  P_TPS_008 -->|"Primary"| SYS_WORKTRACK
  P_COMPLIANCE_001 -->|"Supporting"| SYS_WORKTRACK
  P_RISK_001 -->|"Supporting"| SYS_WORKTRACK
  P_TECH_001 -->|"Primary"| SYS_WORKTRACK
  P_TECH_004 -->|"Supporting"| SYS_WORKTRACK
  P_VENDORMGMT_001 -->|"Supporting"| SYS_WORKTRACK
  P_VENDORMGMT_003 -->|"Supporting"| SYS_WORKTRACK
  P_PRODUCT_001 -->|"Supporting"| SYS_WORKTRACK
  P_PRODUCT_003 -->|"Supporting"| SYS_WORKTRACK
  P_EA_002 -->|"Supporting"| SYS_WORKTRACK
  P_QE_001 -->|"Supporting"| SYS_WORKTRACK
  P_QE_006 -->|"Primary"| SYS_WORKTRACK
  P_APPDEV_001 -->|"Primary"| SYS_WORKTRACK
  P_APPDEV_002 -->|"Supporting"| SYS_WORKTRACK
  P_APPDEV_006 -->|"Primary"| SYS_WORKTRACK
  P_APPDEV_010 -->|"Supporting"| SYS_WORKTRACK
  P_APPDEV_011 -->|"Supporting"| SYS_WORKTRACK
  P_DATAENG_003 -->|"Supporting"| SYS_WORKTRACK
  P_DATAGOV_005 -->|"Supporting"| SYS_WORKTRACK
  P_INFOSEC_017 -->|"Supporting"| SYS_WORKTRACK
  P_TECH_012 -->|"Supporting"| SYS_WORKTRACK
  P_TECH_013 -->|"Supporting"| SYS_WORKTRACK
  P_TECH_014 -->|"Supporting"| SYS_WORKTRACK
  P_TPS_001 -->|"supports"| CAP_TPS_01
  P_TPS_008 -->|"supports"| CAP_TPS_06
  P_COMPLIANCE_001 -->|"supports"| CAP_RGOV_02
  P_RISK_001 -->|"supports"| CAP_RGOV_04
  P_TECH_001 -->|"supports"| CAP_TECH_01
  P_TECH_001 -->|"supports"| CAP_TECH_04
  P_TECH_004 -->|"supports"| CAP_TECH_06
  P_VENDORMGMT_001 -->|"supports"| CAP_TPRM_01
  P_VENDORMGMT_001 -->|"supports"| CAP_TPRM_02
  P_VENDORMGMT_003 -->|"supports"| CAP_TPRM_04
  P_PRODUCT_001 -->|"supports"| CAP_PROD_01
  P_PRODUCT_001 -->|"supports"| CAP_PROD_02
  P_PRODUCT_003 -->|"supports"| CAP_PROD_05
  P_EA_002 -->|"supports"| CAP_STRAT_04
  P_QE_001 -->|"supports"| CAP_TECH_08
  P_QE_006 -->|"supports"| CAP_TECH_08
  P_APPDEV_001 -->|"supports"| CAP_TECH_01
  P_APPDEV_002 -->|"supports"| CAP_TECH_01
  P_APPDEV_006 -->|"supports"| CAP_TECH_01
  P_APPDEV_006 -->|"supports"| CAP_STRAT_04
  P_APPDEV_010 -->|"supports"| CAP_TECH_01_01
  P_APPDEV_011 -->|"supports"| CAP_TECH_01_02
  P_DATAENG_003 -->|"supports"| CAP_DATA_04
  P_DATAGOV_005 -->|"supports"| CAP_DATA_08
  P_INFOSEC_017 -->|"supports"| CAP_SEC_11
  P_TECH_012 -->|"supports"| CAP_TECH_03_03
  P_TECH_013 -->|"supports"| CAP_TECH_04_01
  P_TECH_014 -->|"supports"| CAP_TECH_04_02

  classDef s_capabilities__capabilities fill:#ddd6fe,stroke:#6d28d9,color:#0f172a,stroke-width:1.4px;
  classDef s_processes__processes fill:#bae6fd,stroke:#0369a1,color:#0f172a,stroke-width:1.4px;
  classDef s_systems__systems fill:#c7d6ff,stroke:#4338ca,color:#0f172a,stroke-width:1.4px;
  class CAP_DATA_04,CAP_DATA_08,CAP_PROD_01,CAP_PROD_02,CAP_PROD_05,CAP_RGOV_02,CAP_RGOV_04,CAP_SEC_11,CAP_STRAT_04,CAP_TECH_01,CAP_TECH_01_01,CAP_TECH_01_02,CAP_TECH_03_03,CAP_TECH_04,CAP_TECH_04_01,CAP_TECH_04_02,CAP_TECH_06,CAP_TECH_08,CAP_TPRM_01,CAP_TPRM_02,CAP_TPRM_04,CAP_TPS_01,CAP_TPS_06 s_capabilities__capabilities;
  class P_APPDEV_001,P_APPDEV_002,P_APPDEV_006,P_APPDEV_010,P_APPDEV_011,P_COMPLIANCE_001,P_DATAENG_003,P_DATAGOV_005,P_EA_002,P_INFOSEC_017,P_PRODUCT_001,P_PRODUCT_003,P_QE_001,P_QE_006,P_RISK_001,P_TECH_001,P_TECH_004,P_TECH_012,P_TECH_013,P_TECH_014,P_TPS_001,P_TPS_008,P_VENDORMGMT_001,P_VENDORMGMT_003 s_processes__processes;
  class SYS_WORKTRACK s_systems__systems;
  classDef boundary1 fill:#f3f5fb,stroke:#8f9bb5,color:#3b4a6b;
  class grp_Capability,grp_Process,grp_System boundary1;
```

The same view as the app draws it, written beside the Mermaid by `terrane render`:

![Work and change tracking — Processes and Capabilities](../svg/system-processes--sys-worktrack.svg)

**Hue is the entity type.**

| | Entity type |
|---|---|
| `#6d28d9` | capabilities |
| `#0369a1` | processes |
| `#4338ca` | systems |

48 entities, 52 relationships. Generated from the model; edit the model, not this file.

> 48 entities on an architecture diagram. Past about 40 this has become a landscape: narrow the scope, or mark it `kind: map`.
