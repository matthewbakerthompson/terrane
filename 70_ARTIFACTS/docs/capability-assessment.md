# Importance Against Maturity

Each capability on two axes kept apart: its strategic importance down the side, its maturity across, low for a rating of 0 to 2 and high for 3 to 5. Each cell says the guidance for what sits in it: Invest or Protect for what the business competes on, Remediate or Sustain for what it must do well, Buy or outsource or Rationalize for what must simply work. A capability sits below the cells until its owner rates its maturity.

```mermaid
%%{init: {'flowchart': {'curve': 'basis'}} }%%
flowchart TB
  %% Importance Against Maturity
  %% Generated from the model by `terrane render`. Do not edit by hand.

  subgraph grp_Differentiating["Differentiating"]
    direction LR
    CAP_DATA_06{{"AI/ML Model Operations"}}
    CAP_ORIG_03{{"Application Fraud<br/>Screening"}}
    CAP_ORIG_04{{"Application Underwriting"}}
    CAP_CRED_06{{"Authorization Strategy<br/>Management"}}
    CAP_DEP_03{{"Brokered CD Program<br/>Management"}}
    CAP_DATA_04{{"Business Intelligence"}}
    CAP_ACQ_03{{"Campaign Execution"}}
    CAP_ACQ_05{{"Campaign Performance<br/>Analysis"}}
    CAP_COLL_05{{"Charged-Off Debt Recovery"}}
    CAP_TPS_01{{"Client Program Setup"}}
    CAP_TPS_03{{"Client Reporting"}}
    CAP_PART_04{{"Client Service Level<br/>Management"}}
    CAP_TPS_06{{"Client-Directed Change<br/>Management"}}
    CAP_CRED_03{{"Credit Line Management"}}
    CAP_CRED_02{{"Credit Model Development"}}
    CAP_CRED_01{{"Credit Strategy Management"}}
    CAP_LEND_01{{"Dealer Program Management"}}
    CAP_COLL_03{{"Debt Resolution Management"}}
    CAP_COLL_01{{"Delinquency Treatment<br/>Strategy"}}
    CAP_SERV_03{{"Digital Self-Service"}}
    CAP_FRAUD_08{{"First-Party Fraud<br/>Management"}}
    CAP_FRAUD_02{{"Fraud Case Investigation"}}
    CAP_STRAT_02{{"Investment Planning"}}
    CAP_MERCH_01{{"ISO Program Management"}}
    CAP_STRAT_01{{"Market Analysis"}}
    CAP_MERCH_02{{"Merchant Underwriting"}}
    CAP_ACQ_02{{"Offer Management"}}
    CAP_COLL_02{{"Outbound Contact<br/>Operations"}}
    CAP_TPS_02{{"Portfolio Conversion"}}
    CAP_CRED_04{{"Portfolio Risk Monitoring"}}
    CAP_STRAT_05{{"Portfolio Transaction<br/>Management"}}
    CAP_PROD_01{{"Product Design"}}
    CAP_PROD_02{{"Product Pricing"}}
    CAP_PROD_04{{"Rewards Program Design"}}
    CAP_PART_03{{"Servicing Client<br/>Contracting"}}
    CAP_FRAUD_01{{"Transaction Fraud<br/>Detection"}}
    subgraph grp_Differentiating__Low_maturity__0_2_["Low maturity (0-2): Invest"]
      direction LR
    end
    subgraph grp_Differentiating__High_maturity__3_5_["High maturity (3-5): Protect"]
      direction LR
    end
  end

  subgraph grp_Essential["Essential"]
    direction LR
    CAP_SEC_01{{"Access Management"}}
    CAP_SERV_11{{"Account Closure"}}
    CAP_ORIG_06{{"Account Establishment"}}
    CAP_COLL_06{{"Account Legal Status<br/>Management"}}
    CAP_SERV_02{{"Account Maintenance"}}
    CAP_SERV_10{{"Account Product Change"}}
    CAP_FRAUD_06{{"Account Takeover Response"}}
    CAP_ORIG_05{{"Adverse Action<br/>Notification"}}
    CAP_ORIG_02{{"Applicant Identity<br/>Verification"}}
    CAP_ORIG_01{{"Application Capture"}}
    CAP_PAY_01{{"Authorization Processing"}}
    CAP_BILL_05{{"Balance Adjustment"}}
    CAP_STRAT_03{{"Business Performance<br/>Management"}}
    CAP_PAY_02{{"Card Clearing"}}
    CAP_PART_02{{"Card Network Relationship"}}
    CAP_PAY_07{{"Card Token Management"}}
    CAP_PAY_08{{"Card Transaction Posting"}}
    CAP_PAY_03{{"Cardholder Payment<br/>Management"}}
    CAP_FIN_06{{"Cash Reconciliation"}}
    CAP_COLL_04{{"Charge-Off Processing"}}
    CAP_FRAUD_04{{"Chargeback Management"}}
    CAP_TPS_04{{"Client Billing"}}
    CAP_TPS_05{{"Client Oversight Support"}}
    CAP_PART_05{{"Co-Brand Partner<br/>Management"}}
    CAP_LEND_04{{"Collateral Management"}}
    CAP_COLL_07{{"Collections Compliance<br/>Oversight"}}
    CAP_CORP_07{{"Compensation Management"}}
    CAP_CORP_02{{"Competency Management"}}
    CAP_SERV_05{{"Complaint Management"}}
    CAP_RGOV_06{{"Complaint Oversight"}}
    CAP_RGOV_03{{"Compliance Testing"}}
    CAP_SERV_04{{"Correspondence Management"}}
    CAP_COLL_08{{"Credit Bureau Reporting"}}
    CAP_CRED_05{{"Credit Loss Forecasting"}}
    CAP_COLL_09{{"Credit Report Dispute<br/>Resolution"}}
    CAP_SERV_01{{"Customer Contact<br/>Management"}}
    CAP_SERV_09{{"Customer Retention"}}
    CAP_SEC_10{{"Cyber Incident Recovery"}}
    CAP_SEC_06{{"Cyber Risk Management"}}
    CAP_DATA_01{{"Data Governance"}}
    CAP_DATA_02{{"Data Integration"}}
    CAP_SEC_04{{"Data Protection"}}
    CAP_DATA_03{{"Data Quality Management"}}
    CAP_LEND_07{{"Dealer Reserve<br/>Administration"}}
    CAP_DEP_02{{"Deposit Account Opening"}}
    CAP_DEP_04{{"Deposit Account Servicing"}}
    CAP_DEP_05{{"Deposit Insurance<br/>Administration"}}
    CAP_DEP_01{{"Deposit Product Management"}}
    CAP_ORIG_08{{"Digital Wallet<br/>Provisioning"}}
    CAP_FRAUD_03{{"Dispute Intake"}}
    CAP_STRAT_04{{"Enterprise Architecture<br/>Management"}}
    CAP_TECH_06{{"Enterprise Integration<br/>Management"}}
    CAP_RGOV_09{{"Fair Lending Monitoring"}}
    CAP_BILL_01{{"Finance Charge Assessment"}}
    CAP_RGOV_07{{"Financial Crime Compliance"}}
    CAP_FRAUD_05{{"Fraud Loss Recovery"}}
    CAP_FIN_01{{"General Ledger Management"}}
    CAP_SERV_07{{"Hardship Program<br/>Management"}}
    CAP_LEND_02{{"Indirect Loan Origination"}}
    CAP_TECH_02{{"Infrastructure Management"}}
    CAP_LEND_05{{"Installment Loan Servicing"}}
    CAP_RGOV_10{{"Internal Audit"}}
    CAP_RGOV_04{{"Issue Management"}}
    CAP_CORP_03{{"Legal Counsel"}}
    CAP_FIN_03{{"Liquidity Management"}}
    CAP_LEGAL_01{{"Litigation Management"}}
    CAP_LEND_03{{"Loan Boarding"}}
    CAP_ACQ_04{{"Marketing Material Review"}}
    CAP_MERCH_03{{"Merchant Boarding"}}
    CAP_MERCH_05{{"Merchant Chargeback<br/>Processing"}}
    CAP_MERCH_06{{"Merchant Exposure<br/>Monitoring"}}
    CAP_MERCH_07{{"Merchant Servicing"}}
    CAP_MERCH_04{{"Merchant Settlement"}}
    CAP_DATA_05{{"Metadata Management"}}
    CAP_RGOV_08{{"Model Risk Governance"}}
    CAP_FRAUD_07{{"Network Fraud Reporting"}}
    CAP_PAY_06{{"Network Reconciliation"}}
    CAP_SEC_09{{"Network Security"}}
    CAP_PAY_05{{"Network Settlement"}}
    CAP_TPRM_03{{"Ongoing Vendor Risk<br/>Monitoring"}}
    CAP_CRED_07{{"Periodic Account Review"}}
    CAP_FACILITY_01{{"Physical Security<br/>Management"}}
    CAP_SEC_08{{"Platform Security"}}
    CAP_RGOV_11{{"Policy Management"}}
    CAP_SEC_05{{"Privacy Management"}}
    CAP_PROD_05{{"Product Lifecycle<br/>Management"}}
    CAP_PROD_03{{"Product Terms Management"}}
    CAP_ACQ_01{{"Prospect Management"}}
    CAP_TECH_08{{"Quality Engineering"}}
    CAP_FACILITY_02{{"Real Estate Management"}}
    CAP_DATA_07{{"Records Management"}}
    CAP_RGOV_02{{"Regulatory Change<br/>Management"}}
    CAP_RGOV_05{{"Regulatory Examination<br/>Management"}}
    CAP_FIN_04{{"Regulatory Report<br/>Management"}}
    CAP_LEND_06{{"Repossession Management"}}
    CAP_PAY_04{{"Returned Payment<br/>Management"}}
    CAP_FIN_02{{"Revenue Accounting"}}
    CAP_BILL_04{{"Rewards Account Management"}}
    CAP_RGOV_01{{"Risk Appetite Management"}}
    CAP_SEC_11{{"Security Assessment"}}
    CAP_SEC_07{{"Security Awareness"}}
    CAP_TECH_05{{"Service Continuity<br/>Management"}}
    CAP_SERV_06{{"Servicing Knowledge<br/>Management"}}
    CAP_SERV_08{{"Servicing Quality<br/>Monitoring"}}
    CAP_TECH_01{{"Solution Delivery"}}
    CAP_PART_01{{"Sponsor Bank Relationship"}}
    CAP_BILL_02{{"Statement Generation"}}
    CAP_TECH_04{{"Technology Change<br/>Management"}}
    CAP_TECH_03{{"Technology Service Support"}}
    CAP_SEC_02{{"Threat Management"}}
    CAP_TPRM_02{{"Vendor Contract Management"}}
    CAP_TPRM_01{{"Vendor Due Diligence"}}
    CAP_TPRM_04{{"Vendor Exit Planning"}}
    CAP_SEC_03{{"Vulnerability Management"}}
    CAP_CORP_06{{"Workforce Planning"}}
    subgraph grp_Essential__Low_maturity__0_2_["Low maturity (0-2): Remediate"]
      direction LR
    end
    subgraph grp_Essential__High_maturity__3_5_["High maturity (3-5): Sustain"]
      direction LR
    end
  end

  subgraph grp_Commodity["Commodity"]
    direction LR
    CAP_FIN_05{{"Accounts Payable<br/>Management"}}
    CAP_TECH_11{{"Availability Management"}}
    CAP_ORIG_07{{"Card Production"}}
    CAP_CORP_05{{"Corporate Communications"}}
    CAP_BILL_06{{"Credit Balance Refund"}}
    CAP_DATA_08{{"Data Architecture<br/>Management"}}
    CAP_DATA_09{{"Data Model Management"}}
    CAP_DATA_11{{"Database Management"}}
    CAP_CORP_01{{"Employee Lifecycle<br/>Management"}}
    CAP_CORP_04{{"Facility Operations"}}
    CAP_DATA_10{{"Master Data Management"}}
    CAP_TECH_13{{"Service Catalog Management"}}
    CAP_TECH_09{{"Service Configuration<br/>Management"}}
    CAP_BILL_03{{"Statement Delivery"}}
    CAP_TECH_10{{"Technology Event<br/>Management"}}
    CAP_TECH_14{{"Technology Financial<br/>Management"}}
    CAP_TECH_12{{"Technology Service Level<br/>Management"}}
    CAP_TECH_07{{"Workplace Technology<br/>Management"}}
    subgraph grp_Commodity__Low_maturity__0_2_["Low maturity (0-2): Buy or outsource"]
      direction LR
    end
    subgraph grp_Commodity__High_maturity__3_5_["High maturity (3-5): Rationalize"]
      direction LR
    end
  end


  classDef s_capabilities__default fill:#e2e8f0,stroke:#6d28d9,color:#0f172a,stroke-width:1.1px;
  class CAP_ACQ_01,CAP_ACQ_02,CAP_ACQ_03,CAP_ACQ_04,CAP_ACQ_05,CAP_BILL_01,CAP_BILL_02,CAP_BILL_03,CAP_BILL_04,CAP_BILL_05,CAP_BILL_06,CAP_COLL_01,CAP_COLL_02,CAP_COLL_03,CAP_COLL_04,CAP_COLL_05,CAP_COLL_06,CAP_COLL_07,CAP_COLL_08,CAP_COLL_09,CAP_CORP_01,CAP_CORP_02,CAP_CORP_03,CAP_CORP_04,CAP_CORP_05,CAP_CORP_06,CAP_CORP_07,CAP_CRED_01,CAP_CRED_02,CAP_CRED_03,CAP_CRED_04,CAP_CRED_05,CAP_CRED_06,CAP_CRED_07,CAP_DATA_01,CAP_DATA_02,CAP_DATA_03,CAP_DATA_04,CAP_DATA_05,CAP_DATA_06,CAP_DATA_07,CAP_DATA_08,CAP_DATA_09,CAP_DATA_10,CAP_DATA_11,CAP_DEP_01,CAP_DEP_02,CAP_DEP_03,CAP_DEP_04,CAP_DEP_05,CAP_FACILITY_01,CAP_FACILITY_02,CAP_FIN_01,CAP_FIN_02,CAP_FIN_03,CAP_FIN_04,CAP_FIN_05,CAP_FIN_06,CAP_FRAUD_01,CAP_FRAUD_02,CAP_FRAUD_03,CAP_FRAUD_04,CAP_FRAUD_05,CAP_FRAUD_06,CAP_FRAUD_07,CAP_FRAUD_08,CAP_LEGAL_01,CAP_LEND_01,CAP_LEND_02,CAP_LEND_03,CAP_LEND_04,CAP_LEND_05,CAP_LEND_06,CAP_LEND_07,CAP_MERCH_01,CAP_MERCH_02,CAP_MERCH_03,CAP_MERCH_04,CAP_MERCH_05,CAP_MERCH_06,CAP_MERCH_07,CAP_ORIG_01,CAP_ORIG_02,CAP_ORIG_03,CAP_ORIG_04,CAP_ORIG_05,CAP_ORIG_06,CAP_ORIG_07,CAP_ORIG_08,CAP_PART_01,CAP_PART_02,CAP_PART_03,CAP_PART_04,CAP_PART_05,CAP_PAY_01,CAP_PAY_02,CAP_PAY_03,CAP_PAY_04,CAP_PAY_05,CAP_PAY_06,CAP_PAY_07,CAP_PAY_08,CAP_PROD_01,CAP_PROD_02,CAP_PROD_03,CAP_PROD_04,CAP_PROD_05,CAP_RGOV_01,CAP_RGOV_02,CAP_RGOV_03,CAP_RGOV_04,CAP_RGOV_05,CAP_RGOV_06,CAP_RGOV_07,CAP_RGOV_08,CAP_RGOV_09,CAP_RGOV_10,CAP_RGOV_11,CAP_SEC_01,CAP_SEC_02,CAP_SEC_03,CAP_SEC_04,CAP_SEC_05,CAP_SEC_06,CAP_SEC_07,CAP_SEC_08,CAP_SEC_09,CAP_SEC_10,CAP_SEC_11,CAP_SERV_01,CAP_SERV_02,CAP_SERV_03,CAP_SERV_04,CAP_SERV_05,CAP_SERV_06,CAP_SERV_07,CAP_SERV_08,CAP_SERV_09,CAP_SERV_10,CAP_SERV_11,CAP_STRAT_01,CAP_STRAT_02,CAP_STRAT_03,CAP_STRAT_04,CAP_STRAT_05,CAP_TECH_01,CAP_TECH_02,CAP_TECH_03,CAP_TECH_04,CAP_TECH_05,CAP_TECH_06,CAP_TECH_07,CAP_TECH_08,CAP_TECH_09,CAP_TECH_10,CAP_TECH_11,CAP_TECH_12,CAP_TECH_13,CAP_TECH_14,CAP_TPRM_01,CAP_TPRM_02,CAP_TPRM_03,CAP_TPRM_04,CAP_TPS_01,CAP_TPS_02,CAP_TPS_03,CAP_TPS_04,CAP_TPS_05,CAP_TPS_06 s_capabilities__default;
  classDef boundary1 fill:#e7ebf6,stroke:#8f9bb5,color:#3b4a6b;
  class grp_Differentiating__Low_maturity__0_2_,grp_Differentiating__High_maturity__3_5_,grp_Essential__Low_maturity__0_2_,grp_Essential__High_maturity__3_5_,grp_Commodity__Low_maturity__0_2_,grp_Commodity__High_maturity__3_5_ boundary1;
  classDef boundary2 fill:#f3f5fb,stroke:#8f9bb5,color:#3b4a6b;
  class grp_Differentiating,grp_Essential,grp_Commodity boundary2;
```

The same view as the app draws it, written beside the Mermaid by `terrane render`:

![Importance Against Maturity](../svg/capability-assessment.svg)

**maturity level** is drawn as the fill, deepest first; gray is nothing to read.

| Fill | Value |
|---|---|
| `#e2e8f0` | not rated |

169 entities, 0 relationships. Generated from the model; edit the model, not this file.

> No edges connected the selected entities.
