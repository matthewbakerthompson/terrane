# Technology Management — Frameworks, Controls, Systems

One capability domain and what it answers to and what does it: its level-1 capabilities, the frameworks it follows and is placed in, the controls that govern it, and the systems that realize it. Links to its level-2 capabilities are on their own drawings; a domain with no framework or control shows none. Click any capability to continue from there.

```mermaid
%%{init: {'flowchart': {'curve': 'basis'}} }%%
flowchart LR
  %% Technology Management — Frameworks, Controls, Systems
  %% Generated from the model by `terrane render`. Do not edit by hand.

  subgraph grp_Capability["Capability"]
    direction LR
    CAP_TECH_11{{"Availability Management"}}
    CAP_TECH_06{{"Enterprise Integration<br/>Management"}}
    CAP_TECH_02{{"Infrastructure Management"}}
    CAP_TECH_08{{"Quality Engineering"}}
    CAP_TECH_13{{"Service Catalog Management"}}
    CAP_TECH_09{{"Service Configuration<br/>Management"}}
    CAP_TECH_05{{"Service Continuity<br/>Management"}}
    CAP_TECH_01{{"Solution Delivery"}}
    CAP_TECH_04{{"Technology Change<br/>Management"}}
    CAP_TECH_10{{"Technology Event<br/>Management"}}
    CAP_TECH_14{{"Technology Financial<br/>Management"}}
    CAP_TECH{{"Technology Management"}}
    CAP_TECH_12{{"Technology Service Level<br/>Management"}}
    CAP_TECH_03{{"Technology Service Support"}}
    CAP_TECH_07{{"Workplace Technology<br/>Management"}}
  end

  subgraph grp_Control["Control"]
    direction LR
    CTL_AUTH_AVAIL[["Authorization availability<br/>and stand-in"]]
    CTL_MASK_NONPROD[["Masked data outside<br/>production"]]
    CTL_CHG_APPROVAL[["Production change approval"]]
    CTL_DR_TEST[["Recovery test against<br/>committed objectives"]]
    CTL_VULN_SLA[["Vulnerability remediation<br/>service level"]]
  end

  subgraph grp_Framework["Framework"]
    direction LR
    FW_COBIT["COBIT 2019"]
    FW_CRI["CRI Profile"]
    FW_ITIL["ITIL 4"]
  end

  subgraph grp_System["System"]
    direction LR
    SYS_ARCHREPO["Architecture repository<br/>[SaaS]"]
    SYS_ITSM["IT service management<br/>[SaaS]"]
    SYS_OBSERV["Observability platform<br/>[SaaS]"]
    SYS_SCM["Source control and CI/CD<br/>pipeline<br/>[SaaS]"]
    SYS_TECHCOST["Technology cost management"]
    SYS_TESTMGMT["Test management and<br/>automation<br/>[SaaS]"]
    SYS_WORKTRACK["Work and change tracking<br/>[SaaS]"]
  end

  CAP_TECH_01 -->|"part of"| CAP_TECH
  CAP_TECH_02 -->|"part of"| CAP_TECH
  CAP_TECH_03 -->|"part of"| CAP_TECH
  CAP_TECH_04 -->|"part of"| CAP_TECH
  CAP_TECH_05 -->|"part of"| CAP_TECH
  CAP_TECH_06 -->|"part of"| CAP_TECH
  CAP_TECH_07 -->|"part of"| CAP_TECH
  CAP_TECH_08 -->|"part of"| CAP_TECH
  CAP_TECH_09 -->|"part of"| CAP_TECH
  CAP_TECH_10 -->|"part of"| CAP_TECH
  CAP_TECH_11 -->|"part of"| CAP_TECH
  CAP_TECH_12 -->|"part of"| CAP_TECH
  CAP_TECH_13 -->|"part of"| CAP_TECH
  CAP_TECH_14 -->|"part of"| CAP_TECH
  CAP_TECH -->|"stance: Aligned to"| FW_ITIL
  CAP_TECH -->|"stance: Informed by"| FW_COBIT
  CAP_TECH_01 -->|"Platform Security<br/>(PR.PS)"| FW_CRI
  CAP_TECH_01 -->|"Software Development and<br/>Management"| FW_ITIL
  CAP_TECH_02 -->|"Capacity and Performance<br/>Management"| FW_ITIL
  CAP_TECH_03 -->|"Incident Management"| FW_ITIL
  CAP_TECH_04 -->|"Change Enablement"| FW_ITIL
  CAP_TECH_05 -->|"Incident Recovery Plan<br/>Execution (RC.RP)"| FW_CRI
  CAP_TECH_05 -->|"Service Continuity<br/>Management"| FW_ITIL
  CAP_TECH_06 -->|"Infrastructure and<br/>Platform Management"| FW_ITIL
  CAP_TECH_07 -->|"IT Asset Management"| FW_ITIL
  CAP_TECH_08 -->|"Service Validation and<br/>Testing"| FW_ITIL
  CAP_TECH_09 -->|"Service Configuration<br/>Management"| FW_ITIL
  CAP_TECH_10 -->|"Monitoring and Event<br/>Management"| FW_ITIL
  CAP_TECH_11 -->|"Availability Management"| FW_ITIL
  CAP_TECH_12 -->|"Service Level Management"| FW_ITIL
  CAP_TECH_13 -->|"Service Catalog<br/>Management"| FW_ITIL
  CAP_TECH_14 -->|"Service Financial<br/>Management"| FW_ITIL
  CAP_TECH -->|"governed by"| CTL_AUTH_AVAIL
  CAP_TECH -->|"governed by"| CTL_CHG_APPROVAL
  CAP_TECH -->|"governed by"| CTL_DR_TEST
  CAP_TECH -->|"governed by"| CTL_MASK_NONPROD
  CAP_TECH -->|"governed by"| CTL_VULN_SLA
  CAP_TECH_01 -->|"governed by"| CTL_CHG_APPROVAL
  CAP_TECH_01 -->|"governed by"| CTL_VULN_SLA
  CAP_TECH_02 -->|"governed by"| CTL_MASK_NONPROD
  CAP_TECH_03 -->|"governed by"| CTL_AUTH_AVAIL
  CAP_TECH_04 -->|"governed by"| CTL_CHG_APPROVAL
  CAP_TECH_05 -->|"governed by"| CTL_DR_TEST
  CAP_TECH_08 -->|"governed by"| CTL_CHG_APPROVAL
  CAP_TECH_08 -->|"governed by"| CTL_MASK_NONPROD
  SYS_ARCHREPO -->|"realizes"| CAP_TECH_01
  SYS_ARCHREPO -->|"realizes"| CAP_TECH_02
  SYS_ARCHREPO -->|"realizes"| CAP_TECH_04
  SYS_ARCHREPO -->|"realizes"| CAP_TECH_07
  SYS_ITSM -->|"realizes"| CAP_TECH_01
  SYS_ITSM -->|"realizes"| CAP_TECH_03
  SYS_ITSM -->|"realizes"| CAP_TECH_05
  SYS_ITSM -->|"realizes"| CAP_TECH_06
  SYS_ITSM -->|"realizes"| CAP_TECH_09
  SYS_ITSM -->|"realizes"| CAP_TECH_12
  SYS_ITSM -->|"realizes"| CAP_TECH_13
  SYS_OBSERV -->|"realizes"| CAP_TECH_04
  SYS_OBSERV -->|"realizes"| CAP_TECH_08
  SYS_OBSERV -->|"realizes"| CAP_TECH_10
  SYS_OBSERV -->|"realizes"| CAP_TECH_11
  SYS_SCM -->|"realizes"| CAP_TECH_01
  SYS_SCM -->|"realizes"| CAP_TECH_04
  SYS_TECHCOST -->|"realizes"| CAP_TECH_14
  SYS_TESTMGMT -->|"realizes"| CAP_TECH_02
  SYS_TESTMGMT -->|"realizes"| CAP_TECH_04
  SYS_TESTMGMT -->|"realizes"| CAP_TECH_08
  SYS_WORKTRACK -->|"realizes"| CAP_TECH_01
  SYS_WORKTRACK -->|"realizes"| CAP_TECH_04
  SYS_WORKTRACK -->|"realizes"| CAP_TECH_08

  classDef s_capabilities__capabilities fill:#ddd6fe,stroke:#6d28d9,color:#0f172a,stroke-width:1.4px;
  classDef s_controls__controls fill:#fca5a5,stroke:#b91c1c,color:#0f172a,stroke-width:1.4px;
  classDef s_frameworks__frameworks fill:#d9f99d,stroke:#4d7c0f,color:#0f172a,stroke-width:1.4px;
  classDef s_systems__systems fill:#c7d6ff,stroke:#4338ca,color:#0f172a,stroke-width:1.4px;
  class CAP_TECH,CAP_TECH_01,CAP_TECH_02,CAP_TECH_03,CAP_TECH_04,CAP_TECH_05,CAP_TECH_06,CAP_TECH_07,CAP_TECH_08,CAP_TECH_09,CAP_TECH_10,CAP_TECH_11,CAP_TECH_12,CAP_TECH_13,CAP_TECH_14 s_capabilities__capabilities;
  class CTL_AUTH_AVAIL,CTL_CHG_APPROVAL,CTL_DR_TEST,CTL_MASK_NONPROD,CTL_VULN_SLA s_controls__controls;
  class FW_COBIT,FW_CRI,FW_ITIL s_frameworks__frameworks;
  class SYS_ARCHREPO,SYS_ITSM,SYS_OBSERV,SYS_SCM,SYS_TECHCOST,SYS_TESTMGMT,SYS_WORKTRACK s_systems__systems;
  classDef boundary1 fill:#f3f5fb,stroke:#8f9bb5,color:#3b4a6b;
  class grp_Capability,grp_Control,grp_Framework,grp_System boundary1;
```

The same view as the app draws it, written beside the Mermaid by `terrane render`:

![Technology Management — Frameworks, Controls, Systems](../svg/capability-alignment--cap-tech.svg)

**Hue is the entity type.**

| | Entity type |
|---|---|
| `#6d28d9` | capabilities |
| `#b91c1c` | controls |
| `#4d7c0f` | frameworks |
| `#4338ca` | systems |

30 entities, 69 relationships. Generated from the model; edit the model, not this file.
