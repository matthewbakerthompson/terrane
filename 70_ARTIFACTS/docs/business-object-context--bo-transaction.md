# Card Transaction — What Manages, Keeps and Uses It

One business object in full: the capabilities that manage it, the stores that hold it and the system that masters each, the systems that read or write those stores or use it directly, and the broader object it is a kind of. Where the business's word meets the data.

```mermaid
%%{init: {'flowchart': {'curve': 'basis'}} }%%
flowchart LR
  %% Card Transaction — What Manages, Keeps and Uses It
  %% Generated from the model by `terrane render`. Do not edit by hand.

  subgraph grp_Business_Object["Business Object"]
    direction LR
    BO_TRANSACTION["Card Transaction"]
  end

  subgraph grp_Capability["Capability"]
    direction LR
    CAP_PAY{{"Transaction Management"}}
  end

  subgraph grp_Data_Asset["Data Asset"]
    direction LR
    DA_TRANSACTION[("Card transaction history")]
  end

  subgraph grp_System["System"]
    direction LR
    SYS_AUTH_SWITCH["Authorization Switch"]
    SYS_CARDSVC_API["Card Servicing Service<br/>[AKS · Card Servicing Cache]"]
    SYS_MOBILE["Cardholder mobile<br/>application"]
    SYS_CREDIT_DATA["Credit data and<br/>decisioning environment<br/>[Snowflake Data Cloud]"]
    SYS_CUST360_PIPELINE["Customer 360 Pipeline<br/>[Snowflake Data Cloud +1]"]
    SYS_AML["Financial crimes platform"]
    SYS_RECON["Reconciliation platform"]
    SYS_REWARDS["Rewards ledger"]
    SYS_STATEMENTS["Statement Generation"]
    SYS_FRAUD_DETECT["Transaction fraud<br/>detection"]
  end

  CAP_PAY -->|"manages"| BO_TRANSACTION
  DA_TRANSACTION -->|"holds"| BO_TRANSACTION
  SYS_AUTH_SWITCH -.->|"masters"| DA_TRANSACTION
  SYS_REWARDS -->|"Read"| DA_TRANSACTION
  SYS_CREDIT_DATA -->|"Read"| DA_TRANSACTION
  SYS_FRAUD_DETECT -->|"Read"| DA_TRANSACTION
  SYS_RECON -->|"Read"| DA_TRANSACTION
  SYS_AML -->|"Read"| DA_TRANSACTION
  SYS_MOBILE -->|"Read"| DA_TRANSACTION
  SYS_AUTH_SWITCH -->|"ReadWrite"| DA_TRANSACTION
  SYS_CARDSVC_API -->|"Read"| DA_TRANSACTION
  SYS_CUST360_PIPELINE -->|"Read"| DA_TRANSACTION
  SYS_STATEMENTS -->|"Read"| DA_TRANSACTION

  classDef s_business_objects__restricted fill:#8cd8bb,stroke:#059669,color:#0f172a,stroke-width:2.6px;
  classDef s_capabilities__default fill:#ddd6fe,stroke:#6d28d9,color:#0f172a,stroke-width:1.1px;
  classDef s_data_assets__restricted fill:#70c9a7,stroke:#047857,color:#0f172a,stroke-width:2.6px;
  classDef s_systems__default fill:#c7d6ff,stroke:#4338ca,color:#0f172a,stroke-width:1.1px;
  class BO_TRANSACTION s_business_objects__restricted;
  class CAP_PAY s_capabilities__default;
  class DA_TRANSACTION s_data_assets__restricted;
  class SYS_AML,SYS_AUTH_SWITCH,SYS_CARDSVC_API,SYS_CREDIT_DATA,SYS_CUST360_PIPELINE,SYS_FRAUD_DETECT,SYS_MOBILE,SYS_RECON,SYS_REWARDS,SYS_STATEMENTS s_systems__default;
  classDef boundary1 fill:#f3f5fb,stroke:#8f9bb5,color:#3b4a6b;
  class grp_Business_Object,grp_Capability,grp_Data_Asset,grp_System boundary1;
```

The same view as the app draws it, written beside the Mermaid by `terrane render`:

![Card Transaction — What Manages, Keeps and Uses It](../svg/business-object-context--bo-transaction.svg)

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

13 entities, 13 relationships. Generated from the model; edit the model, not this file.
