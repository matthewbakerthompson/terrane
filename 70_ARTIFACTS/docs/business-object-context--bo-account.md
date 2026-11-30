# Account — What Manages, Keeps and Uses It

One business object in full: the capabilities that manage it, the stores that hold it and the system that masters each, the systems that read or write those stores or use it directly, and the broader object it is a kind of. Where the business's word meets the data.

```mermaid
%%{init: {'flowchart': {'curve': 'basis'}} }%%
flowchart LR
  %% Account — What Manages, Keeps and Uses It
  %% Generated from the model by `terrane render`. Do not edit by hand.

  subgraph grp_Business_Object["Business Object"]
    direction LR
    BO_ACCOUNT["Account"]
    BO_AGREEMENT["Agreement"]
    BO_CARD_ACCOUNT["Card Account"]
    BO_DEPOSIT_ACCOUNT["Deposit Account"]
    BO_LOAN_ACCOUNT["Loan Account"]
  end

  subgraph grp_Data_Asset["Data Asset"]
    direction LR
    DA_CARD_ACCOUNT[("Card account master")]
    DA_DEPOSIT_ACCOUNT[("Deposit account and CD<br/>record")]
    DA_LOAN_ACCOUNT[("Installment loan account")]
  end

  subgraph grp_System["System"]
    direction LR
    SYS_AUTH_SWITCH["Authorization Switch"]
    SYS_BROKER_GW["Brokered deposit<br/>settlement gateway"]
    SYS_CARD_FULFILL["Card production and<br/>fulfillment<br/>[external]"]
    SYS_CARDSVC_API["Card Servicing Service<br/>[AKS · Card Servicing Cache]"]
    SYS_MOBILE["Cardholder mobile<br/>application"]
    SYS_COLLECT_API["Collections Workspace<br/>Service<br/>[AKS · Collections Workspace Cache]"]
    SYS_CORE_LEDGER["Core Card Ledger"]
    SYS_BUREAU_GW["Credit bureau gateway"]
    SYS_CREDIT_DATA["Credit data and<br/>decisioning environment<br/>[Snowflake Data Cloud]"]
    SYS_CUST360_PIPELINE["Customer 360 Pipeline<br/>[Snowflake Data Cloud +1]"]
    SYS_DEPOSIT["Deposit platform"]
    SYS_AML["Financial crimes platform"]
    SYS_KYC["Identity verification"]
    SYS_LOAN_SVC["Installment loan servicing<br/>platform"]
    SYS_IVR["IVR and self-service voice"]
    SYS_LENDPERF_SEMANTIC["Lending Portfolio<br/>Performance Semantic Layer<br/>[BigQuery · Looker]"]
    SYS_REMARKET["Repossession and<br/>remarketing management<br/>[external]"]
    SYS_STATEMENTS["Statement Generation"]
    SYS_TOKEN["Tokenization and<br/>credential management"]
    SYS_TREASURY["Treasury management"]
  end

  BO_ACCOUNT -->|"a kind of"| BO_AGREEMENT
  BO_CARD_ACCOUNT -->|"a kind of"| BO_ACCOUNT
  BO_LOAN_ACCOUNT -->|"a kind of"| BO_ACCOUNT
  BO_DEPOSIT_ACCOUNT -->|"a kind of"| BO_ACCOUNT
  DA_CARD_ACCOUNT -->|"holds"| BO_CARD_ACCOUNT
  DA_DEPOSIT_ACCOUNT -->|"holds"| BO_DEPOSIT_ACCOUNT
  DA_LOAN_ACCOUNT -->|"holds"| BO_LOAN_ACCOUNT
  DA_CARD_ACCOUNT -->|"holds"| BO_ACCOUNT
  DA_DEPOSIT_ACCOUNT -->|"holds"| BO_ACCOUNT
  DA_LOAN_ACCOUNT -->|"holds"| BO_ACCOUNT
  SYS_CORE_LEDGER -.->|"masters"| DA_CARD_ACCOUNT
  SYS_DEPOSIT -.->|"masters"| DA_DEPOSIT_ACCOUNT
  SYS_LOAN_SVC -.->|"masters"| DA_LOAN_ACCOUNT
  SYS_CREDIT_DATA -->|"Read"| DA_CARD_ACCOUNT
  SYS_TOKEN -->|"Read"| DA_CARD_ACCOUNT
  SYS_MOBILE -->|"Read"| DA_CARD_ACCOUNT
  SYS_IVR -->|"Read"| DA_CARD_ACCOUNT
  SYS_CARD_FULFILL -->|"Read"| DA_CARD_ACCOUNT
  SYS_LOAN_SVC -->|"ReadWrite"| DA_LOAN_ACCOUNT
  SYS_REMARKET -->|"Read"| DA_LOAN_ACCOUNT
  SYS_COLLECT_API -->|"Read"| DA_LOAN_ACCOUNT
  SYS_BUREAU_GW -->|"Read"| DA_LOAN_ACCOUNT
  SYS_LENDPERF_SEMANTIC -->|"Read"| DA_LOAN_ACCOUNT
  SYS_DEPOSIT -->|"ReadWrite"| DA_DEPOSIT_ACCOUNT
  SYS_BROKER_GW -->|"Write"| DA_DEPOSIT_ACCOUNT
  SYS_TREASURY -->|"Read"| DA_DEPOSIT_ACCOUNT
  SYS_KYC -->|"Read"| DA_DEPOSIT_ACCOUNT
  SYS_AML -->|"Read"| DA_DEPOSIT_ACCOUNT
  SYS_AUTH_SWITCH -->|"Read"| DA_CARD_ACCOUNT
  SYS_CARDSVC_API -->|"Read"| DA_CARD_ACCOUNT
  SYS_COLLECT_API -->|"Read"| DA_CARD_ACCOUNT
  SYS_CORE_LEDGER -->|"ReadWrite"| DA_CARD_ACCOUNT
  SYS_CUST360_PIPELINE -->|"Read"| DA_CARD_ACCOUNT
  SYS_STATEMENTS -->|"Read"| DA_CARD_ACCOUNT

  classDef s_business_objects__confidential fill:#baefd7,stroke:#059669,color:#0f172a,stroke-width:1.9px;
  classDef s_business_objects__restricted fill:#8cd8bb,stroke:#059669,color:#0f172a,stroke-width:2.6px;
  classDef s_data_assets__restricted fill:#70c9a7,stroke:#047857,color:#0f172a,stroke-width:2.6px;
  classDef s_systems__default fill:#c7d6ff,stroke:#4338ca,color:#0f172a,stroke-width:1.1px;
  class BO_AGREEMENT s_business_objects__confidential;
  class BO_ACCOUNT,BO_CARD_ACCOUNT,BO_DEPOSIT_ACCOUNT,BO_LOAN_ACCOUNT s_business_objects__restricted;
  class DA_CARD_ACCOUNT,DA_DEPOSIT_ACCOUNT,DA_LOAN_ACCOUNT s_data_assets__restricted;
  class SYS_AML,SYS_AUTH_SWITCH,SYS_BROKER_GW,SYS_BUREAU_GW,SYS_CARD_FULFILL,SYS_CARDSVC_API,SYS_COLLECT_API,SYS_CORE_LEDGER,SYS_CREDIT_DATA,SYS_CUST360_PIPELINE,SYS_DEPOSIT,SYS_IVR,SYS_KYC,SYS_LENDPERF_SEMANTIC,SYS_LOAN_SVC,SYS_MOBILE,SYS_REMARKET,SYS_STATEMENTS,SYS_TOKEN,SYS_TREASURY s_systems__default;
  classDef boundary1 fill:#f3f5fb,stroke:#8f9bb5,color:#3b4a6b;
  class grp_Business_Object,grp_Data_Asset,grp_System boundary1;
```

The same view as the app draws it, written beside the Mermaid by `terrane render`:

![Account — What Manages, Keeps and Uses It](../svg/business-object-context--bo-account.svg)

**Hue is the entity type.**

| | Entity type |
|---|---|
| `#059669` | business objects |
| `#047857` | data assets |
| `#4338ca` | systems |

**classification** is drawn as border weight and tint, strongest first.

| Border | Value |
|---|---|
| 2.6px | Restricted |
| 1.9px | Confidential |
| 1.1px | default |

28 entities, 34 relationships. Generated from the model; edit the model, not this file.
