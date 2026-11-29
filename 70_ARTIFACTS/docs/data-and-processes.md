# Processes That Touch Restricted Data

Every process that reads or changes a Restricted data asset, with the kind of access on the line. This is the list a data protection review starts from, kept current from the model rather than gathered by interview.

```mermaid
%%{init: {'flowchart': {'curve': 'basis'}} }%%
flowchart LR
  %% Processes That Touch Restricted Data
  %% Generated from the model by `terrane render`. Do not edit by hand.

  subgraph grp_Data_Asset["Data Asset"]
    direction LR
    DA_AUTH_LOG[("Authorization log")]
    DA_CARD_ACCOUNT[("Card account master")]
    DA_CARDSVC_OPERATIONAL[("Card Servicing operational<br/>data")]
    DA_TRANSACTION[("Card transaction history")]
    DA_COLLECT_OPERATIONAL[("Collections Workspace<br/>operational data")]
    DA_APPLICATION[("Credit application record")]
    DA_BUREAU_FILE[("Credit bureau furnishing<br/>file")]
    DA_CUST360_CURATED[("Customer 360 curated<br/>dataset")]
    DA_CREDIT_PROFILE[("Customer credit profile")]
    DA_CUSTOMER_CONSENT[("Customer privacy choice<br/>record")]
    DA_CUSTOMER_PROFILE[("Customer profile")]
    DA_DEPOSIT_ACCOUNT[("Deposit account and CD<br/>record")]
    DA_DISPUTES_VENDOR_FEED[("Dispute Management<br/>Platform vendor feed")]
    DA_EMPLOYEE_MASTER[("Employee master record")]
    DA_FIRM_OFFER[("Firm offer register")]
    DA_FRAUD_CASE[("Fraud case file")]
    DA_LENDING_OPERATIONAL[("Installment Lending<br/>operational data")]
    DA_LOAN_ACCOUNT[("Installment loan account")]
    DA_LEGAL_MATTER[("Legal matter file")]
    DA_SCREENING_OUTCOMES[("NICE Actimize Screening<br/>outcomes")]
    DA_PARTY_MASTER[("Party master record")]
    DA_PAYMENT_INSTR[("Payment instructions")]
    DA_RECORDS_ARCHIVE[("Records retention schedule<br/>and document archive")]
    DA_SECURITY_EVENT_LOG[("Security event and<br/>incident log")]
    DA_SAR_FILINGS[("Suspicious activity report<br/>filings")]
  end

  subgraph grp_Process["Process"]
    direction LR
    P_DEPOSITS_005[\"Accrue and pay deposit<br/>interest"/]
    P_DEPOSITS_008[\"Administer deposit<br/>insurance records and<br/>escheatment"/]
    P_PAYMENTS_010[\"Allocate payment across<br/>balances"/]
    P_SERVICING_001[\"Assess interest, fees, and<br/>minimum payment"/]
    P_LENDING_012[\"Assign repossession and<br/>send required notices"/]
    P_LENDING_009[\"Bill installment loan and<br/>post payments"/]
    P_LENDING_006[\"Board loan and fund dealer"/]
    P_LENDING_015[\"Calculate and settle<br/>dealer reserve"/]
    P_LENDING_014[\"Cancel ancillary products<br/>and refund unearned<br/>premium"/]
    P_CARD_PMT_001[\"Capture and apply<br/>cardholder payment"/]
    P_ORIG_001[\"Capture card application"/]
    P_SERVICING_015[\"Close account and settle<br/>final balance"/]
    P_LENDING_011[\"Collect delinquent<br/>installment loan"/]
    P_TPS_002[\"Convert client portfolio"/]
    P_STMT_GEN_001[\"Cut cycle and generate<br/>statement"/]
    P_LENDING_004[\"Decide indirect loan and<br/>return terms"/]
    P_FRAUD_007[\"Detect and act on<br/>first-party fraud and<br/>bust-out"/]
    P_FRAUD_001[\"Detect and action<br/>transaction fraud alert"/]
    P_PAYMENTS_008[\"Enroll and run automatic<br/>payments"/]
    P_ORIG_006[\"Establish account and<br/>issue credentials"/]
    P_ORIG_004[\"Execute credit decision"/]
    P_PRIVACY_001[\"Fulfill consumer privacy<br/>request"/]
    P_COLLECTIONS_005[\"Furnish credit bureau data"/]
    P_PAYMENTS_002[\"Ingest clearing file and<br/>post transactions"/]
    P_FRAUD_008[\"Investigate synthetic<br/>identity"/]
    P_ORIG_005[\"Issue adverse action<br/>notice"/]
    P_DEPOSITS_003[\"Issue brokered CDs through<br/>the broker network"/]
    P_PAYMENTS_007[\"Maintain authorization<br/>routing and network<br/>connectivity"/]
    P_LENDING_002[\"Monitor dealer performance<br/>and program compliance"/]
    P_COMPLIANCE_007[\"Monitor transactions for<br/>suspicious activity"/]
    P_COLLECTIONS_008[\"Negotiate settlement offer"/]
    P_DEPOSITS_002[\"Open and fund direct<br/>deposit account"/]
    P_PAYMENTS_006[\"Operate stand-in<br/>authorization during a<br/>host outage"/]
    P_LENDING_016[\"Originate point-of-sale<br/>installment loan"/]
    P_LENDING_007[\"Perfect lien with titling<br/>state"/]
    P_PAYMENTS_001[\"Process authorization<br/>request"/]
    P_DISPUTE_001[\"Process cardholder dispute<br/>claim"/]
    P_DEPOSITS_007[\"Process CD maturity,<br/>renewal, and early<br/>withdrawal"/]
    P_PAYMENTS_009[\"Process lockbox and check<br/>payments"/]
    P_SERVICING_013[\"Process product change or<br/>upgrade"/]
    P_DEPOSITS_006[\"Produce deposit tax<br/>reporting"/]
    P_LENDING_008[\"Quote payoff and release<br/>title"/]
    P_LENDING_003[\"Receive and validate<br/>dealer-submitted<br/>application"/]
    P_NETWORK_RECON_001[\"Reconcile network<br/>settlement"/]
    P_SERVICING_016[\"Refund credit balance and<br/>report unclaimed property"/]
    P_LENDING_013[\"Remarket recovered<br/>collateral and pursue<br/>deficiency"/]
    P_SERVICING_014[\"Retain account at closure<br/>request"/]
    P_LENDING_005[\"Review contract package<br/>and clear stipulations"/]
    P_ORIG_003[\"Screen application for<br/>fraud"/]
    P_COMPLIANCE_008[\"Screen transactions and<br/>parties against sanctions<br/>in line"/]
    P_LENDING_010[\"Service installment loan<br/>account requests"/]
    P_LENDING_017[\"Service point-of-sale<br/>installment loan"/]
    P_CREDIT_001[\"Set and deploy credit<br/>decision strategy"/]
    P_DEPOSITS_001[\"Set deposit rates and<br/>product terms"/]
    P_DEPOSITS_004[\"Settle brokered CDs and<br/>keep the position"/]
    P_COMPLIANCE_006[\"Test credit decisions and<br/>pricing for fair lending"/]
    P_ORIG_002[\"Verify applicant identity<br/>and satisfy CIP"/]
  end

  P_CARD_PMT_001 -->|"Both"| DA_PAYMENT_INSTR
  P_COLLECTIONS_005 -->|"Writes"| DA_BUREAU_FILE
  P_CREDIT_001 -->|"Reads"| DA_BUREAU_FILE
  P_DISPUTE_001 -->|"Reads"| DA_CUSTOMER_PROFILE
  P_DISPUTE_001 -->|"Reads"| DA_TRANSACTION
  P_ORIG_006 -->|"Writes"| DA_CUSTOMER_PROFILE
  P_PAYMENTS_001 -->|"Writes"| DA_TRANSACTION
  P_PRIVACY_001 -->|"Both"| DA_CUSTOMER_PROFILE
  P_ORIG_001 -->|"Writes"| DA_APPLICATION
  P_ORIG_002 -->|"Both"| DA_APPLICATION
  P_ORIG_003 -->|"Reads"| DA_APPLICATION
  P_ORIG_004 -->|"Both"| DA_APPLICATION
  P_ORIG_004 -->|"Reads"| DA_BUREAU_FILE
  P_ORIG_005 -->|"Reads"| DA_APPLICATION
  P_ORIG_005 -->|"Reads"| DA_BUREAU_FILE
  P_PAYMENTS_002 -->|"Writes"| DA_TRANSACTION
  P_PAYMENTS_002 -->|"Reads"| DA_CUSTOMER_PROFILE
  P_PAYMENTS_002 -->|"Reads"| DA_PAYMENT_INSTR
  P_NETWORK_RECON_001 -->|"Reads"| DA_TRANSACTION
  P_SERVICING_001 -->|"Reads"| DA_CUSTOMER_PROFILE
  P_SERVICING_001 -->|"Both"| DA_TRANSACTION
  P_STMT_GEN_001 -->|"Reads"| DA_CUSTOMER_PROFILE
  P_STMT_GEN_001 -->|"Reads"| DA_TRANSACTION
  P_FRAUD_001 -->|"Reads"| DA_TRANSACTION
  P_FRAUD_001 -->|"Both"| DA_CUSTOMER_PROFILE
  P_TPS_002 -->|"Writes"| DA_CUSTOMER_PROFILE
  P_TPS_002 -->|"Writes"| DA_TRANSACTION
  P_LENDING_002 -->|"Read"| DA_LOAN_ACCOUNT
  P_LENDING_003 -->|"Write"| DA_APPLICATION
  P_LENDING_004 -->|"Both"| DA_APPLICATION
  P_LENDING_005 -->|"Read"| DA_APPLICATION
  P_LENDING_006 -->|"Write"| DA_LOAN_ACCOUNT
  P_LENDING_007 -->|"Read"| DA_LOAN_ACCOUNT
  P_LENDING_008 -->|"Both"| DA_LOAN_ACCOUNT
  P_LENDING_009 -->|"Both"| DA_LOAN_ACCOUNT
  P_LENDING_009 -->|"Read"| DA_PAYMENT_INSTR
  P_LENDING_010 -->|"Both"| DA_LOAN_ACCOUNT
  P_LENDING_011 -->|"Read"| DA_LOAN_ACCOUNT
  P_LENDING_012 -->|"Read"| DA_LOAN_ACCOUNT
  P_LENDING_013 -->|"Both"| DA_LOAN_ACCOUNT
  P_LENDING_014 -->|"Both"| DA_LOAN_ACCOUNT
  P_LENDING_015 -->|"Read"| DA_LOAN_ACCOUNT
  P_LENDING_016 -->|"Write"| DA_APPLICATION
  P_LENDING_017 -->|"Read"| DA_PAYMENT_INSTR
  P_DEPOSITS_001 -->|"Read"| DA_DEPOSIT_ACCOUNT
  P_DEPOSITS_002 -->|"Write"| DA_DEPOSIT_ACCOUNT
  P_DEPOSITS_003 -->|"Write"| DA_DEPOSIT_ACCOUNT
  P_DEPOSITS_004 -->|"Both"| DA_DEPOSIT_ACCOUNT
  P_DEPOSITS_005 -->|"Both"| DA_DEPOSIT_ACCOUNT
  P_DEPOSITS_006 -->|"Read"| DA_DEPOSIT_ACCOUNT
  P_DEPOSITS_007 -->|"Both"| DA_DEPOSIT_ACCOUNT
  P_DEPOSITS_008 -->|"Read"| DA_DEPOSIT_ACCOUNT
  P_SERVICING_013 -->|"Read"| DA_CUSTOMER_PROFILE
  P_SERVICING_014 -->|"Read"| DA_CUSTOMER_PROFILE
  P_SERVICING_015 -->|"Write"| DA_CUSTOMER_PROFILE
  P_SERVICING_015 -->|"Write"| DA_BUREAU_FILE
  P_SERVICING_016 -->|"Read"| DA_CUSTOMER_PROFILE
  P_PAYMENTS_006 -->|"Both"| DA_AUTH_LOG
  P_PAYMENTS_007 -->|"Read"| DA_AUTH_LOG
  P_PAYMENTS_008 -->|"Both"| DA_PAYMENT_INSTR
  P_PAYMENTS_009 -->|"Write"| DA_PAYMENT_INSTR
  P_PAYMENTS_010 -->|"Read"| DA_PAYMENT_INSTR
  P_PAYMENTS_010 -->|"Write"| DA_TRANSACTION
  P_COLLECTIONS_008 -->|"Write"| DA_BUREAU_FILE
  P_FRAUD_007 -->|"Read"| DA_TRANSACTION
  P_FRAUD_007 -->|"Read"| DA_PAYMENT_INSTR
  P_FRAUD_008 -->|"Read"| DA_APPLICATION
  P_COMPLIANCE_006 -->|"Read"| DA_APPLICATION
  P_COMPLIANCE_006 -->|"Read"| DA_LOAN_ACCOUNT
  P_COMPLIANCE_007 -->|"Read"| DA_TRANSACTION
  P_COMPLIANCE_007 -->|"Read"| DA_DEPOSIT_ACCOUNT
  P_COMPLIANCE_008 -->|"Read"| DA_AUTH_LOG
  P_COMPLIANCE_008 -->|"Read"| DA_CUSTOMER_PROFILE

  classDef s_data_assets__restricted fill:#70c9a7,stroke:#047857,color:#0f172a,stroke-width:2.6px;
  classDef s_processes__default fill:#bae6fd,stroke:#0369a1,color:#0f172a,stroke-width:1.1px;
  class DA_APPLICATION,DA_AUTH_LOG,DA_BUREAU_FILE,DA_CARD_ACCOUNT,DA_CARDSVC_OPERATIONAL,DA_COLLECT_OPERATIONAL,DA_CREDIT_PROFILE,DA_CUST360_CURATED,DA_CUSTOMER_CONSENT,DA_CUSTOMER_PROFILE,DA_DEPOSIT_ACCOUNT,DA_DISPUTES_VENDOR_FEED,DA_EMPLOYEE_MASTER,DA_FIRM_OFFER,DA_FRAUD_CASE,DA_LEGAL_MATTER,DA_LENDING_OPERATIONAL,DA_LOAN_ACCOUNT,DA_PARTY_MASTER,DA_PAYMENT_INSTR,DA_RECORDS_ARCHIVE,DA_SAR_FILINGS,DA_SCREENING_OUTCOMES,DA_SECURITY_EVENT_LOG,DA_TRANSACTION s_data_assets__restricted;
  class P_CARD_PMT_001,P_COLLECTIONS_005,P_COLLECTIONS_008,P_COMPLIANCE_006,P_COMPLIANCE_007,P_COMPLIANCE_008,P_CREDIT_001,P_DEPOSITS_001,P_DEPOSITS_002,P_DEPOSITS_003,P_DEPOSITS_004,P_DEPOSITS_005,P_DEPOSITS_006,P_DEPOSITS_007,P_DEPOSITS_008,P_DISPUTE_001,P_FRAUD_001,P_FRAUD_007,P_FRAUD_008,P_LENDING_002,P_LENDING_003,P_LENDING_004,P_LENDING_005,P_LENDING_006,P_LENDING_007,P_LENDING_008,P_LENDING_009,P_LENDING_010,P_LENDING_011,P_LENDING_012,P_LENDING_013,P_LENDING_014,P_LENDING_015,P_LENDING_016,P_LENDING_017,P_NETWORK_RECON_001,P_ORIG_001,P_ORIG_002,P_ORIG_003,P_ORIG_004,P_ORIG_005,P_ORIG_006,P_PAYMENTS_001,P_PAYMENTS_002,P_PAYMENTS_006,P_PAYMENTS_007,P_PAYMENTS_008,P_PAYMENTS_009,P_PAYMENTS_010,P_PRIVACY_001,P_SERVICING_001,P_SERVICING_013,P_SERVICING_014,P_SERVICING_015,P_SERVICING_016,P_STMT_GEN_001,P_TPS_002 s_processes__default;
  classDef boundary1 fill:#f3f5fb,stroke:#8f9bb5,color:#3b4a6b;
  class grp_Data_Asset,grp_Process boundary1;
```

The same view as the app draws it, written beside the Mermaid by `terrane render`:

![Processes That Touch Restricted Data](../svg/data-and-processes.svg)

**Hue is the entity type.**

| | Entity type |
|---|---|
| `#047857` | data assets |
| `#0369a1` | processes |

**classification** is drawn as border weight and tint, strongest first.

| Border | Value |
|---|---|
| 2.6px | Restricted |
| 1.1px | default |

82 entities, 73 relationships. Generated from the model; edit the model, not this file.

> 82 entities on an architecture diagram. Past about 40 this has become a landscape: narrow the scope, or mark it `kind: map`.
