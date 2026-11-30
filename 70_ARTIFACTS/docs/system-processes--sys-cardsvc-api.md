# Card Servicing Service — Processes and Capabilities

One system, every process that uses it grouped by its role, Primary or Supporting, and the capabilities those processes support: what changing the system would touch.

```mermaid
%%{init: {'flowchart': {'curve': 'basis'}} }%%
flowchart LR
  %% Card Servicing Service — Processes and Capabilities
  %% Generated from the model by `terrane render`. Do not edit by hand.

  subgraph grp_Capability["Capability"]
    direction LR
    CAP_SERV_11{{"Account Closure"}}
    CAP_SERV_10{{"Account Product Change"}}
  end

  subgraph grp_Process["Process"]
    direction LR
    subgraph grp_Process__Primary["Primary"]
      direction LR
      P_SERVICING_013[\"Process product change or<br/>upgrade"/]
    end
    subgraph grp_Process__Supporting["Supporting"]
      direction LR
      P_SERVICING_015[\"Close account and settle<br/>final balance"/]
    end
  end

  subgraph grp_System["System"]
    direction LR
    SYS_CARDSVC_API["Card Servicing Service<br/>[AKS · Card Servicing Cache]"]
  end

  P_SERVICING_013 -->|"supports"| CAP_SERV_10
  P_SERVICING_015 -->|"supports"| CAP_SERV_11

  classDef s_capabilities__capabilities fill:#ddd6fe,stroke:#6d28d9,color:#0f172a,stroke-width:1.4px;
  classDef s_processes__processes fill:#bae6fd,stroke:#0369a1,color:#0f172a,stroke-width:1.4px;
  classDef s_systems__systems fill:#c7d6ff,stroke:#4338ca,color:#0f172a,stroke-width:1.4px;
  class CAP_SERV_10,CAP_SERV_11 s_capabilities__capabilities;
  class P_SERVICING_013,P_SERVICING_015 s_processes__processes;
  class SYS_CARDSVC_API s_systems__systems;
  classDef boundary1 fill:#e7ebf6,stroke:#8f9bb5,color:#3b4a6b;
  class grp_Process__Primary,grp_Process__Supporting boundary1;
  classDef boundary2 fill:#f3f5fb,stroke:#8f9bb5,color:#3b4a6b;
  class grp_Capability,grp_Process,grp_System boundary2;
```

The same view as the app draws it, written beside the Mermaid by `terrane render`:

![Card Servicing Service — Processes and Capabilities](../svg/system-processes--sys-cardsvc-api.svg)

**Hue is the entity type.**

| | Entity type |
|---|---|
| `#6d28d9` | capabilities |
| `#0369a1` | processes |
| `#4338ca` | systems |

5 entities, 2 relationships. Generated from the model; edit the model, not this file.
