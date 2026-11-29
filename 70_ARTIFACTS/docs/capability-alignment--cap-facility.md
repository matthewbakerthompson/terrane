# Facility Management — Frameworks, Controls, Systems

One capability domain and everything connected to it: its level-1 capabilities, the frameworks it aligns to, the controls that govern it, and the systems that realize it. Click any capability to continue from there.

```mermaid
%%{init: {'flowchart': {'curve': 'basis'}} }%%
flowchart LR
  %% Facility Management — Frameworks, Controls, Systems
  %% Generated from the model by `terrane render`. Do not edit by hand.

  subgraph grp_Capability["Capability"]
    direction LR
    CAP_FACILITY{{"Facility Management"}}
    CAP_CORP_04{{"Facility Operations"}}
    CAP_FACILITY_01{{"Physical Security<br/>Management"}}
    CAP_FACILITY_02{{"Real Estate Management"}}
  end

  subgraph grp_Framework["Framework"]
    direction LR
    FW_APQC["APQC Process<br/>Classification Framework"]
    FW_CRI["CRI Profile"]
  end

  subgraph grp_Process["Process"]
    direction LR
    P_FINANCE_005[\"Administer site leases and<br/>critical dates"/]
    P_INFOSEC_006[\"Grant and revoke site<br/>badge access"/]
    P_TECH_005[\"Plan and dispatch site<br/>maintenance"/]
  end

  subgraph grp_System["System"]
    direction LR
    SYS_IWMS["Integrated workplace<br/>management system"]
    SYS_PACS["Physical access control<br/>system"]
  end

  CAP_CORP_04 -->|"part of"| CAP_FACILITY
  CAP_FACILITY_01 -->|"part of"| CAP_FACILITY
  CAP_FACILITY_02 -->|"part of"| CAP_FACILITY
  CAP_FACILITY -->|"Aligned to"| FW_APQC
  CAP_CORP_04 -->|"10.0 Acquire, Construct…"| FW_APQC
  CAP_FACILITY_01 -->|"Protect #gt; Identity M…"| FW_CRI
  CAP_FACILITY_02 -->|"10.0 Acquire, Construct…"| FW_APQC
  P_FINANCE_005 -->|"supported by"| CAP_FACILITY_02
  P_INFOSEC_006 -->|"supported by"| CAP_FACILITY_01
  P_TECH_005 -->|"supported by"| CAP_CORP_04
  SYS_IWMS -->|"realizes"| CAP_CORP_04
  SYS_IWMS -->|"realizes"| CAP_FACILITY_02
  SYS_PACS -->|"realizes"| CAP_FACILITY_01

  classDef s_capabilities__capabilities fill:#ddd6fe,stroke:#6d28d9,color:#0f172a,stroke-width:1.4px;
  classDef s_frameworks__frameworks fill:#d9f99d,stroke:#4d7c0f,color:#0f172a,stroke-width:1.4px;
  classDef s_processes__processes fill:#bae6fd,stroke:#0369a1,color:#0f172a,stroke-width:1.4px;
  classDef s_systems__systems fill:#c7d6ff,stroke:#4338ca,color:#0f172a,stroke-width:1.4px;
  class CAP_CORP_04,CAP_FACILITY,CAP_FACILITY_01,CAP_FACILITY_02 s_capabilities__capabilities;
  class FW_APQC,FW_CRI s_frameworks__frameworks;
  class P_FINANCE_005,P_INFOSEC_006,P_TECH_005 s_processes__processes;
  class SYS_IWMS,SYS_PACS s_systems__systems;
  classDef boundary1 fill:#f3f5fb,stroke:#8f9bb5,color:#3b4a6b;
  class grp_Capability,grp_Framework,grp_Process,grp_System boundary1;
```

The same view as the app draws it, written beside the Mermaid by `terrane render`:

![Facility Management — Frameworks, Controls, Systems](../svg/capability-alignment--cap-facility.svg)

**Hue is the entity type.**

| | Entity type |
|---|---|
| `#6d28d9` | capabilities |
| `#4d7c0f` | frameworks |
| `#0369a1` | processes |
| `#4338ca` | systems |

11 entities, 13 relationships. Generated from the model; edit the model, not this file.
