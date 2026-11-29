# Customer — What Manages, Keeps and Uses It

One business object in full: the capabilities that manage it, the stores that hold it and the system that masters each, the systems that read or write those stores or use it directly, and the broader object it is a kind of. Where the business's word meets the data.

```mermaid
%%{init: {'flowchart': {'curve': 'basis'}} }%%
flowchart LR
  %% Customer — What Manages, Keeps and Uses It
  %% Generated from the model by `terrane render`. Do not edit by hand.

  subgraph grp_Business_Object["Business Object"]
    direction LR
    BO_CUSTOMER["Customer"]
    BO_CONSENT["Customer Consent"]
    BO_PARTY["Party"]
  end

  subgraph grp_Capability["Capability"]
    direction LR
    CAP_SERV{{"Customer Management"}}
  end

  subgraph grp_Data_Asset["Data Asset"]
    direction LR
    DA_CUST360_CURATED[("Customer 360 curated<br/>dataset")]
    DA_CUSTOMER_PROFILE[("Customer profile")]
  end

  subgraph grp_System["System"]
    direction LR
    SYS_CONTACT["Contact center platform"]
    SYS_CUST360_PIPELINE["Customer 360 Pipeline<br/>[Snowflake Data Cloud +1]"]
    SYS_CUST360_SEMANTIC["Customer 360 Semantic<br/>Layer<br/>[Snowflake Data Cloud]"]
    SYS_CRM["Dynamics 365 Customer<br/>Service<br/>[Microsoft]"]
    SYS_MDM["Master data management hub"]
    SYS_REG_REPORTING["Regulatory Reporting<br/>Engine<br/>[AKS · Snowflake Data Cloud]"]
  end

  BO_CUSTOMER -->|"a kind of"| BO_PARTY
  BO_CONSENT -->|"a kind of"| BO_CUSTOMER
  CAP_SERV -->|"manages"| BO_CUSTOMER
  DA_CUST360_CURATED -->|"holds"| BO_CUSTOMER
  DA_CUSTOMER_PROFILE -->|"holds"| BO_CUSTOMER
  SYS_CRM -.->|"masters"| DA_CUSTOMER_PROFILE
  SYS_CUST360_PIPELINE -.->|"masters"| DA_CUST360_CURATED
  SYS_CUST360_PIPELINE -->|"Write"| DA_CUST360_CURATED
  SYS_CUST360_SEMANTIC -->|"Read"| DA_CUST360_CURATED
  SYS_MDM -->|"Read"| DA_CUSTOMER_PROFILE
  SYS_CONTACT -->|"Read"| DA_CUSTOMER_PROFILE
  SYS_CRM -->|"ReadWrite"| DA_CUSTOMER_PROFILE
  SYS_CUST360_PIPELINE -->|"Read"| DA_CUSTOMER_PROFILE
  SYS_REG_REPORTING -->|"Read"| DA_CUST360_CURATED

  classDef s_business_objects__restricted fill:#8cd8bb,stroke:#059669,color:#0f172a,stroke-width:2.6px;
  classDef s_capabilities__default fill:#ddd6fe,stroke:#6d28d9,color:#0f172a,stroke-width:1.1px;
  classDef s_data_assets__restricted fill:#70c9a7,stroke:#047857,color:#0f172a,stroke-width:2.6px;
  classDef s_systems__default fill:#c7d6ff,stroke:#4338ca,color:#0f172a,stroke-width:1.1px;
  class BO_CONSENT,BO_CUSTOMER,BO_PARTY s_business_objects__restricted;
  class CAP_SERV s_capabilities__default;
  class DA_CUST360_CURATED,DA_CUSTOMER_PROFILE s_data_assets__restricted;
  class SYS_CONTACT,SYS_CRM,SYS_CUST360_PIPELINE,SYS_CUST360_SEMANTIC,SYS_MDM,SYS_REG_REPORTING s_systems__default;
  classDef boundary1 fill:#f3f5fb,stroke:#8f9bb5,color:#3b4a6b;
  class grp_Business_Object,grp_Capability,grp_Data_Asset,grp_System boundary1;
```

The same view as the app draws it, written beside the Mermaid by `terrane render`:

![Customer — What Manages, Keeps and Uses It](../svg/business-object-context--bo-customer.svg)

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
| 1.1px | default |

12 entities, 14 relationships. Generated from the model; edit the model, not this file.
