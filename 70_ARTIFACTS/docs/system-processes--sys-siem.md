# Security Monitoring — Processes and Capabilities

One system, every process that uses it grouped by its role, Primary or Supporting, and the capabilities those processes support: what changing the system would touch.

```mermaid
%%{init: {'flowchart': {'curve': 'basis'}} }%%
flowchart LR
  %% Security Monitoring — Processes and Capabilities
  %% Generated from the model by `terrane render`. Do not edit by hand.

  subgraph grp_Capability["Capability"]
    direction LR
    CAP_SEC_10{{"Cyber Incident Recovery"}}
    CAP_SEC_02_02{{"Security Incident Response"}}
    CAP_SEC_02_01{{"Security Monitoring"}}
  end

  subgraph grp_Process["Process"]
    direction LR
    subgraph grp_Process__Primary["Primary"]
      direction LR
      P_INFOSEC_008[\"Contain and eradicate a<br/>declared security incident"/]
      P_INFOSEC_007[\"Triage security alerts and<br/>declare incidents"/]
    end
    subgraph grp_Process__Supporting["Supporting"]
      direction LR
      P_TECH_007[\"Restore systems from clean<br/>backups after a cyber<br/>incident"/]
    end
  end

  subgraph grp_System["System"]
    direction LR
    SYS_SIEM["Security Monitoring<br/>[Microsoft Sentinel]"]
  end

  P_INFOSEC_007 -->|"supports"| CAP_SEC_02_01
  P_INFOSEC_008 -->|"supports"| CAP_SEC_02_02
  P_TECH_007 -->|"supports"| CAP_SEC_10

  classDef s_capabilities__capabilities fill:#ddd6fe,stroke:#6d28d9,color:#0f172a,stroke-width:1.4px;
  classDef s_processes__processes fill:#bae6fd,stroke:#0369a1,color:#0f172a,stroke-width:1.4px;
  classDef s_systems__systems fill:#c7d6ff,stroke:#4338ca,color:#0f172a,stroke-width:1.4px;
  class CAP_SEC_02_01,CAP_SEC_02_02,CAP_SEC_10 s_capabilities__capabilities;
  class P_INFOSEC_007,P_INFOSEC_008,P_TECH_007 s_processes__processes;
  class SYS_SIEM s_systems__systems;
  classDef boundary1 fill:#e7ebf6,stroke:#8f9bb5,color:#3b4a6b;
  class grp_Process__Primary,grp_Process__Supporting boundary1;
  classDef boundary2 fill:#f3f5fb,stroke:#8f9bb5,color:#3b4a6b;
  class grp_Capability,grp_Process,grp_System boundary2;
```

The same view as the app draws it, written beside the Mermaid by `terrane render`:

![Security Monitoring — Processes and Capabilities](../svg/system-processes--sys-siem.svg)

**Hue is the entity type.**

| | Entity type |
|---|---|
| `#6d28d9` | capabilities |
| `#0369a1` | processes |
| `#4338ca` | systems |

7 entities, 3 relationships. Generated from the model; edit the model, not this file.
