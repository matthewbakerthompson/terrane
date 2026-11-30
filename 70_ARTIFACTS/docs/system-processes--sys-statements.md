# Statement Generation — Processes and Capabilities

One system, every process that uses it grouped by its role, Primary or Supporting, and the capabilities those processes support: what changing the system would touch.

```mermaid
%%{init: {'flowchart': {'curve': 'basis'}} }%%
flowchart LR
  %% Statement Generation — Processes and Capabilities
  %% Generated from the model by `terrane render`. Do not edit by hand.

  subgraph grp_Capability["Capability"]
    direction LR
    CAP_ORIG_05{{"Adverse Action<br/>Notification"}}
    CAP_SERV_04{{"Correspondence Management"}}
    CAP_FRAUD_03{{"Dispute Intake"}}
    CAP_LEND_05{{"Installment Loan Servicing"}}
    CAP_BILL_04{{"Rewards Account Management"}}
    CAP_BILL_03{{"Statement Delivery"}}
    CAP_BILL_02{{"Statement Generation"}}
  end

  subgraph grp_Process["Process"]
    direction LR
    subgraph grp_Process__Primary["Primary"]
      direction LR
      P_SERVICING_002[\"Deliver and archive<br/>statement"/]
    end
    subgraph grp_Process__Supporting["Supporting"]
      direction LR
      P_LENDING_009[\"Bill installment loan and<br/>post payments"/]
      P_STMT_GEN_001[\"Cut cycle and generate<br/>statement"/]
      P_SERVICING_007[\"Generate and deliver<br/>required notice"/]
      P_ORIG_005[\"Issue adverse action<br/>notice"/]
      P_DISPUTE_001[\"Process cardholder dispute<br/>claim"/]
    end
  end

  subgraph grp_System["System"]
    direction LR
    SYS_STATEMENTS["Statement Generation"]
  end

  P_ORIG_005 -->|"supports"| CAP_ORIG_05
  P_STMT_GEN_001 -->|"supports"| CAP_BILL_02
  P_STMT_GEN_001 -->|"supports"| CAP_BILL_04
  P_SERVICING_002 -->|"supports"| CAP_BILL_03
  P_SERVICING_007 -->|"supports"| CAP_SERV_04
  P_DISPUTE_001 -->|"supports"| CAP_FRAUD_03
  P_LENDING_009 -->|"supports"| CAP_LEND_05

  classDef s_capabilities__capabilities fill:#ddd6fe,stroke:#6d28d9,color:#0f172a,stroke-width:1.4px;
  classDef s_processes__processes fill:#bae6fd,stroke:#0369a1,color:#0f172a,stroke-width:1.4px;
  classDef s_systems__systems fill:#c7d6ff,stroke:#4338ca,color:#0f172a,stroke-width:1.4px;
  class CAP_BILL_02,CAP_BILL_03,CAP_BILL_04,CAP_FRAUD_03,CAP_LEND_05,CAP_ORIG_05,CAP_SERV_04 s_capabilities__capabilities;
  class P_DISPUTE_001,P_LENDING_009,P_ORIG_005,P_SERVICING_002,P_SERVICING_007,P_STMT_GEN_001 s_processes__processes;
  class SYS_STATEMENTS s_systems__systems;
  classDef boundary1 fill:#e7ebf6,stroke:#8f9bb5,color:#3b4a6b;
  class grp_Process__Primary,grp_Process__Supporting boundary1;
  classDef boundary2 fill:#f3f5fb,stroke:#8f9bb5,color:#3b4a6b;
  class grp_Capability,grp_Process,grp_System boundary2;
```

The same view as the app draws it, written beside the Mermaid by `terrane render`:

![Statement Generation — Processes and Capabilities](../svg/system-processes--sys-statements.svg)

**Hue is the entity type.**

| | Entity type |
|---|---|
| `#6d28d9` | capabilities |
| `#0369a1` | processes |
| `#4338ca` | systems |

14 entities, 7 relationships. Generated from the model; edit the model, not this file.
