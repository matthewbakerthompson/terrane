# Rewards ledger — Processes and Capabilities

One system, every process that uses it grouped by its role, Primary or Supporting, and the capabilities those processes support: what changing the system would touch.

```mermaid
%%{init: {'flowchart': {'curve': 'basis'}} }%%
flowchart LR
  %% Rewards ledger — Processes and Capabilities
  %% Generated from the model by `terrane render`. Do not edit by hand.

  subgraph grp_Capability["Capability"]
    direction LR
    CAP_SERV_11{{"Account Closure"}}
    CAP_SERV_10{{"Account Product Change"}}
    CAP_PART_05{{"Co-Brand Partner<br/>Management"}}
    CAP_PART_05_02{{"Partner Revenue Share<br/>Settlement"}}
    CAP_FIN_02{{"Revenue Accounting"}}
    CAP_BILL_04{{"Rewards Account Management"}}
    CAP_BILL_04_01{{"Rewards Accrual"}}
    CAP_BILL_04_03{{"Rewards Delivery"}}
    CAP_PROD_04{{"Rewards Program Design"}}
    CAP_BILL_04_02{{"Rewards Redemption"}}
  end

  subgraph grp_Process["Process"]
    direction LR
    subgraph grp_Process__Primary["Primary"]
      direction LR
      P_REWARDS_001[\"Accrue rewards earn"/]
      P_PRODUCT_005[\"Design rewards program and<br/>earn structure"/]
      P_REWARDS_002[\"Process rewards redemption"/]
      P_REWARDS_003[\"Reconcile rewards<br/>liability"/]
    end
    subgraph grp_Process__Supporting["Supporting"]
      direction LR
      P_PARTNERSHIPS_003[\"Calculate and settle<br/>partner revenue share"/]
      P_SERVICING_015[\"Close account and settle<br/>final balance"/]
      P_SERVICING_013[\"Process product change or<br/>upgrade"/]
      P_REWARDS_004[\"Serve redemption catalog<br/>and fulfill orders"/]
    end
  end

  subgraph grp_System["System"]
    direction LR
    SYS_REWARDS["Rewards ledger"]
  end

  P_REWARDS_001 -->|"supports"| CAP_BILL_04
  P_REWARDS_002 -->|"supports"| CAP_BILL_04
  P_REWARDS_003 -->|"supports"| CAP_BILL_04
  P_REWARDS_003 -->|"supports"| CAP_FIN_02
  P_SERVICING_013 -->|"supports"| CAP_SERV_10
  P_SERVICING_015 -->|"supports"| CAP_SERV_11
  P_REWARDS_004 -->|"supports"| CAP_BILL_04_02
  P_REWARDS_004 -->|"supports"| CAP_BILL_04_03
  P_PRODUCT_005 -->|"supports"| CAP_PROD_04
  P_PARTNERSHIPS_003 -->|"supports"| CAP_PART_05_02
  P_REWARDS_001 -->|"supports"| CAP_BILL_04_01
  P_REWARDS_002 -->|"supports"| CAP_BILL_04_02
  P_REWARDS_004 -->|"supports"| CAP_BILL_04
  P_PARTNERSHIPS_003 -->|"supports"| CAP_PART_05

  classDef s_capabilities__capabilities fill:#ddd6fe,stroke:#6d28d9,color:#0f172a,stroke-width:1.4px;
  classDef s_processes__processes fill:#bae6fd,stroke:#0369a1,color:#0f172a,stroke-width:1.4px;
  classDef s_systems__systems fill:#c7d6ff,stroke:#4338ca,color:#0f172a,stroke-width:1.4px;
  class CAP_BILL_04,CAP_BILL_04_01,CAP_BILL_04_02,CAP_BILL_04_03,CAP_FIN_02,CAP_PART_05,CAP_PART_05_02,CAP_PROD_04,CAP_SERV_10,CAP_SERV_11 s_capabilities__capabilities;
  class P_PARTNERSHIPS_003,P_PRODUCT_005,P_REWARDS_001,P_REWARDS_002,P_REWARDS_003,P_REWARDS_004,P_SERVICING_013,P_SERVICING_015 s_processes__processes;
  class SYS_REWARDS s_systems__systems;
  classDef boundary1 fill:#e7ebf6,stroke:#8f9bb5,color:#3b4a6b;
  class grp_Process__Primary,grp_Process__Supporting boundary1;
  classDef boundary2 fill:#f3f5fb,stroke:#8f9bb5,color:#3b4a6b;
  class grp_Capability,grp_Process,grp_System boundary2;
```

The same view as the app draws it, written beside the Mermaid by `terrane render`:

![Rewards ledger — Processes and Capabilities](../svg/system-processes--sys-rewards.svg)

**Hue is the entity type.**

| | Entity type |
|---|---|
| `#6d28d9` | capabilities |
| `#0369a1` | processes |
| `#4338ca` | systems |

19 entities, 14 relationships. Generated from the model; edit the model, not this file.
