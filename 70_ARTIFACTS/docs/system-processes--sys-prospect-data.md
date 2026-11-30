# Prospect and marketing data services — Processes and Capabilities

One system, every process that uses it grouped by its role, Primary or Supporting, and the capabilities those processes support: what changing the system would touch.

```mermaid
%%{init: {'flowchart': {'curve': 'basis'}} }%%
flowchart LR
  %% Prospect and marketing data services — Processes and Capabilities
  %% Generated from the model by `terrane render`. Do not edit by hand.

  subgraph grp_Capability["Capability"]
    direction LR
    CAP_ACQ_04{{"Marketing Material Review"}}
    CAP_ACQ_02_01{{"Offer Construction"}}
    CAP_ACQ_02{{"Offer Management"}}
    CAP_ACQ_02_02{{"Product Matching"}}
    CAP_ACQ_01{{"Prospect Management"}}
  end

  subgraph grp_Process["Process"]
    direction LR
    subgraph grp_Process__Primary["Primary"]
      direction LR
      P_MARKETING_006[\"Assign each prospect the<br/>product and offer tier<br/>they qualify for"/]
      P_MARKETING_001[\"Build and permission<br/>prospect list"/]
    end
    subgraph grp_Process__Supporting["Supporting"]
      direction LR
      P_MARKETING_002[\"Construct and approve firm<br/>offer of credit"/]
    end
  end

  subgraph grp_System["System"]
    direction LR
    SYS_PROSPECT_DATA["Prospect and marketing<br/>data services"]
  end

  P_MARKETING_001 -->|"supports"| CAP_ACQ_01
  P_MARKETING_002 -->|"supports"| CAP_ACQ_02
  P_MARKETING_002 -->|"supports"| CAP_ACQ_04
  P_MARKETING_002 -->|"supports"| CAP_ACQ_02_01
  P_MARKETING_006 -->|"supports"| CAP_ACQ_02_02

  classDef s_capabilities__capabilities fill:#ddd6fe,stroke:#6d28d9,color:#0f172a,stroke-width:1.4px;
  classDef s_processes__processes fill:#bae6fd,stroke:#0369a1,color:#0f172a,stroke-width:1.4px;
  classDef s_systems__systems fill:#c7d6ff,stroke:#4338ca,color:#0f172a,stroke-width:1.4px;
  class CAP_ACQ_01,CAP_ACQ_02,CAP_ACQ_02_01,CAP_ACQ_02_02,CAP_ACQ_04 s_capabilities__capabilities;
  class P_MARKETING_001,P_MARKETING_002,P_MARKETING_006 s_processes__processes;
  class SYS_PROSPECT_DATA s_systems__systems;
  classDef boundary1 fill:#e7ebf6,stroke:#8f9bb5,color:#3b4a6b;
  class grp_Process__Primary,grp_Process__Supporting boundary1;
  classDef boundary2 fill:#f3f5fb,stroke:#8f9bb5,color:#3b4a6b;
  class grp_Capability,grp_Process,grp_System boundary2;
```

The same view as the app draws it, written beside the Mermaid by `terrane render`:

![Prospect and marketing data services — Processes and Capabilities](../svg/system-processes--sys-prospect-data.svg)

**Hue is the entity type.**

| | Entity type |
|---|---|
| `#6d28d9` | capabilities |
| `#0369a1` | processes |
| `#4338ca` | systems |

9 entities, 5 relationships. Generated from the model; edit the model, not this file.
