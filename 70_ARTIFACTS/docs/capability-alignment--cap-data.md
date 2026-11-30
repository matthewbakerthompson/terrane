# Data Management — Frameworks, Controls, Systems

One capability domain and what it answers to and what does it: its level-1 capabilities, the frameworks it follows and is placed in, the controls that govern it, and the systems that realize it. Links to its level-2 capabilities are on their own drawings; a domain with no framework or control shows none. Click any capability to continue from there.

```mermaid
%%{init: {'flowchart': {'curve': 'basis'}} }%%
flowchart LR
  %% Data Management — Frameworks, Controls, Systems
  %% Generated from the model by `terrane render`. Do not edit by hand.

  subgraph grp_Capability["Capability"]
    direction LR
    CAP_DATA_06{{"AI/ML Model Operations"}}
    CAP_DATA_04{{"Business Intelligence"}}
    CAP_DATA_08{{"Data Architecture<br/>Management"}}
    CAP_DATA_01{{"Data Governance"}}
    CAP_DATA_02{{"Data Integration"}}
    CAP_DATA{{"Data Management"}}
    CAP_DATA_09{{"Data Model Management"}}
    CAP_DATA_03{{"Data Quality Management"}}
    CAP_DATA_11{{"Database Management"}}
    CAP_DATA_10{{"Master Data Management"}}
    CAP_DATA_05{{"Metadata Management"}}
    CAP_DATA_07{{"Records Management"}}
  end

  subgraph grp_Control["Control"]
    direction LR
    CTL_CLIENT_SLA[["Client reporting and feed<br/>monitoring"]]
    CTL_CONV_VERIFY[["Conversion balance and<br/>record verification"]]
    CTL_DQ_GATE[["Ingestion data quality<br/>gate"]]
    CTL_REGRPT_CERT[["Regulatory report<br/>certification"]]
    CTL_RETENTION[["Retention schedule<br/>enforcement"]]
  end

  subgraph grp_Framework["Framework"]
    direction LR
    FW_BIAN["BIAN"]
    FW_DMBOK["DAMA-DMBOK"]
  end

  subgraph grp_System["System"]
    direction LR
    SYS_ARCHREPO["Architecture repository<br/>[SaaS]"]
    SYS_BACKUP["Backup and recovery"]
    SYS_CORE_LEDGER["Core Card Ledger"]
    SYS_CUST360_PIPELINE["Customer 360 Pipeline<br/>[Snowflake Data Cloud +1]"]
    SYS_CUST360_SEMANTIC["Customer 360 Semantic<br/>Layer<br/>[Snowflake Data Cloud]"]
    SYS_DOC["Document management and<br/>archive"]
    SYS_DATA_INGEST["Enterprise Data Ingestion<br/>Hub<br/>[Service Bus · Snowflake Data Cloud]"]
    SYS_CATALOG["Governance catalog<br/>[Collibra Data Intelligence]"]
    SYS_MDM["Master data management hub"]
    SYS_MODEL["Model platform"]
    SYS_CLIENT_PORTAL["Servicing client portal"]
  end

  CAP_DATA_01 -->|"part of"| CAP_DATA
  CAP_DATA_02 -->|"part of"| CAP_DATA
  CAP_DATA_03 -->|"part of"| CAP_DATA
  CAP_DATA_04 -->|"part of"| CAP_DATA
  CAP_DATA_05 -->|"part of"| CAP_DATA
  CAP_DATA_06 -->|"part of"| CAP_DATA
  CAP_DATA_07 -->|"part of"| CAP_DATA
  CAP_DATA_08 -->|"part of"| CAP_DATA
  CAP_DATA_09 -->|"part of"| CAP_DATA
  CAP_DATA_10 -->|"part of"| CAP_DATA
  CAP_DATA_11 -->|"part of"| CAP_DATA
  CAP_DATA -->|"stance: Aligned to"| FW_DMBOK
  CAP_DATA_01 -->|"Data Governance"| FW_DMBOK
  CAP_DATA_02 -->|"Data Integration and<br/>Interoperability"| FW_DMBOK
  CAP_DATA_03 -->|"Data Quality"| FW_DMBOK
  CAP_DATA_04 -->|"Data Warehousing and<br/>Business Intelligence"| FW_DMBOK
  CAP_DATA_05 -->|"Metadata Management"| FW_DMBOK
  CAP_DATA_06 -->|"Credit Risk Models"| FW_BIAN
  CAP_DATA_07 -->|"Document Services"| FW_BIAN
  CAP_DATA_07 -->|"Document and Content<br/>Management"| FW_DMBOK
  CAP_DATA_08 -->|"Data Architecture"| FW_DMBOK
  CAP_DATA_09 -->|"Data Modeling and Design"| FW_DMBOK
  CAP_DATA_10 -->|"Reference and Master<br/>Data"| FW_DMBOK
  CAP_DATA_11 -->|"Data Storage and<br/>Operations"| FW_DMBOK
  CAP_DATA -->|"governed by"| CTL_CLIENT_SLA
  CAP_DATA -->|"governed by"| CTL_CONV_VERIFY
  CAP_DATA -->|"governed by"| CTL_DQ_GATE
  CAP_DATA -->|"governed by"| CTL_REGRPT_CERT
  CAP_DATA -->|"governed by"| CTL_RETENTION
  CAP_DATA_02 -->|"governed by"| CTL_CLIENT_SLA
  CAP_DATA_02 -->|"governed by"| CTL_CONV_VERIFY
  CAP_DATA_02 -->|"governed by"| CTL_DQ_GATE
  CAP_DATA_03 -->|"governed by"| CTL_DQ_GATE
  CAP_DATA_03 -->|"governed by"| CTL_REGRPT_CERT
  CAP_DATA_07 -->|"governed by"| CTL_RETENTION
  SYS_CUST360_PIPELINE -->|"realizes"| CAP_DATA_04
  SYS_CUST360_SEMANTIC -->|"realizes"| CAP_DATA_04
  SYS_ARCHREPO -->|"realizes"| CAP_DATA_07
  SYS_ARCHREPO -->|"realizes"| CAP_DATA_08
  SYS_ARCHREPO -->|"realizes"| CAP_DATA_09
  SYS_BACKUP -->|"realizes"| CAP_DATA_11
  SYS_CATALOG -->|"realizes"| CAP_DATA_01
  SYS_CATALOG -->|"realizes"| CAP_DATA_05
  SYS_CLIENT_PORTAL -->|"realizes"| CAP_DATA_02
  SYS_CORE_LEDGER -->|"realizes"| CAP_DATA_02
  SYS_DATA_INGEST -->|"realizes"| CAP_DATA_02
  SYS_DATA_INGEST -->|"realizes"| CAP_DATA_03
  SYS_DATA_INGEST -->|"realizes"| CAP_DATA_04
  SYS_DOC -->|"realizes"| CAP_DATA_07
  SYS_MDM -->|"realizes"| CAP_DATA_10
  SYS_MODEL -->|"realizes"| CAP_DATA_06

  classDef s_capabilities__capabilities fill:#ddd6fe,stroke:#6d28d9,color:#0f172a,stroke-width:1.4px;
  classDef s_controls__controls fill:#fca5a5,stroke:#b91c1c,color:#0f172a,stroke-width:1.4px;
  classDef s_frameworks__frameworks fill:#d9f99d,stroke:#4d7c0f,color:#0f172a,stroke-width:1.4px;
  classDef s_systems__systems fill:#c7d6ff,stroke:#4338ca,color:#0f172a,stroke-width:1.4px;
  class CAP_DATA,CAP_DATA_01,CAP_DATA_02,CAP_DATA_03,CAP_DATA_04,CAP_DATA_05,CAP_DATA_06,CAP_DATA_07,CAP_DATA_08,CAP_DATA_09,CAP_DATA_10,CAP_DATA_11 s_capabilities__capabilities;
  class CTL_CLIENT_SLA,CTL_CONV_VERIFY,CTL_DQ_GATE,CTL_REGRPT_CERT,CTL_RETENTION s_controls__controls;
  class FW_BIAN,FW_DMBOK s_frameworks__frameworks;
  class SYS_ARCHREPO,SYS_BACKUP,SYS_CATALOG,SYS_CLIENT_PORTAL,SYS_CORE_LEDGER,SYS_CUST360_PIPELINE,SYS_CUST360_SEMANTIC,SYS_DATA_INGEST,SYS_DOC,SYS_MDM,SYS_MODEL s_systems__systems;
  classDef boundary1 fill:#f3f5fb,stroke:#8f9bb5,color:#3b4a6b;
  class grp_Capability,grp_Control,grp_Framework,grp_System boundary1;
```

The same view as the app draws it, written beside the Mermaid by `terrane render`:

![Data Management — Frameworks, Controls, Systems](../svg/capability-alignment--cap-data.svg)

**Hue is the entity type.**

| | Entity type |
|---|---|
| `#6d28d9` | capabilities |
| `#b91c1c` | controls |
| `#4d7c0f` | frameworks |
| `#4338ca` | systems |

30 entities, 51 relationships. Generated from the model; edit the model, not this file.
