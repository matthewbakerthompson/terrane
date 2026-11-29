# Deposit platform — Processes and Capabilities

One system, every process that uses it and in what role, and the capabilities those processes support. This shows the business impact of changing the system. A long list against a low criticality rating is worth a second look.

```mermaid
%%{init: {'flowchart': {'curve': 'basis'}} }%%
flowchart LR
  %% Deposit platform — Processes and Capabilities
  %% Generated from the model by `terrane render`. Do not edit by hand.

  subgraph grp_Capability["Capability"]
    direction LR
    CAP_DEP_03_01{{"Brokered CD Issuance"}}
    CAP_DEP_03{{"Brokered CD Program<br/>Management"}}
    CAP_DEP_03_02{{"Brokered CD Settlement"}}
    CAP_DEP_02{{"Deposit Account Opening"}}
    CAP_DEP_04{{"Deposit Account Servicing"}}
    CAP_DEP_05{{"Deposit Insurance<br/>Administration"}}
    CAP_DEP_04_01{{"Deposit Interest Accrual"}}
    CAP_DEP_04_02{{"Deposit Maturity<br/>Management"}}
    CAP_DEP_01{{"Deposit Product Management"}}
    CAP_DATA_10{{"Master Data Management"}}
  end

  subgraph grp_Process["Process"]
    direction LR
    P_DEPOSITS_005[\"Accrue and pay deposit<br/>interest"/]
    P_DEPOSITS_008[\"Administer deposit<br/>insurance records and<br/>escheatment"/]
    P_DEPOSITS_003[\"Issue brokered CDs through<br/>the broker network"/]
    P_DATAGOV_007[\"Match and steward party<br/>master records"/]
    P_DEPOSITS_002[\"Open and fund direct<br/>deposit account"/]
    P_DEPOSITS_007[\"Process CD maturity,<br/>renewal, and early<br/>withdrawal"/]
    P_DEPOSITS_006[\"Produce deposit tax<br/>reporting"/]
    P_DEPOSITS_001[\"Set deposit rates and<br/>product terms"/]
    P_DEPOSITS_004[\"Settle brokered CDs and<br/>keep the position"/]
  end

  subgraph grp_System["System"]
    direction LR
    SYS_DEPOSIT["Deposit platform"]
  end

  P_DEPOSITS_001 -->|"Primary"| SYS_DEPOSIT
  P_DEPOSITS_002 -->|"Primary"| SYS_DEPOSIT
  P_DEPOSITS_003 -->|"Supporting"| SYS_DEPOSIT
  P_DEPOSITS_004 -->|"Primary"| SYS_DEPOSIT
  P_DEPOSITS_005 -->|"Primary"| SYS_DEPOSIT
  P_DEPOSITS_006 -->|"Primary"| SYS_DEPOSIT
  P_DEPOSITS_007 -->|"Primary"| SYS_DEPOSIT
  P_DEPOSITS_008 -->|"Primary"| SYS_DEPOSIT
  P_DATAGOV_007 -->|"Supporting"| SYS_DEPOSIT
  P_DEPOSITS_001 -->|"supports"| CAP_DEP_01
  P_DEPOSITS_002 -->|"supports"| CAP_DEP_02
  P_DEPOSITS_003 -->|"supports"| CAP_DEP_03_01
  P_DEPOSITS_004 -->|"supports"| CAP_DEP_03_02
  P_DEPOSITS_005 -->|"supports"| CAP_DEP_04_01
  P_DEPOSITS_006 -->|"supports"| CAP_DEP_04_01
  P_DEPOSITS_007 -->|"supports"| CAP_DEP_04_02
  P_DEPOSITS_008 -->|"supports"| CAP_DEP_05
  P_DEPOSITS_003 -->|"supports"| CAP_DEP_03
  P_DEPOSITS_004 -->|"supports"| CAP_DEP_03
  P_DEPOSITS_005 -->|"supports"| CAP_DEP_04
  P_DEPOSITS_006 -->|"supports"| CAP_DEP_04
  P_DEPOSITS_007 -->|"supports"| CAP_DEP_04
  P_DATAGOV_007 -->|"supports"| CAP_DATA_10

  classDef s_capabilities__capabilities fill:#ddd6fe,stroke:#6d28d9,color:#0f172a,stroke-width:1.4px;
  classDef s_processes__processes fill:#bae6fd,stroke:#0369a1,color:#0f172a,stroke-width:1.4px;
  classDef s_systems__systems fill:#c7d6ff,stroke:#4338ca,color:#0f172a,stroke-width:1.4px;
  class CAP_DATA_10,CAP_DEP_01,CAP_DEP_02,CAP_DEP_03,CAP_DEP_03_01,CAP_DEP_03_02,CAP_DEP_04,CAP_DEP_04_01,CAP_DEP_04_02,CAP_DEP_05 s_capabilities__capabilities;
  class P_DATAGOV_007,P_DEPOSITS_001,P_DEPOSITS_002,P_DEPOSITS_003,P_DEPOSITS_004,P_DEPOSITS_005,P_DEPOSITS_006,P_DEPOSITS_007,P_DEPOSITS_008 s_processes__processes;
  class SYS_DEPOSIT s_systems__systems;
  classDef boundary1 fill:#f3f5fb,stroke:#8f9bb5,color:#3b4a6b;
  class grp_Capability,grp_Process,grp_System boundary1;
```

The same view as the app draws it, written beside the Mermaid by `terrane render`:

![Deposit platform — Processes and Capabilities](../svg/system-processes--sys-deposit.svg)

**Hue is the entity type.**

| | Entity type |
|---|---|
| `#6d28d9` | capabilities |
| `#0369a1` | processes |
| `#4338ca` | systems |

20 entities, 23 relationships. Generated from the model; edit the model, not this file.
