# Fraud Case — What Manages, Keeps and Uses It

One business object in full: the capabilities that manage it, the stores that hold it and the system that masters each, the systems that read or write those stores or use it directly, and the broader object it is a kind of. Where the business's word meets the data.

```mermaid
%%{init: {'flowchart': {'curve': 'basis'}} }%%
flowchart LR
  %% Fraud Case — What Manages, Keeps and Uses It
  %% Generated from the model by `terrane render`. Do not edit by hand.

  subgraph grp_Business_Object["Business Object"]
    direction LR
    BO_CASE["Case"]
    BO_FRAUD_CASE["Fraud Case"]
  end

  subgraph grp_Capability["Capability"]
    direction LR
    CAP_FRAUD{{"Fraud Management"}}
  end

  subgraph grp_Data_Asset["Data Asset"]
    direction LR
    DA_FRAUD_CASE[("Fraud case file")]
  end

  subgraph grp_System["System"]
    direction LR
    SYS_DISPUTES_SAAS["Pega Smart Dispute<br/>[Pegasystems]"]
    SYS_FRAUD_DETECT["Transaction fraud<br/>detection"]
  end

  BO_FRAUD_CASE -->|"a kind of"| BO_CASE
  CAP_FRAUD -->|"manages"| BO_FRAUD_CASE
  DA_FRAUD_CASE -->|"holds"| BO_FRAUD_CASE
  SYS_DISPUTES_SAAS -.->|"masters"| DA_FRAUD_CASE
  SYS_DISPUTES_SAAS -->|"ReadWrite"| DA_FRAUD_CASE
  SYS_FRAUD_DETECT -->|"Write"| DA_FRAUD_CASE

  classDef s_business_objects__confidential fill:#baefd7,stroke:#059669,color:#0f172a,stroke-width:1.9px;
  classDef s_business_objects__restricted fill:#8cd8bb,stroke:#059669,color:#0f172a,stroke-width:2.6px;
  classDef s_capabilities__default fill:#ddd6fe,stroke:#6d28d9,color:#0f172a,stroke-width:1.1px;
  classDef s_data_assets__restricted fill:#70c9a7,stroke:#047857,color:#0f172a,stroke-width:2.6px;
  classDef s_systems__default fill:#c7d6ff,stroke:#4338ca,color:#0f172a,stroke-width:1.1px;
  class BO_CASE s_business_objects__confidential;
  class BO_FRAUD_CASE s_business_objects__restricted;
  class CAP_FRAUD s_capabilities__default;
  class DA_FRAUD_CASE s_data_assets__restricted;
  class SYS_DISPUTES_SAAS,SYS_FRAUD_DETECT s_systems__default;
  classDef boundary1 fill:#f3f5fb,stroke:#8f9bb5,color:#3b4a6b;
  class grp_Business_Object,grp_Capability,grp_Data_Asset,grp_System boundary1;
```

The same view as the app draws it, written beside the Mermaid by `terrane render`:

![Fraud Case — What Manages, Keeps and Uses It](../svg/business-object-context--bo-fraud-case.svg)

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
