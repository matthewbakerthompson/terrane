# Statement Management — Frameworks, Controls, Systems

One capability domain and what it answers to and what does it: its level-1 capabilities, the frameworks it follows and is placed in, the controls that govern it, and the systems that realize it. Links to its level-2 capabilities are on their own drawings; a domain with no framework or control shows none. Click any capability to continue from there.

```mermaid
%%{init: {'flowchart': {'curve': 'basis'}} }%%
flowchart LR
  %% Statement Management — Frameworks, Controls, Systems
  %% Generated from the model by `terrane render`. Do not edit by hand.

  subgraph grp_Capability["Capability"]
    direction LR
    CAP_BILL_05{{"Balance Adjustment"}}
    CAP_BILL_06{{"Credit Balance Refund"}}
    CAP_BILL_01{{"Finance Charge Assessment"}}
    CAP_BILL_03{{"Statement Delivery"}}
    CAP_BILL_02{{"Statement Generation"}}
    CAP_BILL{{"Statement Management"}}
  end

  subgraph grp_Control["Control"]
    direction LR
    CTL_CREDIT_BAL[["Credit balance refund and<br/>escheatment"]]
    CTL_CYCLE_VALID[["Cycle assessment<br/>validation"]]
  end

  subgraph grp_Framework["Framework"]
    direction LR
    FW_BIAN["BIAN"]
  end

  subgraph grp_System["System"]
    direction LR
    SYS_CORE_LEDGER["Core Card Ledger"]
    SYS_STATEMENTS["Statement Generation"]
  end

  CAP_BILL_01 -->|"part of"| CAP_BILL
  CAP_BILL_02 -->|"part of"| CAP_BILL
  CAP_BILL_03 -->|"part of"| CAP_BILL
  CAP_BILL_05 -->|"part of"| CAP_BILL
  CAP_BILL_06 -->|"part of"| CAP_BILL
  CAP_BILL -->|"stance: Aligned to"| FW_BIAN
  CAP_BILL_01 -->|"Credit Card"| FW_BIAN
  CAP_BILL_02 -->|"Credit Card"| FW_BIAN
  CAP_BILL_03 -->|"Document Services"| FW_BIAN
  CAP_BILL_05 -->|"Customer Billing"| FW_BIAN
  CAP_BILL_06 -->|"Disbursement"| FW_BIAN
  CAP_BILL -->|"governed by"| CTL_CREDIT_BAL
  CAP_BILL -->|"governed by"| CTL_CYCLE_VALID
  CAP_BILL_01 -->|"governed by"| CTL_CYCLE_VALID
  CAP_BILL_02 -->|"governed by"| CTL_CYCLE_VALID
  CAP_BILL_06 -->|"governed by"| CTL_CREDIT_BAL
  SYS_CORE_LEDGER -->|"realizes"| CAP_BILL_01
  SYS_CORE_LEDGER -->|"realizes"| CAP_BILL_02
  SYS_CORE_LEDGER -->|"realizes"| CAP_BILL_05
  SYS_CORE_LEDGER -->|"realizes"| CAP_BILL_06
  SYS_STATEMENTS -->|"realizes"| CAP_BILL_03

  classDef s_capabilities__capabilities fill:#ddd6fe,stroke:#6d28d9,color:#0f172a,stroke-width:1.4px;
  classDef s_controls__controls fill:#fca5a5,stroke:#b91c1c,color:#0f172a,stroke-width:1.4px;
  classDef s_frameworks__frameworks fill:#d9f99d,stroke:#4d7c0f,color:#0f172a,stroke-width:1.4px;
  classDef s_systems__systems fill:#c7d6ff,stroke:#4338ca,color:#0f172a,stroke-width:1.4px;
  class CAP_BILL,CAP_BILL_01,CAP_BILL_02,CAP_BILL_03,CAP_BILL_05,CAP_BILL_06 s_capabilities__capabilities;
  class CTL_CREDIT_BAL,CTL_CYCLE_VALID s_controls__controls;
  class FW_BIAN s_frameworks__frameworks;
  class SYS_CORE_LEDGER,SYS_STATEMENTS s_systems__systems;
  classDef boundary1 fill:#f3f5fb,stroke:#8f9bb5,color:#3b4a6b;
  class grp_Capability,grp_Control,grp_Framework,grp_System boundary1;
```

The same view as the app draws it, written beside the Mermaid by `terrane render`:

![Statement Management — Frameworks, Controls, Systems](../svg/capability-alignment--cap-bill.svg)

**Hue is the entity type.**

| | Entity type |
|---|---|
| `#6d28d9` | capabilities |
| `#b91c1c` | controls |
| `#4d7c0f` | frameworks |
| `#4338ca` | systems |

11 entities, 21 relationships. Generated from the model; edit the model, not this file.
