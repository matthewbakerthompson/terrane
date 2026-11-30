# Document management and archive — Processes and Capabilities

One system, every process that uses it grouped by its role, Primary or Supporting, and the capabilities those processes support: what changing the system would touch.

```mermaid
%%{init: {'flowchart': {'curve': 'basis'}} }%%
flowchart LR
  %% Document management and archive — Processes and Capabilities
  %% Generated from the model by `terrane render`. Do not edit by hand.

  subgraph grp_Capability["Capability"]
    direction LR
    CAP_SERV_11{{"Account Closure"}}
    CAP_COLL_06{{"Account Legal Status<br/>Management"}}
    CAP_SERV_02{{"Account Maintenance"}}
    CAP_ORIG_05{{"Adverse Action<br/>Notification"}}
    CAP_COLL_06_01{{"Bankruptcy Processing"}}
    CAP_PART_02{{"Card Network Relationship"}}
    CAP_TPS_05{{"Client Oversight Support"}}
    CAP_PART_05{{"Co-Brand Partner<br/>Management"}}
    CAP_LEND_06_01{{"Collateral Repossession"}}
    CAP_COLL_06_03{{"Collection Litigation"}}
    CAP_COLL_07{{"Collections Compliance<br/>Oversight"}}
    CAP_SERV_04{{"Correspondence Management"}}
    CAP_CRED_03_02{{"Credit Line Decrease"}}
    CAP_CRED_03{{"Credit Line Management"}}
    CAP_LEND_01{{"Dealer Program Management"}}
    CAP_COLL_03{{"Debt Resolution Management"}}
    CAP_COLL_06_02{{"Deceased Account Handling"}}
    CAP_DEP_04{{"Deposit Account Servicing"}}
    CAP_DEP_05{{"Deposit Insurance<br/>Administration"}}
    CAP_DEP_04_01{{"Deposit Interest Accrual"}}
    CAP_DEP_04_02{{"Deposit Maturity<br/>Management"}}
    CAP_DEP_01{{"Deposit Product Management"}}
    CAP_FRAUD_03{{"Dispute Intake"}}
    CAP_STRAT_04{{"Enterprise Architecture<br/>Management"}}
    CAP_RGOV_07{{"Financial Crime Compliance"}}
    CAP_RGOV_10{{"Internal Audit"}}
    CAP_MERCH_01{{"ISO Program Management"}}
    CAP_CORP_03{{"Legal Counsel"}}
    CAP_LEGAL_01{{"Litigation Management"}}
    CAP_LEND_03{{"Loan Boarding"}}
    CAP_ACQ_04{{"Marketing Material Review"}}
    CAP_MERCH_05{{"Merchant Chargeback<br/>Processing"}}
    CAP_MERCH_02_01{{"Merchant Credit<br/>Underwriting"}}
    CAP_MERCH_02{{"Merchant Underwriting"}}
    CAP_PART_05_01{{"Partner Agreement<br/>Management"}}
    CAP_RGOV_11{{"Policy Management"}}
    CAP_TPS_02{{"Portfolio Conversion"}}
    CAP_PROD_05{{"Product Lifecycle<br/>Management"}}
    CAP_PROD_03{{"Product Terms Management"}}
    CAP_DATA_07{{"Records Management"}}
    CAP_RGOV_05{{"Regulatory Examination<br/>Management"}}
    CAP_LEND_06{{"Repossession Management"}}
    CAP_SERV_02_03{{"Secured Card Collateral<br/>Administration"}}
    CAP_SERV_02_02{{"Servicemember Protections"}}
    CAP_PART_03{{"Servicing Client<br/>Contracting"}}
    CAP_SERV_06{{"Servicing Knowledge<br/>Management"}}
    CAP_COLL_03_02{{"Settlement Offers"}}
    CAP_TECH_01{{"Solution Delivery"}}
    CAP_PART_01{{"Sponsor Bank Relationship"}}
    CAP_BILL_03{{"Statement Delivery"}}
    CAP_RGOV_07_03{{"Suspicious Activity<br/>Reporting"}}
  end

  subgraph grp_Process["Process"]
    direction LR
    subgraph grp_Process__Primary["Primary"]
      direction LR
      P_PRODUCT_002[\"Author and version<br/>disclosure"/]
      P_CLIENTMGMT_003[\"Draft and negotiate client<br/>servicing agreement"/]
      P_DATAGOV_004[\"Execute records retention<br/>and disposition"/]
      P_SERVICING_007[\"Generate and deliver<br/>required notice"/]
      P_ORIG_005[\"Issue adverse action<br/>notice"/]
      P_COLLECTIONS_007[\"Issue debt validation<br/>notice"/]
    end
    subgraph grp_Process__Supporting["Supporting"]
      direction LR
      P_DEPOSITS_008[\"Administer deposit<br/>insurance records and<br/>escheatment"/]
      P_SERVICING_011[\"Administer secured card<br/>deposit lifecycle"/]
      P_SERVICING_012[\"Apply servicemember and<br/>military lending<br/>protections"/]
      P_LENDING_012[\"Assign repossession and<br/>send required notices"/]
      P_MERCHANT_002[\"Capture merchant<br/>application"/]
      P_SERVICING_015[\"Close account and settle<br/>final balance"/]
      P_RISK_003[\"Coordinate regulatory<br/>examination"/]
      P_APPDEV_009[\"Decommission an<br/>application"/]
      P_TPS_003[\"Deconvert client portfolio"/]
      P_SERVICING_002[\"Deliver and archive<br/>statement"/]
      P_CREDIT_004[\"Execute credit line<br/>decrease or account action"/]
      P_DISPUTE_004[\"Finalize dispute<br/>determination and notify"/]
      P_PARTNERSHIPS_001[\"Fulfill issuing bank<br/>oversight obligations"/]
      P_RECOVERY_003[\"Handle bankruptcy<br/>notification"/]
      P_RECOVERY_004[\"Handle deceased cardholder<br/>and estate"/]
      P_PAYMENTS_005[\"Implement network mandate<br/>release"/]
      P_COMPLIANCE_004[\"Investigate and file<br/>suspicious activity report"/]
      P_SERVICING_009[\"Maintain servicing<br/>knowledge content"/]
      P_PARTNERSHIPS_002[\"Manage co-brand program<br/>agreement"/]
      P_COLLECTIONS_008[\"Negotiate settlement offer"/]
      P_MERCHANT_001[\"Onboard and oversee ISO or<br/>agent"/]
      P_RISK_004[\"Open, staff and reserve<br/>litigation matters"/]
      P_RISK_006[\"Plan and execute<br/>risk-based audit<br/>engagements"/]
      P_MERCHANT_008[\"Process acquiring<br/>chargeback"/]
      P_DISPUTE_001[\"Process cardholder dispute<br/>claim"/]
      P_DEPOSITS_007[\"Process CD maturity,<br/>renewal, and early<br/>withdrawal"/]
      P_DEPOSITS_006[\"Produce deposit tax<br/>reporting"/]
      P_CLIENTMGMT_001[\"Qualify, price, and<br/>contract servicing client"/]
      P_LENDING_001[\"Recruit, vet, and contract<br/>dealer"/]
      P_RECOVERY_006[\"Refer account to legal and<br/>manage litigation"/]
      P_PRODUCT_004[\"Retire or migrate product"/]
      P_LENDING_005[\"Review contract package<br/>and clear stipulations"/]
      P_MARKETING_004[\"Review marketing creative<br/>for compliance"/]
      P_RISK_007[\"Run the annual policy<br/>review and attestation<br/>cycle"/]
      P_DEPOSITS_001[\"Set deposit rates and<br/>product terms"/]
      P_TPS_007[\"Support client audit or<br/>examination"/]
    end
  end

  subgraph grp_System["System"]
    direction LR
    SYS_DOC["Document management and<br/>archive"]
  end

  P_MARKETING_004 -->|"supports"| CAP_ACQ_04
  P_ORIG_005 -->|"supports"| CAP_ORIG_05
  P_CREDIT_004 -->|"supports"| CAP_CRED_03
  P_CREDIT_004 -->|"supports"| CAP_ORIG_05
  P_PAYMENTS_005 -->|"supports"| CAP_PART_02
  P_SERVICING_002 -->|"supports"| CAP_BILL_03
  P_SERVICING_007 -->|"supports"| CAP_SERV_04
  P_SERVICING_009 -->|"supports"| CAP_SERV_06
  P_DISPUTE_001 -->|"supports"| CAP_FRAUD_03
  P_DISPUTE_004 -->|"supports"| CAP_FRAUD_03
  P_DISPUTE_004 -->|"supports"| CAP_SERV_04
  P_COLLECTIONS_007 -->|"supports"| CAP_COLL_07
  P_RECOVERY_003 -->|"supports"| CAP_COLL_06
  P_RECOVERY_004 -->|"supports"| CAP_COLL_06
  P_TPS_003 -->|"supports"| CAP_TPS_02
  P_TPS_007 -->|"supports"| CAP_TPS_05
  P_COMPLIANCE_004 -->|"supports"| CAP_RGOV_07
  P_RISK_003 -->|"supports"| CAP_RGOV_05
  P_DATAGOV_004 -->|"supports"| CAP_DATA_07
  P_PRODUCT_002 -->|"supports"| CAP_PROD_03
  P_PRODUCT_004 -->|"supports"| CAP_PROD_05
  P_SERVICING_011 -->|"supports"| CAP_SERV_02
  P_SERVICING_012 -->|"supports"| CAP_SERV_02
  P_PARTNERSHIPS_001 -->|"supports"| CAP_PART_01
  P_APPDEV_009 -->|"supports"| CAP_TECH_01
  P_APPDEV_009 -->|"supports"| CAP_STRAT_04
  P_APPDEV_009 -->|"supports"| CAP_DATA_07
  P_LENDING_001 -->|"supports"| CAP_LEND_01
  P_LENDING_005 -->|"supports"| CAP_LEND_03
  P_LENDING_012 -->|"supports"| CAP_LEND_06_01
  P_MERCHANT_001 -->|"supports"| CAP_MERCH_01
  P_MERCHANT_002 -->|"supports"| CAP_MERCH_02_01
  P_MERCHANT_008 -->|"supports"| CAP_MERCH_05
  P_DEPOSITS_001 -->|"supports"| CAP_DEP_01
  P_DEPOSITS_006 -->|"supports"| CAP_DEP_04_01
  P_DEPOSITS_007 -->|"supports"| CAP_DEP_04_02
  P_DEPOSITS_008 -->|"supports"| CAP_DEP_05
  P_SERVICING_015 -->|"supports"| CAP_SERV_11
  P_COLLECTIONS_008 -->|"supports"| CAP_COLL_03_02
  P_RECOVERY_006 -->|"supports"| CAP_COLL_06_03
  P_PARTNERSHIPS_002 -->|"supports"| CAP_PART_05_01
  P_CLIENTMGMT_001 -->|"supports"| CAP_PART_03
  P_RECOVERY_003 -->|"supports"| CAP_COLL_06_01
  P_RECOVERY_004 -->|"supports"| CAP_COLL_06_02
  P_COMPLIANCE_004 -->|"supports"| CAP_RGOV_07_03
  P_CREDIT_004 -->|"supports"| CAP_CRED_03_02
  P_SERVICING_012 -->|"supports"| CAP_SERV_02_02
  P_SERVICING_011 -->|"supports"| CAP_SERV_02_03
  P_COLLECTIONS_008 -->|"supports"| CAP_COLL_03
  P_RECOVERY_006 -->|"supports"| CAP_COLL_06
  P_PARTNERSHIPS_002 -->|"supports"| CAP_PART_05
  P_LENDING_012 -->|"supports"| CAP_LEND_06
  P_MERCHANT_002 -->|"supports"| CAP_MERCH_02
  P_DEPOSITS_006 -->|"supports"| CAP_DEP_04
  P_DEPOSITS_007 -->|"supports"| CAP_DEP_04
  P_CLIENTMGMT_003 -->|"supports"| CAP_CORP_03
  P_RISK_004 -->|"supports"| CAP_LEGAL_01
  P_RISK_006 -->|"supports"| CAP_RGOV_10
  P_RISK_007 -->|"supports"| CAP_RGOV_11

  classDef s_capabilities__capabilities fill:#ddd6fe,stroke:#6d28d9,color:#0f172a,stroke-width:1.4px;
  classDef s_processes__processes fill:#bae6fd,stroke:#0369a1,color:#0f172a,stroke-width:1.4px;
  classDef s_systems__systems fill:#c7d6ff,stroke:#4338ca,color:#0f172a,stroke-width:1.4px;
  class CAP_ACQ_04,CAP_BILL_03,CAP_COLL_03,CAP_COLL_03_02,CAP_COLL_06,CAP_COLL_06_01,CAP_COLL_06_02,CAP_COLL_06_03,CAP_COLL_07,CAP_CORP_03,CAP_CRED_03,CAP_CRED_03_02,CAP_DATA_07,CAP_DEP_01,CAP_DEP_04,CAP_DEP_04_01,CAP_DEP_04_02,CAP_DEP_05,CAP_FRAUD_03,CAP_LEGAL_01,CAP_LEND_01,CAP_LEND_03,CAP_LEND_06,CAP_LEND_06_01,CAP_MERCH_01,CAP_MERCH_02,CAP_MERCH_02_01,CAP_MERCH_05,CAP_ORIG_05,CAP_PART_01,CAP_PART_02,CAP_PART_03,CAP_PART_05,CAP_PART_05_01,CAP_PROD_03,CAP_PROD_05,CAP_RGOV_05,CAP_RGOV_07,CAP_RGOV_07_03,CAP_RGOV_10,CAP_RGOV_11,CAP_SERV_02,CAP_SERV_02_02,CAP_SERV_02_03,CAP_SERV_04,CAP_SERV_06,CAP_SERV_11,CAP_STRAT_04,CAP_TECH_01,CAP_TPS_02,CAP_TPS_05 s_capabilities__capabilities;
  class P_APPDEV_009,P_CLIENTMGMT_001,P_CLIENTMGMT_003,P_COLLECTIONS_007,P_COLLECTIONS_008,P_COMPLIANCE_004,P_CREDIT_004,P_DATAGOV_004,P_DEPOSITS_001,P_DEPOSITS_006,P_DEPOSITS_007,P_DEPOSITS_008,P_DISPUTE_001,P_DISPUTE_004,P_LENDING_001,P_LENDING_005,P_LENDING_012,P_MARKETING_004,P_MERCHANT_001,P_MERCHANT_002,P_MERCHANT_008,P_ORIG_005,P_PARTNERSHIPS_001,P_PARTNERSHIPS_002,P_PAYMENTS_005,P_PRODUCT_002,P_PRODUCT_004,P_RECOVERY_003,P_RECOVERY_004,P_RECOVERY_006,P_RISK_003,P_RISK_004,P_RISK_006,P_RISK_007,P_SERVICING_002,P_SERVICING_007,P_SERVICING_009,P_SERVICING_011,P_SERVICING_012,P_SERVICING_015,P_TPS_003,P_TPS_007 s_processes__processes;
  class SYS_DOC s_systems__systems;
  classDef boundary1 fill:#e7ebf6,stroke:#8f9bb5,color:#3b4a6b;
  class grp_Process__Primary,grp_Process__Supporting boundary1;
  classDef boundary2 fill:#f3f5fb,stroke:#8f9bb5,color:#3b4a6b;
  class grp_Capability,grp_Process,grp_System boundary2;
```

The same view as the app draws it, written beside the Mermaid by `terrane render`:

![Document management and archive — Processes and Capabilities](../svg/system-processes--sys-doc.svg)

**Hue is the entity type.**

| | Entity type |
|---|---|
| `#6d28d9` | capabilities |
| `#0369a1` | processes |
| `#4338ca` | systems |

94 entities, 59 relationships. Generated from the model; edit the model, not this file.

> 94 entities on an architecture diagram. Past about 40 this has become a landscape: narrow the scope, or mark it `kind: map`.
