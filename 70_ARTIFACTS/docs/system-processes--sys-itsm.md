# IT service management — Processes and Capabilities

One system, every process that uses it and in what role, and the capabilities those processes support. This shows the business impact of changing the system. A long list against a low criticality rating is worth a second look.

```mermaid
%%{init: {'flowchart': {'curve': 'basis'}} }%%
flowchart LR
  %% IT service management — Processes and Capabilities
  %% Generated from the model by `terrane render`. Do not edit by hand.

  subgraph grp_Capability["Capability"]
    direction LR
    CAP_SEC_01{{"Access Management"}}
    CAP_PAY_01{{"Authorization Processing"}}
    CAP_TECH_11{{"Availability Management"}}
    CAP_TECH_04_01{{"Change Enablement"}}
    CAP_PART_04{{"Client Service Level<br/>Management"}}
    CAP_SEC_04_03{{"Cryptographic Key<br/>Management"}}
    CAP_SEC_10{{"Cyber Incident Recovery"}}
    CAP_SEC_04{{"Data Protection"}}
    CAP_SEC_04_02{{"Data-in-Transit Protection"}}
    CAP_DATA_11{{"Database Management"}}
    CAP_TECH_04_03{{"Deployment Management"}}
    CAP_CORP_01{{"Employee Lifecycle<br/>Management"}}
    CAP_STRAT_04{{"Enterprise Architecture<br/>Management"}}
    CAP_TECH_06{{"Enterprise Integration<br/>Management"}}
    CAP_CORP_04{{"Facility Operations"}}
    CAP_TECH_03_02{{"Incident Management"}}
    CAP_TECH_07_01{{"IT Asset Management"}}
    CAP_SEC_09{{"Network Security"}}
    CAP_SEC_03_02{{"Patch Management"}}
    CAP_TECH_02_01{{"Platform Management"}}
    CAP_SEC_08{{"Platform Security"}}
    CAP_TECH_03_03{{"Problem Management"}}
    CAP_TECH_08{{"Quality Engineering"}}
    CAP_TECH_04_02{{"Release Management"}}
    CAP_SEC_02_02{{"Security Incident Response"}}
    CAP_SEC_02_01{{"Security Monitoring"}}
    CAP_TECH_13{{"Service Catalog Management"}}
    CAP_TECH_09{{"Service Configuration<br/>Management"}}
    CAP_TECH_05{{"Service Continuity<br/>Management"}}
    CAP_TECH_03_01{{"Service Desk"}}
    CAP_TECH_07_02{{"Service Request Management"}}
    CAP_TECH_01{{"Solution Delivery"}}
    CAP_TECH_04{{"Technology Change<br/>Management"}}
    CAP_TECH_10{{"Technology Event<br/>Management"}}
    CAP_TECH_14{{"Technology Financial<br/>Management"}}
    CAP_TECH_12{{"Technology Service Level<br/>Management"}}
    CAP_TECH_03{{"Technology Service Support"}}
    CAP_TPRM_03_02{{"Third-Party Performance<br/>Review"}}
    CAP_SEC_02{{"Threat Management"}}
    CAP_PAY_01_05{{"Transaction Switching"}}
    CAP_SEC_03_01{{"Vulnerability<br/>Identification"}}
    CAP_SEC_03{{"Vulnerability Management"}}
    CAP_TECH_07{{"Workplace Technology<br/>Management"}}
  end

  subgraph grp_Process["Process"]
    direction LR
    P_TECH_013[\"Assess and authorize a<br/>normal change"/]
    P_EA_007[\"Assess change impact of a<br/>proposed system change"/]
    P_QE_008[\"Certify a release for<br/>production"/]
    P_INFOSEC_015[\"Check configurations<br/>against hardening<br/>baselines and fix drift"/]
    P_TECH_011[\"Command a major incident<br/>and its communications"/]
    P_INFOSEC_008[\"Contain and eradicate a<br/>declared security incident"/]
    P_TECH_001[\"Deliver software change"/]
    P_TECH_006[\"Deploy security patches<br/>within severity service<br/>levels"/]
    P_INFOSEC_002[\"Detect and respond to<br/>security event"/]
    P_TECH_003[\"Execute disaster recovery<br/>test"/]
    P_TECH_017[\"Fulfill a standard<br/>technology request"/]
    P_TECH_012[\"Investigate root cause and<br/>track the permanent fix"/]
    P_INFOSEC_011[\"Issue and renew TLS<br/>certificates for internal<br/>and partner connections"/]
    P_TECH_010[\"Log and route a user<br/>contact"/]
    P_PAYMENTS_007[\"Maintain authorization<br/>routing and network<br/>connectivity"/]
    P_INFOSEC_004[\"Maintain cardholder data<br/>scope and evidence"/]
    P_EA_009[\"Maintain the application<br/>and technology inventory"/]
    P_APPDEV_007[\"Manage application<br/>configuration and feature<br/>flags"/]
    P_TECH_004[\"Onboard and operate<br/>integration"/]
    P_TECH_005[\"Plan and dispatch site<br/>maintenance"/]
    P_INFOSEC_005[\"Process employee hires,<br/>transfers and terminations"/]
    P_TECH_008[\"Provision a hosting<br/>environment from standard<br/>patterns"/]
    P_INFOSEC_001[\"Provision and certify<br/>access"/]
    P_INFOSEC_016[\"Recertify firewall and<br/>segmentation rules"/]
    P_TECH_016[\"Reconcile the asset<br/>register against discovery<br/>and entitlements"/]
    P_INFOSEC_003[\"Remediate vulnerability"/]
    P_TECH_002[\"Respond to service<br/>incident"/]
    P_TECH_007[\"Restore systems from clean<br/>backups after a cyber<br/>incident"/]
    P_CLIENTMGMT_002[\"Review client service<br/>levels and performance"/]
    P_TECH_015[\"Roll out a release to<br/>production in stages"/]
    P_INFOSEC_012[\"Rotate and retire<br/>cardholder data encryption<br/>keys"/]
    P_INFOSEC_009[\"Scan the estate and<br/>risk-rate vulnerability<br/>findings"/]
    P_TECH_014[\"Set the release calendar<br/>and freeze windows"/]
    P_APPDEV_008[\"Support a production<br/>application"/]
    P_DATAENG_004[\"Test database restores<br/>against recovery<br/>objectives"/]
    P_INFOSEC_007[\"Triage security alerts and<br/>declare incidents"/]
  end

  subgraph grp_System["System"]
    direction LR
    SYS_ITSM["IT service management<br/>[SaaS]"]
  end

  P_TECH_001 -->|"Supporting"| SYS_ITSM
  P_TECH_002 -->|"Primary"| SYS_ITSM
  P_TECH_003 -->|"Primary"| SYS_ITSM
  P_TECH_004 -->|"Primary"| SYS_ITSM
  P_INFOSEC_001 -->|"Supporting"| SYS_ITSM
  P_INFOSEC_002 -->|"Primary"| SYS_ITSM
  P_INFOSEC_003 -->|"Primary"| SYS_ITSM
  P_INFOSEC_004 -->|"Supporting"| SYS_ITSM
  P_EA_007 -->|"Supporting"| SYS_ITSM
  P_EA_009 -->|"Supporting"| SYS_ITSM
  P_QE_008 -->|"Supporting"| SYS_ITSM
  P_APPDEV_007 -->|"Supporting"| SYS_ITSM
  P_APPDEV_008 -->|"Primary"| SYS_ITSM
  P_PAYMENTS_007 -->|"Supporting"| SYS_ITSM
  P_CLIENTMGMT_002 -->|"Supporting"| SYS_ITSM
  P_DATAENG_004 -->|"Supporting"| SYS_ITSM
  P_INFOSEC_005 -->|"Supporting"| SYS_ITSM
  P_INFOSEC_007 -->|"Supporting"| SYS_ITSM
  P_INFOSEC_008 -->|"Supporting"| SYS_ITSM
  P_INFOSEC_009 -->|"Supporting"| SYS_ITSM
  P_INFOSEC_011 -->|"Supporting"| SYS_ITSM
  P_INFOSEC_012 -->|"Supporting"| SYS_ITSM
  P_INFOSEC_015 -->|"Supporting"| SYS_ITSM
  P_INFOSEC_016 -->|"Supporting"| SYS_ITSM
  P_TECH_005 -->|"Supporting"| SYS_ITSM
  P_TECH_006 -->|"Supporting"| SYS_ITSM
  P_TECH_007 -->|"Supporting"| SYS_ITSM
  P_TECH_008 -->|"Supporting"| SYS_ITSM
  P_TECH_010 -->|"Primary"| SYS_ITSM
  P_TECH_011 -->|"Primary"| SYS_ITSM
  P_TECH_012 -->|"Primary"| SYS_ITSM
  P_TECH_013 -->|"Primary"| SYS_ITSM
  P_TECH_014 -->|"Primary"| SYS_ITSM
  P_TECH_015 -->|"Supporting"| SYS_ITSM
  P_TECH_016 -->|"Primary"| SYS_ITSM
  P_TECH_017 -->|"Primary"| SYS_ITSM
  P_TECH_001 -->|"supports"| CAP_TECH_01
  P_TECH_001 -->|"supports"| CAP_TECH_04
  P_TECH_002 -->|"supports"| CAP_TECH_03
  P_TECH_003 -->|"supports"| CAP_TECH_05
  P_TECH_004 -->|"supports"| CAP_TECH_06
  P_INFOSEC_001 -->|"supports"| CAP_SEC_01
  P_INFOSEC_002 -->|"supports"| CAP_SEC_02
  P_INFOSEC_003 -->|"supports"| CAP_SEC_03
  P_INFOSEC_004 -->|"supports"| CAP_SEC_04
  P_EA_007 -->|"supports"| CAP_STRAT_04
  P_EA_007 -->|"supports"| CAP_TECH_04
  P_EA_009 -->|"supports"| CAP_STRAT_04
  P_EA_009 -->|"supports"| CAP_TECH_07
  P_QE_008 -->|"supports"| CAP_TECH_08
  P_QE_008 -->|"supports"| CAP_TECH_04
  P_APPDEV_007 -->|"supports"| CAP_TECH_01
  P_APPDEV_007 -->|"supports"| CAP_TECH_04
  P_APPDEV_008 -->|"supports"| CAP_TECH_01
  P_APPDEV_008 -->|"supports"| CAP_TECH_03
  P_PAYMENTS_007 -->|"supports"| CAP_PAY_01_05
  P_CLIENTMGMT_002 -->|"supports"| CAP_PART_04
  P_PAYMENTS_007 -->|"supports"| CAP_PAY_01
  P_DATAENG_004 -->|"supports"| CAP_DATA_11
  P_INFOSEC_005 -->|"supports"| CAP_CORP_01
  P_INFOSEC_007 -->|"supports"| CAP_SEC_02_01
  P_INFOSEC_008 -->|"supports"| CAP_SEC_02_02
  P_INFOSEC_009 -->|"supports"| CAP_SEC_03_01
  P_INFOSEC_011 -->|"supports"| CAP_SEC_04_02
  P_INFOSEC_012 -->|"supports"| CAP_SEC_04_03
  P_INFOSEC_015 -->|"supports"| CAP_SEC_08
  P_INFOSEC_016 -->|"supports"| CAP_SEC_09
  P_TECH_005 -->|"supports"| CAP_CORP_04
  P_TECH_006 -->|"supports"| CAP_SEC_03_02
  P_TECH_007 -->|"supports"| CAP_SEC_10
  P_TECH_008 -->|"supports"| CAP_TECH_02_01
  P_TECH_010 -->|"supports"| CAP_TECH_03_01
  P_TECH_011 -->|"supports"| CAP_TECH_03_02
  P_TECH_012 -->|"supports"| CAP_TECH_03_03
  P_TECH_013 -->|"supports"| CAP_TECH_04_01
  P_TECH_014 -->|"supports"| CAP_TECH_04_02
  P_TECH_015 -->|"supports"| CAP_TECH_04_03
  P_TECH_016 -->|"supports"| CAP_TECH_07_01
  P_TECH_017 -->|"supports"| CAP_TECH_07_02

  classDef s_capabilities__capabilities fill:#ddd6fe,stroke:#6d28d9,color:#0f172a,stroke-width:1.4px;
  classDef s_processes__processes fill:#bae6fd,stroke:#0369a1,color:#0f172a,stroke-width:1.4px;
  classDef s_systems__systems fill:#c7d6ff,stroke:#4338ca,color:#0f172a,stroke-width:1.4px;
  class CAP_CORP_01,CAP_CORP_04,CAP_DATA_11,CAP_PART_04,CAP_PAY_01,CAP_PAY_01_05,CAP_SEC_01,CAP_SEC_02,CAP_SEC_02_01,CAP_SEC_02_02,CAP_SEC_03,CAP_SEC_03_01,CAP_SEC_03_02,CAP_SEC_04,CAP_SEC_04_02,CAP_SEC_04_03,CAP_SEC_08,CAP_SEC_09,CAP_SEC_10,CAP_STRAT_04,CAP_TECH_01,CAP_TECH_02_01,CAP_TECH_03,CAP_TECH_03_01,CAP_TECH_03_02,CAP_TECH_03_03,CAP_TECH_04,CAP_TECH_04_01,CAP_TECH_04_02,CAP_TECH_04_03,CAP_TECH_05,CAP_TECH_06,CAP_TECH_07,CAP_TECH_07_01,CAP_TECH_07_02,CAP_TECH_08,CAP_TECH_09,CAP_TECH_10,CAP_TECH_11,CAP_TECH_12,CAP_TECH_13,CAP_TECH_14,CAP_TPRM_03_02 s_capabilities__capabilities;
  class P_APPDEV_007,P_APPDEV_008,P_CLIENTMGMT_002,P_DATAENG_004,P_EA_007,P_EA_009,P_INFOSEC_001,P_INFOSEC_002,P_INFOSEC_003,P_INFOSEC_004,P_INFOSEC_005,P_INFOSEC_007,P_INFOSEC_008,P_INFOSEC_009,P_INFOSEC_011,P_INFOSEC_012,P_INFOSEC_015,P_INFOSEC_016,P_PAYMENTS_007,P_QE_008,P_TECH_001,P_TECH_002,P_TECH_003,P_TECH_004,P_TECH_005,P_TECH_006,P_TECH_007,P_TECH_008,P_TECH_010,P_TECH_011,P_TECH_012,P_TECH_013,P_TECH_014,P_TECH_015,P_TECH_016,P_TECH_017 s_processes__processes;
  class SYS_ITSM s_systems__systems;
  classDef boundary1 fill:#f3f5fb,stroke:#8f9bb5,color:#3b4a6b;
  class grp_Capability,grp_Process,grp_System boundary1;
```

The same view as the app draws it, written beside the Mermaid by `terrane render`:

![IT service management — Processes and Capabilities](../svg/system-processes--sys-itsm.svg)

**Hue is the entity type.**

| | Entity type |
|---|---|
| `#6d28d9` | capabilities |
| `#0369a1` | processes |
| `#4338ca` | systems |

80 entities, 79 relationships. Generated from the model; edit the model, not this file.

> 87 entities matched; showing the 1 the scope names and the first 79 of the rest by id. Narrow the scope or raise limits.max_nodes.

> 80 entities on an architecture diagram. Past about 40 this has become a landscape: narrow the scope, or mark it `kind: map`.
