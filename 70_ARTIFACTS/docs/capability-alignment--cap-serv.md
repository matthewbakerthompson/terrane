# Customer Management — Frameworks, Controls, Systems

One capability domain and what it answers to and what does it: its level-1 capabilities, the frameworks it follows and is placed in, the controls that govern it, and the systems that realize it. Links to its level-2 capabilities are on their own drawings; a domain with no framework or control shows none. Click any capability to continue from there.

```mermaid
%%{init: {'flowchart': {'curve': 'basis'}} }%%
flowchart LR
  %% Customer Management — Frameworks, Controls, Systems
  %% Generated from the model by `terrane render`. Do not edit by hand.

  subgraph grp_Capability["Capability"]
    direction LR
    CAP_SERV_05{{"Complaint Management"}}
    CAP_SERV_04{{"Correspondence Management"}}
    CAP_SERV_01{{"Customer Contact<br/>Management"}}
    CAP_SERV{{"Customer Management"}}
    CAP_SERV_09{{"Customer Retention"}}
    CAP_SERV_03{{"Digital Self-Service"}}
    CAP_SERV_06{{"Servicing Knowledge<br/>Management"}}
    CAP_SERV_08{{"Servicing Quality<br/>Monitoring"}}
  end

  subgraph grp_Control["Control"]
    direction LR
    CTL_COMPLAINT_REG[["Complaint regulatory<br/>routing"]]
    CTL_REGE_DETERM[["Dispute determination<br/>timeliness and notice"]]
    CTL_NOTICE_CONTENT[["Notice content and<br/>delivery evidence"]]
  end

  subgraph grp_Framework["Framework"]
    direction LR
    FW_BIAN["BIAN"]
  end

  subgraph grp_System["System"]
    direction LR
    SYS_CARDSVC_WEB["Card Servicing Web<br/>[AKS]"]
    SYS_CONTACT["Contact center platform"]
    SYS_DOC["Document management and<br/>archive"]
    SYS_CRM["Dynamics 365 Customer<br/>Service<br/>[Microsoft]"]
    SYS_DISPUTES_SAAS["Pega Smart Dispute<br/>[Pegasystems]"]
  end

  CAP_SERV_01 -->|"part of"| CAP_SERV
  CAP_SERV_03 -->|"part of"| CAP_SERV
  CAP_SERV_04 -->|"part of"| CAP_SERV
  CAP_SERV_05 -->|"part of"| CAP_SERV
  CAP_SERV_06 -->|"part of"| CAP_SERV
  CAP_SERV_08 -->|"part of"| CAP_SERV
  CAP_SERV_09 -->|"part of"| CAP_SERV
  CAP_SERV -->|"stance: Aligned to"| FW_BIAN
  CAP_SERV_01 -->|"Contact Center<br/>Operations"| FW_BIAN
  CAP_SERV_03 -->|"eBranch Operations"| FW_BIAN
  CAP_SERV_04 -->|"Document Services"| FW_BIAN
  CAP_SERV_05 -->|"Customer Case Management"| FW_BIAN
  CAP_SERV_06 -->|"Interactive Help"| FW_BIAN
  CAP_SERV_08 -->|"Contact Center<br/>Operations"| FW_BIAN
  CAP_SERV_09 -->|"Customer Relationship<br/>Management"| FW_BIAN
  CAP_SERV -->|"governed by"| CTL_COMPLAINT_REG
  CAP_SERV -->|"governed by"| CTL_NOTICE_CONTENT
  CAP_SERV -->|"governed by"| CTL_REGE_DETERM
  CAP_SERV_04 -->|"governed by"| CTL_NOTICE_CONTENT
  CAP_SERV_04 -->|"governed by"| CTL_REGE_DETERM
  CAP_SERV_05 -->|"governed by"| CTL_COMPLAINT_REG
  SYS_CARDSVC_WEB -->|"realizes"| CAP_SERV
  SYS_CRM -->|"realizes"| CAP_SERV
  SYS_CARDSVC_WEB -->|"realizes"| CAP_SERV_03
  SYS_CONTACT -->|"realizes"| CAP_SERV_01
  SYS_CONTACT -->|"realizes"| CAP_SERV_08
  SYS_CRM -->|"realizes"| CAP_SERV_05
  SYS_CRM -->|"realizes"| CAP_SERV_06
  SYS_CRM -->|"realizes"| CAP_SERV_09
  SYS_DISPUTES_SAAS -->|"realizes"| CAP_SERV_04
  SYS_DOC -->|"realizes"| CAP_SERV_04

  classDef s_capabilities__capabilities fill:#ddd6fe,stroke:#6d28d9,color:#0f172a,stroke-width:1.4px;
  classDef s_controls__controls fill:#fca5a5,stroke:#b91c1c,color:#0f172a,stroke-width:1.4px;
  classDef s_frameworks__frameworks fill:#d9f99d,stroke:#4d7c0f,color:#0f172a,stroke-width:1.4px;
  classDef s_systems__systems fill:#c7d6ff,stroke:#4338ca,color:#0f172a,stroke-width:1.4px;
  class CAP_SERV,CAP_SERV_01,CAP_SERV_03,CAP_SERV_04,CAP_SERV_05,CAP_SERV_06,CAP_SERV_08,CAP_SERV_09 s_capabilities__capabilities;
  class CTL_COMPLAINT_REG,CTL_NOTICE_CONTENT,CTL_REGE_DETERM s_controls__controls;
  class FW_BIAN s_frameworks__frameworks;
  class SYS_CARDSVC_WEB,SYS_CONTACT,SYS_CRM,SYS_DISPUTES_SAAS,SYS_DOC s_systems__systems;
  classDef boundary1 fill:#f3f5fb,stroke:#8f9bb5,color:#3b4a6b;
  class grp_Capability,grp_Control,grp_Framework,grp_System boundary1;
```

The same view as the app draws it, written beside the Mermaid by `terrane render`:

![Customer Management — Frameworks, Controls, Systems](../svg/capability-alignment--cap-serv.svg)

**Hue is the entity type.**

| | Entity type |
|---|---|
| `#6d28d9` | capabilities |
| `#b91c1c` | controls |
| `#4d7c0f` | frameworks |
| `#4338ca` | systems |

17 entities, 31 relationships. Generated from the model; edit the model, not this file.
