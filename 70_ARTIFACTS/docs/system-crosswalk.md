# Systems by Company Domain

Every system under the company's own domain and subdomain, as the company tracks its estate: the crosswalk from what runs to how the business is cut. A system with no subdomain sits in its domain alone.

```mermaid
%%{init: {'flowchart': {'curve': 'basis'}} }%%
flowchart LR
  %% Systems by Company Domain
  %% Generated from the model by `terrane render`. Do not edit by hand.

  subgraph grp_Card_Operations["Card Operations"]
    direction LR
    SYS_REWARDS_WORKER["Rewards Redemption Async<br/>Worker<br/>[AKS · Event Hubs]"]
    SYS_REWARDS_STORE["Rewards Redemption<br/>Database<br/>[Azure SQL]"]
    SYS_REWARDS_EVENTS["Rewards Redemption Event<br/>Publisher<br/>[Service Bus]"]
    SYS_REWARDS_API["Rewards Redemption Service<br/>[AKS · Rewards Redemption Cache]"]
    SYS_REWARDS_WEB["Rewards Redemption Web<br/>[AKS]"]
  end

  subgraph grp_Collections["Collections"]
    direction LR
    SYS_COLLECT_STORE["Collections Workspace<br/>Datastore<br/>[Azure SQL]"]
    SYS_COLLECT_API["Collections Workspace<br/>Service<br/>[AKS · Collections Workspace Cache]"]
    SYS_COLLECT_WEB["Collections Workspace Web<br/>[AKS]"]
    subgraph grp_Collections__Recovery_Lifecycle["Recovery Lifecycle"]
      direction LR
      SYS_BUREAU_GW["Credit bureau gateway"]
      SYS_DOC["Document management and<br/>archive"]
      SYS_LEGAL_MATTER["Legal matter management<br/>[SaaS]"]
      SYS_DIALER["Outbound contact platform"]
    end
  end

  subgraph grp_Corporate_Services["Corporate Services"]
    direction LR
    subgraph grp_Corporate_Services__Facilities["Facilities"]
      direction LR
      SYS_IWMS["Integrated workplace<br/>management system"]
      SYS_PACS["Physical access control<br/>system"]
    end
  end

  subgraph grp_Cross_Functional_Services["Cross-Functional Services"]
    direction LR
    SYS_CUST360_PIPELINE["Customer 360 Pipeline<br/>[Snowflake Data Cloud +1]"]
    SYS_CUST360_SEMANTIC["Customer 360 Semantic<br/>Layer<br/>[Snowflake Data Cloud]"]
    SYS_IDENTITY_SVC["Customer Identity Service<br/>[AKS]"]
    SYS_IDV_VENDOR["Identity Document<br/>Verification<br/>[Onfido]"]
    SYS_IDV_GATEWAY["Identity Document<br/>Verification Integration<br/>Gateway<br/>[AKS]"]
    SYS_IDV_WEBHOOKS["Identity Document<br/>Verification Webhook<br/>Listener<br/>[AKS]"]
    SYS_SCREENING_VENDOR["NICE Actimize Screening<br/>[NICE Actimize]"]
    SYS_SCREENING_GATEWAY["NICE Actimize Screening<br/>Integration Gateway<br/>[EKS]"]
    subgraph grp_Cross_Functional_Services__Corporate["Corporate"]
      direction LR
      SYS_COMMS["Corporate communications<br/>publishing"]
      SYS_HRIS["Human resources<br/>information system"]
      SYS_LMS["Learning management system"]
    end
    subgraph grp_Cross_Functional_Services__Data_Governance["Data Governance"]
      direction LR
      SYS_BACKUP["Backup and recovery"]
      SYS_DATA_INGEST["Enterprise Data Ingestion<br/>Hub<br/>[Service Bus · Snowflake Data Cloud]"]
      SYS_CATALOG["Governance catalog<br/>[Collibra Data Intelligence]"]
      SYS_MDM["Master data management hub"]
    end
    subgraph grp_Cross_Functional_Services__Finance["Finance"]
      direction LR
      SYS_GL["General ledger"]
      SYS_RECON["Reconciliation platform"]
      SYS_REG_REPORTING["Regulatory Reporting<br/>Engine<br/>[AKS · Snowflake Data Cloud]"]
      SYS_TREASURY["Treasury management"]
    end
    subgraph grp_Cross_Functional_Services__InfoSec["InfoSec"]
      direction LR
      SYS_IAM["Identity and access<br/>management"]
      SYS_KMS["Key and certificate<br/>management"]
      SYS_NETSEC["Network security policy<br/>management"]
      SYS_CONFIG["Patch and hardening<br/>management"]
      SYS_AWARENESS["Security awareness and<br/>phishing simulation"]
      SYS_SIEM["Security Monitoring<br/>[Microsoft Sentinel]"]
      SYS_VULN["Vulnerability management"]
    end
    subgraph grp_Cross_Functional_Services__Partnerships["Partnerships"]
      direction LR
      SYS_CLIENT_PORTAL["Servicing client portal"]
    end
    subgraph grp_Cross_Functional_Services__Risk___Compliance["Risk & Compliance"]
      direction LR
      SYS_CREDIT_BUREAU["Experian Credit Bureau<br/>[Experian]"]
      SYS_AML["Financial crimes platform"]
      SYS_GRC["Governance, risk and<br/>compliance platform"]
      SYS_KYC["Identity verification"]
    end
  end

  subgraph grp_Deposits["Deposits"]
    direction LR
    subgraph grp_Deposits__Brokered_Funding["Brokered Funding"]
      direction LR
      SYS_BROKER_GW["Brokered deposit<br/>settlement gateway"]
    end
    subgraph grp_Deposits__Servicing["Servicing"]
      direction LR
      SYS_DEPOSIT["Deposit platform"]
    end
  end

  subgraph grp_Enterprise_Platform["Enterprise Platform"]
    direction LR
    SYS_IDV_EGRESS["Identity Document<br/>Verification Private<br/>Egress"]
    SYS_SCREENING_FEDERATION["NICE Actimize Screening<br/>Identity Federation"]
    SYS_SCREENING_EGRESS["NICE Actimize Screening<br/>Private Egress"]
    SYS_OBAFF_EGRESS["Open Banking Affordability<br/>Private Egress"]
  end

  subgraph grp_Lending["Lending"]
    direction LR
    SYS_LENDING_WORKER["Installment Lending Async<br/>Worker<br/>[EKS · MSK]"]
    SYS_LENDING_DB["Installment Lending<br/>Database<br/>[RDS]"]
    SYS_LENDING_EDGE["Installment Lending Edge"]
    SYS_LENDING_HUB["Installment Lending<br/>Integration Hub"]
    SYS_LENDING_ALB["Installment Lending Load<br/>Balancer"]
    SYS_LENDING_BUCKET["Installment Lending Object<br/>Store<br/>[S3]"]
    SYS_LENDING_API["Installment Lending<br/>Service<br/>[EKS · Installment Lending Cache]"]
    SYS_LENDING_WEB["Installment Lending Web<br/>[EKS]"]
    SYS_LENDPERF_PIPELINE["Lending Portfolio<br/>Performance Pipeline<br/>[BigQuery · Dataflow +3]"]
    SYS_LENDPERF_SEMANTIC["Lending Portfolio<br/>Performance Semantic Layer<br/>[BigQuery · Looker]"]
    SYS_OBAFF_VENDOR["Open Banking Affordability<br/>[TrueLayer]"]
    SYS_OBAFF_GATEWAY["Open Banking Affordability<br/>Integration Gateway<br/>[GKE]"]
    SYS_OBAFF_WEBHOOKS["Open Banking Affordability<br/>Webhook Listener<br/>[GKE]"]
    SYS_POSFIN_DB["Point-of-Sale Finance<br/>Database<br/>[Cloud SQL]"]
    SYS_POSFIN_EVENTS["Point-of-Sale Finance<br/>Event Publisher<br/>[Pub/Sub]"]
    SYS_POSFIN_API["Point-of-Sale Finance<br/>Service<br/>[GKE · Point-of-Sale Finance Cache]"]
    SYS_POSFIN_WEB["Point-of-Sale Finance Web<br/>[GKE]"]
    subgraph grp_Lending__Collateral["Collateral"]
      direction LR
      SYS_TITLE["Title and lien management<br/>[external]"]
    end
    subgraph grp_Lending__Dealer_Channel["Dealer Channel"]
      direction LR
      SYS_DEALER_PORTAL["Dealer portal<br/>[SaaS]"]
    end
    subgraph grp_Lending__Origination["Origination"]
      direction LR
      SYS_LOS["Indirect loan origination<br/>system"]
    end
    subgraph grp_Lending__Recovery["Recovery"]
      direction LR
      SYS_REMARKET["Repossession and<br/>remarketing management<br/>[external]"]
    end
    subgraph grp_Lending__Servicing["Servicing"]
      direction LR
      SYS_LOAN_SVC["Installment loan servicing<br/>platform"]
    end
  end

  subgraph grp_MarTech["MarTech"]
    direction LR
    subgraph grp_MarTech__Campaigns["Campaigns"]
      direction LR
      SYS_MARKETING["Campaign management"]
      SYS_CREDIT_DATA["Credit data and<br/>decisioning environment<br/>[Snowflake Data Cloud]"]
      SYS_PROSPECT_DATA["Prospect and marketing<br/>data services"]
    end
  end

  subgraph grp_Merchant_Services["Merchant Services"]
    direction LR
    subgraph grp_Merchant_Services__Settlement["Settlement"]
      direction LR
      SYS_MERCH_ACQ["Merchant acquiring<br/>platform<br/>[external]"]
      SYS_MERCH_RISK["Merchant risk monitoring"]
    end
  end

  subgraph grp_Originations["Originations"]
    direction LR
    subgraph grp_Originations__Apply["Apply"]
      direction LR
      SYS_APPFRAUD["Application fraud<br/>screening"]
      SYS_CARD_FULFILL["Card production and<br/>fulfillment<br/>[external]"]
      SYS_ORIG_DECISION["Originations decision<br/>engine"]
      SYS_TOKEN["Tokenization and<br/>credential management"]
    end
    subgraph grp_Originations__Decision["Decision"]
      direction LR
      SYS_MODEL["Model platform"]
    end
  end

  subgraph grp_Servicing["Servicing"]
    direction LR
    SYS_CARDSVC_STORE["Card Servicing Datastore<br/>[Azure SQL]"]
    SYS_CARDSVC_EVENTS["Card Servicing Event<br/>Publisher<br/>[Service Bus]"]
    SYS_CARDSVC_API["Card Servicing Service<br/>[AKS · Card Servicing Cache]"]
    SYS_CARDSVC_WEB["Card Servicing Web<br/>[AKS]"]
    SYS_MOBILE["Cardholder mobile<br/>application"]
    SYS_DISPUTES_GATEWAY["Dispute Management<br/>Platform Integration<br/>Gateway<br/>[AKS]"]
    SYS_IVR["IVR and self-service voice"]
    SYS_MERCHANT_STORE["Merchant Portal Database<br/>[Azure SQL]"]
    SYS_MERCHANT_EVENTS["Merchant Portal Event<br/>Publisher<br/>[Service Bus]"]
    SYS_MERCHANT_API["Merchant Portal Service<br/>[AKS · Merchant Portal Cache]"]
    SYS_MERCHANT_WEB["Merchant Portal Web<br/>[AKS]"]
    SYS_DISPUTES_SAAS["Pega Smart Dispute<br/>[Pegasystems]"]
    subgraph grp_Servicing__Disputes["Disputes"]
      direction LR
      SYS_FRAUD_DETECT["Transaction fraud<br/>detection"]
    end
    subgraph grp_Servicing__Live_Agent_Customer_Service["Live Agent Customer Service"]
      direction LR
      SYS_CONTACT["Contact center platform"]
      SYS_CRM["Dynamics 365 Customer<br/>Service<br/>[Microsoft]"]
    end
    subgraph grp_Servicing__Payments["Payments"]
      direction LR
      SYS_AUTH_SWITCH["Authorization Switch"]
      SYS_CORE_LEDGER["Core Card Ledger"]
      SYS_PAYMENT_GW["Payment capture gateway"]
    end
    subgraph grp_Servicing__Statements["Statements"]
      direction LR
      SYS_REWARDS["Rewards ledger"]
      SYS_STATEMENTS["Statement Generation"]
    end
  end

  subgraph grp_Technology["Technology"]
    direction LR
    subgraph grp_Technology__Core_Platform["Core Platform"]
      direction LR
      SYS_ARCHREPO["Architecture repository<br/>[SaaS]"]
      SYS_CLOUD["Cloud landing zone"]
      SYS_ITSM["IT service management<br/>[SaaS]"]
      SYS_OBSERV["Observability platform<br/>[SaaS]"]
      SYS_SCM["Source control and CI/CD<br/>pipeline<br/>[SaaS]"]
      SYS_TECHCOST["Technology cost management"]
      SYS_TESTMGMT["Test management and<br/>automation<br/>[SaaS]"]
      SYS_WORKTRACK["Work and change tracking<br/>[SaaS]"]
    end
  end

  SYS_ORIG_DECISION --> SYS_CREDIT_DATA
  SYS_ORIG_DECISION --> SYS_APPFRAUD
  SYS_ORIG_DECISION --> SYS_KYC
  SYS_ORIG_DECISION --> SYS_MODEL
  SYS_ORIG_DECISION --> SYS_CORE_LEDGER
  SYS_ORIG_DECISION --> SYS_DOC
  SYS_CORE_LEDGER --> SYS_CARD_FULFILL
  SYS_PAYMENT_GW --> SYS_CORE_LEDGER
  SYS_PAYMENT_GW --> SYS_GL
  SYS_CORE_LEDGER --> SYS_GL
  SYS_CORE_LEDGER --> SYS_RECON
  SYS_GL --> SYS_RECON
  SYS_GL --> SYS_TREASURY
  SYS_AUTH_SWITCH --> SYS_FRAUD_DETECT
  SYS_FRAUD_DETECT --> SYS_MODEL
  SYS_FRAUD_DETECT --> SYS_CRM
  SYS_AUTH_SWITCH --> SYS_TOKEN
  SYS_MOBILE --> SYS_TOKEN
  SYS_MOBILE --> SYS_CARDSVC_API
  SYS_CORE_LEDGER --> SYS_BUREAU_GW
  SYS_BUREAU_GW --> SYS_CREDIT_BUREAU
  SYS_BUREAU_GW --> SYS_CRM
  SYS_COLLECT_API --> SYS_DIALER
  SYS_DIALER --> SYS_COLLECT_API
  SYS_COLLECT_API --> SYS_DOC
  SYS_CORE_LEDGER --> SYS_DOC
  SYS_STATEMENTS --> SYS_DOC
  SYS_CLIENT_PORTAL --> SYS_DOC
  SYS_CORE_LEDGER --> SYS_CLIENT_PORTAL
  SYS_CONTACT --> SYS_CRM
  SYS_IVR --> SYS_CONTACT
  SYS_IVR --> SYS_CARDSVC_API
  SYS_CRM --> SYS_DISPUTES_GATEWAY
  SYS_PROSPECT_DATA --> SYS_MARKETING
  SYS_MARKETING --> SYS_CRM
  SYS_DATA_INGEST --> SYS_MODEL
  SYS_DATA_INGEST --> SYS_CATALOG
  SYS_DATA_INGEST --> SYS_CREDIT_DATA
  SYS_KYC --> SYS_AML
  SYS_CORE_LEDGER --> SYS_AML
  SYS_HRIS --> SYS_IAM
  SYS_IAM --> SYS_SIEM
  SYS_CRM --> SYS_IAM
  SYS_CONTACT --> SYS_IAM
  SYS_OBSERV --> SYS_ITSM
  SYS_SIEM --> SYS_ITSM
  SYS_SCM --> SYS_ITSM
  SYS_SCM --> SYS_TESTMGMT
  SYS_ITSM --> SYS_GRC
  SYS_WORKTRACK --> SYS_GRC
  SYS_ARCHREPO --> SYS_GRC
  SYS_ITSM --> SYS_ARCHREPO
  SYS_DEALER_PORTAL --> SYS_LOS
  SYS_LOS --> SYS_BUREAU_GW
  SYS_LOS --> SYS_KYC
  SYS_LOS --> SYS_APPFRAUD
  SYS_LOS --> SYS_LOAN_SVC
  SYS_LOAN_SVC --> SYS_TITLE
  SYS_PAYMENT_GW --> SYS_LOAN_SVC
  SYS_LOAN_SVC --> SYS_GL
  SYS_LOAN_SVC --> SYS_COLLECT_API
  SYS_LOAN_SVC --> SYS_BUREAU_GW
  SYS_LOAN_SVC --> SYS_REMARKET
  SYS_MERCHANT_API --> SYS_MERCH_ACQ
  SYS_MERCH_ACQ --> SYS_MERCH_RISK
  SYS_MERCH_RISK --> SYS_SCREENING_GATEWAY
  SYS_MERCH_ACQ --> SYS_GL
  SYS_MERCH_ACQ --> SYS_RECON
  SYS_DEPOSIT --> SYS_KYC
  SYS_DEPOSIT --> SYS_SCREENING_GATEWAY
  SYS_BROKER_GW --> SYS_DEPOSIT
  SYS_DEPOSIT --> SYS_GL
  SYS_DEPOSIT --> SYS_TREASURY
  SYS_COLLECT_API --> SYS_LEGAL_MATTER
  SYS_AUTH_SWITCH --> SYS_CORE_LEDGER
  SYS_CARDSVC_API --> SYS_IDENTITY_SVC
  SYS_CARDSVC_API --> SYS_CORE_LEDGER
  SYS_CARDSVC_EVENTS --> SYS_DATA_INGEST
  SYS_COLLECT_API --> SYS_IDENTITY_SVC
  SYS_COLLECT_API --> SYS_CORE_LEDGER
  SYS_CRM --> SYS_CORE_LEDGER
  SYS_CUST360_SEMANTIC --> SYS_REG_REPORTING
  SYS_CORE_LEDGER --> SYS_DATA_INGEST
  SYS_CORE_LEDGER --> SYS_STATEMENTS
  SYS_LENDING_API --> SYS_CORE_LEDGER
  SYS_LENDING_API --> SYS_IDENTITY_SVC
  SYS_LENDING_WORKER --> SYS_DATA_INGEST
  SYS_LENDING_API --> SYS_CREDIT_BUREAU
  SYS_CARDSVC_WEB --> SYS_CARDSVC_API
  SYS_CARDSVC_API --> SYS_CARDSVC_STORE
  SYS_CARDSVC_API --> SYS_CARDSVC_EVENTS
  SYS_COLLECT_WEB --> SYS_COLLECT_API
  SYS_COLLECT_API --> SYS_COLLECT_STORE
  SYS_DATA_INGEST --> SYS_CUST360_PIPELINE
  SYS_CUST360_PIPELINE --> SYS_CUST360_SEMANTIC
  SYS_CORE_LEDGER --> SYS_DISPUTES_GATEWAY
  SYS_DISPUTES_GATEWAY --> SYS_DISPUTES_SAAS
  SYS_DISPUTES_SAAS --> SYS_DATA_INGEST
  SYS_IDENTITY_SVC --> SYS_IDV_GATEWAY
  SYS_IDV_GATEWAY --> SYS_IDV_EGRESS
  SYS_IDV_EGRESS --> SYS_IDV_VENDOR
  SYS_IDV_VENDOR --> SYS_IDV_WEBHOOKS
  SYS_IDV_WEBHOOKS --> SYS_IDENTITY_SVC
  SYS_LENDING_WEB --> SYS_LENDING_API
  SYS_LENDING_EDGE --> SYS_LENDING_ALB
  SYS_LENDING_ALB --> SYS_LENDING_WEB
  SYS_LENDING_API --> SYS_LENDING_WORKER
  SYS_LENDING_API --> SYS_LENDING_DB
  SYS_LENDING_API --> SYS_LENDING_BUCKET
  SYS_CORE_LEDGER --> SYS_LENDING_HUB
  SYS_CREDIT_BUREAU --> SYS_LENDING_HUB
  SYS_CRM --> SYS_LENDING_HUB
  SYS_POSFIN_EVENTS --> SYS_LENDPERF_PIPELINE
  SYS_LENDPERF_PIPELINE --> SYS_LENDPERF_SEMANTIC
  SYS_LENDPERF_SEMANTIC --> SYS_REG_REPORTING
  SYS_MERCHANT_WEB --> SYS_MERCHANT_API
  SYS_MERCHANT_API --> SYS_MERCHANT_STORE
  SYS_MERCHANT_API --> SYS_MERCHANT_EVENTS
  SYS_POSFIN_API --> SYS_OBAFF_GATEWAY
  SYS_OBAFF_GATEWAY --> SYS_OBAFF_EGRESS
  SYS_OBAFF_EGRESS --> SYS_OBAFF_VENDOR
  SYS_OBAFF_VENDOR --> SYS_OBAFF_WEBHOOKS
  SYS_OBAFF_WEBHOOKS --> SYS_POSFIN_API
  SYS_POSFIN_WEB --> SYS_POSFIN_API
  SYS_POSFIN_API --> SYS_POSFIN_DB
  SYS_POSFIN_API --> SYS_POSFIN_EVENTS
  SYS_REWARDS_WEB --> SYS_REWARDS_API
  SYS_REWARDS_API --> SYS_REWARDS_STORE
  SYS_REWARDS_API --> SYS_REWARDS_EVENTS
  SYS_REWARDS_API --> SYS_REWARDS_WORKER
  SYS_REWARDS_WORKER --> SYS_CORE_LEDGER
  SYS_AUTH_SWITCH --> SYS_SCREENING_GATEWAY
  SYS_SCREENING_FEDERATION --> SYS_SCREENING_VENDOR
  SYS_SCREENING_VENDOR --> SYS_SIEM
  SYS_SCREENING_GATEWAY --> SYS_SCREENING_EGRESS
  SYS_SCREENING_EGRESS --> SYS_SCREENING_VENDOR
  SYS_SCREENING_VENDOR --> SYS_DATA_INGEST

  classDef s_systems__active fill:#c7d6ff,stroke:#4338ca,color:#0f172a,stroke-width:1.4px;
  classDef s_systems__planned fill:#c7d6ff,stroke:#4338ca,color:#0f172a,stroke-width:1.4px,stroke-dasharray:6 3;
  classDef s_systems__proposed fill:#c7d6ff,stroke:#4338ca,color:#0f172a,stroke-width:1.4px,stroke-dasharray:2 3;
  class SYS_AUTH_SWITCH,SYS_CARDSVC_API,SYS_CARDSVC_EVENTS,SYS_CARDSVC_STORE,SYS_CARDSVC_WEB,SYS_COLLECT_API,SYS_COLLECT_STORE,SYS_COLLECT_WEB,SYS_CORE_LEDGER,SYS_CREDIT_BUREAU,SYS_CRM,SYS_CUST360_PIPELINE,SYS_CUST360_SEMANTIC,SYS_DATA_INGEST,SYS_DISPUTES_GATEWAY,SYS_DISPUTES_SAAS,SYS_IDENTITY_SVC,SYS_SIEM,SYS_STATEMENTS s_systems__active;
  class SYS_IDV_EGRESS,SYS_IDV_GATEWAY,SYS_IDV_VENDOR,SYS_IDV_WEBHOOKS,SYS_LENDING_ALB,SYS_LENDING_API,SYS_LENDING_BUCKET,SYS_LENDING_DB,SYS_LENDING_EDGE,SYS_LENDING_HUB,SYS_LENDING_WEB,SYS_LENDING_WORKER,SYS_LENDPERF_PIPELINE,SYS_LENDPERF_SEMANTIC,SYS_MERCHANT_API,SYS_MERCHANT_EVENTS,SYS_MERCHANT_STORE,SYS_MERCHANT_WEB,SYS_OBAFF_EGRESS,SYS_OBAFF_GATEWAY,SYS_OBAFF_VENDOR,SYS_OBAFF_WEBHOOKS,SYS_POSFIN_API,SYS_POSFIN_DB,SYS_POSFIN_EVENTS,SYS_POSFIN_WEB,SYS_REG_REPORTING,SYS_REWARDS_API,SYS_REWARDS_EVENTS,SYS_REWARDS_STORE,SYS_REWARDS_WEB,SYS_REWARDS_WORKER,SYS_SCREENING_EGRESS,SYS_SCREENING_FEDERATION,SYS_SCREENING_GATEWAY,SYS_SCREENING_VENDOR s_systems__planned;
  class SYS_AML,SYS_APPFRAUD,SYS_ARCHREPO,SYS_AWARENESS,SYS_BACKUP,SYS_BROKER_GW,SYS_BUREAU_GW,SYS_CARD_FULFILL,SYS_CATALOG,SYS_CLIENT_PORTAL,SYS_CLOUD,SYS_COMMS,SYS_CONFIG,SYS_CONTACT,SYS_CREDIT_DATA,SYS_DEALER_PORTAL,SYS_DEPOSIT,SYS_DIALER,SYS_DOC,SYS_FRAUD_DETECT,SYS_GL,SYS_GRC,SYS_HRIS,SYS_IAM,SYS_ITSM,SYS_IVR,SYS_IWMS,SYS_KMS,SYS_KYC,SYS_LEGAL_MATTER,SYS_LMS,SYS_LOAN_SVC,SYS_LOS,SYS_MARKETING,SYS_MDM,SYS_MERCH_ACQ,SYS_MERCH_RISK,SYS_MOBILE,SYS_MODEL,SYS_NETSEC,SYS_OBSERV,SYS_ORIG_DECISION,SYS_PACS,SYS_PAYMENT_GW,SYS_PROSPECT_DATA,SYS_RECON,SYS_REMARKET,SYS_REWARDS,SYS_SCM,SYS_TECHCOST,SYS_TESTMGMT,SYS_TITLE,SYS_TOKEN,SYS_TREASURY,SYS_VULN,SYS_WORKTRACK s_systems__proposed;
  classDef boundary1 fill:#e7ebf6,stroke:#8f9bb5,color:#3b4a6b;
  class grp_Collections__Recovery_Lifecycle,grp_Corporate_Services__Facilities,grp_Cross_Functional_Services__Corporate,grp_Cross_Functional_Services__Data_Governance,grp_Cross_Functional_Services__Finance,grp_Cross_Functional_Services__InfoSec,grp_Cross_Functional_Services__Partnerships,grp_Cross_Functional_Services__Risk___Compliance,grp_Deposits__Brokered_Funding,grp_Deposits__Servicing,grp_Lending__Collateral,grp_Lending__Dealer_Channel,grp_Lending__Origination,grp_Lending__Recovery,grp_Lending__Servicing,grp_MarTech__Campaigns,grp_Merchant_Services__Settlement,grp_Originations__Apply,grp_Originations__Decision,grp_Servicing__Disputes,grp_Servicing__Live_Agent_Customer_Service,grp_Servicing__Payments,grp_Servicing__Statements,grp_Technology__Core_Platform boundary1;
  classDef boundary2 fill:#f3f5fb,stroke:#8f9bb5,color:#3b4a6b;
  class grp_Card_Operations,grp_Collections,grp_Corporate_Services,grp_Cross_Functional_Services,grp_Deposits,grp_Enterprise_Platform,grp_Lending,grp_MarTech,grp_Merchant_Services,grp_Originations,grp_Servicing,grp_Technology boundary2;
```

