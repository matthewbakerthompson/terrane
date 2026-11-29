# Draft and negotiate client servicing agreement — Systems, Data and Controls

One process, the systems it uses and in what role, the data it touches, and the controls and policies that apply to it. The process comes from the business layer; everything around it comes from the technology estate.

```mermaid
%%{init: {'flowchart': {'curve': 'basis'}} }%%
flowchart LR
  %% Draft and negotiate client servicing agreement — Systems, Data and Controls
  %% Generated from the model by `terrane render`. Do not edit by hand.

  subgraph grp_Capability["Capability"]
    direction LR
    CAP_CORP_03{{"Legal Counsel"}}
  end

  subgraph grp_Process["Process"]
    direction LR
    P_CLIENTMGMT_003[\"Draft and negotiate client<br/>servicing agreement"/]
  end

  subgraph grp_System["System"]
    direction LR
    SYS_DOC["Document management and<br/>archive"]
    SYS_LEGAL_MATTER["Legal matter management<br/>[SaaS]"]
  end

  P_CLIENTMGMT_003 -->|"Primary"| SYS_DOC
  P_CLIENTMGMT_003 -->|"Supporting"| SYS_LEGAL_MATTER
  P_CLIENTMGMT_003 -->|"supports"| CAP_CORP_03

  classDef s_capabilities__capabilities fill:#ddd6fe,stroke:#6d28d9,color:#0f172a,stroke-width:1.4px;
  classDef s_processes__processes fill:#bae6fd,stroke:#0369a1,color:#0f172a,stroke-width:1.4px;
  classDef s_systems__systems fill:#c7d6ff,stroke:#4338ca,color:#0f172a,stroke-width:1.4px;
  class CAP_CORP_03 s_capabilities__capabilities;
  class P_CLIENTMGMT_003 s_processes__processes;
  class SYS_DOC,SYS_LEGAL_MATTER s_systems__systems;
  classDef boundary1 fill:#f3f5fb,stroke:#8f9bb5,color:#3b4a6b;
  class grp_Capability,grp_Process,grp_System boundary1;
```

The same view as the app draws it, written beside the Mermaid by `terrane render`:

![Draft and negotiate client servicing agreement — Systems, Data and Controls](../svg/process-systems--p-clientmgmt-003.svg)

**Hue is the entity type.**

| | Entity type |
|---|---|
| `#6d28d9` | capabilities |
| `#0369a1` | processes |
| `#4338ca` | systems |

4 entities, 3 relationships. Generated from the model; edit the model, not this file.
