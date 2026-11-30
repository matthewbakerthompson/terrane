# Vulnerability management — Processes and Capabilities

One system, every process that uses it grouped by its role, Primary or Supporting, and the capabilities those processes support: what changing the system would touch.

```mermaid
%%{init: {'flowchart': {'curve': 'basis'}} }%%
flowchart LR
  %% Vulnerability management — Processes and Capabilities
  %% Generated from the model by `terrane render`. Do not edit by hand.

  subgraph grp_Capability["Capability"]
    direction TB
    CAP_SEC_06{{"Cyber Risk Management"}}
    CAP_SEC_03_02{{"Patch Management"}}
    CAP_SEC_11{{"Security Assessment"}}
    CAP_SEC_03_01{{"Vulnerability<br/>Identification"}}
  end

  subgraph grp_Process["Process"]
    direction TB
    subgraph grp_Process__Primary["Primary"]
      direction TB
      P_INFOSEC_009[\"Scan the estate and<br/>risk-rate vulnerability<br/>findings"/]
    end
    subgraph grp_Process__Supporting["Supporting"]
      direction TB
      P_INFOSEC_013[\"Assess cyber risk<br/>scenarios against the<br/>board's appetite"/]
      P_INFOSEC_017[\"Commission penetration<br/>tests and track findings<br/>to closure"/]
      P_TECH_006[\"Deploy security patches<br/>within severity service<br/>levels"/]
    end
  end

  subgraph grp_System["System"]
    direction TB
    SYS_VULN["Vulnerability management"]
  end

  P_INFOSEC_009 -->|"supports"| CAP_SEC_03_01
  P_INFOSEC_013 -->|"supports"| CAP_SEC_06
  P_INFOSEC_017 -->|"supports"| CAP_SEC_11
  P_TECH_006 -->|"supports"| CAP_SEC_03_02

  classDef s_capabilities__capabilities fill:#ddd6fe,stroke:#6d28d9,color:#0f172a,stroke-width:1.4px;
  classDef s_processes__processes fill:#bae6fd,stroke:#0369a1,color:#0f172a,stroke-width:1.4px;
  classDef s_systems__systems fill:#c7d6ff,stroke:#4338ca,color:#0f172a,stroke-width:1.4px;
  class CAP_SEC_03_01,CAP_SEC_03_02,CAP_SEC_06,CAP_SEC_11 s_capabilities__capabilities;
  class P_INFOSEC_009,P_INFOSEC_013,P_INFOSEC_017,P_TECH_006 s_processes__processes;
  class SYS_VULN s_systems__systems;
  classDef boundary1 fill:#e7ebf6,stroke:#8f9bb5,color:#3b4a6b;
  class grp_Process__Primary,grp_Process__Supporting boundary1;
  classDef boundary2 fill:#f3f5fb,stroke:#8f9bb5,color:#3b4a6b;
  class grp_Capability,grp_Process,grp_System boundary2;
```

The same view as the app draws it, written beside the Mermaid by `terrane render`:

![Vulnerability management — Processes and Capabilities](../svg/system-processes--sys-vuln.svg)

**Hue is the entity type.**

| | Entity type |
|---|---|
| `#6d28d9` | capabilities |
| `#0369a1` | processes |
| `#4338ca` | systems |

9 entities, 4 relationships. Generated from the model; edit the model, not this file.
