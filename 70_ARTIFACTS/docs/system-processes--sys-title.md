# Title and lien management — Processes and Capabilities

One system, every process that uses it grouped by its role, Primary or Supporting, and the capabilities those processes support: what changing the system would touch.

```mermaid
%%{init: {'flowchart': {'curve': 'basis'}} }%%
flowchart LR
  %% Title and lien management — Processes and Capabilities
  %% Generated from the model by `terrane render`. Do not edit by hand.

  subgraph grp_Capability["Capability"]
    direction LR
    CAP_LEND_04{{"Collateral Management"}}
    CAP_LEND_04_01{{"Lien Perfection"}}
    CAP_LEND_04_02{{"Lien Release"}}
  end

  subgraph grp_Process["Process"]
    direction LR
    subgraph grp_Process__Primary["Primary"]
      direction LR
      P_LENDING_007[\"Perfect lien with titling<br/>state"/]
      P_LENDING_008[\"Quote payoff and release<br/>title"/]
    end
  end

  subgraph grp_System["System"]
    direction LR
    SYS_TITLE["Title and lien management<br/>[external]"]
  end

  P_LENDING_007 -->|"supports"| CAP_LEND_04_01
  P_LENDING_008 -->|"supports"| CAP_LEND_04_02
  P_LENDING_007 -->|"supports"| CAP_LEND_04
  P_LENDING_008 -->|"supports"| CAP_LEND_04

  classDef s_capabilities__capabilities fill:#ddd6fe,stroke:#6d28d9,color:#0f172a,stroke-width:1.4px;
  classDef s_processes__processes fill:#bae6fd,stroke:#0369a1,color:#0f172a,stroke-width:1.4px;
  classDef s_systems__systems fill:#c7d6ff,stroke:#4338ca,color:#0f172a,stroke-width:1.4px;
  class CAP_LEND_04,CAP_LEND_04_01,CAP_LEND_04_02 s_capabilities__capabilities;
  class P_LENDING_007,P_LENDING_008 s_processes__processes;
  class SYS_TITLE s_systems__systems;
  classDef boundary1 fill:#e7ebf6,stroke:#8f9bb5,color:#3b4a6b;
  class grp_Process__Primary boundary1;
  classDef boundary2 fill:#f3f5fb,stroke:#8f9bb5,color:#3b4a6b;
  class grp_Capability,grp_Process,grp_System boundary2;
```

The same view as the app draws it, written beside the Mermaid by `terrane render`:

![Title and lien management — Processes and Capabilities](../svg/system-processes--sys-title.svg)

**Hue is the entity type.**

| | Entity type |
|---|---|
| `#6d28d9` | capabilities |
| `#0369a1` | processes |
| `#4338ca` | systems |

6 entities, 4 relationships. Generated from the model; edit the model, not this file.
