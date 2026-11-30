# Card Servicing Web — Processes and Capabilities

One system, every process that uses it grouped by its role, Primary or Supporting, and the capabilities those processes support: what changing the system would touch.

```mermaid
%%{init: {'flowchart': {'curve': 'basis'}} }%%
flowchart LR
  %% Card Servicing Web — Processes and Capabilities
  %% Generated from the model by `terrane render`. Do not edit by hand.

  subgraph grp_Capability["Capability"]
    direction LR
    CAP_ORIG_01{{"Application Capture"}}
    CAP_PAY_03{{"Cardholder Payment<br/>Management"}}
    CAP_SERV_03{{"Digital Self-Service"}}
    CAP_FRAUD_03{{"Dispute Intake"}}
    CAP_PAY_03_01{{"Payment Channel Capture"}}
    CAP_BILL_04{{"Rewards Account Management"}}
    CAP_BILL_04_02{{"Rewards Redemption"}}
  end

  subgraph grp_Process["Process"]
    direction LR
    subgraph grp_Process__Primary["Primary"]
      direction LR
      P_DIGITAL_001[\"Enroll cardholder in<br/>digital servicing"/]
      P_DIGITAL_002[\"Serve digital self-service<br/>transaction"/]
    end
    subgraph grp_Process__Supporting["Supporting"]
      direction LR
      P_CARD_PMT_001[\"Capture and apply<br/>cardholder payment"/]
      P_ORIG_001[\"Capture card application"/]
      P_PAYMENTS_008[\"Enroll and run automatic<br/>payments"/]
      P_DISPUTE_001[\"Process cardholder dispute<br/>claim"/]
      P_REWARDS_002[\"Process rewards redemption"/]
    end
  end

  subgraph grp_System["System"]
    direction LR
    SYS_CARDSVC_WEB["Card Servicing Web<br/>[AKS]"]
  end

  P_ORIG_001 -->|"supports"| CAP_ORIG_01
  P_CARD_PMT_001 -->|"supports"| CAP_PAY_03
  P_REWARDS_002 -->|"supports"| CAP_BILL_04
  P_DIGITAL_001 -->|"supports"| CAP_SERV_03
  P_DIGITAL_002 -->|"supports"| CAP_SERV_03
  P_DISPUTE_001 -->|"supports"| CAP_FRAUD_03
  P_PAYMENTS_008 -->|"supports"| CAP_PAY_03_01
  P_CARD_PMT_001 -->|"supports"| CAP_PAY_03_01
  P_REWARDS_002 -->|"supports"| CAP_BILL_04_02
  P_PAYMENTS_008 -->|"supports"| CAP_PAY_03

  classDef s_capabilities__capabilities fill:#ddd6fe,stroke:#6d28d9,color:#0f172a,stroke-width:1.4px;
  classDef s_processes__processes fill:#bae6fd,stroke:#0369a1,color:#0f172a,stroke-width:1.4px;
  classDef s_systems__systems fill:#c7d6ff,stroke:#4338ca,color:#0f172a,stroke-width:1.4px;
  class CAP_BILL_04,CAP_BILL_04_02,CAP_FRAUD_03,CAP_ORIG_01,CAP_PAY_03,CAP_PAY_03_01,CAP_SERV_03 s_capabilities__capabilities;
  class P_CARD_PMT_001,P_DIGITAL_001,P_DIGITAL_002,P_DISPUTE_001,P_ORIG_001,P_PAYMENTS_008,P_REWARDS_002 s_processes__processes;
  class SYS_CARDSVC_WEB s_systems__systems;
  classDef boundary1 fill:#e7ebf6,stroke:#8f9bb5,color:#3b4a6b;
  class grp_Process__Primary,grp_Process__Supporting boundary1;
  classDef boundary2 fill:#f3f5fb,stroke:#8f9bb5,color:#3b4a6b;
  class grp_Capability,grp_Process,grp_System boundary2;
```

The same view as the app draws it, written beside the Mermaid by `terrane render`:

![Card Servicing Web — Processes and Capabilities](../svg/system-processes--sys-cardsvc-web.svg)

**Hue is the entity type.**

| | Entity type |
|---|---|
| `#6d28d9` | capabilities |
| `#0369a1` | processes |
| `#4338ca` | systems |

15 entities, 10 relationships. Generated from the model; edit the model, not this file.
