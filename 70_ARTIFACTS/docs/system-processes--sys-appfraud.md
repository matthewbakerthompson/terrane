# Application fraud screening — Processes and Capabilities

One system, every process that uses it grouped by its role, Primary or Supporting, and the capabilities those processes support: what changing the system would touch.

```mermaid
%%{init: {'flowchart': {'curve': 'basis'}} }%%
flowchart LR
  %% Application fraud screening — Processes and Capabilities
  %% Generated from the model by `terrane render`. Do not edit by hand.

  subgraph grp_Capability["Capability"]
    direction LR
    CAP_ORIG_03{{"Application Fraud<br/>Screening"}}
    CAP_LEND_02_01{{"Dealer Application Intake"}}
    CAP_FRAUD_08{{"First-Party Fraud<br/>Management"}}
    CAP_LEND_02{{"Indirect Loan Origination"}}
  end

  subgraph grp_Process["Process"]
    direction LR
    subgraph grp_Process__Primary["Primary"]
      direction LR
      P_FRAUD_008[\"Investigate synthetic<br/>identity"/]
      P_ORIG_003[\"Screen application for<br/>fraud"/]
    end
    subgraph grp_Process__Supporting["Supporting"]
      direction LR
      P_LENDING_003[\"Receive and validate<br/>dealer-submitted<br/>application"/]
    end
  end

  subgraph grp_System["System"]
    direction LR
    SYS_APPFRAUD["Application fraud<br/>screening"]
  end

  P_ORIG_003 -->|"supports"| CAP_ORIG_03
  P_LENDING_003 -->|"supports"| CAP_LEND_02_01
  P_FRAUD_008 -->|"supports"| CAP_FRAUD_08
  P_LENDING_003 -->|"supports"| CAP_LEND_02

  classDef s_capabilities__capabilities fill:#ddd6fe,stroke:#6d28d9,color:#0f172a,stroke-width:1.4px;
  classDef s_processes__processes fill:#bae6fd,stroke:#0369a1,color:#0f172a,stroke-width:1.4px;
  classDef s_systems__systems fill:#c7d6ff,stroke:#4338ca,color:#0f172a,stroke-width:1.4px;
  class CAP_FRAUD_08,CAP_LEND_02,CAP_LEND_02_01,CAP_ORIG_03 s_capabilities__capabilities;
  class P_FRAUD_008,P_LENDING_003,P_ORIG_003 s_processes__processes;
  class SYS_APPFRAUD s_systems__systems;
  classDef boundary1 fill:#e7ebf6,stroke:#8f9bb5,color:#3b4a6b;
  class grp_Process__Primary,grp_Process__Supporting boundary1;
  classDef boundary2 fill:#f3f5fb,stroke:#8f9bb5,color:#3b4a6b;
  class grp_Capability,grp_Process,grp_System boundary2;
```

The same view as the app draws it, written beside the Mermaid by `terrane render`:

![Application fraud screening — Processes and Capabilities](../svg/system-processes--sys-appfraud.svg)

**Hue is the entity type.**

| | Entity type |
|---|---|
| `#6d28d9` | capabilities |
| `#0369a1` | processes |
| `#4338ca` | systems |

8 entities, 4 relationships. Generated from the model; edit the model, not this file.