The same view as the app draws it, written beside the Mermaid by `terrane render`:

![Systems by Company Domain](../svg/system-crosswalk.svg)

**status** is drawn as the border style: solid for Active, dashed for Planned, dotted for Proposed, and faded for Deprecated and Retired.

## Flows across this diagram

Each flow is a recorded sequence of interfaces. The steps drawn on this diagram are numbered; a step whose interface is not on it is marked.

**Installment Loan Application**: An applicant applies for point-of-sale credit. Bureau search, affordability and a decision, with referral to an underwriter when the automated decision declines to take it.

1. Installment Lending Edge → Installment Lending Load Balancer (HTTPS)
2. Installment Lending Load Balancer → Installment Lending Web (HTTPS)
3. Installment Lending Web → Installment Lending Service (HTTPS)
4. Installment Lending Service → Customer Identity Service (HTTPS)
5. Installment Lending Service → Experian Credit Bureau (HTTPS)
6. Installment Lending Service → Installment Lending Database (PostgreSQL)
7. Installment Lending Service → Core Card Ledger (MQ)
8. Installment Lending Service → Installment Lending Async Worker (Kafka)

**Card Authorization**: A card presented at a merchant, authorized or declined inside the scheme timeout. The tightest latency budget in the estate, and the reason the screening call has a circuit breaker rather than a retry.

