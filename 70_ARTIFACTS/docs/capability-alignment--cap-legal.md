# Legal Matter Management — Frameworks, Controls, Systems

One capability domain and everything connected to it: its level-1 capabilities, the frameworks it aligns to, the controls that govern it, and the systems that realize it. Click any capability to continue from there.

```mermaid
%%{init: {'flowchart': {'curve': 'basis'}} }%%
flowchart LR
  %% Legal Matter Management — Frameworks, Controls, Systems
  %% Generated from the model by `terrane render`. Do not edit by hand.

  subgraph grp_Capability["Capability"]
    direction LR
    CAP_CORP_03{{"Legal Counsel"}}
    CAP_LEGAL{{"Legal Matter Management"}}
    CAP_LEGAL_01{{"Litigation Management"}}
  end

  subgraph grp_Framework["Framework"]
    direction LR
    FW_APQC["APQC Process<br/>Classification Framework"]
  end

  subgraph grp_Process["Process"]
    direction LR
    P_CLIENTMGMT_003[\"Draft and negotiate client<br/>servicing agreement"/]
    P_RISK_004[\"Open, staff and reserve<br/>litigation matters"/]
  end

  subgraph grp_System["System"]
    direction LR
    SYS_DOC["Document management and<br/>archive"]
    SYS_LEGAL_MATTER["Legal matter management<br/>[SaaS]"]
  end

  CAP_CORP_03 -->|"part of"| CAP_LEGAL
  CAP_LEGAL_01 -->|"part of"| CAP_LEGAL
  CAP_LEGAL -->|"Aligned to"| FW_APQC
  CAP_CORP_03 -->|"12.0 Manage External Re…"| FW_APQC
  CAP_LEGAL_01 -->|"12.0 Manage External Re…"| FW_APQC
  P_CLIENTMGMT_003 -->|"supported by"| CAP_CORP_03
  P_RISK_004 -->|"supported by"| CAP_LEGAL_01
  SYS_DOC -->|"realizes"| CAP_CORP_03
  SYS_LEGAL_MATTER -->|"realizes"| CAP_LEGAL_01

  classDef s_capabilities__capabilities fill:#ddd6fe,stroke:#6d28d9,color:#0f172a,stroke-width:1.4px;
  classDef s_frameworks__frameworks fill:#d9f99d,stroke:#4d7c0f,color:#0f172a,stroke-width:1.4px;
  classDef s_processes__processes fill:#bae6fd,stroke:#0369a1,color:#0f172a,stroke-width:1.4px;
  classDef s_systems__systems fill:#c7d6ff,stroke:#4338ca,color:#0f172a,stroke-width:1.4px;
  class CAP_CORP_03,CAP_LEGAL,CAP_LEGAL_01 s_capabilities__capabilities;
  class FW_APQC s_frameworks__frameworks;
  class P_CLIENTMGMT_003,P_RISK_004 s_processes__processes;
  class SYS_DOC,SYS_LEGAL_MATTER s_systems__systems;
  classDef boundary1 fill:#f3f5fb,stroke:#8f9bb5,color:#3b4a6b;
  class grp_Capability,grp_Framework,grp_Process,grp_System boundary1;
```

The same view as the app draws it, written beside the Mermaid by `terrane render`:

![Legal Matter Management — Frameworks, Controls, Systems](../svg/capability-alignment--cap-legal.svg)

**Hue is the entity type.**

| | Entity type |
|---|---|
| `#6d28d9` | capabilities |
| `#4d7c0f` | frameworks |
| `#0369a1` | processes |
| `#4338ca` | systems |

8 entities, 9 relationships. Generated from the model; edit the model, not this file.
