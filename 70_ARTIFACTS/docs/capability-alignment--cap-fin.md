# Financial Management — Frameworks, Controls, Systems

One capability domain and what it answers to and what does it: its level-1 capabilities, the frameworks it follows and is placed in, the controls that govern it, and the systems that realize it. Links to its level-2 capabilities are on their own drawings; a domain with no framework or control shows none. Click any capability to continue from there.

```mermaid
%%{init: {'flowchart': {'curve': 'basis'}} }%%
flowchart LR
  %% Financial Management — Frameworks, Controls, Systems
  %% Generated from the model by `terrane render`. Do not edit by hand.

  subgraph grp_Capability["Capability"]
    direction LR
    CAP_FIN_05{{"Accounts Payable<br/>Management"}}
    CAP_FIN_06{{"Cash Reconciliation"}}
    CAP_FIN{{"Financial Management"}}
    CAP_FIN_01{{"General Ledger Management"}}
    CAP_FIN_03{{"Liquidity Management"}}
    CAP_FIN_04{{"Regulatory Report<br/>Management"}}
    CAP_FIN_02{{"Revenue Accounting"}}
  end

  subgraph grp_Control["Control"]
    direction LR
    CTL_CHARGEOFF_TIME[["Charge-off timing to<br/>policy"]]
    CTL_CLOSE_SIGNOFF[["Close reconciliation<br/>sign-off"]]
    CTL_DAILY_RECON[["Daily settlement and<br/>clearing reconciliation"]]
    CTL_DQ_GATE[["Ingestion data quality<br/>gate"]]
    CTL_REGRPT_CERT[["Regulatory report<br/>certification"]]
    CTL_FUNDING_CONF[["Settlement funding<br/>confirmation"]]
  end

  subgraph grp_Framework["Framework"]
    direction LR
    FW_APQC["APQC Process<br/>Classification Framework"]
    FW_BIAN["BIAN"]
  end

  subgraph grp_System["System"]
    direction LR
    SYS_COLLECT_API["Collections Workspace<br/>Service<br/>[AKS · Collections Workspace Cache]"]
    SYS_CORE_LEDGER["Core Card Ledger"]
    SYS_DATA_INGEST["Enterprise Data Ingestion<br/>Hub<br/>[Service Bus · Snowflake Data Cloud]"]
    SYS_GL["General ledger"]
    SYS_RECON["Reconciliation platform"]
    SYS_REG_REPORTING["Regulatory Reporting<br/>Engine<br/>[AKS · Snowflake Data Cloud]"]
    SYS_REWARDS["Rewards ledger"]
    SYS_TREASURY["Treasury management"]
  end

  CAP_FIN_01 -->|"part of"| CAP_FIN
  CAP_FIN_02 -->|"part of"| CAP_FIN
  CAP_FIN_03 -->|"part of"| CAP_FIN
  CAP_FIN_04 -->|"part of"| CAP_FIN
  CAP_FIN_05 -->|"part of"| CAP_FIN
  CAP_FIN_06 -->|"part of"| CAP_FIN
  CAP_FIN -->|"stance: Aligned to"| FW_APQC
  CAP_FIN_01 -->|"Financial Accounting"| FW_BIAN
  CAP_FIN_02 -->|"Financial Accounting"| FW_BIAN
  CAP_FIN_03 -->|"Position Management"| FW_BIAN
  CAP_FIN_04 -->|"Regulatory Reporting"| FW_BIAN
  CAP_FIN_05 -->|"9.0 Manage Financial<br/>Resources"| FW_APQC
  CAP_FIN_06 -->|"Account Reconciliation"| FW_BIAN
  CAP_FIN -->|"governed by"| CTL_CHARGEOFF_TIME
  CAP_FIN -->|"governed by"| CTL_CLOSE_SIGNOFF
  CAP_FIN -->|"governed by"| CTL_DAILY_RECON
  CAP_FIN -->|"governed by"| CTL_DQ_GATE
  CAP_FIN -->|"governed by"| CTL_FUNDING_CONF
  CAP_FIN -->|"governed by"| CTL_REGRPT_CERT
  CAP_FIN_01 -->|"governed by"| CTL_CHARGEOFF_TIME
  CAP_FIN_01 -->|"governed by"| CTL_CLOSE_SIGNOFF
  CAP_FIN_02 -->|"governed by"| CTL_DAILY_RECON
  CAP_FIN_03 -->|"governed by"| CTL_DAILY_RECON
  CAP_FIN_03 -->|"governed by"| CTL_FUNDING_CONF
  CAP_FIN_04 -->|"governed by"| CTL_DQ_GATE
  CAP_FIN_04 -->|"governed by"| CTL_REGRPT_CERT
  SYS_COLLECT_API -->|"realizes"| CAP_FIN_02
  SYS_CORE_LEDGER -->|"realizes"| CAP_FIN_01
  SYS_CORE_LEDGER -->|"realizes"| CAP_FIN_02
  SYS_CORE_LEDGER -->|"realizes"| CAP_FIN_03
  SYS_DATA_INGEST -->|"realizes"| CAP_FIN_02
  SYS_DATA_INGEST -->|"realizes"| CAP_FIN_04
  SYS_GL -->|"realizes"| CAP_FIN_01
  SYS_GL -->|"realizes"| CAP_FIN_02
  SYS_GL -->|"realizes"| CAP_FIN_05
  SYS_RECON -->|"realizes"| CAP_FIN_06
  SYS_REG_REPORTING -->|"realizes"| CAP_FIN_04
  SYS_REWARDS -->|"realizes"| CAP_FIN_02
  SYS_TREASURY -->|"realizes"| CAP_FIN_03

  classDef s_capabilities__capabilities fill:#ddd6fe,stroke:#6d28d9,color:#0f172a,stroke-width:1.4px;
  classDef s_controls__controls fill:#fca5a5,stroke:#b91c1c,color:#0f172a,stroke-width:1.4px;
  classDef s_frameworks__frameworks fill:#d9f99d,stroke:#4d7c0f,color:#0f172a,stroke-width:1.4px;
  classDef s_systems__systems fill:#c7d6ff,stroke:#4338ca,color:#0f172a,stroke-width:1.4px;
  class CAP_FIN,CAP_FIN_01,CAP_FIN_02,CAP_FIN_03,CAP_FIN_04,CAP_FIN_05,CAP_FIN_06 s_capabilities__capabilities;
  class CTL_CHARGEOFF_TIME,CTL_CLOSE_SIGNOFF,CTL_DAILY_RECON,CTL_DQ_GATE,CTL_FUNDING_CONF,CTL_REGRPT_CERT s_controls__controls;
  class FW_APQC,FW_BIAN s_frameworks__frameworks;
  class SYS_COLLECT_API,SYS_CORE_LEDGER,SYS_DATA_INGEST,SYS_GL,SYS_RECON,SYS_REG_REPORTING,SYS_REWARDS,SYS_TREASURY s_systems__systems;
  classDef boundary1 fill:#f3f5fb,stroke:#8f9bb5,color:#3b4a6b;
  class grp_Capability,grp_Control,grp_Framework,grp_System boundary1;
```

The same view as the app draws it, written beside the Mermaid by `terrane render`:

![Financial Management — Frameworks, Controls, Systems](../svg/capability-alignment--cap-fin.svg)

**Hue is the entity type.**

| | Entity type |
|---|---|
| `#6d28d9` | capabilities |
| `#b91c1c` | controls |
| `#4d7c0f` | frameworks |
| `#4338ca` | systems |

23 entities, 39 relationships. Generated from the model; edit the model, not this file.
