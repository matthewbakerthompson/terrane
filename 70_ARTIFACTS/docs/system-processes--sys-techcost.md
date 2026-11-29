# Technology cost management — Processes and Capabilities

One system, every process that uses it and in what role, and the capabilities those processes support. This shows the business impact of changing the system. A long list against a low criticality rating is worth a second look.

```mermaid
%%{init: {'flowchart': {'curve': 'basis'}} }%%
flowchart LR
  %% Technology cost management — Processes and Capabilities
  %% Generated from the model by `terrane render`. Do not edit by hand.

  subgraph grp_Capability["Capability"]
    direction LR
    CAP_TECH_13{{"Service Catalog Management"}}
    CAP_TECH_14{{"Technology Financial<br/>Management"}}
  end

  subgraph grp_Process["Process"]
    direction LR
    P_TECH_022[\"Add, change, or retire a<br/>catalog offering"/]
    P_TECH_023[\"Allocate technology cost<br/>to business lines"/]
  end

  subgraph grp_System["System"]
    direction LR
    SYS_TECHCOST["Technology cost management"]
  end

  P_TECH_022 -->|"Supporting"| SYS_TECHCOST
  P_TECH_023 -->|"Primary"| SYS_TECHCOST
  P_TECH_022 -->|"supports"| CAP_TECH_13
  P_TECH_023 -->|"supports"| CAP_TECH_14

  classDef s_capabilities__capabilities fill:#ddd6fe,stroke:#6d28d9,color:#0f172a,stroke-width:1.4px;
  classDef s_processes__processes fill:#bae6fd,stroke:#0369a1,color:#0f172a,stroke-width:1.4px;
  classDef s_systems__systems fill:#c7d6ff,stroke:#4338ca,color:#0f172a,stroke-width:1.4px;
  class CAP_TECH_13,CAP_TECH_14 s_capabilities__capabilities;
  class P_TECH_022,P_TECH_023 s_processes__processes;
  class SYS_TECHCOST s_systems__systems;
  classDef boundary1 fill:#f3f5fb,stroke:#8f9bb5,color:#3b4a6b;
  class grp_Capability,grp_Process,grp_System boundary1;
```

The same view as the app draws it, written beside the Mermaid by `terrane render`:

![Technology cost management — Processes and Capabilities](../svg/system-processes--sys-techcost.svg)

**Hue is the entity type.**

| | Entity type |
|---|---|
| `#6d28d9` | capabilities |
| `#0369a1` | processes |
| `#4338ca` | systems |

5 entities, 4 relationships. Generated from the model; edit the model, not this file.
