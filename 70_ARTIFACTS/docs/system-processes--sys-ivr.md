# IVR and self-service voice — Processes and Capabilities

One system, every process that uses it grouped by its role, Primary or Supporting, and the capabilities those processes support: what changing the system would touch.

```mermaid
%%{init: {'flowchart': {'curve': 'basis'}} }%%
flowchart LR
  %% IVR and self-service voice — Processes and Capabilities
  %% Generated from the model by `terrane render`. Do not edit by hand.

  subgraph grp_Capability["Capability"]
    direction LR
    CAP_SERV_02{{"Account Maintenance"}}
    CAP_PAY_03{{"Cardholder Payment<br/>Management"}}
    CAP_SERV_01_01{{"Contact Center Operations"}}
    CAP_SERV_01_02{{"Contact Routing"}}
    CAP_SERV_01{{"Customer Contact<br/>Management"}}
    CAP_PAY_03_01{{"Payment Channel Capture"}}
  end

  subgraph grp_Process["Process"]
    direction LR
    subgraph grp_Process__Supporting["Supporting"]
      direction LR
      P_CARD_PMT_001[\"Capture and apply<br/>cardholder payment"/]
      P_CUST_INQ_001[\"Handle cardholder inquiry"/]
    end
  end

  subgraph grp_System["System"]
    direction LR
    SYS_IVR["IVR and self-service voice"]
  end

  P_CARD_PMT_001 -->|"supports"| CAP_PAY_03
  P_CUST_INQ_001 -->|"supports"| CAP_SERV_01
  P_CUST_INQ_001 -->|"supports"| CAP_SERV_02
  P_CARD_PMT_001 -->|"supports"| CAP_PAY_03_01
  P_CUST_INQ_001 -->|"supports"| CAP_SERV_01_01
  P_CUST_INQ_001 -->|"supports"| CAP_SERV_01_02

  classDef s_capabilities__capabilities fill:#ddd6fe,stroke:#6d28d9,color:#0f172a,stroke-width:1.4px;
  classDef s_processes__processes fill:#bae6fd,stroke:#0369a1,color:#0f172a,stroke-width:1.4px;
  classDef s_systems__systems fill:#c7d6ff,stroke:#4338ca,color:#0f172a,stroke-width:1.4px;
  class CAP_PAY_03,CAP_PAY_03_01,CAP_SERV_01,CAP_SERV_01_01,CAP_SERV_01_02,CAP_SERV_02 s_capabilities__capabilities;
  class P_CARD_PMT_001,P_CUST_INQ_001 s_processes__processes;
  class SYS_IVR s_systems__systems;
  classDef boundary1 fill:#e7ebf6,stroke:#8f9bb5,color:#3b4a6b;
  class grp_Process__Supporting boundary1;
  classDef boundary2 fill:#f3f5fb,stroke:#8f9bb5,color:#3b4a6b;
  class grp_Capability,grp_Process,grp_System boundary2;
```

The same view as the app draws it, written beside the Mermaid by `terrane render`:

![IVR and self-service voice — Processes and Capabilities](../svg/system-processes--sys-ivr.svg)

**Hue is the entity type.**

| | Entity type |
|---|---|
| `#6d28d9` | capabilities |
| `#0369a1` | processes |
| `#4338ca` | systems |

9 entities, 6 relationships. Generated from the model; edit the model, not this file.
