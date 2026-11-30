# Pega Smart Dispute — Processes and Capabilities

One system, every process that uses it grouped by its role, Primary or Supporting, and the capabilities those processes support: what changing the system would touch.

```mermaid
%%{init: {'flowchart': {'curve': 'basis'}} }%%
flowchart LR
  %% Pega Smart Dispute — Processes and Capabilities
  %% Generated from the model by `terrane render`. Do not edit by hand.

  subgraph grp_Capability["Capability"]
    direction LR
    CAP_FRAUD_06{{"Account Takeover Response"}}
    CAP_FRAUD_04_02{{"Chargeback Arbitration"}}
    CAP_FRAUD_04{{"Chargeback Management"}}
    CAP_FRAUD_04_01{{"Chargeback Processing"}}
    CAP_SERV_04{{"Correspondence Management"}}
    CAP_FRAUD_03{{"Dispute Intake"}}
    CAP_FRAUD_02{{"Fraud Case Investigation"}}
    CAP_FRAUD_05{{"Fraud Loss Recovery"}}
    CAP_FRAUD_07{{"Network Fraud Reporting"}}
  end

  subgraph grp_Process["Process"]
    direction LR
    subgraph grp_Process__Primary["Primary"]
      direction LR
      P_DISPUTE_002[\"Execute network chargeback"/]
      P_DISPUTE_004[\"Finalize dispute<br/>determination and notify"/]
      P_FRAUD_002[\"Investigate and adjudicate<br/>fraud case"/]
      P_DISPUTE_001[\"Process cardholder dispute<br/>claim"/]
      P_DISPUTE_003[\"Process representment and<br/>pre-arbitration"/]
      P_FRAUD_004[\"Recover and write off<br/>fraud loss"/]
      P_FRAUD_003[\"Respond to account<br/>takeover event"/]
      P_FRAUD_005[\"Submit network fraud<br/>reporting"/]
    end
  end

  subgraph grp_System["System"]
    direction LR
    SYS_DISPUTES_SAAS["Pega Smart Dispute<br/>[Pegasystems]"]
  end

  P_FRAUD_002 -->|"supports"| CAP_FRAUD_02
  P_FRAUD_003 -->|"supports"| CAP_FRAUD_06
  P_FRAUD_004 -->|"supports"| CAP_FRAUD_05
  P_FRAUD_005 -->|"supports"| CAP_FRAUD_07
  P_DISPUTE_001 -->|"supports"| CAP_FRAUD_03
  P_DISPUTE_002 -->|"supports"| CAP_FRAUD_04
  P_DISPUTE_003 -->|"supports"| CAP_FRAUD_04
  P_DISPUTE_004 -->|"supports"| CAP_FRAUD_03
  P_DISPUTE_004 -->|"supports"| CAP_SERV_04
  P_DISPUTE_002 -->|"supports"| CAP_FRAUD_04_01
  P_DISPUTE_003 -->|"supports"| CAP_FRAUD_04_02

  classDef s_capabilities__capabilities fill:#ddd6fe,stroke:#6d28d9,color:#0f172a,stroke-width:1.4px;
  classDef s_processes__processes fill:#bae6fd,stroke:#0369a1,color:#0f172a,stroke-width:1.4px;
  classDef s_systems__systems fill:#c7d6ff,stroke:#4338ca,color:#0f172a,stroke-width:1.4px;
  class CAP_FRAUD_02,CAP_FRAUD_03,CAP_FRAUD_04,CAP_FRAUD_04_01,CAP_FRAUD_04_02,CAP_FRAUD_05,CAP_FRAUD_06,CAP_FRAUD_07,CAP_SERV_04 s_capabilities__capabilities;
  class P_DISPUTE_001,P_DISPUTE_002,P_DISPUTE_003,P_DISPUTE_004,P_FRAUD_002,P_FRAUD_003,P_FRAUD_004,P_FRAUD_005 s_processes__processes;
  class SYS_DISPUTES_SAAS s_systems__systems;
  classDef boundary1 fill:#e7ebf6,stroke:#8f9bb5,color:#3b4a6b;
  class grp_Process__Primary boundary1;
  classDef boundary2 fill:#f3f5fb,stroke:#8f9bb5,color:#3b4a6b;
  class grp_Capability,grp_Process,grp_System boundary2;
```

The same view as the app draws it, written beside the Mermaid by `terrane render`:

![Pega Smart Dispute — Processes and Capabilities](../svg/system-processes--sys-disputes-saas.svg)

**Hue is the entity type.**

| | Entity type |
|---|---|
| `#6d28d9` | capabilities |
| `#0369a1` | processes |
| `#4338ca` | systems |

18 entities, 11 relationships. Generated from the model; edit the model, not this file.
