# Screening Alert — What Manages, Keeps and Uses It

One business object in full: the capabilities that manage it, the stores that hold it and the system that masters each, the systems that read or write those stores or use it directly, and the broader object it is a kind of. Where the business's word meets the data.

```mermaid
%%{init: {'flowchart': {'curve': 'basis'}} }%%
flowchart LR
  %% Screening Alert — What Manages, Keeps and Uses It
  %% Generated from the model by `terrane render`. Do not edit by hand.

  subgraph grp_Business_Object["Business Object"]
    direction LR
    BO_CASE["Case"]
    BO_SCREENING_ALERT["Screening Alert"]
  end

  subgraph grp_Capability["Capability"]
    direction LR
    CAP_RGOV_07{{"Financial Crime Compliance"}}
  end

  subgraph grp_Data_Asset["Data Asset"]
    direction LR
    DA_SCREENING_OUTCOMES[("NICE Actimize Screening<br/>outcomes")]
  end

  subgraph grp_System["System"]
    direction LR
    SYS_DATA_INGEST["Enterprise Data Ingestion<br/>Hub<br/>[Service Bus · Snowflake Data Cloud]"]
    SYS_SCREENING_VENDOR["NICE Actimize Screening<br/>[NICE Actimize]"]
  end

  BO_SCREENING_ALERT -->|"a kind of"| BO_CASE
  CAP_RGOV_07 -->|"manages"| BO_SCREENING_ALERT
  DA_SCREENING_OUTCOMES -->|"holds"| BO_SCREENING_ALERT
  SYS_SCREENING_VENDOR -.->|"masters"| DA_SCREENING_OUTCOMES
  SYS_SCREENING_VENDOR -->|"Write"| DA_SCREENING_OUTCOMES
  SYS_DATA_INGEST -->|"Read"| DA_SCREENING_OUTCOMES

  classDef s_business_objects__confidential fill:#baefd7,stroke:#059669,color:#0f172a,stroke-width:1.9px;
  classDef s_business_objects__restricted fill:#8cd8bb,stroke:#059669,color:#0f172a,stroke-width:2.6px;
  classDef s_capabilities__default fill:#ddd6fe,stroke:#6d28d9,color:#0f172a,stroke-width:1.1px;
  classDef s_data_assets__restricted fill:#70c9a7,stroke:#047857,color:#0f172a,stroke-width:2.6px;
  classDef s_systems__default fill:#c7d6ff,stroke:#4338ca,color:#0f172a,stroke-width:1.1px;
  class BO_CASE s_business_objects__confidential;
  class BO_SCREENING_ALERT s_business_objects__restricted;
  class CAP_RGOV_07 s_capabilities__default;
  class DA_SCREENING_OUTCOMES s_data_assets__restricted;
  class SYS_DATA_INGEST,SYS_SCREENING_VENDOR s_systems__default;
  classDef boundary1 fill:#f3f5fb,stroke:#8f9bb5,color:#3b4a6b;
  class grp_Business_Object,grp_Capability,grp_Data_Asset,grp_System boundary1;
```

The same view as the app draws it, written beside the Mermaid by `terrane render`:

![Screening Alert — What Manages, Keeps and Uses It](../svg/business-object-context--bo-screening-alert.svg)

**Hue is the entity type.**

| | Entity type |
|---|---|
| `#059669` | business objects |
| `#6d28d9` | capabilities |
| `#047857` | data assets |
| `#4338ca` | systems |

**classification** is drawn as border weight and tint, strongest first.

| Border | Value |
|---|---|
| 2.6px | Restricted |
| 1.9px | Confidential |
| 1.1px | default |

6 entities, 6 relationships. Generated from the model; edit the model, not this file.
