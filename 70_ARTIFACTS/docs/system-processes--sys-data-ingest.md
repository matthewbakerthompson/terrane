# Enterprise Data Ingestion Hub — Processes and Capabilities

One system, every process that uses it grouped by its role, Primary or Supporting, and the capabilities those processes support: what changing the system would touch.

```mermaid
%%{init: {'flowchart': {'curve': 'basis'}} }%%
flowchart LR
  %% Enterprise Data Ingestion Hub — Processes and Capabilities
  %% Generated from the model by `terrane render`. Do not edit by hand.

  subgraph grp_Capability["Capability"]
    direction LR
    CAP_DATA_06{{"AI/ML Model Operations"}}
    CAP_DATA_04{{"Business Intelligence"}}
    CAP_STRAT_03{{"Business Performance<br/>Management"}}
    CAP_ACQ_03{{"Campaign Execution"}}
    CAP_ACQ_05{{"Campaign Performance<br/>Analysis"}}
    CAP_TECH_02_02{{"Capacity Management"}}
    CAP_COLL_05{{"Charged-Off Debt Recovery"}}
    CAP_TPS_03{{"Client Reporting"}}
    CAP_PART_04{{"Client Service Level<br/>Management"}}
    CAP_PART_05{{"Co-Brand Partner<br/>Management"}}
    CAP_RGOV_06{{"Complaint Oversight"}}
    CAP_RGOV_03{{"Compliance Testing"}}
    CAP_CRED_05{{"Credit Loss Forecasting"}}
    CAP_CRED_02{{"Credit Model Development"}}
    CAP_DATA_01{{"Data Governance"}}
    CAP_DATA_02{{"Data Integration"}}
    CAP_DATA_09{{"Data Model Management"}}
    CAP_DATA_03{{"Data Quality Management"}}
    CAP_DATA_11{{"Database Management"}}
    CAP_COLL_01{{"Delinquency Treatment<br/>Strategy"}}
    CAP_RGOV_09{{"Fair Lending Monitoring"}}
    CAP_RGOV_07{{"Financial Crime Compliance"}}
    CAP_STRAT_01{{"Market Analysis"}}
    CAP_DATA_05{{"Metadata Management"}}
    CAP_RGOV_08{{"Model Risk Governance"}}
    CAP_FRAUD_07{{"Network Fraud Reporting"}}
    CAP_PAY_05{{"Network Settlement"}}
    CAP_ACQ_02{{"Offer Management"}}
    CAP_PART_05_02{{"Partner Revenue Share<br/>Settlement"}}
    CAP_TPS_02{{"Portfolio Conversion"}}
    CAP_CRED_04{{"Portfolio Risk Monitoring"}}
    CAP_STRAT_05{{"Portfolio Transaction<br/>Management"}}
    CAP_ACQ_01{{"Prospect Management"}}
    CAP_FIN_04{{"Regulatory Report<br/>Management"}}
    CAP_FIN_02{{"Revenue Accounting"}}
    CAP_PROD_04{{"Rewards Program Design"}}
    CAP_RGOV_01{{"Risk Appetite Management"}}
    CAP_SERV_08{{"Servicing Quality<br/>Monitoring"}}
    CAP_RGOV_07_02{{"Transaction Monitoring"}}
    CAP_CORP_06{{"Workforce Planning"}}
  end

  subgraph grp_Process["Process"]
    direction LR
    subgraph grp_Process__Primary["Primary"]
      direction LR
      P_STRATEGY_004[\"Assess competitor and<br/>portfolio economics for<br/>new client opportunities"/]
      P_DATAENG_003[\"Build and certify<br/>management reports and<br/>dashboards"/]
      P_STRATEGY_005[\"Cascade scorecard targets<br/>and run the monthly<br/>performance review"/]
      P_CREDIT_005[\"Conduct monthly portfolio<br/>credit review"/]
      P_STRATEGY_001[\"Evaluate and execute<br/>portfolio transaction"/]
      P_DATAENG_001[\"Ingest and integrate<br/>source data"/]
      P_DATAGOV_002[\"Measure and remediate data<br/>quality"/]
      P_SETTLEMENT_004[\"Monitor and optimize<br/>interchange qualification"/]
      P_REG_DATA_PREP_001[\"Prepare regulatory<br/>reporting data"/]
      P_MARKETING_005[\"Review campaign<br/>performance and adjust<br/>targeting"/]
    end
    subgraph grp_Process__Supporting["Supporting"]
      direction LR
      P_CREDIT_009[\"Acquire and refresh credit<br/>bureau data"/]
      P_COMPLIANCE_005[\"Analyze complaint signal<br/>for conduct risk"/]
      P_COLLECTIONS_001[\"Assign delinquency<br/>treatment strategy"/]
      P_MARKETING_001[\"Build and permission<br/>prospect list"/]
      P_STRATEGY_003[\"Build the annual headcount<br/>and location plan"/]
      P_PARTNERSHIPS_003[\"Calculate and settle<br/>partner revenue share"/]
      P_RISK_005[\"Calibrate risk appetite<br/>limits and escalate<br/>breaches"/]
      P_FINANCE_003[\"Compile, certify, and file<br/>regulatory reports"/]
      P_TPS_002[\"Convert client portfolio"/]
      P_TPS_003[\"Deconvert client portfolio"/]
      P_DATAENG_002[\"Deploy and monitor<br/>production model"/]
      P_PRODUCT_005[\"Design rewards program and<br/>earn structure"/]
      P_CREDIT_002[\"Develop and validate<br/>credit model"/]
      P_TPS_005[\"Exchange client data feed"/]
      P_MARKETING_003[\"Execute acquisition<br/>campaign"/]
      P_COMPLIANCE_002[\"Execute compliance<br/>monitoring test"/]
      P_RECOVERY_002[\"Execute debt sale"/]
      P_DATAGOV_006[\"Extend and approve logical<br/>data model changes"/]
      P_TECH_009[\"Forecast capacity for peak<br/>transaction periods"/]
      P_SERVICING_010[\"Monitor and score<br/>servicing interactions"/]
      P_COMPLIANCE_007[\"Monitor transactions for<br/>suspicious activity"/]
      P_DATAGOV_001[\"Onboard and classify data<br/>asset"/]
      P_TPS_004[\"Produce contracted client<br/>reporting"/]
      P_CREDIT_006[\"Produce loss forecast and<br/>allowance"/]
      P_DATAGOV_003[\"Publish metadata and<br/>lineage to catalog"/]
      P_CLIENTMGMT_002[\"Review client service<br/>levels and performance"/]
      P_FRAUD_005[\"Submit network fraud<br/>reporting"/]
      P_COMPLIANCE_006[\"Test credit decisions and<br/>pricing for fair lending"/]
      P_DATAENG_004[\"Test database restores<br/>against recovery<br/>objectives"/]
    end
  end

  subgraph grp_System["System"]
    direction LR
    SYS_DATA_INGEST["Enterprise Data Ingestion<br/>Hub<br/>[Service Bus · Snowflake Data Cloud]"]
  end

  P_MARKETING_001 -->|"supports"| CAP_ACQ_01
  P_MARKETING_003 -->|"supports"| CAP_ACQ_03
  P_MARKETING_005 -->|"supports"| CAP_ACQ_05
  P_CREDIT_002 -->|"supports"| CAP_CRED_02
  P_CREDIT_002 -->|"supports"| CAP_RGOV_08
  P_CREDIT_005 -->|"supports"| CAP_CRED_04
  P_CREDIT_006 -->|"supports"| CAP_CRED_05
  P_SERVICING_010 -->|"supports"| CAP_SERV_08
  P_FRAUD_005 -->|"supports"| CAP_FRAUD_07
  P_COLLECTIONS_001 -->|"supports"| CAP_COLL_01
  P_RECOVERY_002 -->|"supports"| CAP_COLL_05
  P_TPS_002 -->|"supports"| CAP_TPS_02
  P_TPS_002 -->|"supports"| CAP_DATA_02
  P_TPS_003 -->|"supports"| CAP_TPS_02
  P_TPS_004 -->|"supports"| CAP_TPS_03
  P_TPS_005 -->|"supports"| CAP_TPS_03
  P_TPS_005 -->|"supports"| CAP_DATA_02
  P_REG_DATA_PREP_001 -->|"supports"| CAP_FIN_04
  P_REG_DATA_PREP_001 -->|"supports"| CAP_DATA_03
  P_COMPLIANCE_002 -->|"supports"| CAP_RGOV_03
  P_COMPLIANCE_005 -->|"supports"| CAP_RGOV_06
  P_DATAGOV_001 -->|"supports"| CAP_DATA_01
  P_DATAGOV_002 -->|"supports"| CAP_DATA_03
  P_DATAGOV_003 -->|"supports"| CAP_DATA_05
  P_DATAENG_001 -->|"supports"| CAP_DATA_02
  P_DATAENG_002 -->|"supports"| CAP_DATA_06
  P_STRATEGY_001 -->|"supports"| CAP_STRAT_05
  P_CREDIT_009 -->|"supports"| CAP_CRED_04
  P_CREDIT_009 -->|"supports"| CAP_ACQ_02
  P_SETTLEMENT_004 -->|"supports"| CAP_PAY_05
  P_SETTLEMENT_004 -->|"supports"| CAP_FIN_02
  P_PRODUCT_005 -->|"supports"| CAP_PROD_04
  P_PARTNERSHIPS_003 -->|"supports"| CAP_PART_05_02
  P_CLIENTMGMT_002 -->|"supports"| CAP_PART_04
  P_COMPLIANCE_006 -->|"supports"| CAP_RGOV_09
  P_COMPLIANCE_007 -->|"supports"| CAP_RGOV_07_02
  P_FINANCE_003 -->|"supports"| CAP_FIN_04
  P_COMPLIANCE_007 -->|"supports"| CAP_RGOV_07
  P_PARTNERSHIPS_003 -->|"supports"| CAP_PART_05
  P_DATAENG_003 -->|"supports"| CAP_DATA_04
  P_DATAENG_004 -->|"supports"| CAP_DATA_11
  P_DATAGOV_006 -->|"supports"| CAP_DATA_09
  P_RISK_005 -->|"supports"| CAP_RGOV_01
  P_STRATEGY_003 -->|"supports"| CAP_CORP_06
  P_STRATEGY_004 -->|"supports"| CAP_STRAT_01
  P_STRATEGY_005 -->|"supports"| CAP_STRAT_03
  P_TECH_009 -->|"supports"| CAP_TECH_02_02

  classDef s_capabilities__capabilities fill:#ddd6fe,stroke:#6d28d9,color:#0f172a,stroke-width:1.4px;
  classDef s_processes__processes fill:#bae6fd,stroke:#0369a1,color:#0f172a,stroke-width:1.4px;
  classDef s_systems__systems fill:#c7d6ff,stroke:#4338ca,color:#0f172a,stroke-width:1.4px;
  class CAP_ACQ_01,CAP_ACQ_02,CAP_ACQ_03,CAP_ACQ_05,CAP_COLL_01,CAP_COLL_05,CAP_CORP_06,CAP_CRED_02,CAP_CRED_04,CAP_CRED_05,CAP_DATA_01,CAP_DATA_02,CAP_DATA_03,CAP_DATA_04,CAP_DATA_05,CAP_DATA_06,CAP_DATA_09,CAP_DATA_11,CAP_FIN_02,CAP_FIN_04,CAP_FRAUD_07,CAP_PART_04,CAP_PART_05,CAP_PART_05_02,CAP_PAY_05,CAP_PROD_04,CAP_RGOV_01,CAP_RGOV_03,CAP_RGOV_06,CAP_RGOV_07,CAP_RGOV_07_02,CAP_RGOV_08,CAP_RGOV_09,CAP_SERV_08,CAP_STRAT_01,CAP_STRAT_03,CAP_STRAT_05,CAP_TECH_02_02,CAP_TPS_02,CAP_TPS_03 s_capabilities__capabilities;
  class P_CLIENTMGMT_002,P_COLLECTIONS_001,P_COMPLIANCE_002,P_COMPLIANCE_005,P_COMPLIANCE_006,P_COMPLIANCE_007,P_CREDIT_002,P_CREDIT_005,P_CREDIT_006,P_CREDIT_009,P_DATAENG_001,P_DATAENG_002,P_DATAENG_003,P_DATAENG_004,P_DATAGOV_001,P_DATAGOV_002,P_DATAGOV_003,P_DATAGOV_006,P_FINANCE_003,P_FRAUD_005,P_MARKETING_001,P_MARKETING_003,P_MARKETING_005,P_PARTNERSHIPS_003,P_PRODUCT_005,P_RECOVERY_002,P_REG_DATA_PREP_001,P_RISK_005,P_SERVICING_010,P_SETTLEMENT_004,P_STRATEGY_001,P_STRATEGY_003,P_STRATEGY_004,P_STRATEGY_005,P_TECH_009,P_TPS_002,P_TPS_003,P_TPS_004,P_TPS_005 s_processes__processes;
  class SYS_DATA_INGEST s_systems__systems;
  classDef boundary1 fill:#e7ebf6,stroke:#8f9bb5,color:#3b4a6b;
  class grp_Process__Primary,grp_Process__Supporting boundary1;
  classDef boundary2 fill:#f3f5fb,stroke:#8f9bb5,color:#3b4a6b;
  class grp_Capability,grp_Process,grp_System boundary2;
```

The same view as the app draws it, written beside the Mermaid by `terrane render`:

![Enterprise Data Ingestion Hub — Processes and Capabilities](../svg/system-processes--sys-data-ingest.svg)

**Hue is the entity type.**

| | Entity type |
|---|---|
| `#6d28d9` | capabilities |
| `#0369a1` | processes |
| `#4338ca` | systems |

80 entities, 47 relationships. Generated from the model; edit the model, not this file.

> 80 entities on an architecture diagram. Past about 40 this has become a landscape: narrow the scope, or mark it `kind: map`.
