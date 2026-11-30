# Core Card Ledger — Processes and Capabilities

One system, every process that uses it grouped by its role, Primary or Supporting, and the capabilities those processes support: what changing the system would touch.

```mermaid
%%{init: {'flowchart': {'curve': 'basis'}} }%%
flowchart LR
  %% Core Card Ledger — Processes and Capabilities
  %% Generated from the model by `terrane render`. Do not edit by hand.

  subgraph grp_Capability["Capability"]
    direction LR
    CAP_SERV_11{{"Account Closure"}}
    CAP_ORIG_06{{"Account Establishment"}}
    CAP_COLL_06{{"Account Legal Status<br/>Management"}}
    CAP_SERV_02{{"Account Maintenance"}}
    CAP_SERV_10{{"Account Product Change"}}
    CAP_FRAUD_06{{"Account Takeover Response"}}
    CAP_ORIG_05{{"Adverse Action<br/>Notification"}}
    CAP_PAY_01_02{{"Authorization Fraud<br/>Screening"}}
    CAP_PAY_01{{"Authorization Processing"}}
    CAP_CRED_06{{"Authorization Strategy<br/>Management"}}
    CAP_BILL_05{{"Balance Adjustment"}}
    CAP_COLL_06_01{{"Bankruptcy Processing"}}
    CAP_PAY_02{{"Card Clearing"}}
    CAP_PART_02{{"Card Network Relationship"}}
    CAP_ORIG_07{{"Card Production"}}
    CAP_PAY_07{{"Card Token Management"}}
    CAP_PAY_08{{"Card Transaction Posting"}}
    CAP_PAY_03{{"Cardholder Payment<br/>Management"}}
    CAP_COLL_04{{"Charge-Off Processing"}}
    CAP_FRAUD_04_02{{"Chargeback Arbitration"}}
    CAP_FRAUD_04{{"Chargeback Management"}}
    CAP_FRAUD_04_01{{"Chargeback Processing"}}
    CAP_TPS_01{{"Client Program Setup"}}
    CAP_SERV_01_01{{"Contact Center Operations"}}
    CAP_SERV_01_02{{"Contact Routing"}}
    CAP_SERV_04{{"Correspondence Management"}}
    CAP_PAY_01_01{{"Credential Authentication"}}
    CAP_BILL_06{{"Credit Balance Refund"}}
    CAP_COLL_08{{"Credit Bureau Reporting"}}
    CAP_PAY_01_03{{"Credit Limit Check"}}
    CAP_CRED_03_02{{"Credit Line Decrease"}}
    CAP_CRED_03_01{{"Credit Line Increase"}}
    CAP_CRED_03{{"Credit Line Management"}}
    CAP_COLL_09{{"Credit Report Dispute<br/>Resolution"}}
    CAP_SEC_04_03{{"Cryptographic Key<br/>Management"}}
    CAP_SERV_01{{"Customer Contact<br/>Management"}}
    CAP_DATA_02{{"Data Integration"}}
    CAP_LEND_02_01{{"Dealer Application Intake"}}
    CAP_COLL_03{{"Debt Resolution Management"}}
    CAP_COLL_06_02{{"Deceased Account Handling"}}
    CAP_COLL_01{{"Delinquency Treatment<br/>Strategy"}}
    CAP_SERV_03{{"Digital Self-Service"}}
    CAP_ORIG_08{{"Digital Wallet<br/>Provisioning"}}
    CAP_FRAUD_03{{"Dispute Intake"}}
    CAP_BILL_01{{"Finance Charge Assessment"}}
    CAP_RGOV_07{{"Financial Crime Compliance"}}
    CAP_FRAUD_08{{"First-Party Fraud<br/>Management"}}
    CAP_SERV_02_01{{"General Account<br/>Maintenance"}}
    CAP_FIN_01{{"General Ledger Management"}}
    CAP_SERV_07{{"Hardship Program<br/>Management"}}
    CAP_LEND_02_02{{"Indirect Credit Decision"}}
    CAP_LEND_02{{"Indirect Loan Origination"}}
    CAP_FIN_03{{"Liquidity Management"}}
    CAP_DATA_10{{"Master Data Management"}}
    CAP_PAY_06{{"Network Reconciliation"}}
    CAP_PAY_05{{"Network Settlement"}}
    CAP_PAY_03_02{{"Payment Allocation"}}
    CAP_COLL_03_01{{"Payment Arrangements"}}
    CAP_PAY_03_01{{"Payment Channel Capture"}}
    CAP_CRED_07{{"Periodic Account Review"}}
    CAP_TPS_02{{"Portfolio Conversion"}}
    CAP_PROD_01{{"Product Design"}}
    CAP_PROD_05{{"Product Lifecycle<br/>Management"}}
    CAP_PROD_02{{"Product Pricing"}}
    CAP_PAY_04{{"Returned Payment<br/>Management"}}
    CAP_FIN_02{{"Revenue Accounting"}}
    CAP_BILL_04{{"Rewards Account Management"}}
    CAP_BILL_04_01{{"Rewards Accrual"}}
    CAP_BILL_04_03{{"Rewards Delivery"}}
    CAP_BILL_04_02{{"Rewards Redemption"}}
    CAP_RGOV_07_01{{"Sanctions Screening"}}
    CAP_SERV_02_03{{"Secured Card Collateral<br/>Administration"}}
    CAP_SERV_02_02{{"Servicemember Protections"}}
    CAP_PAY_01_04{{"Stand-In Processing"}}
    CAP_BILL_02{{"Statement Generation"}}
    CAP_FRAUD_01{{"Transaction Fraud<br/>Detection"}}
    CAP_RGOV_07_02{{"Transaction Monitoring"}}
    CAP_PAY_01_05{{"Transaction Switching"}}
  end

  subgraph grp_Process["Process"]
    direction LR
    subgraph grp_Process__Primary["Primary"]
      direction LR
      P_SERVICING_011[\"Administer secured card<br/>deposit lifecycle"/]
      P_PAYMENTS_010[\"Allocate payment across<br/>balances"/]
      P_SERVICING_012[\"Apply servicemember and<br/>military lending<br/>protections"/]
      P_SERVICING_001[\"Assess interest, fees, and<br/>minimum payment"/]
      P_SERVICING_015[\"Close account and settle<br/>final balance"/]
      P_TPS_001[\"Configure client program"/]
      P_TPS_002[\"Convert client portfolio"/]
      P_STMT_GEN_001[\"Cut cycle and generate<br/>statement"/]
      P_TPS_003[\"Deconvert client portfolio"/]
      P_PRODUCT_001[\"Design and approve product<br/>change"/]
      P_DELQ_001[\"Detect and bucket<br/>delinquent account"/]
      P_ORIG_006[\"Establish account and<br/>issue credentials"/]
      P_SERVICING_004[\"Execute account<br/>maintenance request"/]
      P_COLLECTIONS_004[\"Execute charge-off"/]
      P_CREDIT_004[\"Execute credit line<br/>decrease or account action"/]
      P_CREDIT_003[\"Execute credit line<br/>increase program"/]
      P_SETTLEMENT_001[\"Fund daily network<br/>settlement position"/]
      P_PAYMENTS_005[\"Implement network mandate<br/>release"/]
      P_PAYMENTS_002[\"Ingest clearing file and<br/>post transactions"/]
      P_PRODUCT_003[\"Launch product to market"/]
      P_CREDIT_007[\"Maintain authorization<br/>strategy"/]
      P_CREDIT_008[\"Perform account review and<br/>reissue decision"/]
      P_INTERCHANGE_POST_001[\"Post interchange and<br/>settlement entries"/]
      P_PAYMENTS_001[\"Process authorization<br/>request"/]
      P_SERVICING_003[\"Process billing adjustment<br/>or goodwill credit"/]
      P_SERVICING_016[\"Refund credit balance and<br/>report unclaimed property"/]
      P_PRODUCT_004[\"Retire or migrate product"/]
    end
    subgraph grp_Process__Supporting["Supporting"]
      direction LR
      P_REWARDS_001[\"Accrue rewards earn"/]
      P_COLLECTIONS_001[\"Assign delinquency<br/>treatment strategy"/]
      P_CARD_PMT_001[\"Capture and apply<br/>cardholder payment"/]
      P_FRAUD_007[\"Detect and act on<br/>first-party fraud and<br/>bust-out"/]
      P_FRAUD_001[\"Detect and action<br/>transaction fraud alert"/]
      P_SERVICING_008[\"Enroll account in hardship<br/>or assistance program"/]
      P_PAYMENTS_008[\"Enroll and run automatic<br/>payments"/]
      P_GL_CLOSE_001[\"Execute monthly financial<br/>close"/]
      P_DISPUTE_002[\"Execute network chargeback"/]
      P_DISPUTE_004[\"Finalize dispute<br/>determination and notify"/]
      P_COLLECTIONS_005[\"Furnish credit bureau data"/]
      P_RECOVERY_003[\"Handle bankruptcy<br/>notification"/]
      P_CUST_INQ_001[\"Handle cardholder inquiry"/]
      P_COLLECTIONS_006[\"Handle credit reporting<br/>dispute"/]
      P_RECOVERY_004[\"Handle deceased cardholder<br/>and estate"/]
      P_DATAENG_001[\"Ingest and integrate<br/>source data"/]
      P_SETTLEMENT_003[\"Investigate and clear<br/>settlement exception"/]
      P_ORIG_007[\"Manage card production and<br/>fulfillment"/]
      P_PAYMENTS_004[\"Manage token and<br/>credential lifecycle"/]
      P_DATAGOV_007[\"Match and steward party<br/>master records"/]
      P_SETTLEMENT_004[\"Monitor and optimize<br/>interchange qualification"/]
      P_COMPLIANCE_007[\"Monitor transactions for<br/>suspicious activity"/]
      P_COLLECTIONS_003[\"Negotiate and administer<br/>payment arrangement"/]
      P_PAYMENTS_006[\"Operate stand-in<br/>authorization during a<br/>host outage"/]
      P_LENDING_016[\"Originate point-of-sale<br/>installment loan"/]
      P_DISPUTE_001[\"Process cardholder dispute<br/>claim"/]
      P_PAYMENTS_009[\"Process lockbox and check<br/>payments"/]
      P_SERVICING_013[\"Process product change or<br/>upgrade"/]
      P_DISPUTE_003[\"Process representment and<br/>pre-arbitration"/]
      P_PAYMENTS_003[\"Process returned payment<br/>and assess NSF"/]
      P_REWARDS_002[\"Process rewards redemption"/]
      P_ORIG_008[\"Provision credential to<br/>digital wallet"/]
      P_FINANCE_001[\"Recognize interchange and<br/>servicing revenue"/]
      P_NETWORK_RECON_001[\"Reconcile network<br/>settlement"/]
      P_FRAUD_003[\"Respond to account<br/>takeover event"/]
      P_INFOSEC_012[\"Rotate and retire<br/>cardholder data encryption<br/>keys"/]
      P_COMPLIANCE_003[\"Screen for sanctions and<br/>watchlists"/]
      P_DIGITAL_002[\"Serve digital self-service<br/>transaction"/]
      P_REWARDS_004[\"Serve redemption catalog<br/>and fulfill orders"/]
    end
  end

  subgraph grp_System["System"]
    direction LR
    SYS_CORE_LEDGER["Core Card Ledger"]
  end

  P_ORIG_006 -->|"supports"| CAP_ORIG_06
  P_ORIG_007 -->|"supports"| CAP_ORIG_07
  P_ORIG_008 -->|"supports"| CAP_ORIG_08
  P_ORIG_008 -->|"supports"| CAP_PAY_07
  P_CREDIT_003 -->|"supports"| CAP_CRED_03
  P_CREDIT_004 -->|"supports"| CAP_CRED_03
  P_CREDIT_004 -->|"supports"| CAP_ORIG_05
  P_CREDIT_007 -->|"supports"| CAP_CRED_06
  P_CREDIT_008 -->|"supports"| CAP_CRED_07
  P_PAYMENTS_001 -->|"supports"| CAP_PAY_01
  P_PAYMENTS_001 -->|"supports"| CAP_CRED_06
  P_PAYMENTS_002 -->|"supports"| CAP_PAY_02
  P_PAYMENTS_002 -->|"supports"| CAP_PAY_08
  P_CARD_PMT_001 -->|"supports"| CAP_PAY_03
  P_PAYMENTS_003 -->|"supports"| CAP_PAY_04
  P_PAYMENTS_004 -->|"supports"| CAP_PAY_07
  P_PAYMENTS_005 -->|"supports"| CAP_PART_02
  P_NETWORK_RECON_001 -->|"supports"| CAP_PAY_06
  P_INTERCHANGE_POST_001 -->|"supports"| CAP_PAY_05
  P_INTERCHANGE_POST_001 -->|"supports"| CAP_FIN_02
  P_SETTLEMENT_001 -->|"supports"| CAP_PAY_05
  P_SETTLEMENT_001 -->|"supports"| CAP_FIN_03
  P_SETTLEMENT_003 -->|"supports"| CAP_PAY_06
  P_SERVICING_001 -->|"supports"| CAP_BILL_01
  P_STMT_GEN_001 -->|"supports"| CAP_BILL_02
  P_STMT_GEN_001 -->|"supports"| CAP_BILL_04
  P_SERVICING_003 -->|"supports"| CAP_BILL_05
  P_CUST_INQ_001 -->|"supports"| CAP_SERV_01
  P_CUST_INQ_001 -->|"supports"| CAP_SERV_02
  P_SERVICING_004 -->|"supports"| CAP_SERV_02
  P_SERVICING_008 -->|"supports"| CAP_SERV_07
  P_REWARDS_001 -->|"supports"| CAP_BILL_04
  P_REWARDS_002 -->|"supports"| CAP_BILL_04
  P_DIGITAL_002 -->|"supports"| CAP_SERV_03
  P_FRAUD_001 -->|"supports"| CAP_FRAUD_01
  P_FRAUD_003 -->|"supports"| CAP_FRAUD_06
  P_DISPUTE_001 -->|"supports"| CAP_FRAUD_03
  P_DISPUTE_002 -->|"supports"| CAP_FRAUD_04
  P_DISPUTE_003 -->|"supports"| CAP_FRAUD_04
  P_DISPUTE_004 -->|"supports"| CAP_FRAUD_03
  P_DISPUTE_004 -->|"supports"| CAP_SERV_04
  P_DELQ_001 -->|"supports"| CAP_COLL_01
  P_COLLECTIONS_001 -->|"supports"| CAP_COLL_01
  P_COLLECTIONS_003 -->|"supports"| CAP_COLL_03
  P_COLLECTIONS_004 -->|"supports"| CAP_COLL_04
  P_COLLECTIONS_004 -->|"supports"| CAP_FIN_01
  P_COLLECTIONS_005 -->|"supports"| CAP_COLL_08
  P_COLLECTIONS_006 -->|"supports"| CAP_COLL_09
  P_RECOVERY_003 -->|"supports"| CAP_COLL_06
  P_RECOVERY_004 -->|"supports"| CAP_COLL_06
  P_TPS_001 -->|"supports"| CAP_TPS_01
  P_TPS_002 -->|"supports"| CAP_TPS_02
  P_TPS_002 -->|"supports"| CAP_DATA_02
  P_TPS_003 -->|"supports"| CAP_TPS_02
  P_GL_CLOSE_001 -->|"supports"| CAP_FIN_01
  P_FINANCE_001 -->|"supports"| CAP_FIN_02
  P_COMPLIANCE_003 -->|"supports"| CAP_RGOV_07
  P_DATAENG_001 -->|"supports"| CAP_DATA_02
  P_PRODUCT_001 -->|"supports"| CAP_PROD_01
  P_PRODUCT_001 -->|"supports"| CAP_PROD_02
  P_PRODUCT_003 -->|"supports"| CAP_PROD_05
  P_PRODUCT_004 -->|"supports"| CAP_PROD_05
  P_SERVICING_011 -->|"supports"| CAP_SERV_02
  P_SERVICING_012 -->|"supports"| CAP_SERV_02
  P_SETTLEMENT_004 -->|"supports"| CAP_PAY_05
  P_SETTLEMENT_004 -->|"supports"| CAP_FIN_02
  P_LENDING_016 -->|"supports"| CAP_LEND_02_01
  P_LENDING_016 -->|"supports"| CAP_LEND_02_02
  P_SERVICING_013 -->|"supports"| CAP_SERV_10
  P_SERVICING_015 -->|"supports"| CAP_SERV_11
  P_SERVICING_016 -->|"supports"| CAP_BILL_06
  P_PAYMENTS_006 -->|"supports"| CAP_PAY_01_04
  P_PAYMENTS_008 -->|"supports"| CAP_PAY_03_01
  P_PAYMENTS_009 -->|"supports"| CAP_PAY_03_01
  P_PAYMENTS_010 -->|"supports"| CAP_PAY_03_02
  P_REWARDS_004 -->|"supports"| CAP_BILL_04_02
  P_REWARDS_004 -->|"supports"| CAP_BILL_04_03
  P_FRAUD_007 -->|"supports"| CAP_FRAUD_08
  P_COMPLIANCE_007 -->|"supports"| CAP_RGOV_07_02
  P_PAYMENTS_001 -->|"supports"| CAP_PAY_01_01
  P_PAYMENTS_001 -->|"supports"| CAP_PAY_01_02
  P_PAYMENTS_001 -->|"supports"| CAP_PAY_01_03
  P_PAYMENTS_001 -->|"supports"| CAP_PAY_01_05
  P_FRAUD_001 -->|"supports"| CAP_PAY_01_02
  P_CARD_PMT_001 -->|"supports"| CAP_PAY_03_01
  P_REWARDS_001 -->|"supports"| CAP_BILL_04_01
  P_REWARDS_002 -->|"supports"| CAP_BILL_04_02
  P_DISPUTE_002 -->|"supports"| CAP_FRAUD_04_01
  P_DISPUTE_003 -->|"supports"| CAP_FRAUD_04_02
  P_COLLECTIONS_003 -->|"supports"| CAP_COLL_03_01
  P_RECOVERY_003 -->|"supports"| CAP_COLL_06_01
  P_RECOVERY_004 -->|"supports"| CAP_COLL_06_02
  P_COMPLIANCE_003 -->|"supports"| CAP_RGOV_07_01
  P_CREDIT_003 -->|"supports"| CAP_CRED_03_01
  P_CREDIT_004 -->|"supports"| CAP_CRED_03_02
  P_SERVICING_004 -->|"supports"| CAP_SERV_02_01
  P_SERVICING_012 -->|"supports"| CAP_SERV_02_02
  P_SERVICING_011 -->|"supports"| CAP_SERV_02_03
  P_CUST_INQ_001 -->|"supports"| CAP_SERV_01_01
  P_CUST_INQ_001 -->|"supports"| CAP_SERV_01_02
  P_PAYMENTS_006 -->|"supports"| CAP_PAY_01
  P_PAYMENTS_008 -->|"supports"| CAP_PAY_03
  P_PAYMENTS_009 -->|"supports"| CAP_PAY_03
  P_PAYMENTS_010 -->|"supports"| CAP_PAY_03
  P_REWARDS_004 -->|"supports"| CAP_BILL_04
  P_COMPLIANCE_007 -->|"supports"| CAP_RGOV_07
  P_LENDING_016 -->|"supports"| CAP_LEND_02
  P_DATAGOV_007 -->|"supports"| CAP_DATA_10
  P_INFOSEC_012 -->|"supports"| CAP_SEC_04_03

  classDef s_capabilities__capabilities fill:#ddd6fe,stroke:#6d28d9,color:#0f172a,stroke-width:1.4px;
  classDef s_processes__processes fill:#bae6fd,stroke:#0369a1,color:#0f172a,stroke-width:1.4px;
  classDef s_systems__systems fill:#c7d6ff,stroke:#4338ca,color:#0f172a,stroke-width:1.4px;
  class CAP_BILL_01,CAP_BILL_02,CAP_BILL_04,CAP_BILL_04_01,CAP_BILL_04_02,CAP_BILL_04_03,CAP_BILL_05,CAP_BILL_06,CAP_COLL_01,CAP_COLL_03,CAP_COLL_03_01,CAP_COLL_04,CAP_COLL_06,CAP_COLL_06_01,CAP_COLL_06_02,CAP_COLL_08,CAP_COLL_09,CAP_CRED_03,CAP_CRED_03_01,CAP_CRED_03_02,CAP_CRED_06,CAP_CRED_07,CAP_DATA_02,CAP_DATA_10,CAP_FIN_01,CAP_FIN_02,CAP_FIN_03,CAP_FRAUD_01,CAP_FRAUD_03,CAP_FRAUD_04,CAP_FRAUD_04_01,CAP_FRAUD_04_02,CAP_FRAUD_06,CAP_FRAUD_08,CAP_LEND_02,CAP_LEND_02_01,CAP_LEND_02_02,CAP_ORIG_05,CAP_ORIG_06,CAP_ORIG_07,CAP_ORIG_08,CAP_PART_02,CAP_PAY_01,CAP_PAY_01_01,CAP_PAY_01_02,CAP_PAY_01_03,CAP_PAY_01_04,CAP_PAY_01_05,CAP_PAY_02,CAP_PAY_03,CAP_PAY_03_01,CAP_PAY_03_02,CAP_PAY_04,CAP_PAY_05,CAP_PAY_06,CAP_PAY_07,CAP_PAY_08,CAP_PROD_01,CAP_PROD_02,CAP_PROD_05,CAP_RGOV_07,CAP_RGOV_07_01,CAP_RGOV_07_02,CAP_SEC_04_03,CAP_SERV_01,CAP_SERV_01_01,CAP_SERV_01_02,CAP_SERV_02,CAP_SERV_02_01,CAP_SERV_02_02,CAP_SERV_02_03,CAP_SERV_03,CAP_SERV_04,CAP_SERV_07,CAP_SERV_10,CAP_SERV_11,CAP_TPS_01,CAP_TPS_02 s_capabilities__capabilities;
  class P_CARD_PMT_001,P_COLLECTIONS_001,P_COLLECTIONS_003,P_COLLECTIONS_004,P_COLLECTIONS_005,P_COLLECTIONS_006,P_COMPLIANCE_003,P_COMPLIANCE_007,P_CREDIT_003,P_CREDIT_004,P_CREDIT_007,P_CREDIT_008,P_CUST_INQ_001,P_DATAENG_001,P_DATAGOV_007,P_DELQ_001,P_DIGITAL_002,P_DISPUTE_001,P_DISPUTE_002,P_DISPUTE_003,P_DISPUTE_004,P_FINANCE_001,P_FRAUD_001,P_FRAUD_003,P_FRAUD_007,P_GL_CLOSE_001,P_INFOSEC_012,P_INTERCHANGE_POST_001,P_LENDING_016,P_NETWORK_RECON_001,P_ORIG_006,P_ORIG_007,P_ORIG_008,P_PAYMENTS_001,P_PAYMENTS_002,P_PAYMENTS_003,P_PAYMENTS_004,P_PAYMENTS_005,P_PAYMENTS_006,P_PAYMENTS_008,P_PAYMENTS_009,P_PAYMENTS_010,P_PRODUCT_001,P_PRODUCT_003,P_PRODUCT_004,P_RECOVERY_003,P_RECOVERY_004,P_REWARDS_001,P_REWARDS_002,P_REWARDS_004,P_SERVICING_001,P_SERVICING_003,P_SERVICING_004,P_SERVICING_008,P_SERVICING_011,P_SERVICING_012,P_SERVICING_013,P_SERVICING_015,P_SERVICING_016,P_SETTLEMENT_001,P_SETTLEMENT_003,P_SETTLEMENT_004,P_STMT_GEN_001,P_TPS_001,P_TPS_002,P_TPS_003 s_processes__processes;
  class SYS_CORE_LEDGER s_systems__systems;
  classDef boundary1 fill:#e7ebf6,stroke:#8f9bb5,color:#3b4a6b;
  class grp_Process__Primary,grp_Process__Supporting boundary1;
  classDef boundary2 fill:#f3f5fb,stroke:#8f9bb5,color:#3b4a6b;
  class grp_Capability,grp_Process,grp_System boundary2;
```

The same view as the app draws it, written beside the Mermaid by `terrane render`:

![Core Card Ledger — Processes and Capabilities](../svg/system-processes--sys-core-ledger.svg)

**Hue is the entity type.**

| | Entity type |
|---|---|
| `#6d28d9` | capabilities |
| `#0369a1` | processes |
| `#4338ca` | systems |

145 entities, 109 relationships. Generated from the model; edit the model, not this file.

> 145 entities on an architecture diagram. Past about 40 this has become a landscape: narrow the scope, or mark it `kind: map`.
