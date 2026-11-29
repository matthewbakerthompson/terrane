# BIAN — Landscape

The capabilities placed in one framework, laid out in the framework's own terms: BIAN's business areas and domains, ITIL's groups of practices, the CRI Profile's functions, with what nothing is placed in shown as a gap. It is drawn for every framework something is placed in, an organization's own included; a capability placed twice is drawn at its first placement.

```mermaid
%%{init: {'flowchart': {'curve': 'basis'}} }%%
flowchart LR
  %% BIAN — Landscape
  %% Generated from the model by `terrane render`. Do not edit by hand.

  subgraph grp_Sales_and_Service["Sales and Service"]
    direction TB
    subgraph grp_Sales_and_Service__Channel_Specific["Channel Specific"]
      direction TB
      CAP_SERV_01_01{{"Contact Center Operations"}}
      CAP_SERV_01{{"Customer Contact<br/>Management"}}
      CAP_SERV_03{{"Digital Self-Service"}}
      CAP_COLL_02{{"Outbound Contact<br/>Operations"}}
      CAP_SERV_08{{"Servicing Quality<br/>Monitoring"}}
    end
    subgraph grp_Sales_and_Service__Cross_Channel["Cross Channel"]
      direction TB
      CAP_SERV_02{{"Account Maintenance"}}
      CAP_ORIG_02{{"Applicant Identity<br/>Verification"}}
      CAP_SERV_01_02{{"Contact Routing"}}
      CAP_SERV_06{{"Servicing Knowledge<br/>Management"}}
    end
    subgraph grp_Sales_and_Service__Marketing["Marketing"]
      direction TB
      CAP_STRAT_02{{"Investment Planning"}}
    end
    subgraph grp_Sales_and_Service__Sales["Sales"]
      direction TB
      CAP_ORIG_01{{"Application Capture"}}
      CAP_ORIG_04{{"Application Underwriting"}}
      CAP_ACQ_03{{"Campaign Execution"}}
      CAP_LEND_02_01{{"Dealer Application Intake"}}
      CAP_LEND_02_02{{"Indirect Credit Decision"}}
      CAP_MERCH_02_01{{"Merchant Credit<br/>Underwriting"}}
      CAP_ACQ_02_01{{"Offer Construction"}}
      CAP_ACQ_02{{"Offer Management"}}
      CAP_ACQ_02_02{{"Product Matching"}}
    end
    subgraph grp_Sales_and_Service__Customer_Management["Customer Management"]
      direction TB
      CAP_SERV_11{{"Account Closure"}}
      CAP_COLL_06{{"Account Legal Status<br/>Management"}}
      CAP_SERV_10{{"Account Product Change"}}
      CAP_COLL_06_01{{"Bankruptcy Processing"}}
      CAP_COLL_04{{"Charge-off Processing"}}
      CAP_COLL_05{{"Charged-Off Debt Recovery"}}
      CAP_LEND_06_01{{"Collateral Repossession"}}
      CAP_COLL_08{{"Credit Bureau Reporting"}}
      CAP_COLL_09{{"Credit Report Dispute<br/>Resolution"}}
      CAP_SERV_09{{"Customer Retention"}}
      CAP_COLL_06_02{{"Deceased Account Handling"}}
      CAP_SERV_02_02{{"Servicemember Protections"}}
    end
    subgraph grp_Sales_and_Service__Servicing["Servicing"]
      direction TB
      CAP_FRAUD_04_02{{"Chargeback Arbitration"}}
      CAP_FRAUD_04{{"Chargeback Management"}}
      CAP_FRAUD_04_01{{"Chargeback Processing"}}
      CAP_SERV_05{{"Complaint Management"}}
      CAP_RGOV_06{{"Complaint Oversight"}}
      CAP_FRAUD_03{{"Dispute Intake"}}
      CAP_SERV_02_01{{"General Account<br/>Maintenance"}}
      CAP_MERCH_05{{"Merchant Chargeback<br/>Processing"}}
      CAP_PAY_03_01{{"Payment Channel Capture"}}
      CAP_PAY_04{{"Returned Payment<br/>Management"}}
    end
  end

  subgraph grp_Reference_Data["Reference Data"]
    direction TB
    subgraph grp_Reference_Data__Party["Party"]
      direction TB
    end
    subgraph grp_Reference_Data__External_Agency["External Agency"]
      direction TB
      CAP_LEND_01{{"Dealer Program Management"}}
      CAP_MERCH_01{{"ISO Program Management"}}
      CAP_PART_05_01{{"Partner Agreement<br/>Management"}}
      CAP_PART_01{{"Sponsor Bank Relationship"}}
      CAP_TPRM_02{{"Vendor Contract Management"}}
    end
    subgraph grp_Reference_Data__Market_Data["Market Data"]
      direction TB
      CAP_ACQ_05{{"Campaign Performance<br/>Analysis"}}
      CAP_ACQ_01{{"Prospect Management"}}
    end
    subgraph grp_Reference_Data__Product_Management["Product Management"]
      direction TB
      CAP_TPS_01{{"Client Program Setup"}}
      CAP_TPS_02{{"Portfolio Conversion"}}
      CAP_PROD_01{{"Product Design"}}
      CAP_PROD_05{{"Product Lifecycle<br/>Management"}}
      CAP_PROD_02{{"Product Pricing"}}
      CAP_PROD_03{{"Product Terms Management"}}
    end
  end

  subgraph grp_Operations_and_Execution["Operations and Execution"]
    direction TB
    subgraph grp_Operations_and_Execution__Product_Specific_Fulfillment["Product Specific Fulfillment"]
      direction TB
    end
    subgraph grp_Operations_and_Execution__Loans_and_Deposits["Loans and Deposits"]
      direction TB
      CAP_DEP_03_02{{"Brokered CD Settlement"}}
      CAP_DEP_02{{"Deposit Account Opening"}}
      CAP_DEP_04{{"Deposit Account Servicing"}}
      CAP_DEP_04_02{{"Deposit Maturity<br/>Management"}}
      CAP_DEP_01{{"Deposit Product Management"}}
      CAP_LEND_02{{"Indirect Loan Origination"}}
      CAP_LEND_05{{"Installment Loan Servicing"}}
      CAP_LEND_04_02{{"Lien Release"}}
      CAP_LEND_03{{"Loan Boarding"}}
    end
    subgraph grp_Operations_and_Execution__Investment_Management["Investment Management"]
      direction TB
    end
    subgraph grp_Operations_and_Execution__Trade_Banking["Trade Banking"]
      direction TB
      CAP_CRED_03_02{{"Credit Line Decrease"}}
      CAP_CRED_03_01{{"Credit Line Increase"}}
      CAP_CRED_03{{"Credit Line Management"}}
      CAP_CRED_07{{"Periodic Account Review"}}
    end
    subgraph grp_Operations_and_Execution__Wholesale_Trading["Wholesale Trading"]
      direction TB
    end
    subgraph grp_Operations_and_Execution__Cards["Cards"]
      direction TB
      CAP_ORIG_06{{"Account Establishment"}}
      CAP_PAY_01_02{{"Authorization Fraud<br/>Screening"}}
      CAP_PAY_01{{"Authorization Processing"}}
      CAP_CRED_06{{"Authorization Strategy<br/>Management"}}
      CAP_PART_02{{"Card Network Relationship"}}
      CAP_PAY_08{{"Card Transaction Posting"}}
      CAP_PAY_03{{"Cardholder Payment<br/>Management"}}
      CAP_PAY_01_01{{"Credential Authentication"}}
      CAP_PAY_01_03{{"Credit Limit Check"}}
      CAP_BILL_01{{"Finance Charge Assessment"}}
      CAP_MERCH_03{{"Merchant Boarding"}}
      CAP_MERCH_04_01{{"Merchant Funding"}}
      CAP_MERCH_04_02{{"Merchant Reserve<br/>Management"}}
      CAP_MERCH_02_02{{"Merchant Screening"}}
      CAP_MERCH_07{{"Merchant Servicing"}}
      CAP_MERCH_02{{"Merchant Underwriting"}}
      CAP_PAY_03_02{{"Payment Allocation"}}
      CAP_PAY_01_04{{"Stand-In Processing"}}
      CAP_BILL_02{{"Statement Generation"}}
    end
    subgraph grp_Operations_and_Execution__Market_Operations["Market Operations"]
      direction TB
    end
    subgraph grp_Operations_and_Execution__Corporate_Financing_and_Advisory_Services["Corporate Financing and Advisory Services"]
      direction TB
    end
    subgraph grp_Operations_and_Execution__Consumer_Services["Consumer Services"]
      direction TB
      CAP_DEP_03_01{{"Brokered CD Issuance"}}
      CAP_DEP_03{{"Brokered CD Program<br/>Management"}}
      CAP_DEP_04_01{{"Deposit Interest Accrual"}}
    end
    subgraph grp_Operations_and_Execution__Cross_Product_Operations["Cross Product Operations"]
      direction TB
    end
    subgraph grp_Operations_and_Execution__Payments["Payments"]
      direction TB
      CAP_PAY_02{{"Card Clearing"}}
      CAP_PAY_05{{"Network Settlement"}}
    end
    subgraph grp_Operations_and_Execution__Account_Management["Account Management"]
      direction TB
      CAP_ORIG_03{{"Application Fraud<br/>Screening"}}
      CAP_FIN_06{{"Cash Reconciliation"}}
      CAP_TPS_04{{"Client Billing"}}
      CAP_LEND_07{{"Dealer Reserve<br/>Administration"}}
      CAP_FRAUD_08{{"First-Party Fraud<br/>Management"}}
      CAP_FRAUD_02{{"Fraud Case Investigation"}}
      CAP_FIN_03{{"Liquidity Management"}}
      CAP_MERCH_06{{"Merchant Exposure<br/>Monitoring"}}
      CAP_MERCH_04{{"Merchant Settlement"}}
      CAP_FRAUD_07{{"Network Fraud Reporting"}}
      CAP_PAY_06{{"Network Reconciliation"}}
      CAP_BILL_04_01{{"Rewards Accrual"}}
      CAP_FRAUD_01{{"Transaction Fraud<br/>Detection"}}
    end
    subgraph grp_Operations_and_Execution__Operational_Services["Operational Services"]
      direction TB
      CAP_BILL_05{{"Balance Adjustment"}}
      CAP_ORIG_07{{"Card Production"}}
      CAP_PAY_07{{"Card Token Management"}}
      CAP_BILL_06{{"Credit Balance Refund"}}
      CAP_COLL_03{{"Debt Resolution Management"}}
      CAP_COLL_01{{"Delinquency Treatment<br/>Strategy"}}
      CAP_ORIG_08{{"Digital Wallet<br/>Provisioning"}}
      CAP_SERV_07{{"Hardship Program<br/>Management"}}
      CAP_COLL_02_01{{"Owned-Portfolio<br/>Collections Contact"}}
      CAP_COLL_03_01{{"Payment Arrangements"}}
      CAP_BILL_04{{"Rewards Account Management"}}
      CAP_BILL_04_03{{"Rewards Delivery"}}
      CAP_PROD_04{{"Rewards Program Design"}}
      CAP_BILL_04_02{{"Rewards Redemption"}}
      CAP_COLL_02_02{{"Serviced-Portfolio<br/>Collections Contact"}}
      CAP_COLL_03_02{{"Settlement Offers"}}
      CAP_PAY_01_05{{"Transaction Switching"}}
    end
    subgraph grp_Operations_and_Execution__Collateral_Administration["Collateral Administration"]
      direction TB
      CAP_LEND_04{{"Collateral Management"}}
      CAP_LEND_06_02{{"Collateral Remarketing"}}
      CAP_LEND_04_01{{"Lien Perfection"}}
      CAP_LEND_06{{"Repossession Management"}}
      CAP_SERV_02_03{{"Secured Card Collateral<br/>Administration"}}
    end
  end

  subgraph grp_Risk_and_Compliance["Risk and Compliance"]
    direction TB
    subgraph grp_Risk_and_Compliance__Bank_Portfolio_and_Treasury["Bank Portfolio and Treasury"]
      direction TB
    end
    subgraph grp_Risk_and_Compliance__Business_Analysis["Business Analysis"]
      direction TB
      CAP_STRAT_01{{"Market Analysis"}}
    end
    subgraph grp_Risk_and_Compliance__Regulations_and_Compliance["Regulations and Compliance"]
      direction TB
      CAP_FRAUD_06{{"Account Takeover Response"}}
      CAP_ORIG_05{{"Adverse Action<br/>Notification"}}
      CAP_TPS_05{{"Client Oversight Support"}}
      CAP_COLL_07{{"Collections Compliance<br/>Oversight"}}
      CAP_RGOV_03{{"Compliance Testing"}}
      CAP_RGOV_09{{"Fair Lending Monitoring"}}
      CAP_RGOV_07{{"Financial Crime Compliance"}}
      CAP_FRAUD_05{{"Fraud Loss Recovery"}}
      CAP_FIN_01{{"General Ledger Management"}}
      CAP_RGOV_04{{"Issue Management"}}
      CAP_ACQ_04{{"Marketing Material Review"}}
      CAP_RGOV_11{{"Policy Management"}}
      CAP_RGOV_02{{"Regulatory Change<br/>Management"}}
      CAP_FIN_04{{"Regulatory Report<br/>Management"}}
      CAP_FIN_02{{"Revenue Accounting"}}
      CAP_RGOV_01{{"Risk Appetite Management"}}
      CAP_RGOV_07_01{{"Sanctions Screening"}}
      CAP_RGOV_07_03{{"Suspicious Activity<br/>Reporting"}}
      CAP_RGOV_07_02{{"Transaction Monitoring"}}
    end
    subgraph grp_Risk_and_Compliance__Models["Models"]
      direction TB
      CAP_DATA_06{{"AI/ML Model Operations"}}
      CAP_CRED_05{{"Credit Loss Forecasting"}}
      CAP_CRED_02{{"Credit Model Development"}}
      CAP_CRED_01{{"Credit Strategy Management"}}
      CAP_RGOV_08{{"Model Risk Governance"}}
      CAP_CRED_04{{"Portfolio Risk Monitoring"}}
    end
  end

  subgraph grp_Business_Support["Business Support"]
    direction TB
    subgraph grp_Business_Support__IT_Management["IT Management"]
      direction TB
    end
    subgraph grp_Business_Support__Non_IT_and_Non_HR_Enterprise_Services["Non-IT and Non-HR Enterprise Services"]
      direction TB
      CAP_COLL_06_03{{"Collection Litigation"}}
      CAP_RGOV_10{{"Internal Audit"}}
    end
    subgraph grp_Business_Support__Buildings_Equipment_and_Facilities["Buildings Equipment and Facilities"]
      direction TB
    end
    subgraph grp_Business_Support__Business_Command_and_Control["Business Command and Control"]
      direction TB
    end
    subgraph grp_Business_Support__Finance["Finance"]
      direction TB
    end
    subgraph grp_Business_Support__Human_Resource_Management["Human Resource Management"]
      direction TB
    end
    subgraph grp_Business_Support__Knowledge_and_Intellectual_Property["Knowledge and Intellectual Property"]
      direction TB
    end
    subgraph grp_Business_Support__Corporate_Relations["Corporate Relations"]
      direction TB
      CAP_RGOV_05{{"Regulatory Examination<br/>Management"}}
    end
    subgraph grp_Business_Support__Business_Direction["Business Direction"]
      direction TB
    end
    subgraph grp_Business_Support__Document_Management_and_Archive["Document Management and Archive"]
      direction TB
      CAP_SERV_04{{"Correspondence Management"}}
      CAP_DATA_07{{"Records Management"}}
      CAP_BILL_03{{"Statement Delivery"}}
    end
  end


  classDef s_capabilities__commodity fill:#ddd6fe,stroke:#6d28d9,color:#0f172a,stroke-width:1.0px;
  classDef s_capabilities__differentiating fill:#b79bf1,stroke:#6d28d9,color:#0f172a,stroke-width:2.6px;
  classDef s_capabilities__essential fill:#c9b7f7,stroke:#6d28d9,color:#0f172a,stroke-width:1.9px;
  class CAP_BILL_03,CAP_BILL_06,CAP_ORIG_07,CAP_SERV_02_01 s_capabilities__commodity;
  class CAP_ACQ_02,CAP_ACQ_02_01,CAP_ACQ_02_02,CAP_ACQ_03,CAP_ACQ_05,CAP_COLL_01,CAP_COLL_02,CAP_COLL_02_01,CAP_COLL_03,CAP_COLL_03_01,CAP_COLL_03_02,CAP_COLL_05,CAP_CRED_01,CAP_CRED_02,CAP_CRED_03,CAP_CRED_03_01,CAP_CRED_04,CAP_CRED_06,CAP_DATA_06,CAP_DEP_03,CAP_DEP_03_01,CAP_FRAUD_01,CAP_FRAUD_02,CAP_FRAUD_08,CAP_LEND_01,CAP_LEND_02_02,CAP_MERCH_01,CAP_MERCH_02,CAP_MERCH_02_01,CAP_ORIG_03,CAP_ORIG_04,CAP_PROD_01,CAP_PROD_02,CAP_PROD_04,CAP_SERV_03,CAP_STRAT_01,CAP_STRAT_02,CAP_TPS_01,CAP_TPS_02 s_capabilities__differentiating;
  class CAP_ACQ_01,CAP_ACQ_04,CAP_BILL_01,CAP_BILL_02,CAP_BILL_04,CAP_BILL_04_01,CAP_BILL_04_02,CAP_BILL_04_03,CAP_BILL_05,CAP_COLL_02_02,CAP_COLL_04,CAP_COLL_06,CAP_COLL_06_01,CAP_COLL_06_02,CAP_COLL_06_03,CAP_COLL_07,CAP_COLL_08,CAP_COLL_09,CAP_CRED_03_02,CAP_CRED_05,CAP_CRED_07,CAP_DATA_07,CAP_DEP_01,CAP_DEP_02,CAP_DEP_03_02,CAP_DEP_04,CAP_DEP_04_01,CAP_DEP_04_02,CAP_FIN_01,CAP_FIN_02,CAP_FIN_03,CAP_FIN_04,CAP_FIN_06,CAP_FRAUD_03,CAP_FRAUD_04,CAP_FRAUD_04_01,CAP_FRAUD_04_02,CAP_FRAUD_05,CAP_FRAUD_06,CAP_FRAUD_07,CAP_LEND_02,CAP_LEND_02_01,CAP_LEND_03,CAP_LEND_04,CAP_LEND_04_01,CAP_LEND_04_02,CAP_LEND_05,CAP_LEND_06,CAP_LEND_06_01,CAP_LEND_06_02,CAP_LEND_07,CAP_MERCH_02_02,CAP_MERCH_03,CAP_MERCH_04,CAP_MERCH_04_01,CAP_MERCH_04_02,CAP_MERCH_05,CAP_MERCH_06,CAP_MERCH_07,CAP_ORIG_01,CAP_ORIG_02,CAP_ORIG_05,CAP_ORIG_06,CAP_ORIG_08,CAP_PART_01,CAP_PART_02,CAP_PART_05_01,CAP_PAY_01,CAP_PAY_01_01,CAP_PAY_01_02,CAP_PAY_01_03,CAP_PAY_01_04,CAP_PAY_01_05,CAP_PAY_02,CAP_PAY_03,CAP_PAY_03_01,CAP_PAY_03_02,CAP_PAY_04,CAP_PAY_05,CAP_PAY_06,CAP_PAY_07,CAP_PAY_08,CAP_PROD_03,CAP_PROD_05,CAP_RGOV_01,CAP_RGOV_02,CAP_RGOV_03,CAP_RGOV_04,CAP_RGOV_05,CAP_RGOV_06,CAP_RGOV_07,CAP_RGOV_07_01,CAP_RGOV_07_02,CAP_RGOV_07_03,CAP_RGOV_08,CAP_RGOV_09,CAP_RGOV_10,CAP_RGOV_11,CAP_SERV_01,CAP_SERV_01_01,CAP_SERV_01_02,CAP_SERV_02,CAP_SERV_02_02,CAP_SERV_02_03,CAP_SERV_04,CAP_SERV_05,CAP_SERV_06,CAP_SERV_07,CAP_SERV_08,CAP_SERV_09,CAP_SERV_10,CAP_SERV_11,CAP_TPRM_02,CAP_TPS_04,CAP_TPS_05 s_capabilities__essential;
  classDef boundary1 fill:#e7ebf6,stroke:#8f9bb5,color:#3b4a6b;
  class grp_Sales_and_Service__Channel_Specific,grp_Sales_and_Service__Cross_Channel,grp_Sales_and_Service__Marketing,grp_Sales_and_Service__Sales,grp_Sales_and_Service__Customer_Management,grp_Sales_and_Service__Servicing,grp_Reference_Data__Party,grp_Reference_Data__External_Agency,grp_Reference_Data__Market_Data,grp_Reference_Data__Product_Management,grp_Operations_and_Execution__Product_Specific_Fulfillment,grp_Operations_and_Execution__Loans_and_Deposits,grp_Operations_and_Execution__Investment_Management,grp_Operations_and_Execution__Trade_Banking,grp_Operations_and_Execution__Wholesale_Trading,grp_Operations_and_Execution__Cards,grp_Operations_and_Execution__Market_Operations,grp_Operations_and_Execution__Corporate_Financing_and_Advisory_Services,grp_Operations_and_Execution__Consumer_Services,grp_Operations_and_Execution__Cross_Product_Operations,grp_Operations_and_Execution__Payments,grp_Operations_and_Execution__Account_Management,grp_Operations_and_Execution__Operational_Services,grp_Operations_and_Execution__Collateral_Administration,grp_Risk_and_Compliance__Bank_Portfolio_and_Treasury,grp_Risk_and_Compliance__Business_Analysis,grp_Risk_and_Compliance__Regulations_and_Compliance,grp_Risk_and_Compliance__Models,grp_Business_Support__IT_Management,grp_Business_Support__Non_IT_and_Non_HR_Enterprise_Services,grp_Business_Support__Buildings_Equipment_and_Facilities,grp_Business_Support__Business_Command_and_Control,grp_Business_Support__Finance,grp_Business_Support__Human_Resource_Management,grp_Business_Support__Knowledge_and_Intellectual_Property,grp_Business_Support__Corporate_Relations,grp_Business_Support__Business_Direction,grp_Business_Support__Document_Management_and_Archive boundary1;
  classDef boundary2 fill:#f3f5fb,stroke:#8f9bb5,color:#3b4a6b;
  class grp_Sales_and_Service,grp_Reference_Data,grp_Operations_and_Execution,grp_Risk_and_Compliance,grp_Business_Support boundary2;
```

The same view as the app draws it, written beside the Mermaid by `terrane render`:

![BIAN — Landscape](../svg/framework-landscape--fw-bian.svg)

**strategic importance** is drawn as border weight and tint, strongest first.

| Border | Value |
|---|---|
| 2.6px | Differentiating |
| 1.9px | Essential |
| 1.0px | Commodity |

158 entities, 0 relationships. Generated from the model; edit the model, not this file.

> No edges connected the selected entities.
