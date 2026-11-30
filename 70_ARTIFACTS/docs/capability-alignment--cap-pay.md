# Transaction Management — Frameworks, Controls, Systems

One capability domain and what it answers to and what does it: its level-1 capabilities, the frameworks it follows and is placed in, the controls that govern it, and the systems that realize it. Links to its level-2 capabilities are on their own drawings; a domain with no framework or control shows none. Click any capability to continue from there.

```mermaid
%%{init: {'flowchart': {'curve': 'basis'}} }%%
flowchart LR
  %% Transaction Management — Frameworks, Controls, Systems
  %% Generated from the model by `terrane render`. Do not edit by hand.

  subgraph grp_Capability["Capability"]
    direction LR
    CAP_PAY_01{{"Authorization Processing"}}
    CAP_PAY_02{{"Card Clearing"}}
    CAP_PAY_08{{"Card Transaction Posting"}}
    CAP_PAY_03{{"Cardholder Payment<br/>Management"}}
    CAP_PAY_06{{"Network Reconciliation"}}
    CAP_PAY_05{{"Network Settlement"}}
    CAP_PAY_04{{"Returned Payment<br/>Management"}}
    CAP_PAY{{"Transaction Management"}}
  end

  subgraph grp_Control["Control"]
    direction LR
    CTL_AUTH_AVAIL[["Authorization availability<br/>and stand-in"]]
    CTL_DAILY_RECON[["Daily settlement and<br/>clearing reconciliation"]]
    CTL_FRAUD_SLA[["Fraud alert handling<br/>service level"]]
    CTL_PMT_ALLOC[["Payment allocation to rule"]]
    CTL_PMT_POSTING[["Payment posting timeliness"]]
    CTL_CHG_APPROVAL[["Production change approval"]]
  end

  subgraph grp_Framework["Framework"]
    direction LR
    FW_BIAN["BIAN"]
    FW_PCI_DSS["PCI DSS"]
  end

  subgraph grp_System["System"]
    direction LR
    SYS_AUTH_SWITCH["Authorization Switch"]
    SYS_CORE_LEDGER["Core Card Ledger"]
    SYS_DATA_INGEST["Enterprise Data Ingestion<br/>Hub<br/>[Service Bus · Snowflake Data Cloud]"]
    SYS_PAYMENT_GW["Payment capture gateway"]
    SYS_RECON["Reconciliation platform"]
  end

  CAP_PAY_01 -->|"part of"| CAP_PAY
  CAP_PAY_02 -->|"part of"| CAP_PAY
  CAP_PAY_03 -->|"part of"| CAP_PAY
  CAP_PAY_04 -->|"part of"| CAP_PAY
  CAP_PAY_05 -->|"part of"| CAP_PAY
  CAP_PAY_06 -->|"part of"| CAP_PAY
  CAP_PAY_08 -->|"part of"| CAP_PAY
  CAP_PAY -->|"stance: Aligned to"| FW_BIAN
  CAP_PAY -->|"stance: Governed by"| FW_PCI_DSS
  CAP_PAY_01 -->|"Card Authorization"| FW_BIAN
  CAP_PAY_02 -->|"Card Clearing"| FW_BIAN
  CAP_PAY_08 -->|"Card Transaction Capture"| FW_BIAN
  CAP_PAY_03 -->|"Credit Card"| FW_BIAN
  CAP_PAY_04 -->|"Payment Order Initiation"| FW_BIAN
  CAP_PAY_05 -->|"Card Financial<br/>Settlement"| FW_BIAN
  CAP_PAY_06 -->|"Account Reconciliation"| FW_BIAN
  CAP_PAY -->|"governed by"| CTL_AUTH_AVAIL
  CAP_PAY -->|"governed by"| CTL_CHG_APPROVAL
  CAP_PAY -->|"governed by"| CTL_DAILY_RECON
  CAP_PAY -->|"governed by"| CTL_FRAUD_SLA
  CAP_PAY -->|"governed by"| CTL_PMT_ALLOC
  CAP_PAY -->|"governed by"| CTL_PMT_POSTING
  CAP_PAY_01 -->|"governed by"| CTL_AUTH_AVAIL
  CAP_PAY_01 -->|"governed by"| CTL_CHG_APPROVAL
  CAP_PAY_01 -->|"governed by"| CTL_FRAUD_SLA
  CAP_PAY_02 -->|"governed by"| CTL_DAILY_RECON
  CAP_PAY_03 -->|"governed by"| CTL_PMT_ALLOC
  CAP_PAY_03 -->|"governed by"| CTL_PMT_POSTING
  CAP_PAY_05 -->|"governed by"| CTL_DAILY_RECON
  CAP_PAY_06 -->|"governed by"| CTL_DAILY_RECON
  CAP_PAY_08 -->|"governed by"| CTL_DAILY_RECON
  SYS_AUTH_SWITCH -->|"realizes"| CAP_PAY
  SYS_AUTH_SWITCH -->|"realizes"| CAP_PAY_01
  SYS_CORE_LEDGER -->|"realizes"| CAP_PAY_01
  SYS_CORE_LEDGER -->|"realizes"| CAP_PAY_02
  SYS_CORE_LEDGER -->|"realizes"| CAP_PAY_03
  SYS_CORE_LEDGER -->|"realizes"| CAP_PAY_05
  SYS_CORE_LEDGER -->|"realizes"| CAP_PAY_08
  SYS_DATA_INGEST -->|"realizes"| CAP_PAY_05
  SYS_PAYMENT_GW -->|"realizes"| CAP_PAY_03
  SYS_PAYMENT_GW -->|"realizes"| CAP_PAY_04
  SYS_RECON -->|"realizes"| CAP_PAY_06

  classDef s_capabilities__capabilities fill:#ddd6fe,stroke:#6d28d9,color:#0f172a,stroke-width:1.4px;
  classDef s_controls__controls fill:#fca5a5,stroke:#b91c1c,color:#0f172a,stroke-width:1.4px;
  classDef s_frameworks__frameworks fill:#d9f99d,stroke:#4d7c0f,color:#0f172a,stroke-width:1.4px;
  classDef s_systems__systems fill:#c7d6ff,stroke:#4338ca,color:#0f172a,stroke-width:1.4px;
  class CAP_PAY,CAP_PAY_01,CAP_PAY_02,CAP_PAY_03,CAP_PAY_04,CAP_PAY_05,CAP_PAY_06,CAP_PAY_08 s_capabilities__capabilities;
  class CTL_AUTH_AVAIL,CTL_CHG_APPROVAL,CTL_DAILY_RECON,CTL_FRAUD_SLA,CTL_PMT_ALLOC,CTL_PMT_POSTING s_controls__controls;
  class FW_BIAN,FW_PCI_DSS s_frameworks__frameworks;
  class SYS_AUTH_SWITCH,SYS_CORE_LEDGER,SYS_DATA_INGEST,SYS_PAYMENT_GW,SYS_RECON s_systems__systems;
  classDef boundary1 fill:#f3f5fb,stroke:#8f9bb5,color:#3b4a6b;
  class grp_Capability,grp_Control,grp_Framework,grp_System boundary1;
```

The same view as the app draws it, written beside the Mermaid by `terrane render`:

![Transaction Management — Frameworks, Controls, Systems](../svg/capability-alignment--cap-pay.svg)

**Hue is the entity type.**

| | Entity type |
|---|---|
| `#6d28d9` | capabilities |
| `#b91c1c` | controls |
| `#4d7c0f` | frameworks |
| `#4338ca` | systems |

21 entities, 42 relationships. Generated from the model; edit the model, not this file.
