# Legal matter management — Processes and Capabilities

One system, every process that uses it grouped by its role, Primary or Supporting, and the capabilities those processes support: what changing the system would touch.

```mermaid
%%{init: {'flowchart': {'curve': 'basis'}} }%%
flowchart LR
  %% Legal matter management — Processes and Capabilities
  %% Generated from the model by `terrane render`. Do not edit by hand.

  subgraph grp_Capability["Capability"]
    direction LR
    CAP_COLL_06{{"Account Legal Status<br/>Management"}}
    CAP_COLL_06_03{{"Collection Litigation"}}
    CAP_CORP_03{{"Legal Counsel"}}
    CAP_LEGAL_01{{"Litigation Management"}}
  end

  subgraph grp_Process["Process"]
    direction LR
    subgraph grp_Process__Primary["Primary"]
      direction LR
      P_RISK_004[\"Open, staff and reserve<br/>litigation matters"/]
      P_RECOVERY_006[\"Refer account to legal and<br/>manage litigation"/]
    end
    subgraph grp_Process__Supporting["Supporting"]
      direction LR
      P_CLIENTMGMT_003[\"Draft and negotiate client<br/>servicing agreement"/]
    end
  end

  subgraph grp_System["System"]
    direction LR
    SYS_LEGAL_MATTER["Legal matter management<br/>[SaaS]"]
  end

  P_RECOVERY_006 -->|"supports"| CAP_COLL_06_03
  P_RECOVERY_006 -->|"supports"| CAP_COLL_06
  P_CLIENTMGMT_003 -->|"supports"| CAP_CORP_03
  P_RISK_004 -->|"supports"| CAP_LEGAL_01

  classDef s_capabilities__capabilities fill:#ddd6fe,stroke:#6d28d9,color:#0f172a,stroke-width:1.4px;
  classDef s_processes__processes fill:#bae6fd,stroke:#0369a1,color:#0f172a,stroke-width:1.4px;
  classDef s_systems__systems fill:#c7d6ff,stroke:#4338ca,color:#0f172a,stroke-width:1.4px;
  class CAP_COLL_06,CAP_COLL_06_03,CAP_CORP_03,CAP_LEGAL_01 s_capabilities__capabilities;
  class P_CLIENTMGMT_003,P_RECOVERY_006,P_RISK_004 s_processes__processes;
  class SYS_LEGAL_MATTER s_systems__systems;
  classDef boundary1 fill:#e7ebf6,stroke:#8f9bb5,color:#3b4a6b;
  class grp_Process__Primary,grp_Process__Supporting boundary1;
  classDef boundary2 fill:#f3f5fb,stroke:#8f9bb5,color:#3b4a6b;
  class grp_Capability,grp_Process,grp_System boundary2;
```

The same view as the app draws it, written beside the Mermaid by `terrane render`:

![Legal matter management — Processes and Capabilities](../svg/system-processes--sys-legal-matter.svg)

**Hue is the entity type.**

| | Entity type |
|---|---|
| `#6d28d9` | capabilities |
| `#0369a1` | processes |
| `#4338ca` | systems |

8 entities, 4 relationships. Generated from the model; edit the model, not this file.
