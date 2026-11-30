# Systems of Record

Each data asset and the one system that masters it. An asset with no line has no system of record, which is a finding about the estate, not a gap in the drawing. Who else reads or writes it is the table and the per-asset view.

```mermaid
%%{init: {'flowchart': {'curve': 'basis'}} }%%
flowchart LR
  %% Systems of Record
  %% Generated from the model by `terrane render`. Do not edit by hand.

  subgraph grp_Data_Asset["Data Asset"]
    direction LR
    DA_AUTH_LOG[("Authorization log")]
    DA_CAMPAIGN[("Campaign plan and response<br/>history")]
    DA_CARD_ACCOUNT[("Card account master")]
    DA_CARDSVC_OPERATIONAL[("Card Servicing operational<br/>data")]
    DA_TRANSACTION[("Card transaction history")]
    DA_COLLATERAL[("Collateral, title and lien<br/>record")]
    DA_COLLECT_ACT[("Collections activity<br/>record")]
    DA_COLLECT_OPERATIONAL[("Collections Workspace<br/>operational data")]
    DA_COMPLAINT_REGISTER[("Complaint register")]
    DA_CMDB[("Configuration management<br/>database")]
    DA_CONTRACT_REPOSITORY[("Contract and agreement<br/>repository")]
    DA_STRATEGY_PLAN[("Corporate strategy and<br/>plan register")]
    DA_APPLICATION[("Credit application record")]
    DA_BUREAU_FILE[("Credit bureau furnishing<br/>file")]
    DA_CUST360_CURATED[("Customer 360 curated<br/>dataset")]
    DA_CORRESPONDENCE_ARCHIVE[("Customer correspondence<br/>archive")]
    DA_CREDIT_PROFILE[("Customer credit profile")]
    DA_CUSTOMER_CONSENT[("Customer privacy choice<br/>record")]
    DA_CUSTOMER_PROFILE[("Customer profile")]
    DA_DEALER[("Dealer master and<br/>agreement")]
    DA_DEPOSIT_ACCOUNT[("Deposit account and CD<br/>record")]
    DA_DISPUTE_CASE[("Dispute case file")]
    DA_DISPUTES_VENDOR_FEED[("Dispute Management<br/>Platform vendor feed")]
    DA_EMPLOYEE_MASTER[("Employee master record")]
    DA_RISK_REGISTER[("Enterprise risk and<br/>control register")]
    DA_FIRM_OFFER[("Firm offer register")]
    DA_FRAUD_CASE[("Fraud case file")]
    DA_GL[("General ledger entries")]
    DA_INCIDENT_REGISTER[("Incident and problem<br/>register")]
    DA_LENDING_OPERATIONAL[("Installment Lending<br/>operational data")]
    DA_LOAN_ACCOUNT[("Installment loan account")]
    DA_LEGAL_MATTER[("Legal matter file")]
    DA_LENDPERF_CURATED[("Lending Portfolio<br/>Performance curated<br/>dataset")]
    DA_MERCHANT[("Merchant master and<br/>underwriting file")]
    DA_MERCHANT_OPERATIONAL[("Merchant Portal<br/>operational data")]
    DA_MERCH_SETTLE[("Merchant settlement and<br/>reserve ledger")]
    DA_MODEL_FEAT[("Model feature store")]
    DA_SCREENING_OUTCOMES[("NICE Actimize Screening<br/>outcomes")]
    DA_PARTNER_PROGRAM[("Partner program terms and<br/>economics")]
    DA_PARTY_MASTER[("Party master record")]
    DA_PAYMENT_INSTR[("Payment instructions")]
    DA_POSFIN_OPERATIONAL[("Point-of-Sale Finance<br/>operational data")]
    DA_PRODUCT_CATALOG[("Product catalog")]
    DA_PROSPECT[("Prospect marketing list")]
    DA_RECORDS_ARCHIVE[("Records retention schedule<br/>and document archive")]
    DA_REFERENCE_DATA[("Reference data code sets")]
    DA_REGULATORY_FILINGS[("Regulatory filing register")]
    DA_OBLIGATION_REGISTER[("Regulatory obligation<br/>inventory")]
    DA_REWARDS_OPERATIONAL[("Rewards Redemption<br/>operational data")]
    DA_SECURITY_EVENT_LOG[("Security event and<br/>incident log")]
    DA_CLIENT_SERV[("Servicing client program<br/>data")]
    DA_SITE_LEASE[("Site and lease portfolio")]
    DA_STATEMENTS[("Statement archive")]
    DA_SAR_FILINGS[("Suspicious activity report<br/>filings")]
    DA_VENDOR_INVENTORY[("Third-party vendor<br/>inventory")]
    DA_TRAINING_RECORD[("Training and certification<br/>record")]
    DA_ACCESS_ENTITLEMENT[("Workforce identity and<br/>entitlement record")]
  end

  subgraph grp_System["System"]
    direction LR
    SYS_ARCHREPO["Architecture repository<br/>[SaaS]"]
    SYS_AUTH_SWITCH["Authorization Switch"]
    SYS_MARKETING["Campaign management"]
    SYS_CARDSVC_STORE["Card Servicing Datastore<br/>[Azure SQL]"]
    SYS_COLLECT_STORE["Collections Workspace<br/>Datastore<br/>[Azure SQL]"]
    SYS_COLLECT_API["Collections Workspace<br/>Service<br/>[AKS · Collections Workspace Cache]"]
    SYS_CORE_LEDGER["Core Card Ledger"]
    SYS_BUREAU_GW["Credit bureau gateway"]
    SYS_CREDIT_DATA["Credit data and<br/>decisioning environment<br/>[Snowflake Data Cloud]"]
    SYS_CUST360_PIPELINE["Customer 360 Pipeline<br/>[Snowflake Data Cloud +1]"]
    SYS_DEALER_PORTAL["Dealer portal<br/>[SaaS]"]
    SYS_DEPOSIT["Deposit platform"]
    SYS_DOC["Document management and<br/>archive"]
    SYS_CRM["Dynamics 365 Customer<br/>Service<br/>[Microsoft]"]
    SYS_AML["Financial crimes platform"]
    SYS_GL["General ledger"]
    SYS_GRC["Governance, risk and<br/>compliance platform"]
    SYS_HRIS["Human resources<br/>information system"]
    SYS_IAM["Identity and access<br/>management"]
    SYS_LENDING_DB["Installment Lending<br/>Database<br/>[RDS]"]
    SYS_LOAN_SVC["Installment loan servicing<br/>platform"]
    SYS_IWMS["Integrated workplace<br/>management system"]
    SYS_ITSM["IT service management<br/>[SaaS]"]
    SYS_LMS["Learning management system"]
    SYS_LEGAL_MATTER["Legal matter management<br/>[SaaS]"]
    SYS_LENDPERF_PIPELINE["Lending Portfolio<br/>Performance Pipeline<br/>[BigQuery · Dataflow +3]"]
    SYS_MDM["Master data management hub"]
    SYS_MERCH_ACQ["Merchant acquiring<br/>platform<br/>[external]"]
    SYS_MERCHANT_STORE["Merchant Portal Database<br/>[Azure SQL]"]
    SYS_MODEL["Model platform"]
    SYS_SCREENING_VENDOR["NICE Actimize Screening<br/>[NICE Actimize]"]
    SYS_ORIG_DECISION["Originations decision<br/>engine"]
    SYS_PAYMENT_GW["Payment capture gateway"]
    SYS_DISPUTES_SAAS["Pega Smart Dispute<br/>[Pegasystems]"]
    SYS_POSFIN_DB["Point-of-Sale Finance<br/>Database<br/>[Cloud SQL]"]
    SYS_PROSPECT_DATA["Prospect and marketing<br/>data services"]
    SYS_REWARDS_STORE["Rewards Redemption<br/>Database<br/>[Azure SQL]"]
    SYS_SIEM["Security Monitoring<br/>[Microsoft Sentinel]"]
    SYS_CLIENT_PORTAL["Servicing client portal"]
    SYS_STATEMENTS["Statement Generation"]
    SYS_TITLE["Title and lien management<br/>[external]"]
  end

  SYS_IAM -.->|"masters"| DA_ACCESS_ENTITLEMENT
  SYS_MARKETING -.->|"masters"| DA_CAMPAIGN
  SYS_CORE_LEDGER -.->|"masters"| DA_CARD_ACCOUNT
  SYS_ITSM -.->|"masters"| DA_CMDB
  SYS_CRM -.->|"masters"| DA_COMPLAINT_REGISTER
  SYS_DOC -.->|"masters"| DA_CONTRACT_REPOSITORY
  SYS_DOC -.->|"masters"| DA_CORRESPONDENCE_ARCHIVE
  SYS_CREDIT_DATA -.->|"masters"| DA_CREDIT_PROFILE
  SYS_CRM -.->|"masters"| DA_CUSTOMER_CONSENT
  SYS_CRM -.->|"masters"| DA_CUSTOMER_PROFILE
  SYS_HRIS -.->|"masters"| DA_EMPLOYEE_MASTER
  SYS_CREDIT_DATA -.->|"masters"| DA_FIRM_OFFER
  SYS_DISPUTES_SAAS -.->|"masters"| DA_FRAUD_CASE
  SYS_ITSM -.->|"masters"| DA_INCIDENT_REGISTER
  SYS_LEGAL_MATTER -.->|"masters"| DA_LEGAL_MATTER
  SYS_GRC -.->|"masters"| DA_OBLIGATION_REGISTER
  SYS_MDM -.->|"masters"| DA_PARTY_MASTER
  SYS_MDM -.->|"masters"| DA_PRODUCT_CATALOG
  SYS_DOC -.->|"masters"| DA_RECORDS_ARCHIVE
  SYS_MDM -.->|"masters"| DA_REFERENCE_DATA
  SYS_GRC -.->|"masters"| DA_RISK_REGISTER
  SYS_AML -.->|"masters"| DA_SAR_FILINGS
  SYS_SIEM -.->|"masters"| DA_SECURITY_EVENT_LOG
  SYS_IWMS -.->|"masters"| DA_SITE_LEASE
  SYS_ARCHREPO -.->|"masters"| DA_STRATEGY_PLAN
  SYS_LMS -.->|"masters"| DA_TRAINING_RECORD
  SYS_AUTH_SWITCH -.->|"masters"| DA_TRANSACTION
  SYS_GRC -.->|"masters"| DA_VENDOR_INVENTORY
  SYS_ORIG_DECISION -.->|"masters"| DA_APPLICATION
  SYS_AUTH_SWITCH -.->|"masters"| DA_AUTH_LOG
  SYS_BUREAU_GW -.->|"masters"| DA_BUREAU_FILE
  SYS_CLIENT_PORTAL -.->|"masters"| DA_CLIENT_SERV
  SYS_TITLE -.->|"masters"| DA_COLLATERAL
  SYS_COLLECT_API -.->|"masters"| DA_COLLECT_ACT
  SYS_DEALER_PORTAL -.->|"masters"| DA_DEALER
  SYS_DEPOSIT -.->|"masters"| DA_DEPOSIT_ACCOUNT
  SYS_DISPUTES_SAAS -.->|"masters"| DA_DISPUTE_CASE
  SYS_GL -.->|"masters"| DA_GL
  SYS_LOAN_SVC -.->|"masters"| DA_LOAN_ACCOUNT
  SYS_MERCH_ACQ -.->|"masters"| DA_MERCH_SETTLE
  SYS_MERCH_ACQ -.->|"masters"| DA_MERCHANT
  SYS_MODEL -.->|"masters"| DA_MODEL_FEAT
  SYS_PAYMENT_GW -.->|"masters"| DA_PAYMENT_INSTR
  SYS_PROSPECT_DATA -.->|"masters"| DA_PROSPECT
  SYS_STATEMENTS -.->|"masters"| DA_STATEMENTS
  SYS_CARDSVC_STORE -.->|"masters"| DA_CARDSVC_OPERATIONAL
  SYS_COLLECT_STORE -.->|"masters"| DA_COLLECT_OPERATIONAL
  SYS_CUST360_PIPELINE -.->|"masters"| DA_CUST360_CURATED
  SYS_DISPUTES_SAAS -.->|"masters"| DA_DISPUTES_VENDOR_FEED
  SYS_LENDING_DB -.->|"masters"| DA_LENDING_OPERATIONAL
  SYS_LENDPERF_PIPELINE -.->|"masters"| DA_LENDPERF_CURATED
  SYS_MERCHANT_STORE -.->|"masters"| DA_MERCHANT_OPERATIONAL
  SYS_POSFIN_DB -.->|"masters"| DA_POSFIN_OPERATIONAL
  SYS_REWARDS_STORE -.->|"masters"| DA_REWARDS_OPERATIONAL
  SYS_SCREENING_VENDOR -.->|"masters"| DA_SCREENING_OUTCOMES

  classDef s_data_assets__confidential fill:#95e5c2,stroke:#047857,color:#0f172a,stroke-width:1.9px;
  classDef s_data_assets__internal fill:#b9f5d9,stroke:#047857,color:#0f172a,stroke-width:1.1px;
  classDef s_data_assets__restricted fill:#70c9a7,stroke:#047857,color:#0f172a,stroke-width:2.6px;
  classDef s_systems__default fill:#c7d6ff,stroke:#4338ca,color:#0f172a,stroke-width:1.1px;
  class DA_ACCESS_ENTITLEMENT,DA_CAMPAIGN,DA_CLIENT_SERV,DA_COLLATERAL,DA_COLLECT_ACT,DA_COMPLAINT_REGISTER,DA_CONTRACT_REPOSITORY,DA_CORRESPONDENCE_ARCHIVE,DA_DEALER,DA_DISPUTE_CASE,DA_INCIDENT_REGISTER,DA_LENDPERF_CURATED,DA_MERCH_SETTLE,DA_MERCHANT,DA_MERCHANT_OPERATIONAL,DA_MODEL_FEAT,DA_OBLIGATION_REGISTER,DA_PARTNER_PROGRAM,DA_POSFIN_OPERATIONAL,DA_PROSPECT,DA_REGULATORY_FILINGS,DA_REWARDS_OPERATIONAL,DA_RISK_REGISTER,DA_STATEMENTS,DA_STRATEGY_PLAN,DA_TRAINING_RECORD,DA_VENDOR_INVENTORY s_data_assets__confidential;
  class DA_CMDB,DA_GL,DA_PRODUCT_CATALOG,DA_REFERENCE_DATA,DA_SITE_LEASE s_data_assets__internal;
  class DA_APPLICATION,DA_AUTH_LOG,DA_BUREAU_FILE,DA_CARD_ACCOUNT,DA_CARDSVC_OPERATIONAL,DA_COLLECT_OPERATIONAL,DA_CREDIT_PROFILE,DA_CUST360_CURATED,DA_CUSTOMER_CONSENT,DA_CUSTOMER_PROFILE,DA_DEPOSIT_ACCOUNT,DA_DISPUTES_VENDOR_FEED,DA_EMPLOYEE_MASTER,DA_FIRM_OFFER,DA_FRAUD_CASE,DA_LEGAL_MATTER,DA_LENDING_OPERATIONAL,DA_LOAN_ACCOUNT,DA_PARTY_MASTER,DA_PAYMENT_INSTR,DA_RECORDS_ARCHIVE,DA_SAR_FILINGS,DA_SCREENING_OUTCOMES,DA_SECURITY_EVENT_LOG,DA_TRANSACTION s_data_assets__restricted;
  class SYS_AML,SYS_ARCHREPO,SYS_AUTH_SWITCH,SYS_BUREAU_GW,SYS_CARDSVC_STORE,SYS_CLIENT_PORTAL,SYS_COLLECT_API,SYS_COLLECT_STORE,SYS_CORE_LEDGER,SYS_CREDIT_DATA,SYS_CRM,SYS_CUST360_PIPELINE,SYS_DEALER_PORTAL,SYS_DEPOSIT,SYS_DISPUTES_SAAS,SYS_DOC,SYS_GL,SYS_GRC,SYS_HRIS,SYS_IAM,SYS_ITSM,SYS_IWMS,SYS_LEGAL_MATTER,SYS_LENDING_DB,SYS_LENDPERF_PIPELINE,SYS_LMS,SYS_LOAN_SVC,SYS_MARKETING,SYS_MDM,SYS_MERCH_ACQ,SYS_MERCHANT_STORE,SYS_MODEL,SYS_ORIG_DECISION,SYS_PAYMENT_GW,SYS_POSFIN_DB,SYS_PROSPECT_DATA,SYS_REWARDS_STORE,SYS_SCREENING_VENDOR,SYS_SIEM,SYS_STATEMENTS,SYS_TITLE s_systems__default;
  classDef boundary1 fill:#f3f5fb,stroke:#8f9bb5,color:#3b4a6b;
  class grp_Data_Asset,grp_System boundary1;
```

The same view as the app draws it, written beside the Mermaid by `terrane render`:

![Systems of Record](../svg/data-dissemination.svg)

**Hue is the entity type.**

| | Entity type |
|---|---|
| `#047857` | data assets |
| `#4338ca` | systems |

**classification** is drawn as border weight and tint, strongest first.

| Border | Value |
|---|---|
| 2.6px | Restricted |
| 1.9px | Confidential |
| 1.1px | Internal |
| 1.1px | default |

98 entities, 55 relationships. Generated from the model; edit the model, not this file.

> 98 entities on an architecture diagram. Past about 40 this has become a landscape: narrow the scope, or mark it `kind: map`.
