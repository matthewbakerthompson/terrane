# Campaign Management — Frameworks, Controls, Systems

One capability domain and what it answers to and what does it: its level-1 capabilities, the frameworks it follows and is placed in, the controls that govern it, and the systems that realize it. Links to its level-2 capabilities are on their own drawings; a domain with no framework or control shows none. Click any capability to continue from there.

```mermaid
%%{init: {'flowchart': {'curve': 'basis'}} }%%
flowchart LR
  %% Campaign Management — Frameworks, Controls, Systems
  %% Generated from the model by `terrane render`. Do not edit by hand.

  subgraph grp_Capability["Capability"]
    direction LR
    CAP_ACQ_03{{"Campaign Execution"}}
    CAP_ACQ{{"Campaign Management"}}
    CAP_ACQ_05{{"Campaign Performance<br/>Analysis"}}
    CAP_ACQ_04{{"Marketing Material Review"}}
    CAP_ACQ_02{{"Offer Management"}}
    CAP_ACQ_01{{"Prospect Management"}}
  end

  subgraph grp_Control["Control"]
    direction LR
    CTL_MKT_REVIEW[["Marketing material<br/>compliance review"]]
  end

  subgraph grp_Framework["Framework"]
    direction LR
    FW_BIAN["BIAN"]
  end

  subgraph grp_System["System"]
    direction LR
    SYS_MARKETING["Campaign management"]
    SYS_CREDIT_DATA["Credit data and<br/>decisioning environment<br/>[Snowflake Data Cloud]"]
    SYS_DATA_INGEST["Enterprise Data Ingestion<br/>Hub<br/>[Service Bus · Snowflake Data Cloud]"]
    SYS_PROSPECT_DATA["Prospect and marketing<br/>data services"]
  end

  CAP_ACQ_01 -->|"part of"| CAP_ACQ
  CAP_ACQ_02 -->|"part of"| CAP_ACQ
  CAP_ACQ_03 -->|"part of"| CAP_ACQ
  CAP_ACQ_04 -->|"part of"| CAP_ACQ
  CAP_ACQ_05 -->|"part of"| CAP_ACQ
  CAP_ACQ -->|"stance: Informed by"| FW_BIAN
  CAP_ACQ_01 -->|"Market Information<br/>Management"| FW_BIAN
  CAP_ACQ_02 -->|"Customer Offer"| FW_BIAN
  CAP_ACQ_03 -->|"Prospect Campaign<br/>Execution"| FW_BIAN
  CAP_ACQ_04 -->|"Regulatory Compliance"| FW_BIAN
  CAP_ACQ_05 -->|"Market Information<br/>Management"| FW_BIAN
  CAP_ACQ -->|"governed by"| CTL_MKT_REVIEW
  CAP_ACQ_04 -->|"governed by"| CTL_MKT_REVIEW
  SYS_CREDIT_DATA -->|"realizes"| CAP_ACQ_02
  SYS_CREDIT_DATA -->|"realizes"| CAP_ACQ_04
  SYS_DATA_INGEST -->|"realizes"| CAP_ACQ_05
  SYS_MARKETING -->|"realizes"| CAP_ACQ_03
  SYS_PROSPECT_DATA -->|"realizes"| CAP_ACQ_01

  classDef s_capabilities__capabilities fill:#ddd6fe,stroke:#6d28d9,color:#0f172a,stroke-width:1.4px;
  classDef s_controls__controls fill:#fca5a5,stroke:#b91c1c,color:#0f172a,stroke-width:1.4px;
  classDef s_frameworks__frameworks fill:#d9f99d,stroke:#4d7c0f,color:#0f172a,stroke-width:1.4px;
  classDef s_systems__systems fill:#c7d6ff,stroke:#4338ca,color:#0f172a,stroke-width:1.4px;
  class CAP_ACQ,CAP_ACQ_01,CAP_ACQ_02,CAP_ACQ_03,CAP_ACQ_04,CAP_ACQ_05 s_capabilities__capabilities;
  class CTL_MKT_REVIEW s_controls__controls;
  class FW_BIAN s_frameworks__frameworks;
  class SYS_CREDIT_DATA,SYS_DATA_INGEST,SYS_MARKETING,SYS_PROSPECT_DATA s_systems__systems;
  classDef boundary1 fill:#f3f5fb,stroke:#8f9bb5,color:#3b4a6b;
  class grp_Capability,grp_Control,grp_Framework,grp_System boundary1;
```

The same view as the app draws it, written beside the Mermaid by `terrane render`:

![Campaign Management — Frameworks, Controls, Systems](../svg/capability-alignment--cap-acq.svg)

**Hue is the entity type.**

| | Entity type |
|---|---|
| `#6d28d9` | capabilities |
| `#b91c1c` | controls |
| `#4d7c0f` | frameworks |
| `#4338ca` | systems |

12 entities, 18 relationships. Generated from the model; edit the model, not this file.
