# Strategy Management — Frameworks, Controls, Systems

One capability domain and what it answers to and what does it: its level-1 capabilities, the frameworks it follows and is placed in, the controls that govern it, and the systems that realize it. Links to its level-2 capabilities are on their own drawings; a domain with no framework or control shows none. Click any capability to continue from there.

```mermaid
%%{init: {'flowchart': {'curve': 'basis'}} }%%
flowchart LR
  %% Strategy Management — Frameworks, Controls, Systems
  %% Generated from the model by `terrane render`. Do not edit by hand.

  subgraph grp_Capability["Capability"]
    direction LR
    CAP_STRAT_03{{"Business Performance<br/>Management"}}
    CAP_CORP_05{{"Corporate Communications"}}
    CAP_STRAT_04{{"Enterprise Architecture<br/>Management"}}
    CAP_STRAT_02{{"Investment Planning"}}
    CAP_STRAT_01{{"Market Analysis"}}
    CAP_STRAT_05{{"Portfolio Transaction<br/>Management"}}
    CAP_STRAT{{"Strategy Management"}}
  end

  subgraph grp_Framework["Framework"]
    direction LR
    FW_APQC["APQC Process<br/>Classification Framework"]
    FW_BIAN["BIAN"]
    FW_BIZBOK["BIZBOK"]
    FW_ITIL["ITIL 4"]
    FW_TOGAF["TOGAF"]
  end

  subgraph grp_System["System"]
    direction LR
    SYS_ARCHREPO["Architecture repository<br/>[SaaS]"]
    SYS_COMMS["Corporate communications<br/>publishing"]
    SYS_DATA_INGEST["Enterprise Data Ingestion<br/>Hub<br/>[Service Bus · Snowflake Data Cloud]"]
    SYS_WORKTRACK["Work and change tracking<br/>[SaaS]"]
  end

  CAP_CORP_05 -->|"part of"| CAP_STRAT
  CAP_STRAT_01 -->|"part of"| CAP_STRAT
  CAP_STRAT_02 -->|"part of"| CAP_STRAT
  CAP_STRAT_03 -->|"part of"| CAP_STRAT
  CAP_STRAT_04 -->|"part of"| CAP_STRAT
  CAP_STRAT_05 -->|"part of"| CAP_STRAT
  CAP_STRAT -->|"stance: Informed by"| FW_TOGAF
  CAP_STRAT -->|"stance: Aligned to"| FW_BIZBOK
  CAP_CORP_05 -->|"12.0 Manage External<br/>Relationships"| FW_APQC
  CAP_STRAT_01 -->|"Market Research"| FW_BIAN
  CAP_STRAT_02 -->|"Business Development"| FW_BIAN
  CAP_STRAT_03 -->|"1.0 Develop Vision and<br/>Strategy"| FW_APQC
  CAP_STRAT_04 -->|"13.0 Develop and Manage<br/>Business Capabilities"| FW_APQC
  CAP_STRAT_04 -->|"Architecture Management"| FW_ITIL
  CAP_STRAT_05 -->|"1.0 Develop Vision and<br/>Strategy"| FW_APQC
  SYS_ARCHREPO -->|"realizes"| CAP_STRAT_02
  SYS_ARCHREPO -->|"realizes"| CAP_STRAT_04
  SYS_COMMS -->|"realizes"| CAP_CORP_05
  SYS_DATA_INGEST -->|"realizes"| CAP_STRAT_01
  SYS_DATA_INGEST -->|"realizes"| CAP_STRAT_03
  SYS_DATA_INGEST -->|"realizes"| CAP_STRAT_05
  SYS_WORKTRACK -->|"realizes"| CAP_STRAT_04

  classDef s_capabilities__capabilities fill:#ddd6fe,stroke:#6d28d9,color:#0f172a,stroke-width:1.4px;
  classDef s_frameworks__frameworks fill:#d9f99d,stroke:#4d7c0f,color:#0f172a,stroke-width:1.4px;
  classDef s_systems__systems fill:#c7d6ff,stroke:#4338ca,color:#0f172a,stroke-width:1.4px;
  class CAP_CORP_05,CAP_STRAT,CAP_STRAT_01,CAP_STRAT_02,CAP_STRAT_03,CAP_STRAT_04,CAP_STRAT_05 s_capabilities__capabilities;
  class FW_APQC,FW_BIAN,FW_BIZBOK,FW_ITIL,FW_TOGAF s_frameworks__frameworks;
  class SYS_ARCHREPO,SYS_COMMS,SYS_DATA_INGEST,SYS_WORKTRACK s_systems__systems;
  classDef boundary1 fill:#f3f5fb,stroke:#8f9bb5,color:#3b4a6b;
  class grp_Capability,grp_Framework,grp_System boundary1;
```

The same view as the app draws it, written beside the Mermaid by `terrane render`:

![Strategy Management — Frameworks, Controls, Systems](../svg/capability-alignment--cap-strat.svg)

**Hue is the entity type.**

| | Entity type |
|---|---|
| `#6d28d9` | capabilities |
| `#4d7c0f` | frameworks |
| `#4338ca` | systems |

16 entities, 22 relationships. Generated from the model; edit the model, not this file.
