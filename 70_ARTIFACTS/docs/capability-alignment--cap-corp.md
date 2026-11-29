# Workforce Management — Frameworks, Controls, Systems

One capability domain and everything connected to it: its level-1 capabilities, the frameworks it aligns to, the controls that govern it, and the systems that realize it. Click any capability to continue from there.

```mermaid
%%{init: {'flowchart': {'curve': 'basis'}} }%%
flowchart LR
  %% Workforce Management — Frameworks, Controls, Systems
  %% Generated from the model by `terrane render`. Do not edit by hand.

  subgraph grp_Capability["Capability"]
    direction LR
    CAP_CORP_07{{"Compensation Management"}}
    CAP_CORP_02{{"Competency Management"}}
    CAP_CORP_01{{"Employee Lifecycle<br/>Management"}}
    CAP_CORP{{"Workforce Management"}}
    CAP_CORP_06{{"Workforce Planning"}}
  end

  subgraph grp_Framework["Framework"]
    direction LR
    FW_APQC["APQC Process<br/>Classification Framework"]
  end

  subgraph grp_Process["Process"]
    direction LR
    P_COMPLIANCE_009[\"Assign and track required<br/>training"/]
    P_STRATEGY_003[\"Build the annual headcount<br/>and location plan"/]
    P_INFOSEC_005[\"Process employee hires,<br/>transfers and terminations"/]
    P_FINANCE_004[\"Run payroll and post it to<br/>the ledger"/]
  end

  subgraph grp_System["System"]
    direction LR
    SYS_HRIS["Human resources<br/>information system"]
    SYS_LMS["Learning management system"]
  end

  CAP_CORP_01 -->|"part of"| CAP_CORP
  CAP_CORP_02 -->|"part of"| CAP_CORP
  CAP_CORP_06 -->|"part of"| CAP_CORP
  CAP_CORP_07 -->|"part of"| CAP_CORP
  CAP_CORP -->|"Aligned to"| FW_APQC
  CAP_CORP_01 -->|"7.0 Develop and Manage…"| FW_APQC
  CAP_CORP_02 -->|"7.0 Develop and Manage…"| FW_APQC
  CAP_CORP_06 -->|"7.0 Develop and Manage…"| FW_APQC
  CAP_CORP_07 -->|"7.0 Develop and Manage…"| FW_APQC
  P_COMPLIANCE_009 -->|"supported by"| CAP_CORP_02
  P_FINANCE_004 -->|"supported by"| CAP_CORP_07
  P_INFOSEC_005 -->|"supported by"| CAP_CORP_01
  P_STRATEGY_003 -->|"supported by"| CAP_CORP_06
  SYS_HRIS -->|"realizes"| CAP_CORP_01
  SYS_HRIS -->|"realizes"| CAP_CORP_06
  SYS_HRIS -->|"realizes"| CAP_CORP_07
  SYS_LMS -->|"realizes"| CAP_CORP_02

  classDef s_capabilities__capabilities fill:#ddd6fe,stroke:#6d28d9,color:#0f172a,stroke-width:1.4px;
  classDef s_frameworks__frameworks fill:#d9f99d,stroke:#4d7c0f,color:#0f172a,stroke-width:1.4px;
  classDef s_processes__processes fill:#bae6fd,stroke:#0369a1,color:#0f172a,stroke-width:1.4px;
  classDef s_systems__systems fill:#c7d6ff,stroke:#4338ca,color:#0f172a,stroke-width:1.4px;
  class CAP_CORP,CAP_CORP_01,CAP_CORP_02,CAP_CORP_06,CAP_CORP_07 s_capabilities__capabilities;
  class FW_APQC s_frameworks__frameworks;
  class P_COMPLIANCE_009,P_FINANCE_004,P_INFOSEC_005,P_STRATEGY_003 s_processes__processes;
  class SYS_HRIS,SYS_LMS s_systems__systems;
  classDef boundary1 fill:#f3f5fb,stroke:#8f9bb5,color:#3b4a6b;
  class grp_Capability,grp_Framework,grp_Process,grp_System boundary1;
```

The same view as the app draws it, written beside the Mermaid by `terrane render`:

![Workforce Management — Frameworks, Controls, Systems](../svg/capability-alignment--cap-corp.svg)

**Hue is the entity type.**

| | Entity type |
|---|---|
| `#6d28d9` | capabilities |
| `#4d7c0f` | frameworks |
| `#0369a1` | processes |
| `#4338ca` | systems |

12 entities, 17 relationships. Generated from the model; edit the model, not this file.
