# Loan Account — What Manages, Keeps and Uses It

One business object in full: the capabilities that manage it, the stores that hold it and the system that masters each, the systems that read or write those stores or use it directly, and the broader object it is a kind of. Where the business's word meets the data.

```mermaid
%%{init: {'flowchart': {'curve': 'basis'}} }%%
flowchart LR
  %% Loan Account — What Manages, Keeps and Uses It
  %% Generated from the model by `terrane render`. Do not edit by hand.

  subgraph grp_Business_Object["Business Object"]
    direction LR
    BO_ACCOUNT["Account"]
    BO_LOAN_ACCOUNT["Loan Account"]
  end

  subgraph grp_Capability["Capability"]
    direction LR
    CAP_LEND{{"Loan Management"}}
  end

  subgraph grp_Data_Asset["Data Asset"]
    direction LR
    DA_BUREAU_FILE[("Credit bureau furnishing<br/>file")]
    DA_LENDING_OPERATIONAL[("Installment Lending<br/>operational data")]
    DA_LOAN_ACCOUNT[("Installment loan account")]
    DA_LENDPERF_CURATED[("Lending Portfolio<br/>Performance curated<br/>dataset")]
    DA_POSFIN_OPERATIONAL[("Point-of-Sale Finance<br/>operational data")]
  end

  subgraph grp_System["System"]
    direction LR
    SYS_COLLECT_API["Collections Workspace<br/>Service<br/>[AKS · Collections Workspace Cache]"]
    SYS_BUREAU_GW["Credit bureau gateway"]
    SYS_CREDIT_BUREAU["Experian Credit Bureau<br/>[Experian]"]
    SYS_LENDING_WORKER["Installment Lending Async<br/>Worker<br/>[EKS · MSK]"]
    SYS_LENDING_DB["Installment Lending<br/>Database<br/>[RDS]"]
    SYS_LENDING_API["Installment Lending<br/>Service<br/>[EKS · Installment Lending Cache]"]
    SYS_LOAN_SVC["Installment loan servicing<br/>platform"]
    SYS_LENDPERF_PIPELINE["Lending Portfolio<br/>Performance Pipeline<br/>[BigQuery · Dataflow +3]"]
    SYS_LENDPERF_SEMANTIC["Lending Portfolio<br/>Performance Semantic Layer<br/>[BigQuery · Looker]"]
    SYS_POSFIN_DB["Point-of-Sale Finance<br/>Database<br/>[Cloud SQL]"]
    SYS_POSFIN_API["Point-of-Sale Finance<br/>Service<br/>[GKE · Point-of-Sale Finance Cache]"]
    SYS_REG_REPORTING["Regulatory Reporting<br/>Engine<br/>[AKS · Snowflake Data Cloud]"]
    SYS_REMARKET["Repossession and<br/>remarketing management<br/>[external]"]
  end

  BO_LOAN_ACCOUNT -->|"a kind of"| BO_ACCOUNT
  CAP_LEND -->|"manages"| BO_LOAN_ACCOUNT
  DA_BUREAU_FILE -->|"holds"| BO_LOAN_ACCOUNT
  DA_LENDING_OPERATIONAL -->|"holds"| BO_LOAN_ACCOUNT
  DA_LENDPERF_CURATED -->|"holds"| BO_LOAN_ACCOUNT
  DA_LOAN_ACCOUNT -->|"holds"| BO_LOAN_ACCOUNT
  DA_POSFIN_OPERATIONAL -->|"holds"| BO_LOAN_ACCOUNT
  DA_LOAN_ACCOUNT -->|"holds"| BO_ACCOUNT
  SYS_BUREAU_GW -.->|"masters"| DA_BUREAU_FILE
  SYS_LOAN_SVC -.->|"masters"| DA_LOAN_ACCOUNT
  SYS_LENDING_DB -.->|"masters"| DA_LENDING_OPERATIONAL
  SYS_LENDPERF_PIPELINE -.->|"masters"| DA_LENDPERF_CURATED
  SYS_POSFIN_DB -.->|"masters"| DA_POSFIN_OPERATIONAL
  SYS_LENDING_API -->|"ReadWrite"| DA_LENDING_OPERATIONAL
  SYS_LENDING_WORKER -->|"Read"| DA_LENDING_OPERATIONAL
  SYS_LENDPERF_PIPELINE -->|"Write"| DA_LENDPERF_CURATED
  SYS_LENDPERF_SEMANTIC -->|"Read"| DA_LENDPERF_CURATED
  SYS_REG_REPORTING -->|"Read"| DA_LENDPERF_CURATED
  SYS_POSFIN_API -->|"ReadWrite"| DA_POSFIN_OPERATIONAL
  SYS_POSFIN_DB -->|"ReadWrite"| DA_POSFIN_OPERATIONAL
  SYS_BUREAU_GW -->|"ReadWrite"| DA_BUREAU_FILE
  SYS_CREDIT_BUREAU -->|"Read"| DA_BUREAU_FILE
  SYS_LOAN_SVC -->|"ReadWrite"| DA_LOAN_ACCOUNT
  SYS_REMARKET -->|"Read"| DA_LOAN_ACCOUNT
  SYS_COLLECT_API -->|"Read"| DA_LOAN_ACCOUNT
  SYS_BUREAU_GW -->|"Read"| DA_LOAN_ACCOUNT
  SYS_LENDPERF_SEMANTIC -->|"Read"| DA_LOAN_ACCOUNT

  classDef s_business_objects__restricted fill:#8cd8bb,stroke:#059669,color:#0f172a,stroke-width:2.6px;
  classDef s_capabilities__default fill:#ddd6fe,stroke:#6d28d9,color:#0f172a,stroke-width:1.1px;
  classDef s_data_assets__confidential fill:#8addba,stroke:#047857,color:#0f172a,stroke-width:1.9px;
  classDef s_data_assets__restricted fill:#70c9a7,stroke:#047857,color:#0f172a,stroke-width:2.6px;
  classDef s_systems__default fill:#c7d6ff,stroke:#4338ca,color:#0f172a,stroke-width:1.1px;
  class BO_ACCOUNT,BO_LOAN_ACCOUNT s_business_objects__restricted;
  class CAP_LEND s_capabilities__default;
  class DA_LENDPERF_CURATED,DA_POSFIN_OPERATIONAL s_data_assets__confidential;
  class DA_BUREAU_FILE,DA_LENDING_OPERATIONAL,DA_LOAN_ACCOUNT s_data_assets__restricted;
  class SYS_BUREAU_GW,SYS_COLLECT_API,SYS_CREDIT_BUREAU,SYS_LENDING_API,SYS_LENDING_DB,SYS_LENDING_WORKER,SYS_LENDPERF_PIPELINE,SYS_LENDPERF_SEMANTIC,SYS_LOAN_SVC,SYS_POSFIN_API,SYS_POSFIN_DB,SYS_REG_REPORTING,SYS_REMARKET s_systems__default;
  classDef boundary1 fill:#f3f5fb,stroke:#8f9bb5,color:#3b4a6b;
  class grp_Business_Object,grp_Capability,grp_Data_Asset,grp_System boundary1;
```

The same view as the app draws it, written beside the Mermaid by `terrane render`:

![Loan Account — What Manages, Keeps and Uses It](../svg/business-object-context--bo-loan-account.svg)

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

21 entities, 27 relationships. Generated from the model; edit the model, not this file.
