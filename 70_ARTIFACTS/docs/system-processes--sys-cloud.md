# Cloud landing zone — Processes and Capabilities

One system, every process that uses it and in what role, and the capabilities those processes support. This shows the business impact of changing the system. A long list against a low criticality rating is worth a second look.

```mermaid
%%{init: {'flowchart': {'curve': 'basis'}} }%%
flowchart LR
  %% Cloud landing zone — Processes and Capabilities
  %% Generated from the model by `terrane render`. Do not edit by hand.

  subgraph grp_Capability["Capability"]
    direction LR
    CAP_TECH_02_02{{"Capacity Management"}}
    CAP_TECH_04_03{{"Deployment Management"}}
    CAP_TECH_07_01{{"IT Asset Management"}}
    CAP_TECH_02_01{{"Platform Management"}}
    CAP_TECH_14{{"Technology Financial<br/>Management"}}
  end

  subgraph grp_Process["Process"]
    direction LR
    P_TECH_023[\"Allocate technology cost<br/>to business lines"/]
    P_TECH_009[\"Forecast capacity for peak<br/>transaction periods"/]
    P_TECH_008[\"Provision a hosting<br/>environment from standard<br/>patterns"/]
    P_TECH_016[\"Reconcile the asset<br/>register against discovery<br/>and entitlements"/]
    P_TECH_015[\"Roll out a release to<br/>production in stages"/]
  end

  subgraph grp_System["System"]
    direction LR
    SYS_CLOUD["Cloud landing zone"]
  end

  P_TECH_008 -->|"Primary"| SYS_CLOUD
  P_TECH_009 -->|"Supporting"| SYS_CLOUD
  P_TECH_015 -->|"Supporting"| SYS_CLOUD
  P_TECH_016 -->|"Supporting"| SYS_CLOUD
  P_TECH_023 -->|"Supporting"| SYS_CLOUD
  P_TECH_008 -->|"supports"| CAP_TECH_02_01
  P_TECH_009 -->|"supports"| CAP_TECH_02_02
  P_TECH_015 -->|"supports"| CAP_TECH_04_03
  P_TECH_016 -->|"supports"| CAP_TECH_07_01
  P_TECH_023 -->|"supports"| CAP_TECH_14

  classDef s_capabilities__capabilities fill:#ddd6fe,stroke:#6d28d9,color:#0f172a,stroke-width:1.4px;
  classDef s_processes__processes fill:#bae6fd,stroke:#0369a1,color:#0f172a,stroke-width:1.4px;
  classDef s_systems__systems fill:#c7d6ff,stroke:#4338ca,color:#0f172a,stroke-width:1.4px;
  class CAP_TECH_02_01,CAP_TECH_02_02,CAP_TECH_04_03,CAP_TECH_07_01,CAP_TECH_14 s_capabilities__capabilities;
  class P_TECH_008,P_TECH_009,P_TECH_015,P_TECH_016,P_TECH_023 s_processes__processes;
  class SYS_CLOUD s_systems__systems;
  classDef boundary1 fill:#f3f5fb,stroke:#8f9bb5,color:#3b4a6b;
  class grp_Capability,grp_Process,grp_System boundary1;
```

The same view as the app draws it, written beside the Mermaid by `terrane render`:

![Cloud landing zone — Processes and Capabilities](../svg/system-processes--sys-cloud.svg)

**Hue is the entity type.**

| | Entity type |
|---|---|
| `#6d28d9` | capabilities |
| `#0369a1` | processes |
| `#4338ca` | systems |

11 entities, 10 relationships. Generated from the model; edit the model, not this file.