1. Authorization Switch → NICE Actimize Screening Integration Gateway (HTTPS)
2. NICE Actimize Screening Integration Gateway → NICE Actimize Screening Private Egress (HTTPS)
3. NICE Actimize Screening Private Egress → NICE Actimize Screening (PrivateLink)
4. Authorization Switch → Core Card Ledger (MQ)

**Dispute and Chargeback**: A cardholder disputes a transaction. Raised in the contact center, handled in the vendor platform, settled back through the ledger.

1. Dynamics 365 Customer Service → Core Card Ledger (HTTPS)
2. Core Card Ledger → Dispute Management Platform Integration Gateway (HTTPS)
3. Dispute Management Platform Integration Gateway → Pega Smart Dispute (HTTPS)
4. Pega Smart Dispute → Enterprise Data Ingestion Hub (SFTP)

**Regulatory Return**: The monthly supervisory return. Entirely batch, and the only flow whose deadline is external and non-negotiable.

1. Core Card Ledger → Enterprise Data Ingestion Hub (FileTransfer)
2. Enterprise Data Ingestion Hub → Customer 360 Pipeline (Snowpipe)
3. Customer 360 Pipeline → Customer 360 Semantic Layer (SQL)
4. Customer 360 Semantic Layer → Regulatory Reporting Engine (SQL)

111 entities, 137 relationships. Generated from the model; edit the model, not this file.
