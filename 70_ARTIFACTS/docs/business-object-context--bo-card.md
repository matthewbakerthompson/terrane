# Card — What Manages, Keeps and Uses It

One business object in full: the capabilities that manage it, the stores that hold it and the system that masters each, the systems that read or write those stores or use it directly, and the broader object it is a kind of. Where the business's word meets the data.

```mermaid
%%{init: {'flowchart': {'curve': 'basis'}} }%%
flowchart LR
  %% Card — What Manages, Keeps and Uses It
  %% Generated from the model by `terrane render`. Do not edit by hand.

  subgraph grp_Business_Object["Business Object"]
    direction LR
    BO_CARD["Card"]
  end

  subgraph grp_Capability["Capability"]
    direction LR
    CAP_CARD{{"Card Management"}}
  end

  subgraph grp_Data_Asset["Data Asset"]
    direction LR
    DA_CARD_ACCOUNT[("Card account master")]
  end

  subgraph grp_System["System"]
    direction LR
    SYS_AUTH_SWITCH["Authorization Switch"]
    SYS_CARD_FULFILL["Card production and<br/>fulfillment<br/>[external]"]
    SYS_CARDSVC_API["Card Servicing Service<br/>[AKS · Card Servicing Cache]"]
    SYS_MOBILE["Cardholder mobile<br/>application"]
    SYS_COLLECT_API["Collections Workspace<br/>Service<br/>[AKS · Collections Workspace Cache]"]
    SYS_CORE_LEDGER["Core Card Ledger"]
    SYS_CREDIT_DATA["Credit data and<br/>decisioning environment<br/>[Snowflake Data Cloud]"]
    SYS_CUST360_PIPELINE["Customer 360 Pipeline<br/>[Snowflake Data Cloud +1]"]
    SYS_IVR["IVR and self-service voice"]
    SYS_STATEMENTS["Statement Generation"]
    SYS_TOKEN["Tokenization and<br/>credential management"]
  end

  CAP_CARD -->|"manages"| BO_CARD
  DA_CARD_ACCOUNT -->|"holds"| BO_CARD
  SYS_CORE_LEDGER -.->|"masters"| DA_CARD_ACCOUNT
  SYS_CREDIT_DATA -->|"Read"| DA_CARD_ACCOUNT
  SYS_TOKEN -->|"Read"| DA_CARD_ACCOUNT
  SYS_MOBILE -->|"Read"| DA_CARD_ACCOUNT
  SYS_IVR -->|"Read"| DA_CARD_ACCOUNT
  SYS_CARD_FULFILL -->|"Read"| DA_CARD_ACCOUNT
  SYS_AUTH_SWITCH -->|"Read"| DA_CARD_ACCOUNT
  SYS_CARDSVC_API -->|"Read"| DA_CARD_ACCOUNT
  SYS_COLLECT_API -->|"Read"| DA_CARD_ACCOUNT
  SYS_CORE_LEDGER -->|"ReadWrite"| DA_CARD_ACCOUNT
  SYS_CUST360_PIPELINE -->|"Read"| DA_CARD_ACCOUNT
  SYS_STATEMENTS -->|"Read"| DA_CARD_ACCOUNT

  classDef s_business_objects__restricted fill:#8cd8bb,stroke:#059669,color:#0f172a,stroke-width:2.6px;
  classDef s_capabilities__default fill:#ddd6fe,stroke:#6d28d9,color:#0f172a,stroke-width:1.1px;
  classDef s_data_assets__restricted fill:#70c9a7,stroke:#047857,color:#0f172a,stroke-width:2.6px;
  classDef s_systems__default fill:#c7d6ff,stroke:#4338ca,color:#0f172a,stroke-width:1.1px;
  class BO_CARD s_business_objects__restricted;
  class CAP_CARD s_capabilities__default;
  class DA_CARD_ACCOUNT s_data_assets__restricted;
  class SYS_AUTH_SWITCH,SYS_CARD_FULFILL,SYS_CARDSVC_API,SYS_COLLECT_API,SYS_CORE_LEDGER,SYS_CREDIT_DATA,SYS_CUST360_PIPELINE,SYS_IVR,SYS_MOBILE,SYS_STATEMENTS,SYS_TOKEN s_systems__default;
  classDef boundary1 fill:#f3f5fb,stroke:#8f9bb5,color:#3b4a6b;
  class grp_Business_Object,grp_Capability,grp_Data_Asset,grp_System boundary1;
```

The same view as the app draws it, written beside the Mermaid by `terrane render`:

![Card — What Manages, Keeps and Uses It](../svg/business-object-context--bo-card.svg)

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

14 entities, 14 relationships. Generated from the model; edit the model, not this file.
