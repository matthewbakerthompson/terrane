# Data Landscape

Every data asset, grouped by business domain and shaded by classification. A domain with no data recorded is a gap in the model, not in the business, and the assets with no domain are the ones nobody has placed yet.

```mermaid
%%{init: {'flowchart': {'curve': 'basis'}} }%%
flowchart TB
  %% Data Landscape
  %% Generated from the model by `terrane render`. Do not edit by hand.

  subgraph grp_Card_Issuing["Card Issuing"]
    direction LR
    DA_CARD_ACCOUNT[("Card account master")]
  end

  subgraph grp_Card_Operations["Card Operations"]
    direction LR
    DA_REWARDS_OPERATIONAL[("Rewards Redemption<br/>operational data")]
  end

  subgraph grp_Collections["Collections"]
    direction LR
    DA_COLLECT_OPERATIONAL[("Collections Workspace<br/>operational data")]
    DA_LEGAL_MATTER[("Legal matter file")]
  end

  subgraph grp_Cross_Functional_Services["Cross-Functional Services"]
    direction LR
    DA_CUST360_CURATED[("Customer 360 curated<br/>dataset")]
    DA_SCREENING_OUTCOMES[("NICE Actimize Screening<br/>outcomes")]
  end

  subgraph grp_Data_and_Analytics["Data and Analytics"]
    direction LR
    DA_CREDIT_PROFILE[("Customer credit profile")]
    DA_FIRM_OFFER[("Firm offer register")]
    DA_PARTY_MASTER[("Party master record")]
    DA_PRODUCT_CATALOG[("Product catalog")]
    DA_REFERENCE_DATA[("Reference data code sets")]
  end

  subgraph grp_Enterprise_Platform["Enterprise Platform"]
    direction LR
    DA_CMDB[("Configuration management<br/>database")]
    DA_CONTRACT_REPOSITORY[("Contract and agreement<br/>repository")]
    DA_STRATEGY_PLAN[("Corporate strategy and<br/>plan register")]
    DA_CORRESPONDENCE_ARCHIVE[("Customer correspondence<br/>archive")]
    DA_EMPLOYEE_MASTER[("Employee master record")]
    DA_INCIDENT_REGISTER[("Incident and problem<br/>register")]
    DA_RECORDS_ARCHIVE[("Records retention schedule<br/>and document archive")]
    DA_SECURITY_EVENT_LOG[("Security event and<br/>incident log")]
    DA_SITE_LEASE[("Site and lease portfolio")]
    DA_TRAINING_RECORD[("Training and certification<br/>record")]
    DA_ACCESS_ENTITLEMENT[("Workforce identity and<br/>entitlement record")]
  end

  subgraph grp_Lending["Lending"]
    direction LR
    DA_LENDING_OPERATIONAL[("Installment Lending<br/>operational data")]
    DA_LENDPERF_CURATED[("Lending Portfolio<br/>Performance curated<br/>dataset")]
    DA_POSFIN_OPERATIONAL[("Point-of-Sale Finance<br/>operational data")]
  end

  subgraph grp_Marketing["Marketing"]
    direction LR
    DA_CAMPAIGN[("Campaign plan and response<br/>history")]
  end

  subgraph grp_Payments["Payments"]
    direction LR
    DA_TRANSACTION[("Card transaction history")]
  end

  subgraph grp_Risk_and_Compliance["Risk and Compliance"]
    direction LR
    DA_RISK_REGISTER[("Enterprise risk and<br/>control register")]
    DA_OBLIGATION_REGISTER[("Regulatory obligation<br/>inventory")]
    DA_SAR_FILINGS[("Suspicious activity report<br/>filings")]
    DA_VENDOR_INVENTORY[("Third-party vendor<br/>inventory")]
  end

  subgraph grp_Servicing["Servicing"]
    direction LR
    DA_CARDSVC_OPERATIONAL[("Card Servicing operational<br/>data")]
    DA_COMPLAINT_REGISTER[("Complaint register")]
    DA_CUSTOMER_CONSENT[("Customer privacy choice<br/>record")]
    DA_CUSTOMER_PROFILE[("Customer profile")]
    DA_DISPUTES_VENDOR_FEED[("Dispute Management<br/>Platform vendor feed")]
    DA_FRAUD_CASE[("Fraud case file")]
    DA_MERCHANT_OPERATIONAL[("Merchant Portal<br/>operational data")]
  end

  DA_AUTH_LOG[("Authorization log")]
  DA_COLLATERAL[("Collateral, title and lien<br/>record")]
  DA_COLLECT_ACT[("Collections activity<br/>record")]
  DA_APPLICATION[("Credit application record")]
  DA_BUREAU_FILE[("Credit bureau furnishing<br/>file")]
  DA_DEALER[("Dealer master and<br/>agreement")]
  DA_DEPOSIT_ACCOUNT[("Deposit account and CD<br/>record")]
  DA_DISPUTE_CASE[("Dispute case file")]
  DA_GL[("General ledger entries")]
  DA_LOAN_ACCOUNT[("Installment loan account")]
  DA_MERCHANT[("Merchant master and<br/>underwriting file")]
  DA_MERCH_SETTLE[("Merchant settlement and<br/>reserve ledger")]
  DA_MODEL_FEAT[("Model feature store")]
  DA_PARTNER_PROGRAM[("Partner program terms and<br/>economics")]
  DA_PAYMENT_INSTR[("Payment instructions")]
  DA_PROSPECT[("Prospect marketing list")]
  DA_REGULATORY_FILINGS[("Regulatory filing register")]
  DA_CLIENT_SERV[("Servicing client program<br/>data")]
  DA_STATEMENTS[("Statement archive")]


  classDef s_data_assets__confidential fill:#95e5c2,stroke:#047857,color:#0f172a,stroke-width:1.9px;
  classDef s_data_assets__internal fill:#b9f5d9,stroke:#047857,color:#0f172a,stroke-width:1.1px;
  classDef s_data_assets__restricted fill:#70c9a7,stroke:#047857,color:#0f172a,stroke-width:2.6px;
  class DA_ACCESS_ENTITLEMENT,DA_CAMPAIGN,DA_CLIENT_SERV,DA_COLLATERAL,DA_COLLECT_ACT,DA_COMPLAINT_REGISTER,DA_CONTRACT_REPOSITORY,DA_CORRESPONDENCE_ARCHIVE,DA_DEALER,DA_DISPUTE_CASE,DA_INCIDENT_REGISTER,DA_LENDPERF_CURATED,DA_MERCH_SETTLE,DA_MERCHANT,DA_MERCHANT_OPERATIONAL,DA_MODEL_FEAT,DA_OBLIGATION_REGISTER,DA_PARTNER_PROGRAM,DA_POSFIN_OPERATIONAL,DA_PROSPECT,DA_REGULATORY_FILINGS,DA_REWARDS_OPERATIONAL,DA_RISK_REGISTER,DA_STATEMENTS,DA_STRATEGY_PLAN,DA_TRAINING_RECORD,DA_VENDOR_INVENTORY s_data_assets__confidential;
  class DA_CMDB,DA_GL,DA_PRODUCT_CATALOG,DA_REFERENCE_DATA,DA_SITE_LEASE s_data_assets__internal;
  class DA_APPLICATION,DA_AUTH_LOG,DA_BUREAU_FILE,DA_CARD_ACCOUNT,DA_CARDSVC_OPERATIONAL,DA_COLLECT_OPERATIONAL,DA_CREDIT_PROFILE,DA_CUST360_CURATED,DA_CUSTOMER_CONSENT,DA_CUSTOMER_PROFILE,DA_DEPOSIT_ACCOUNT,DA_DISPUTES_VENDOR_FEED,DA_EMPLOYEE_MASTER,DA_FIRM_OFFER,DA_FRAUD_CASE,DA_LEGAL_MATTER,DA_LENDING_OPERATIONAL,DA_LOAN_ACCOUNT,DA_PARTY_MASTER,DA_PAYMENT_INSTR,DA_RECORDS_ARCHIVE,DA_SAR_FILINGS,DA_SCREENING_OUTCOMES,DA_SECURITY_EVENT_LOG,DA_TRANSACTION s_data_assets__restricted;
  classDef boundary1 fill:#f3f5fb,stroke:#8f9bb5,color:#3b4a6b;
  class grp_Card_Issuing,grp_Card_Operations,grp_Collections,grp_Cross_Functional_Services,grp_Data_and_Analytics,grp_Enterprise_Platform,grp_Lending,grp_Marketing,grp_Payments,grp_Risk_and_Compliance,grp_Servicing boundary1;
```

The same view as the app draws it, written beside the Mermaid by `terrane render`:

![Data Landscape](../svg/data-landscape.svg)

**classification** is drawn as border weight and tint, strongest first.

| Border | Value |
|---|---|
| 2.6px | Restricted |
| 1.9px | Confidential |
| 1.1px | Internal |

57 entities, 0 relationships. Generated from the model; edit the model, not this file.

> No edges connected the selected entities.
