# Collections Workspace Service — Processes and Capabilities

One system, every process that uses it grouped by its role, Primary or Supporting, and the capabilities those processes support: what changing the system would touch.

```mermaid
%%{init: {'flowchart': {'curve': 'basis'}} }%%
flowchart LR
  %% Collections Workspace Service — Processes and Capabilities
  %% Generated from the model by `terrane render`. Do not edit by hand.

  subgraph grp_Capability["Capability"]
    direction LR
    CAP_COLL_06{{"Account Legal Status<br/>Management"}}
    CAP_COLL_06_01{{"Bankruptcy Processing"}}
    CAP_COLL_04{{"Charge-Off Processing"}}
    CAP_COLL_05{{"Charged-Off Debt Recovery"}}
    CAP_LEND_06_02{{"Collateral Remarketing"}}
    CAP_COLL_06_03{{"Collection Litigation"}}
    CAP_COLL_07{{"Collections Compliance<br/>Oversight"}}
    CAP_COLL_03{{"Debt Resolution Management"}}
    CAP_COLL_06_02{{"Deceased Account Handling"}}
    CAP_COLL_01{{"Delinquency Treatment<br/>Strategy"}}
    CAP_FRAUD_03{{"Dispute Intake"}}
    CAP_FIN_01{{"General Ledger Management"}}
    CAP_SERV_07{{"Hardship Program<br/>Management"}}
    CAP_LEND_05{{"Installment Loan Servicing"}}
    CAP_COLL_02{{"Outbound Contact<br/>Operations"}}
    CAP_COLL_02_01{{"Owned-Portfolio<br/>Collections Contact"}}
    CAP_COLL_03_01{{"Payment Arrangements"}}
    CAP_LEND_06{{"Repossession Management"}}
    CAP_FIN_02{{"Revenue Accounting"}}
    CAP_COLL_02_02{{"Serviced-Portfolio<br/>Collections Contact"}}
    CAP_COLL_03_02{{"Settlement Offers"}}
  end

  subgraph grp_Process["Process"]
    direction LR
    subgraph grp_Process__Primary["Primary"]
      direction LR
      P_COLLECTIONS_001[\"Assign delinquency<br/>treatment strategy"/]
      P_LENDING_011[\"Collect delinquent<br/>installment loan"/]
      P_COLLECTIONS_010[\"Collect serviced client<br/>portfolio to client<br/>strategy"/]
      P_SERVICING_008[\"Enroll account in hardship<br/>or assistance program"/]
      P_RECOVERY_002[\"Execute debt sale"/]
      P_RECOVERY_003[\"Handle bankruptcy<br/>notification"/]
      P_RECOVERY_004[\"Handle deceased cardholder<br/>and estate"/]
      P_COLLECTIONS_009[\"Locate unreachable<br/>borrower"/]
      P_COLLECTIONS_003[\"Negotiate and administer<br/>payment arrangement"/]
      P_COLLECTIONS_008[\"Negotiate settlement offer"/]
      P_RECOVERY_001[\"Place account with<br/>collection agency"/]
      P_RECOVERY_005[\"Post recovery and account<br/>for proceeds"/]
    end
    subgraph grp_Process__Supporting["Supporting"]
      direction LR
      P_DELQ_001[\"Detect and bucket<br/>delinquent account"/]
      P_COLLECTIONS_004[\"Execute charge-off"/]
      P_COLLECTIONS_002[\"Execute outbound<br/>collections contact"/]
      P_COLLECTIONS_007[\"Issue debt validation<br/>notice"/]
      P_DISPUTE_001[\"Process cardholder dispute<br/>claim"/]
      P_RECOVERY_006[\"Refer account to legal and<br/>manage litigation"/]
      P_LENDING_013[\"Remarket recovered<br/>collateral and pursue<br/>deficiency"/]
    end
  end

  subgraph grp_System["System"]
    direction LR
    SYS_COLLECT_API["Collections Workspace<br/>Service<br/>[AKS · Collections Workspace Cache]"]
  end

  P_SERVICING_008 -->|"supports"| CAP_SERV_07
  P_DISPUTE_001 -->|"supports"| CAP_FRAUD_03
  P_DELQ_001 -->|"supports"| CAP_COLL_01
  P_COLLECTIONS_001 -->|"supports"| CAP_COLL_01
  P_COLLECTIONS_002 -->|"supports"| CAP_COLL_02
  P_COLLECTIONS_002 -->|"supports"| CAP_COLL_07
  P_COLLECTIONS_003 -->|"supports"| CAP_COLL_03
  P_COLLECTIONS_004 -->|"supports"| CAP_COLL_04
  P_COLLECTIONS_004 -->|"supports"| CAP_FIN_01
  P_COLLECTIONS_007 -->|"supports"| CAP_COLL_07
  P_RECOVERY_001 -->|"supports"| CAP_COLL_05
  P_RECOVERY_002 -->|"supports"| CAP_COLL_05
  P_RECOVERY_003 -->|"supports"| CAP_COLL_06
  P_RECOVERY_004 -->|"supports"| CAP_COLL_06
  P_RECOVERY_005 -->|"supports"| CAP_COLL_05
  P_RECOVERY_005 -->|"supports"| CAP_FIN_02
  P_LENDING_011 -->|"supports"| CAP_LEND_05
  P_LENDING_011 -->|"supports"| CAP_COLL_02_01
  P_LENDING_013 -->|"supports"| CAP_LEND_06_02
  P_COLLECTIONS_008 -->|"supports"| CAP_COLL_03_02
  P_COLLECTIONS_009 -->|"supports"| CAP_COLL_02_01
  P_COLLECTIONS_010 -->|"supports"| CAP_COLL_02_02
  P_RECOVERY_006 -->|"supports"| CAP_COLL_06_03
  P_COLLECTIONS_002 -->|"supports"| CAP_COLL_02_01
  P_COLLECTIONS_003 -->|"supports"| CAP_COLL_03_01
  P_RECOVERY_003 -->|"supports"| CAP_COLL_06_01
  P_RECOVERY_004 -->|"supports"| CAP_COLL_06_02
  P_COLLECTIONS_008 -->|"supports"| CAP_COLL_03
  P_COLLECTIONS_009 -->|"supports"| CAP_COLL_02
  P_COLLECTIONS_010 -->|"supports"| CAP_COLL_02
  P_RECOVERY_006 -->|"supports"| CAP_COLL_06
  P_LENDING_011 -->|"supports"| CAP_COLL_02
  P_LENDING_013 -->|"supports"| CAP_LEND_06

  classDef s_capabilities__capabilities fill:#ddd6fe,stroke:#6d28d9,color:#0f172a,stroke-width:1.4px;
  classDef s_processes__processes fill:#bae6fd,stroke:#0369a1,color:#0f172a,stroke-width:1.4px;
  classDef s_systems__systems fill:#c7d6ff,stroke:#4338ca,color:#0f172a,stroke-width:1.4px;
  class CAP_COLL_01,CAP_COLL_02,CAP_COLL_02_01,CAP_COLL_02_02,CAP_COLL_03,CAP_COLL_03_01,CAP_COLL_03_02,CAP_COLL_04,CAP_COLL_05,CAP_COLL_06,CAP_COLL_06_01,CAP_COLL_06_02,CAP_COLL_06_03,CAP_COLL_07,CAP_FIN_01,CAP_FIN_02,CAP_FRAUD_03,CAP_LEND_05,CAP_LEND_06,CAP_LEND_06_02,CAP_SERV_07 s_capabilities__capabilities;
  class P_COLLECTIONS_001,P_COLLECTIONS_002,P_COLLECTIONS_003,P_COLLECTIONS_004,P_COLLECTIONS_007,P_COLLECTIONS_008,P_COLLECTIONS_009,P_COLLECTIONS_010,P_DELQ_001,P_DISPUTE_001,P_LENDING_011,P_LENDING_013,P_RECOVERY_001,P_RECOVERY_002,P_RECOVERY_003,P_RECOVERY_004,P_RECOVERY_005,P_RECOVERY_006,P_SERVICING_008 s_processes__processes;
  class SYS_COLLECT_API s_systems__systems;
  classDef boundary1 fill:#e7ebf6,stroke:#8f9bb5,color:#3b4a6b;
  class grp_Process__Primary,grp_Process__Supporting boundary1;
  classDef boundary2 fill:#f3f5fb,stroke:#8f9bb5,color:#3b4a6b;
  class grp_Capability,grp_Process,grp_System boundary2;
```

The same view as the app draws it, written beside the Mermaid by `terrane render`:

![Collections Workspace Service — Processes and Capabilities](../svg/system-processes--sys-collect-api.svg)

**Hue is the entity type.**

| | Entity type |
|---|---|
| `#6d28d9` | capabilities |
| `#0369a1` | processes |
| `#4338ca` | systems |

41 entities, 33 relationships. Generated from the model; edit the model, not this file.

> 41 entities on an architecture diagram. Past about 40 this has become a landscape: narrow the scope, or mark it `kind: map`.
