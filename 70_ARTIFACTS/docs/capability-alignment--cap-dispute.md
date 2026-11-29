# Dispute Management — Frameworks, Controls, Systems

One capability domain and everything connected to it: its level-1 capabilities, the frameworks it aligns to, the controls that govern it, and the systems that realize it. Click any capability to continue from there.

```mermaid
%%{init: {'flowchart': {'curve': 'basis'}} }%%
flowchart LR
  %% Dispute Management — Frameworks, Controls, Systems
  %% Generated from the model by `terrane render`. Do not edit by hand.

  subgraph grp_Capability["Capability"]
    direction LR
    CAP_FRAUD_04{{"Chargeback Management"}}
    CAP_FRAUD_03{{"Dispute Intake"}}
    CAP_DISPUTE{{"Dispute Management"}}
  end

  subgraph grp_Control["Control"]
    direction LR
    CTL_REGE_ACK[["Dispute acknowledgment<br/>timeliness"]]
    CTL_REGE_DETERM[["Dispute determination<br/>timeliness and notice"]]
    CTL_REGE_PROVCR[["Provisional credit within<br/>regulatory window"]]
  end

  subgraph grp_Framework["Framework"]
    direction LR
    FW_BIAN["BIAN"]
  end

  subgraph grp_Process["Process"]
    direction LR
    P_DISPUTE_002[\"Execute network chargeback"/]
    P_DISPUTE_004[\"Finalize dispute<br/>determination and notify"/]
    P_DISPUTE_001[\"Process cardholder dispute<br/>claim"/]
    P_DISPUTE_003[\"Process representment and<br/>pre-arbitration"/]
  end

  subgraph grp_System["System"]
    direction LR
    SYS_DISPUTES_SAAS["Pega Smart Dispute<br/>[Pegasystems]"]
  end

  CAP_FRAUD_03 -->|"part of"| CAP_DISPUTE
  CAP_FRAUD_04 -->|"part of"| CAP_DISPUTE
  CAP_DISPUTE -->|"Aligned to"| FW_BIAN
  CAP_FRAUD_03 -->|"Sales and Service #gt;…"| FW_BIAN
  CAP_FRAUD_04 -->|"Sales and Service #gt;…"| FW_BIAN
  P_DISPUTE_001 -->|"supported by"| CAP_FRAUD_03
  P_DISPUTE_002 -->|"supported by"| CAP_FRAUD_04
  P_DISPUTE_003 -->|"supported by"| CAP_FRAUD_04
  P_DISPUTE_004 -->|"supported by"| CAP_FRAUD_03
  CAP_DISPUTE -->|"governed by"| CTL_REGE_ACK
  CAP_DISPUTE -->|"governed by"| CTL_REGE_DETERM
  CAP_DISPUTE -->|"governed by"| CTL_REGE_PROVCR
  CAP_FRAUD_03 -->|"governed by"| CTL_REGE_ACK
  CAP_FRAUD_03 -->|"governed by"| CTL_REGE_DETERM
  CAP_FRAUD_03 -->|"governed by"| CTL_REGE_PROVCR
  CAP_FRAUD_04 -->|"governed by"| CTL_REGE_DETERM
  SYS_DISPUTES_SAAS -->|"realizes"| CAP_FRAUD_03
  SYS_DISPUTES_SAAS -->|"realizes"| CAP_FRAUD_04

  classDef s_capabilities__capabilities fill:#ddd6fe,stroke:#6d28d9,color:#0f172a,stroke-width:1.4px;
  classDef s_controls__controls fill:#fca5a5,stroke:#b91c1c,color:#0f172a,stroke-width:1.4px;
  classDef s_frameworks__frameworks fill:#d9f99d,stroke:#4d7c0f,color:#0f172a,stroke-width:1.4px;
  classDef s_processes__processes fill:#bae6fd,stroke:#0369a1,color:#0f172a,stroke-width:1.4px;
  classDef s_systems__systems fill:#c7d6ff,stroke:#4338ca,color:#0f172a,stroke-width:1.4px;
  class CAP_DISPUTE,CAP_FRAUD_03,CAP_FRAUD_04 s_capabilities__capabilities;
  class CTL_REGE_ACK,CTL_REGE_DETERM,CTL_REGE_PROVCR s_controls__controls;
  class FW_BIAN s_frameworks__frameworks;
  class P_DISPUTE_001,P_DISPUTE_002,P_DISPUTE_003,P_DISPUTE_004 s_processes__processes;
  class SYS_DISPUTES_SAAS s_systems__systems;
  classDef boundary1 fill:#f3f5fb,stroke:#8f9bb5,color:#3b4a6b;
  class grp_Capability,grp_Control,grp_Framework,grp_Process,grp_System boundary1;
```

The same view as the app draws it, written beside the Mermaid by `terrane render`:

![Dispute Management — Frameworks, Controls, Systems](../svg/capability-alignment--cap-dispute.svg)

**Hue is the entity type.**

| | Entity type |
|---|---|
| `#6d28d9` | capabilities |
| `#b91c1c` | controls |
| `#4d7c0f` | frameworks |
| `#0369a1` | processes |
| `#4338ca` | systems |

12 entities, 18 relationships. Generated from the model; edit the model, not this file.
