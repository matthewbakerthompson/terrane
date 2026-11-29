# Reward Management — Frameworks, Controls, Systems

One capability domain and everything connected to it: its level-1 capabilities, the frameworks it aligns to, the controls that govern it, and the systems that realize it. Click any capability to continue from there.

```mermaid
%%{init: {'flowchart': {'curve': 'basis'}} }%%
flowchart LR
  %% Reward Management — Frameworks, Controls, Systems
  %% Generated from the model by `terrane render`. Do not edit by hand.

  subgraph grp_Capability["Capability"]
    direction LR
    CAP_REWARD{{"Reward Management"}}
    CAP_BILL_04{{"Rewards Account Management"}}
  end

  subgraph grp_Control["Control"]
    direction LR
    CTL_CYCLE_VALID[["Cycle assessment<br/>validation"]]
  end

  subgraph grp_Framework["Framework"]
    direction LR
    FW_BIAN["BIAN"]
  end

  subgraph grp_Process["Process"]
    direction LR
    P_REWARDS_001[\"Accrue rewards earn"/]
    P_STMT_GEN_001[\"Cut cycle and generate<br/>statement"/]
    P_REWARDS_002[\"Process rewards redemption"/]
    P_REWARDS_003[\"Reconcile rewards<br/>liability"/]
    P_REWARDS_004[\"Serve redemption catalog<br/>and fulfill orders"/]
  end

  subgraph grp_System["System"]
    direction LR
    SYS_CORE_LEDGER["Core Card Ledger"]
    SYS_REWARDS["Rewards ledger"]
    SYS_REWARDS_API["Rewards Redemption Service<br/>[AKS · Rewards Redemption Cache]"]
  end

  CAP_BILL_04 -->|"part of"| CAP_REWARD
  CAP_REWARD -->|"Aligned to"| FW_BIAN
  CAP_BILL_04 -->|"Operations and Executio…"| FW_BIAN
  P_STMT_GEN_001 -->|"supported by"| CAP_BILL_04
  P_REWARDS_001 -->|"supported by"| CAP_BILL_04
  P_REWARDS_002 -->|"supported by"| CAP_BILL_04
  P_REWARDS_003 -->|"supported by"| CAP_BILL_04
  P_REWARDS_004 -->|"supported by"| CAP_BILL_04
  CAP_BILL_04 -->|"governed by"| CTL_CYCLE_VALID
  CAP_REWARD -->|"governed by"| CTL_CYCLE_VALID
  SYS_CORE_LEDGER -->|"realizes"| CAP_BILL_04
  SYS_REWARDS -->|"realizes"| CAP_BILL_04
  SYS_REWARDS_API -->|"realizes"| CAP_BILL_04

  classDef s_capabilities__capabilities fill:#ddd6fe,stroke:#6d28d9,color:#0f172a,stroke-width:1.4px;
  classDef s_controls__controls fill:#fca5a5,stroke:#b91c1c,color:#0f172a,stroke-width:1.4px;
  classDef s_frameworks__frameworks fill:#d9f99d,stroke:#4d7c0f,color:#0f172a,stroke-width:1.4px;
  classDef s_processes__processes fill:#bae6fd,stroke:#0369a1,color:#0f172a,stroke-width:1.4px;
  classDef s_systems__systems fill:#c7d6ff,stroke:#4338ca,color:#0f172a,stroke-width:1.4px;
  class CAP_BILL_04,CAP_REWARD s_capabilities__capabilities;
  class CTL_CYCLE_VALID s_controls__controls;
  class FW_BIAN s_frameworks__frameworks;
  class P_REWARDS_001,P_REWARDS_002,P_REWARDS_003,P_REWARDS_004,P_STMT_GEN_001 s_processes__processes;
  class SYS_CORE_LEDGER,SYS_REWARDS,SYS_REWARDS_API s_systems__systems;
  classDef boundary1 fill:#f3f5fb,stroke:#8f9bb5,color:#3b4a6b;
  class grp_Capability,grp_Control,grp_Framework,grp_Process,grp_System boundary1;
```

The same view as the app draws it, written beside the Mermaid by `terrane render`:

![Reward Management — Frameworks, Controls, Systems](../svg/capability-alignment--cap-reward.svg)

**Hue is the entity type.**

| | Entity type |
|---|---|
| `#6d28d9` | capabilities |
| `#b91c1c` | controls |
| `#4d7c0f` | frameworks |
| `#0369a1` | processes |
| `#4338ca` | systems |

12 entities, 13 relationships. Generated from the model; edit the model, not this file.
