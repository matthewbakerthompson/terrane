# Identity Document Verification — Processes and Capabilities

One system, every process that uses it grouped by its role, Primary or Supporting, and the capabilities those processes support: what changing the system would touch.

```mermaid
%%{init: {'flowchart': {'curve': 'basis'}} }%%
flowchart LR
  %% Identity Document Verification — Processes and Capabilities
  %% Generated from the model by `terrane render`. Do not edit by hand.

  subgraph grp_Capability["Capability"]
    direction LR
    CAP_LEND_02_01{{"Dealer Application Intake"}}
    CAP_DEP_02{{"Deposit Account Opening"}}
    CAP_LEND_02_02{{"Indirect Credit Decision"}}
    CAP_LEND_02{{"Indirect Loan Origination"}}
  end

  subgraph grp_Process["Process"]
    direction LR
    subgraph grp_Process__Supporting["Supporting"]
      direction LR
      P_DEPOSITS_002[\"Open and fund direct<br/>deposit account"/]
      P_LENDING_016[\"Originate point-of-sale<br/>installment loan"/]
    end
  end

  subgraph grp_System["System"]
    direction LR
    SYS_IDV_VENDOR["Identity Document<br/>Verification<br/>[Onfido]"]
  end

  P_LENDING_016 -->|"supports"| CAP_LEND_02_01
  P_LENDING_016 -->|"supports"| CAP_LEND_02_02
  P_DEPOSITS_002 -->|"supports"| CAP_DEP_02
  P_LENDING_016 -->|"supports"| CAP_LEND_02

  classDef s_capabilities__capabilities fill:#ddd6fe,stroke:#6d28d9,color:#0f172a,stroke-width:1.4px;
  classDef s_processes__processes fill:#bae6fd,stroke:#0369a1,color:#0f172a,stroke-width:1.4px;
  classDef s_systems__systems fill:#c7d6ff,stroke:#4338ca,color:#0f172a,stroke-width:1.4px;
  class CAP_DEP_02,CAP_LEND_02,CAP_LEND_02_01,CAP_LEND_02_02 s_capabilities__capabilities;
  class P_DEPOSITS_002,P_LENDING_016 s_processes__processes;
  class SYS_IDV_VENDOR s_systems__systems;
  classDef boundary1 fill:#e7ebf6,stroke:#8f9bb5,color:#3b4a6b;
  class grp_Process__Supporting boundary1;
  classDef boundary2 fill:#f3f5fb,stroke:#8f9bb5,color:#3b4a6b;
  class grp_Capability,grp_Process,grp_System boundary2;
```

The same view as the app draws it, written beside the Mermaid by `terrane render`:

![Identity Document Verification — Processes and Capabilities](../svg/system-processes--sys-idv-vendor.svg)

**Hue is the entity type.**

| | Entity type |
|---|---|
| `#6d28d9` | capabilities |
| `#0369a1` | processes |
| `#4338ca` | systems |

7 entities, 4 relationships. Generated from the model; edit the model, not this file.
