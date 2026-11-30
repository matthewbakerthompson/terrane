# Controls and Where They Are Enforced

Every control in the register and where it is enforced: the systems and data assets it governs directly, and the capabilities it governs through recorded processes. A row with a capability but no system means the model does not say which system enforces that control.

![Controls and Where They Are Enforced](../svg/control-coverage.svg)

| From | | To | Detail |
|---|---|---|---|
| Access Management <br>`CAP-SEC-01` L1 | capability governed by control | Cardholder authentication to policy <br>`CTL-AUTH-POLICY` | Process |
| Access Management <br>`CAP-SEC-01` L1 | capability governed by control | Periodic access certification <br>`CTL-ACCESS-CERT` | Process |
| Account Closure <br>`CAP-SERV-11` L1 | capability governed by control | Bureau furnishing accuracy <br>`CTL-BUREAU-ACC` | Process |
| Account Establishment <br>`CAP-ORIG-06` L1 | capability governed by control | Cardholder authentication to policy <br>`CTL-AUTH-POLICY` | Process |
| Account Legal Status Management <br>`CAP-COLL-06` L1 | capability governed by control | Statutory collections notices <br>`CTL-FDCPA-NOTICE` | Process |
| Account Maintenance <br>`CAP-SERV-02` L1 | capability governed by control | Servicemember protections screening <br>`CTL-SCRA-MLA` | Process |
| Account Product Change <br>`CAP-SERV-10` L1 | capability governed by control | Notice content and delivery evidence <br>`CTL-NOTICE-CONTENT` | Process |
| Account Takeover Response <br>`CAP-FRAUD-06` L1 | capability governed by control | Cardholder authentication to policy <br>`CTL-AUTH-POLICY` | Process |
| Account Takeover Response <br>`CAP-FRAUD-06` L1 | capability governed by control | Security incident response execution <br>`CTL-IR-PLAYBOOK` | Process |
| Adverse Action Notification <br>`CAP-ORIG-05` L1 | capability governed by control | Adverse action notice completeness <br>`CTL-ADVERSE-ACT` | Process |
| Applicant Identity Verification <br>`CAP-ORIG-02` L1 | capability governed by control | Sanctions and watchlist screening <br>`CTL-SANCTIONS` | Process |
| Application Capture <br>`CAP-ORIG-01` L1 | capability governed by control | Application completeness and disclosure <br>`CTL-APP-INTAKE` | Process |
| Application Capture <br>`CAP-ORIG-01` L1 | capability governed by control | Servicemember protections screening <br>`CTL-SCRA-MLA` | Process |
| Application Fraud Screening <br>`CAP-ORIG-03` L1 | capability governed by control | Application completeness and disclosure <br>`CTL-APP-INTAKE` | Process |
| Application Underwriting <br>`CAP-ORIG-04` L1 | capability governed by control | Adverse action notice completeness <br>`CTL-ADVERSE-ACT` | Process |
| Authorization Fraud Screening <br>`CAP-PAY-01-02` L2 | capability governed by control | Authorization availability and stand-in <br>`CTL-AUTH-AVAIL` | Process |
| Authorization Fraud Screening <br>`CAP-PAY-01-02` L2 | capability governed by control | Fraud alert handling service level <br>`CTL-FRAUD-SLA` | Process |
| Authorization Processing <br>`CAP-PAY-01` L1 | capability governed by control | Authorization availability and stand-in <br>`CTL-AUTH-AVAIL` | Process |
| Authorization Processing <br>`CAP-PAY-01` L1 | capability governed by control | Fraud alert handling service level <br>`CTL-FRAUD-SLA` | Descendant |
| Authorization Processing <br>`CAP-PAY-01` L1 | capability governed by control | Production change approval <br>`CTL-CHG-APPROVAL` | Process |
| Authorization Strategy Management <br>`CAP-CRED-06` L1 | capability governed by control | Authorization availability and stand-in <br>`CTL-AUTH-AVAIL` | Process |
| Authorization Strategy Management <br>`CAP-CRED-06` L1 | capability governed by control | Treatment strategy approval <br>`CTL-TREATMENT-APPR` | Process |
| Bankruptcy Processing <br>`CAP-COLL-06-01` L2 | capability governed by control | Statutory collections notices <br>`CTL-FDCPA-NOTICE` | Process |
| Brokered CD Issuance <br>`CAP-DEP-03-01` L2 | capability governed by control | Brokered deposit position reconciliation <br>`CTL-BROKERED-RECON` | Process |
| Brokered CD Program Management <br>`CAP-DEP-03` L1 | capability governed by control | Brokered deposit position reconciliation <br>`CTL-BROKERED-RECON` | Process |
| Brokered CD Settlement <br>`CAP-DEP-03-02` L2 | capability governed by control | Brokered deposit position reconciliation <br>`CTL-BROKERED-RECON` | Process |
| Campaign Management <br>`CAP-ACQ` L0 | capability governed by control | Marketing material compliance review <br>`CTL-MKT-REVIEW` | Descendant |
| Card Account Management <br>`CAP-ACCT` L0 | capability governed by control | Bureau furnishing accuracy <br>`CTL-BUREAU-ACC` | Descendant |
| Card Account Management <br>`CAP-ACCT` L0 | capability governed by control | Cardholder authentication to policy <br>`CTL-AUTH-POLICY` | Descendant |
| Card Account Management <br>`CAP-ACCT` L0 | capability governed by control | Notice content and delivery evidence <br>`CTL-NOTICE-CONTENT` | Descendant |
| Card Account Management <br>`CAP-ACCT` L0 | capability governed by control | Servicemember protections screening <br>`CTL-SCRA-MLA` | Descendant |
| Card Clearing <br>`CAP-PAY-02` L1 | capability governed by control | Daily settlement and clearing reconciliation <br>`CTL-DAILY-RECON` | Process |
| Card Transaction Posting <br>`CAP-PAY-08` L1 | capability governed by control | Daily settlement and clearing reconciliation <br>`CTL-DAILY-RECON` | Process |
| Cardholder Payment Management <br>`CAP-PAY-03` L1 | capability governed by control | Payment allocation to rule <br>`CTL-PMT-ALLOC` | Process |
| Cardholder Payment Management <br>`CAP-PAY-03` L1 | capability governed by control | Payment posting timeliness <br>`CTL-PMT-POSTING` | Process |
| Charge-Off Processing <br>`CAP-COLL-04` L1 | capability governed by control | Charge-off timing to policy <br>`CTL-CHARGEOFF-TIME` | Process |
| Chargeback Management <br>`CAP-FRAUD-04` L1 | capability governed by control | Dispute determination timeliness and notice <br>`CTL-REGE-DETERM` | Process |
| Chargeback Processing <br>`CAP-FRAUD-04-01` L2 | capability governed by control | Dispute determination timeliness and notice <br>`CTL-REGE-DETERM` | Process |
| Client Program Management <br>`CAP-TPS` L0 | capability governed by control | Client reporting and feed monitoring <br>`CTL-CLIENT-SLA` | Descendant |
| Client Program Management <br>`CAP-TPS` L0 | capability governed by control | Conversion balance and record verification <br>`CTL-CONV-VERIFY` | Descendant |
| Client Program Setup <br>`CAP-TPS-01` L1 | capability governed by control | Client reporting and feed monitoring <br>`CTL-CLIENT-SLA` | Process |
| Client Reporting <br>`CAP-TPS-03` L1 | capability governed by control | Client reporting and feed monitoring <br>`CTL-CLIENT-SLA` | Process |
| Client Service Level Management <br>`CAP-PART-04` L1 | capability governed by control | Client reporting and feed monitoring <br>`CTL-CLIENT-SLA` | Process |
| Co-Brand Partner Management <br>`CAP-PART-05` L1 | capability governed by control | Close reconciliation sign-off <br>`CTL-CLOSE-SIGNOFF` | Process |
| Co-Brand Partner Management <br>`CAP-PART-05` L1 | capability governed by control | Marketing material compliance review <br>`CTL-MKT-REVIEW` | Process |
| Collateral Management <br>`CAP-LEND-04` L1 | capability governed by control | Lien perfection within policy window <br>`CTL-LIEN-PERFECT` | Process |
| Collateral Management <br>`CAP-LEND-04` L1 | capability governed by control | Title release within statutory deadline <br>`CTL-LIEN-RELEASE` | Process |
| Collateral Remarketing <br>`CAP-LEND-06-02` L2 | capability governed by control | Repossession and disposition notices <br>`CTL-REPO-NOTICE` | Process |
| Collateral Repossession <br>`CAP-LEND-06-01` L2 | capability governed by control | Repossession and disposition notices <br>`CTL-REPO-NOTICE` | Process |
| Collection Litigation <br>`CAP-COLL-06-03` L2 | capability governed by control | Statutory collections notices <br>`CTL-FDCPA-NOTICE` | Process |
| Collection Management <br>`CAP-COLL` L0 | capability governed by control | Bureau furnishing accuracy <br>`CTL-BUREAU-ACC` | Descendant |
| Collection Management <br>`CAP-COLL` L0 | capability governed by control | Charge-off timing to policy <br>`CTL-CHARGEOFF-TIME` | Descendant |
| Collection Management <br>`CAP-COLL` L0 | capability governed by control | Client reporting and feed monitoring <br>`CTL-CLIENT-SLA` | Descendant |
| Collection Management <br>`CAP-COLL` L0 | capability governed by control | Collections contact limits <br>`CTL-CONTACT-LIM` | Descendant |
| Collection Management <br>`CAP-COLL` L0 | capability governed by control | Furnishing and bucketing reconciliation <br>`CTL-METRO2-RECON` | Descendant |
| Collection Management <br>`CAP-COLL` L0 | capability governed by control | Statutory collections notices <br>`CTL-FDCPA-NOTICE` | Descendant |
| Collection Management <br>`CAP-COLL` L0 | capability governed by control | Treatment strategy approval <br>`CTL-TREATMENT-APPR` | Descendant |
| Collections Compliance Oversight <br>`CAP-COLL-07` L1 | capability governed by control | Collections contact limits <br>`CTL-CONTACT-LIM` | Process |
| Collections Compliance Oversight <br>`CAP-COLL-07` L1 | capability governed by control | Statutory collections notices <br>`CTL-FDCPA-NOTICE` | Process |
| Complaint Management <br>`CAP-SERV-05` L1 | capability governed by control | Complaint regulatory routing <br>`CTL-COMPLAINT-REG` | Process |
| Complaint Oversight <br>`CAP-RGOV-06` L1 | capability governed by control | Complaint regulatory routing <br>`CTL-COMPLAINT-REG` | Process |
| Compliance Management <br>`CAP-COMP` L0 | capability governed by control | Complaint regulatory routing <br>`CTL-COMPLAINT-REG` | Descendant |
| Compliance Management <br>`CAP-COMP` L0 | capability governed by control | Fair lending testing <br>`CTL-FAIR-LEND-TEST` | Descendant |
| Compliance Management <br>`CAP-COMP` L0 | capability governed by control | Regulatory change implementation tracking <br>`CTL-REGCHANGE-TRACK` | Descendant |
| Compliance Management <br>`CAP-COMP` L0 | capability governed by control | Regulatory report certification <br>`CTL-REGRPT-CERT` | Descendant |
| Compliance Management <br>`CAP-COMP` L0 | capability governed by control | Sanctions and watchlist screening <br>`CTL-SANCTIONS` | Descendant |
| Compliance Management <br>`CAP-COMP` L0 | capability governed by control | Suspicious activity investigation and filing <br>`CTL-SAR-FILING` | Descendant |
| Correspondence Management <br>`CAP-SERV-04` L1 | capability governed by control | Dispute determination timeliness and notice <br>`CTL-REGE-DETERM` | Process |
| Correspondence Management <br>`CAP-SERV-04` L1 | capability governed by control | Notice content and delivery evidence <br>`CTL-NOTICE-CONTENT` | Process |
| Credential Authentication <br>`CAP-PAY-01-01` L2 | capability governed by control | Authorization availability and stand-in <br>`CTL-AUTH-AVAIL` | Process |
| Credit Application Management <br>`CAP-ORIG` L0 | capability governed by control | Adverse action notice completeness <br>`CTL-ADVERSE-ACT` | Descendant |
| Credit Application Management <br>`CAP-ORIG` L0 | capability governed by control | Application completeness and disclosure <br>`CTL-APP-INTAKE` | Descendant |
| Credit Application Management <br>`CAP-ORIG` L0 | capability governed by control | Sanctions and watchlist screening <br>`CTL-SANCTIONS` | Descendant |
| Credit Application Management <br>`CAP-ORIG` L0 | capability governed by control | Servicemember protections screening <br>`CTL-SCRA-MLA` | Descendant |
| Credit Balance Refund <br>`CAP-BILL-06` L1 | capability governed by control | Credit balance refund and escheatment <br>`CTL-CREDIT-BAL` | Process |
| Credit Bureau Reporting <br>`CAP-COLL-08` L1 | capability governed by control | Bureau furnishing accuracy <br>`CTL-BUREAU-ACC` | Process |
| Credit Limit Check <br>`CAP-PAY-01-03` L2 | capability governed by control | Authorization availability and stand-in <br>`CTL-AUTH-AVAIL` | Process |
| Credit Line Management <br>`CAP-CRED-03` L1 | capability governed by control | Adverse action notice completeness <br>`CTL-ADVERSE-ACT` | Process |
| Credit Management <br>`CAP-CRED` L0 | capability governed by control | Adverse action notice completeness <br>`CTL-ADVERSE-ACT` | Descendant |
| Credit Management <br>`CAP-CRED` L0 | capability governed by control | Authorization availability and stand-in <br>`CTL-AUTH-AVAIL` | Descendant |
| Credit Management <br>`CAP-CRED` L0 | capability governed by control | Treatment strategy approval <br>`CTL-TREATMENT-APPR` | Descendant |
| Credit Report Dispute Resolution <br>`CAP-COLL-09` L1 | capability governed by control | Furnishing and bucketing reconciliation <br>`CTL-METRO2-RECON` | Process |
| Credit Strategy Management <br>`CAP-CRED-01` L1 | capability governed by control | Adverse action notice completeness <br>`CTL-ADVERSE-ACT` | Process |
| Customer Management <br>`CAP-SERV` L0 | capability governed by control | Complaint regulatory routing <br>`CTL-COMPLAINT-REG` | Descendant |
| Customer Management <br>`CAP-SERV` L0 | capability governed by control | Dispute determination timeliness and notice <br>`CTL-REGE-DETERM` | Descendant |
| Customer Management <br>`CAP-SERV` L0 | capability governed by control | Notice content and delivery evidence <br>`CTL-NOTICE-CONTENT` | Descendant |
| Data Integration <br>`CAP-DATA-02` L1 | capability governed by control | Client reporting and feed monitoring <br>`CTL-CLIENT-SLA` | Process |
| Data Integration <br>`CAP-DATA-02` L1 | capability governed by control | Conversion balance and record verification <br>`CTL-CONV-VERIFY` | Process |
| Data Integration <br>`CAP-DATA-02` L1 | capability governed by control | Ingestion data quality gate <br>`CTL-DQ-GATE` | Process |
| Data Management <br>`CAP-DATA` L0 | capability governed by control | Client reporting and feed monitoring <br>`CTL-CLIENT-SLA` | Descendant |
| Data Management <br>`CAP-DATA` L0 | capability governed by control | Conversion balance and record verification <br>`CTL-CONV-VERIFY` | Descendant |
| Data Management <br>`CAP-DATA` L0 | capability governed by control | Ingestion data quality gate <br>`CTL-DQ-GATE` | Descendant |
| Data Management <br>`CAP-DATA` L0 | capability governed by control | Regulatory report certification <br>`CTL-REGRPT-CERT` | Descendant |
| Data Management <br>`CAP-DATA` L0 | capability governed by control | Retention schedule enforcement <br>`CTL-RETENTION` | Descendant |
| Data Protection <br>`CAP-SEC-04` L1 | capability governed by control | Cardholder data scope and evidence maintenance <br>`CTL-PCI-EVIDENCE` | Process |
| Data Protection <br>`CAP-SEC-04` L1 | capability governed by control | Masked data outside production <br>`CTL-MASK-NONPROD` | Process |
| Data Quality Management <br>`CAP-DATA-03` L1 | capability governed by control | Ingestion data quality gate <br>`CTL-DQ-GATE` | Process |
| Data Quality Management <br>`CAP-DATA-03` L1 | capability governed by control | Regulatory report certification <br>`CTL-REGRPT-CERT` | Process |
| Dealer Application Intake <br>`CAP-LEND-02-01` L2 | capability governed by control | Adverse action notice completeness <br>`CTL-ADVERSE-ACT` | Process |
| Dealer Application Intake <br>`CAP-LEND-02-01` L2 | capability governed by control | Application completeness and disclosure <br>`CTL-APP-INTAKE` | Process |
| Dealer Application Intake <br>`CAP-LEND-02-01` L2 | capability governed by control | Sanctions and watchlist screening <br>`CTL-SANCTIONS` | Process |
| Dealer Program Management <br>`CAP-LEND-01` L1 | capability governed by control | Dealer program and markup monitoring <br>`CTL-DEALER-MON` | Process |
| Dealer Program Management <br>`CAP-LEND-01` L1 | capability governed by control | Third-party due diligence before onboarding <br>`CTL-TPRM-DD` | Process |
| Dealer Reserve Administration <br>`CAP-LEND-07` L1 | capability governed by control | Ancillary product refund on early termination <br>`CTL-ANCILLARY-REFUND` | Process |
| Dealer Reserve Administration <br>`CAP-LEND-07` L1 | capability governed by control | Dealer program and markup monitoring <br>`CTL-DEALER-MON` | Process |
| Debt Resolution Management <br>`CAP-COLL-03` L1 | capability governed by control | Treatment strategy approval <br>`CTL-TREATMENT-APPR` | Process |
| Delinquency Treatment Strategy <br>`CAP-COLL-01` L1 | capability governed by control | Furnishing and bucketing reconciliation <br>`CTL-METRO2-RECON` | Process |
| Delinquency Treatment Strategy <br>`CAP-COLL-01` L1 | capability governed by control | Treatment strategy approval <br>`CTL-TREATMENT-APPR` | Process |
| Deposit Account Opening <br>`CAP-DEP-02` L1 | capability governed by control | Sanctions and watchlist screening <br>`CTL-SANCTIONS` | Process |
| Deposit Account Servicing <br>`CAP-DEP-04` L1 | capability governed by control | Deposit interest tax reporting <br>`CTL-TAX-REPORT` | Process |
| Deposit Insurance Administration <br>`CAP-DEP-05` L1 | capability governed by control | Retention schedule enforcement <br>`CTL-RETENTION` | Process |
| Deposit Interest Accrual <br>`CAP-DEP-04-01` L2 | capability governed by control | Deposit interest tax reporting <br>`CTL-TAX-REPORT` | Process |
| Deposit Management <br>`CAP-DEP` L0 | capability governed by control | Brokered deposit position reconciliation <br>`CTL-BROKERED-RECON` | Descendant |
| Deposit Management <br>`CAP-DEP` L0 | capability governed by control | Deposit interest tax reporting <br>`CTL-TAX-REPORT` | Descendant |
| Deposit Management <br>`CAP-DEP` L0 | capability governed by control | Marketing material compliance review <br>`CTL-MKT-REVIEW` | Descendant |
| Deposit Management <br>`CAP-DEP` L0 | capability governed by control | Retention schedule enforcement <br>`CTL-RETENTION` | Descendant |
| Deposit Management <br>`CAP-DEP` L0 | capability governed by control | Sanctions and watchlist screening <br>`CTL-SANCTIONS` | Descendant |
| Deposit Product Management <br>`CAP-DEP-01` L1 | capability governed by control | Marketing material compliance review <br>`CTL-MKT-REVIEW` | Process |
| Dispute Intake <br>`CAP-FRAUD-03` L1 | capability governed by control | Dispute acknowledgment timeliness <br>`CTL-REGE-ACK` | Process |
| Dispute Intake <br>`CAP-FRAUD-03` L1 | capability governed by control | Dispute determination timeliness and notice <br>`CTL-REGE-DETERM` | Process |
| Dispute Intake <br>`CAP-FRAUD-03` L1 | capability governed by control | Provisional credit within regulatory window <br>`CTL-REGE-PROVCR` | Process |
| Dispute Management <br>`CAP-DISPUTE` L0 | capability governed by control | Dispute acknowledgment timeliness <br>`CTL-REGE-ACK` | Descendant |
| Dispute Management <br>`CAP-DISPUTE` L0 | capability governed by control | Dispute determination timeliness and notice <br>`CTL-REGE-DETERM` | Descendant |
| Dispute Management <br>`CAP-DISPUTE` L0 | capability governed by control | Provisional credit within regulatory window <br>`CTL-REGE-PROVCR` | Descendant |
| Fair Lending Monitoring <br>`CAP-RGOV-09` L1 | capability governed by control | Fair lending testing <br>`CTL-FAIR-LEND-TEST` | Process |
| Finance Charge Assessment <br>`CAP-BILL-01` L1 | capability governed by control | Cycle assessment validation <br>`CTL-CYCLE-VALID` | Process |
| Financial Crime Compliance <br>`CAP-RGOV-07` L1 | capability governed by control | Sanctions and watchlist screening <br>`CTL-SANCTIONS` | Process |
| Financial Crime Compliance <br>`CAP-RGOV-07` L1 | capability governed by control | Suspicious activity investigation and filing <br>`CTL-SAR-FILING` | Process |
| Financial Management <br>`CAP-FIN` L0 | capability governed by control | Charge-off timing to policy <br>`CTL-CHARGEOFF-TIME` | Descendant |
| Financial Management <br>`CAP-FIN` L0 | capability governed by control | Close reconciliation sign-off <br>`CTL-CLOSE-SIGNOFF` | Descendant |
| Financial Management <br>`CAP-FIN` L0 | capability governed by control | Daily settlement and clearing reconciliation <br>`CTL-DAILY-RECON` | Descendant |
| Financial Management <br>`CAP-FIN` L0 | capability governed by control | Ingestion data quality gate <br>`CTL-DQ-GATE` | Descendant |
| Financial Management <br>`CAP-FIN` L0 | capability governed by control | Regulatory report certification <br>`CTL-REGRPT-CERT` | Descendant |
| Financial Management <br>`CAP-FIN` L0 | capability governed by control | Settlement funding confirmation <br>`CTL-FUNDING-CONF` | Descendant |
| First-Party Fraud Management <br>`CAP-FRAUD-08` L1 | capability governed by control | Fraud alert handling service level <br>`CTL-FRAUD-SLA` | Process |
| Fraud Case Investigation <br>`CAP-FRAUD-02` L1 | capability governed by control | Fraud alert handling service level <br>`CTL-FRAUD-SLA` | Process |
| Fraud Management <br>`CAP-FRAUD` L0 | capability governed by control | Cardholder authentication to policy <br>`CTL-AUTH-POLICY` | Descendant |
| Fraud Management <br>`CAP-FRAUD` L0 | capability governed by control | Fraud alert handling service level <br>`CTL-FRAUD-SLA` | Descendant |
| Fraud Management <br>`CAP-FRAUD` L0 | capability governed by control | Security incident response execution <br>`CTL-IR-PLAYBOOK` | Descendant |
| General Ledger Management <br>`CAP-FIN-01` L1 | capability governed by control | Charge-off timing to policy <br>`CTL-CHARGEOFF-TIME` | Process |
| General Ledger Management <br>`CAP-FIN-01` L1 | capability governed by control | Close reconciliation sign-off <br>`CTL-CLOSE-SIGNOFF` | Process |
| Indirect Credit Decision <br>`CAP-LEND-02-02` L2 | capability governed by control | Adverse action notice completeness <br>`CTL-ADVERSE-ACT` | Process |
| Indirect Loan Origination <br>`CAP-LEND-02` L1 | capability governed by control | Adverse action notice completeness <br>`CTL-ADVERSE-ACT` | Process |
| Indirect Loan Origination <br>`CAP-LEND-02` L1 | capability governed by control | Application completeness and disclosure <br>`CTL-APP-INTAKE` | Process |
| Indirect Loan Origination <br>`CAP-LEND-02` L1 | capability governed by control | Sanctions and watchlist screening <br>`CTL-SANCTIONS` | Process |
| Information Security Management <br>`CAP-SEC` L0 | capability governed by control | Cardholder authentication to policy <br>`CTL-AUTH-POLICY` | Descendant |
| Information Security Management <br>`CAP-SEC` L0 | capability governed by control | Cardholder data scope and evidence maintenance <br>`CTL-PCI-EVIDENCE` | Descendant |
| Information Security Management <br>`CAP-SEC` L0 | capability governed by control | Consumer privacy request fulfillment <br>`CTL-PRIV-REQ` | Descendant |
| Information Security Management <br>`CAP-SEC` L0 | capability governed by control | Masked data outside production <br>`CTL-MASK-NONPROD` | Descendant |
| Information Security Management <br>`CAP-SEC` L0 | capability governed by control | Periodic access certification <br>`CTL-ACCESS-CERT` | Descendant |
| Information Security Management <br>`CAP-SEC` L0 | capability governed by control | Security incident response execution <br>`CTL-IR-PLAYBOOK` | Descendant |
| Information Security Management <br>`CAP-SEC` L0 | capability governed by control | Vulnerability remediation service level <br>`CTL-VULN-SLA` | Descendant |
| Infrastructure Management <br>`CAP-TECH-02` L1 | capability governed by control | Masked data outside production <br>`CTL-MASK-NONPROD` | Process |
| Installment Loan Servicing <br>`CAP-LEND-05` L1 | capability governed by control | Collections contact limits <br>`CTL-CONTACT-LIM` | Process |
| Installment Loan Servicing <br>`CAP-LEND-05` L1 | capability governed by control | Payment posting timeliness <br>`CTL-PMT-POSTING` | Process |
| ISO Program Management <br>`CAP-MERCH-01` L1 | capability governed by control | Third-party due diligence before onboarding <br>`CTL-TPRM-DD` | Process |
| Lien Perfection <br>`CAP-LEND-04-01` L2 | capability governed by control | Lien perfection within policy window <br>`CTL-LIEN-PERFECT` | Process |
| Lien Release <br>`CAP-LEND-04-02` L2 | capability governed by control | Title release within statutory deadline <br>`CTL-LIEN-RELEASE` | Process |
| Liquidity Management <br>`CAP-FIN-03` L1 | capability governed by control | Daily settlement and clearing reconciliation <br>`CTL-DAILY-RECON` | Process |
| Liquidity Management <br>`CAP-FIN-03` L1 | capability governed by control | Settlement funding confirmation <br>`CTL-FUNDING-CONF` | Process |
| Loan Boarding <br>`CAP-LEND-03` L1 | capability governed by control | Settlement funding confirmation <br>`CTL-FUNDING-CONF` | Process |
| Loan Boarding <br>`CAP-LEND-03` L1 | capability governed by control | Stipulations cleared before funding <br>`CTL-FUND-STIPS` | Process |
| Loan Management <br>`CAP-LEND` L0 | capability governed by control | Adverse action notice completeness <br>`CTL-ADVERSE-ACT` | Descendant |
| Loan Management <br>`CAP-LEND` L0 | capability governed by control | Ancillary product refund on early termination <br>`CTL-ANCILLARY-REFUND` | Descendant |
| Loan Management <br>`CAP-LEND` L0 | capability governed by control | Application completeness and disclosure <br>`CTL-APP-INTAKE` | Descendant |
| Loan Management <br>`CAP-LEND` L0 | capability governed by control | Collections contact limits <br>`CTL-CONTACT-LIM` | Descendant |
| Loan Management <br>`CAP-LEND` L0 | capability governed by control | Dealer program and markup monitoring <br>`CTL-DEALER-MON` | Descendant |
| Loan Management <br>`CAP-LEND` L0 | capability governed by control | Lien perfection within policy window <br>`CTL-LIEN-PERFECT` | Descendant |
| Loan Management <br>`CAP-LEND` L0 | capability governed by control | Payment posting timeliness <br>`CTL-PMT-POSTING` | Descendant |
| Loan Management <br>`CAP-LEND` L0 | capability governed by control | Repossession and disposition notices <br>`CTL-REPO-NOTICE` | Descendant |
| Loan Management <br>`CAP-LEND` L0 | capability governed by control | Sanctions and watchlist screening <br>`CTL-SANCTIONS` | Descendant |
| Loan Management <br>`CAP-LEND` L0 | capability governed by control | Settlement funding confirmation <br>`CTL-FUNDING-CONF` | Descendant |
| Loan Management <br>`CAP-LEND` L0 | capability governed by control | Stipulations cleared before funding <br>`CTL-FUND-STIPS` | Descendant |
| Loan Management <br>`CAP-LEND` L0 | capability governed by control | Third-party due diligence before onboarding <br>`CTL-TPRM-DD` | Descendant |
| Loan Management <br>`CAP-LEND` L0 | capability governed by control | Title release within statutory deadline <br>`CTL-LIEN-RELEASE` | Descendant |
| Marketing Material Review <br>`CAP-ACQ-04` L1 | capability governed by control | Marketing material compliance review <br>`CTL-MKT-REVIEW` | Process |
| Merchant Boarding <br>`CAP-MERCH-03` L1 | capability governed by control | Merchant screening before boarding <br>`CTL-MERCH-SCREEN` | Process |
| Merchant Credit Underwriting <br>`CAP-MERCH-02-01` L2 | capability governed by control | Merchant exposure limit monitoring <br>`CTL-MERCH-EXPOSURE` | Process |
| Merchant Exposure Monitoring <br>`CAP-MERCH-06` L1 | capability governed by control | Merchant exposure limit monitoring <br>`CTL-MERCH-EXPOSURE` | Process |
| Merchant Funding <br>`CAP-MERCH-04-01` L2 | capability governed by control | Daily settlement and clearing reconciliation <br>`CTL-DAILY-RECON` | Process |
| Merchant Funding <br>`CAP-MERCH-04-01` L2 | capability governed by control | Settlement funding confirmation <br>`CTL-FUNDING-CONF` | Process |
| Merchant Management <br>`CAP-MERCH` L0 | capability governed by control | Daily settlement and clearing reconciliation <br>`CTL-DAILY-RECON` | Descendant |
| Merchant Management <br>`CAP-MERCH` L0 | capability governed by control | Merchant exposure limit monitoring <br>`CTL-MERCH-EXPOSURE` | Descendant |
| Merchant Management <br>`CAP-MERCH` L0 | capability governed by control | Merchant screening before boarding <br>`CTL-MERCH-SCREEN` | Descendant |
| Merchant Management <br>`CAP-MERCH` L0 | capability governed by control | Sanctions and watchlist screening <br>`CTL-SANCTIONS` | Descendant |
| Merchant Management <br>`CAP-MERCH` L0 | capability governed by control | Settlement funding confirmation <br>`CTL-FUNDING-CONF` | Descendant |
| Merchant Management <br>`CAP-MERCH` L0 | capability governed by control | Third-party due diligence before onboarding <br>`CTL-TPRM-DD` | Descendant |
| Merchant Reserve Management <br>`CAP-MERCH-04-02` L2 | capability governed by control | Merchant exposure limit monitoring <br>`CTL-MERCH-EXPOSURE` | Process |
| Merchant Screening <br>`CAP-MERCH-02-02` L2 | capability governed by control | Merchant screening before boarding <br>`CTL-MERCH-SCREEN` | Process |
| Merchant Screening <br>`CAP-MERCH-02-02` L2 | capability governed by control | Sanctions and watchlist screening <br>`CTL-SANCTIONS` | Process |
| Merchant Settlement <br>`CAP-MERCH-04` L1 | capability governed by control | Daily settlement and clearing reconciliation <br>`CTL-DAILY-RECON` | Process |
| Merchant Settlement <br>`CAP-MERCH-04` L1 | capability governed by control | Merchant exposure limit monitoring <br>`CTL-MERCH-EXPOSURE` | Process |
| Merchant Settlement <br>`CAP-MERCH-04` L1 | capability governed by control | Settlement funding confirmation <br>`CTL-FUNDING-CONF` | Process |
| Merchant Underwriting <br>`CAP-MERCH-02` L1 | capability governed by control | Merchant exposure limit monitoring <br>`CTL-MERCH-EXPOSURE` | Process |
| Merchant Underwriting <br>`CAP-MERCH-02` L1 | capability governed by control | Merchant screening before boarding <br>`CTL-MERCH-SCREEN` | Process |
| Merchant Underwriting <br>`CAP-MERCH-02` L1 | capability governed by control | Sanctions and watchlist screening <br>`CTL-SANCTIONS` | Process |
| Network Reconciliation <br>`CAP-PAY-06` L1 | capability governed by control | Daily settlement and clearing reconciliation <br>`CTL-DAILY-RECON` | Process |
| Network Settlement <br>`CAP-PAY-05` L1 | capability governed by control | Daily settlement and clearing reconciliation <br>`CTL-DAILY-RECON` | Process |
| Outbound Contact Operations <br>`CAP-COLL-02` L1 | capability governed by control | Client reporting and feed monitoring <br>`CTL-CLIENT-SLA` | Process |
| Outbound Contact Operations <br>`CAP-COLL-02` L1 | capability governed by control | Collections contact limits <br>`CTL-CONTACT-LIM` | Process |
| Outbound Contact Operations <br>`CAP-COLL-02` L1 | capability governed by control | Statutory collections notices <br>`CTL-FDCPA-NOTICE` | Process |
| Owned-Portfolio Collections Contact <br>`CAP-COLL-02-01` L2 | capability governed by control | Collections contact limits <br>`CTL-CONTACT-LIM` | Process |
| Partner Agreement Management <br>`CAP-PART-05-01` L2 | capability governed by control | Marketing material compliance review <br>`CTL-MKT-REVIEW` | Process |
| Partner Management <br>`CAP-PART` L0 | capability governed by control | Client reporting and feed monitoring <br>`CTL-CLIENT-SLA` | Descendant |
| Partner Management <br>`CAP-PART` L0 | capability governed by control | Close reconciliation sign-off <br>`CTL-CLOSE-SIGNOFF` | Descendant |
| Partner Management <br>`CAP-PART` L0 | capability governed by control | Marketing material compliance review <br>`CTL-MKT-REVIEW` | Descendant |
| Partner Revenue Share Settlement <br>`CAP-PART-05-02` L2 | capability governed by control | Close reconciliation sign-off <br>`CTL-CLOSE-SIGNOFF` | Process |
| Payment Allocation <br>`CAP-PAY-03-02` L2 | capability governed by control | Payment allocation to rule <br>`CTL-PMT-ALLOC` | Process |
| Payment Channel Capture <br>`CAP-PAY-03-01` L2 | capability governed by control | Payment posting timeliness <br>`CTL-PMT-POSTING` | Process |
| Portfolio Conversion <br>`CAP-TPS-02` L1 | capability governed by control | Conversion balance and record verification <br>`CTL-CONV-VERIFY` | Process |
| Privacy Management <br>`CAP-SEC-05` L1 | capability governed by control | Consumer privacy request fulfillment <br>`CTL-PRIV-REQ` | Process |
| Product Management <br>`CAP-PROD` L0 | capability governed by control | Marketing material compliance review <br>`CTL-MKT-REVIEW` | Descendant |
| Product Management <br>`CAP-PROD` L0 | capability governed by control | Notice content and delivery evidence <br>`CTL-NOTICE-CONTENT` | Descendant |
| Product Terms Management <br>`CAP-PROD-03` L1 | capability governed by control | Notice content and delivery evidence <br>`CTL-NOTICE-CONTENT` | Process |
| Quality Engineering <br>`CAP-TECH-08` L1 | capability governed by control | Masked data outside production <br>`CTL-MASK-NONPROD` | Process |
| Quality Engineering <br>`CAP-TECH-08` L1 | capability governed by control | Production change approval <br>`CTL-CHG-APPROVAL` | Process |
| Records Management <br>`CAP-DATA-07` L1 | capability governed by control | Retention schedule enforcement <br>`CTL-RETENTION` | Process |
| Regulatory Change Management <br>`CAP-RGOV-02` L1 | capability governed by control | Regulatory change implementation tracking <br>`CTL-REGCHANGE-TRACK` | Process |
| Regulatory Examination Management <br>`CAP-RGOV-05` L1 | capability governed by control | Regulatory report certification <br>`CTL-REGRPT-CERT` | Process |
| Regulatory Report Management <br>`CAP-FIN-04` L1 | capability governed by control | Ingestion data quality gate <br>`CTL-DQ-GATE` | Process |
| Regulatory Report Management <br>`CAP-FIN-04` L1 | capability governed by control | Regulatory report certification <br>`CTL-REGRPT-CERT` | Process |
| Repossession Management <br>`CAP-LEND-06` L1 | capability governed by control | Repossession and disposition notices <br>`CTL-REPO-NOTICE` | Process |
| Revenue Accounting <br>`CAP-FIN-02` L1 | capability governed by control | Daily settlement and clearing reconciliation <br>`CTL-DAILY-RECON` | Process |
| Reward Management <br>`CAP-REWARD` L0 | capability governed by control | Cycle assessment validation <br>`CTL-CYCLE-VALID` | Descendant |
| Rewards Account Management <br>`CAP-BILL-04` L1 | capability governed by control | Cycle assessment validation <br>`CTL-CYCLE-VALID` | Process |
| Rewards Program Design <br>`CAP-PROD-04` L1 | capability governed by control | Marketing material compliance review <br>`CTL-MKT-REVIEW` | Process |
| Sanctions Screening <br>`CAP-RGOV-07-01` L2 | capability governed by control | Sanctions and watchlist screening <br>`CTL-SANCTIONS` | Process |
| Service Continuity Management <br>`CAP-TECH-05` L1 | capability governed by control | Recovery test against committed objectives <br>`CTL-DR-TEST` | Process |
| Serviced-Portfolio Collections Contact <br>`CAP-COLL-02-02` L2 | capability governed by control | Client reporting and feed monitoring <br>`CTL-CLIENT-SLA` | Process |
| Serviced-Portfolio Collections Contact <br>`CAP-COLL-02-02` L2 | capability governed by control | Collections contact limits <br>`CTL-CONTACT-LIM` | Process |
| Serviced-Portfolio Collections Contact <br>`CAP-COLL-02-02` L2 | capability governed by control | Statutory collections notices <br>`CTL-FDCPA-NOTICE` | Process |
| Servicemember Protections <br>`CAP-SERV-02-02` L2 | capability governed by control | Servicemember protections screening <br>`CTL-SCRA-MLA` | Process |
| Settlement Offers <br>`CAP-COLL-03-02` L2 | capability governed by control | Treatment strategy approval <br>`CTL-TREATMENT-APPR` | Process |
| Solution Delivery <br>`CAP-TECH-01` L1 | capability governed by control | Production change approval <br>`CTL-CHG-APPROVAL` | Process |
| Solution Delivery <br>`CAP-TECH-01` L1 | capability governed by control | Vulnerability remediation service level <br>`CTL-VULN-SLA` | Process |
| Stand-In Processing <br>`CAP-PAY-01-04` L2 | capability governed by control | Authorization availability and stand-in <br>`CTL-AUTH-AVAIL` | Process |
| Statement Generation <br>`CAP-BILL-02` L1 | capability governed by control | Cycle assessment validation <br>`CTL-CYCLE-VALID` | Process |
| Statement Management <br>`CAP-BILL` L0 | capability governed by control | Credit balance refund and escheatment <br>`CTL-CREDIT-BAL` | Descendant |
| Statement Management <br>`CAP-BILL` L0 | capability governed by control | Cycle assessment validation <br>`CTL-CYCLE-VALID` | Descendant |
| Suspicious Activity Reporting <br>`CAP-RGOV-07-03` L2 | capability governed by control | Suspicious activity investigation and filing <br>`CTL-SAR-FILING` | Process |
| Technology Change Management <br>`CAP-TECH-04` L1 | capability governed by control | Production change approval <br>`CTL-CHG-APPROVAL` | Process |
| Technology Management <br>`CAP-TECH` L0 | capability governed by control | Authorization availability and stand-in <br>`CTL-AUTH-AVAIL` | Descendant |
| Technology Management <br>`CAP-TECH` L0 | capability governed by control | Masked data outside production <br>`CTL-MASK-NONPROD` | Descendant |
| Technology Management <br>`CAP-TECH` L0 | capability governed by control | Production change approval <br>`CTL-CHG-APPROVAL` | Descendant |
| Technology Management <br>`CAP-TECH` L0 | capability governed by control | Recovery test against committed objectives <br>`CTL-DR-TEST` | Descendant |
| Technology Management <br>`CAP-TECH` L0 | capability governed by control | Vulnerability remediation service level <br>`CTL-VULN-SLA` | Descendant |
| Technology Service Support <br>`CAP-TECH-03` L1 | capability governed by control | Authorization availability and stand-in <br>`CTL-AUTH-AVAIL` | Process |
| Threat Management <br>`CAP-SEC-02` L1 | capability governed by control | Security incident response execution <br>`CTL-IR-PLAYBOOK` | Process |
| Transaction Fraud Detection <br>`CAP-FRAUD-01` L1 | capability governed by control | Fraud alert handling service level <br>`CTL-FRAUD-SLA` | Process |
| Transaction Management <br>`CAP-PAY` L0 | capability governed by control | Authorization availability and stand-in <br>`CTL-AUTH-AVAIL` | Descendant |
| Transaction Management <br>`CAP-PAY` L0 | capability governed by control | Daily settlement and clearing reconciliation <br>`CTL-DAILY-RECON` | Descendant |
| Transaction Management <br>`CAP-PAY` L0 | capability governed by control | Fraud alert handling service level <br>`CTL-FRAUD-SLA` | Descendant |
| Transaction Management <br>`CAP-PAY` L0 | capability governed by control | Payment allocation to rule <br>`CTL-PMT-ALLOC` | Descendant |
| Transaction Management <br>`CAP-PAY` L0 | capability governed by control | Payment posting timeliness <br>`CTL-PMT-POSTING` | Descendant |
| Transaction Management <br>`CAP-PAY` L0 | capability governed by control | Production change approval <br>`CTL-CHG-APPROVAL` | Descendant |
| Transaction Monitoring <br>`CAP-RGOV-07-02` L2 | capability governed by control | Suspicious activity investigation and filing <br>`CTL-SAR-FILING` | Process |
| Transaction Switching <br>`CAP-PAY-01-05` L2 | capability governed by control | Authorization availability and stand-in <br>`CTL-AUTH-AVAIL` | Process |
| Transaction Switching <br>`CAP-PAY-01-05` L2 | capability governed by control | Production change approval <br>`CTL-CHG-APPROVAL` | Process |
| Vendor Contract Management <br>`CAP-TPRM-02` L1 | capability governed by control | Third-party due diligence before onboarding <br>`CTL-TPRM-DD` | Process |
| Vendor Due Diligence <br>`CAP-TPRM-01` L1 | capability governed by control | Third-party due diligence before onboarding <br>`CTL-TPRM-DD` | Process |
| Vendor Management <br>`CAP-TPRM` L0 | capability governed by control | Third-party due diligence before onboarding <br>`CTL-TPRM-DD` | Descendant |
| Vulnerability Management <br>`CAP-SEC-03` L1 | capability governed by control | Vulnerability remediation service level <br>`CTL-VULN-SLA` | Process |
| Card account master <br>`DA-CARD-ACCOUNT` | data governed by control | Cardholder data scope and evidence maintenance <br>`CTL-PCI-EVIDENCE` | enforced on |
| Card account master <br>`DA-CARD-ACCOUNT` | data governed by control | Retention schedule enforcement <br>`CTL-RETENTION` | enforced on |
| Card transaction history <br>`DA-TRANSACTION` | data governed by control | Cardholder data scope and evidence maintenance <br>`CTL-PCI-EVIDENCE` | enforced on |
| Card transaction history <br>`DA-TRANSACTION` | data governed by control | Daily settlement and clearing reconciliation <br>`CTL-DAILY-RECON` | enforced on |
| Customer 360 curated dataset <br>`DA-CUST360-CURATED` | data governed by control | Ingestion data quality gate <br>`CTL-DQ-GATE` | enforced on |
| Customer 360 curated dataset <br>`DA-CUST360-CURATED` | data governed by control | Masked data outside production <br>`CTL-MASK-NONPROD` | enforced on |
| Customer profile <br>`DA-CUSTOMER-PROFILE` | data governed by control | Consumer privacy request fulfillment <br>`CTL-PRIV-REQ` | enforced on |
| Dispute Management Platform vendor feed <br>`DA-DISPUTES-VENDOR-FEED` | data governed by control | Retention schedule enforcement <br>`CTL-RETENTION` | enforced on |
| NICE Actimize Screening outcomes <br>`DA-SCREENING-OUTCOMES` | data governed by control | Retention schedule enforcement <br>`CTL-RETENTION` | enforced on |
| Application fraud screening <br>`SYS-APPFRAUD` | system governed by control | Fraud alert handling service level <br>`CTL-FRAUD-SLA` | enforced by |
| Authorization Switch <br>`SYS-AUTH-SWITCH` | system governed by control | Authorization availability and stand-in <br>`CTL-AUTH-AVAIL` | enforced by |
| Authorization Switch <br>`SYS-AUTH-SWITCH` | system governed by control | Cardholder data scope and evidence maintenance <br>`CTL-PCI-EVIDENCE` | enforced by |
| Brokered deposit settlement gateway <br>`SYS-BROKER-GW` | system governed by control | Brokered deposit position reconciliation <br>`CTL-BROKERED-RECON` | enforced by |
| Campaign management <br>`SYS-MARKETING` | system governed by control | Marketing material compliance review <br>`CTL-MKT-REVIEW` | enforced by |
| Card production and fulfillment <br>`SYS-CARD-FULFILL` | system governed by control | Third-party due diligence before onboarding <br>`CTL-TPRM-DD` | enforced by |
| Cardholder mobile application <br>`SYS-MOBILE` | system governed by control | Cardholder authentication to policy <br>`CTL-AUTH-POLICY` | enforced by |
| Collections Workspace Service <br>`SYS-COLLECT-API` | system governed by control | Collections contact limits <br>`CTL-CONTACT-LIM` | enforced by |
| Collections Workspace Service <br>`SYS-COLLECT-API` | system governed by control | Statutory collections notices <br>`CTL-FDCPA-NOTICE` | enforced by |
| Collections Workspace Web <br>`SYS-COLLECT-WEB` | system governed by control | Collections contact limits <br>`CTL-CONTACT-LIM` | enforced by |
| Contact center platform <br>`SYS-CONTACT` | system governed by control | Cardholder authentication to policy <br>`CTL-AUTH-POLICY` | enforced by |
| Contact center platform <br>`SYS-CONTACT` | system governed by control | Complaint regulatory routing <br>`CTL-COMPLAINT-REG` | enforced by |
| Core Card Ledger <br>`SYS-CORE-LEDGER` | system governed by control | Cardholder data scope and evidence maintenance <br>`CTL-PCI-EVIDENCE` | enforced by |
| Core Card Ledger <br>`SYS-CORE-LEDGER` | system governed by control | Cycle assessment validation <br>`CTL-CYCLE-VALID` | enforced by |
| Core Card Ledger <br>`SYS-CORE-LEDGER` | system governed by control | Daily settlement and clearing reconciliation <br>`CTL-DAILY-RECON` | enforced by |
| Core Card Ledger <br>`SYS-CORE-LEDGER` | system governed by control | Payment posting timeliness <br>`CTL-PMT-POSTING` | enforced by |
| Core Card Ledger <br>`SYS-CORE-LEDGER` | system governed by control | Production change approval <br>`CTL-CHG-APPROVAL` | enforced by |
| Core Card Ledger <br>`SYS-CORE-LEDGER` | system governed by control | Recovery test against committed objectives <br>`CTL-DR-TEST` | enforced by |
| Credit bureau gateway <br>`SYS-BUREAU-GW` | system governed by control | Bureau furnishing accuracy <br>`CTL-BUREAU-ACC` | enforced by |
| Credit bureau gateway <br>`SYS-BUREAU-GW` | system governed by control | Dispute acknowledgment timeliness <br>`CTL-REGE-ACK` | enforced by |
| Credit bureau gateway <br>`SYS-BUREAU-GW` | system governed by control | Furnishing and bucketing reconciliation <br>`CTL-METRO2-RECON` | enforced by |
| Credit data and decisioning environment <br>`SYS-CREDIT-DATA` | system governed by control | Fair lending testing <br>`CTL-FAIR-LEND-TEST` | enforced by |
| Credit data and decisioning environment <br>`SYS-CREDIT-DATA` | system governed by control | Ingestion data quality gate <br>`CTL-DQ-GATE` | enforced by |
| Customer 360 Pipeline <br>`SYS-CUST360-PIPELINE` | system governed by control | Ingestion data quality gate <br>`CTL-DQ-GATE` | enforced by |
| Customer 360 Pipeline <br>`SYS-CUST360-PIPELINE` | system governed by control | Masked data outside production <br>`CTL-MASK-NONPROD` | enforced by |
| Customer Identity Service <br>`SYS-IDENTITY-SVC` | system governed by control | Cardholder authentication to policy <br>`CTL-AUTH-POLICY` | enforced by |
| Customer Identity Service <br>`SYS-IDENTITY-SVC` | system governed by control | Periodic access certification <br>`CTL-ACCESS-CERT` | enforced by |
| Dealer portal <br>`SYS-DEALER-PORTAL` | system governed by control | Dealer program and markup monitoring <br>`CTL-DEALER-MON` | enforced by |
| Deposit platform <br>`SYS-DEPOSIT` | system governed by control | Deposit interest tax reporting <br>`CTL-TAX-REPORT` | enforced by |
| Deposit platform <br>`SYS-DEPOSIT` | system governed by control | Sanctions and watchlist screening <br>`CTL-SANCTIONS` | enforced by |
| Dispute Management Platform Integration Gateway <br>`SYS-DISPUTES-GATEWAY` | system governed by control | Third-party due diligence before onboarding <br>`CTL-TPRM-DD` | enforced by |
| Document management and archive <br>`SYS-DOC` | system governed by control | Notice content and delivery evidence <br>`CTL-NOTICE-CONTENT` | enforced by |
| Document management and archive <br>`SYS-DOC` | system governed by control | Retention schedule enforcement <br>`CTL-RETENTION` | enforced by |
| Dynamics 365 Customer Service <br>`SYS-CRM` | system governed by control | Complaint regulatory routing <br>`CTL-COMPLAINT-REG` | enforced by |
| Dynamics 365 Customer Service <br>`SYS-CRM` | system governed by control | Consumer privacy request fulfillment <br>`CTL-PRIV-REQ` | enforced by |
| Experian Credit Bureau <br>`SYS-CREDIT-BUREAU` | system governed by control | Bureau furnishing accuracy <br>`CTL-BUREAU-ACC` | enforced by |
| Experian Credit Bureau <br>`SYS-CREDIT-BUREAU` | system governed by control | Furnishing and bucketing reconciliation <br>`CTL-METRO2-RECON` | enforced by |
| Experian Credit Bureau <br>`SYS-CREDIT-BUREAU` | system governed by control | Third-party due diligence before onboarding <br>`CTL-TPRM-DD` | enforced by |
| Financial crimes platform <br>`SYS-AML` | system governed by control | Sanctions and watchlist screening <br>`CTL-SANCTIONS` | enforced by |
| Financial crimes platform <br>`SYS-AML` | system governed by control | Suspicious activity investigation and filing <br>`CTL-SAR-FILING` | enforced by |
| General ledger <br>`SYS-GL` | system governed by control | Close reconciliation sign-off <br>`CTL-CLOSE-SIGNOFF` | enforced by |
| General ledger <br>`SYS-GL` | system governed by control | Daily settlement and clearing reconciliation <br>`CTL-DAILY-RECON` | enforced by |
| Governance catalog <br>`SYS-CATALOG` | system governed by control | Retention schedule enforcement <br>`CTL-RETENTION` | enforced by |
| Governance, risk and compliance platform <br>`SYS-GRC` | system governed by control | Regulatory change implementation tracking <br>`CTL-REGCHANGE-TRACK` | enforced by |
| Identity and access management <br>`SYS-IAM` | system governed by control | Periodic access certification <br>`CTL-ACCESS-CERT` | enforced by |
| Identity Document Verification <br>`SYS-IDV-VENDOR` | system governed by control | Third-party due diligence before onboarding <br>`CTL-TPRM-DD` | enforced by |
| Identity verification <br>`SYS-KYC` | system governed by control | Sanctions and watchlist screening <br>`CTL-SANCTIONS` | enforced by |
| Identity verification <br>`SYS-KYC` | system governed by control | Servicemember protections screening <br>`CTL-SCRA-MLA` | enforced by |
| Indirect loan origination system <br>`SYS-LOS` | system governed by control | Adverse action notice completeness <br>`CTL-ADVERSE-ACT` | enforced by |
| Indirect loan origination system <br>`SYS-LOS` | system governed by control | Application completeness and disclosure <br>`CTL-APP-INTAKE` | enforced by |
| Indirect loan origination system <br>`SYS-LOS` | system governed by control | Stipulations cleared before funding <br>`CTL-FUND-STIPS` | enforced by |
| Installment Lending Integration Hub <br>`SYS-LENDING-HUB` | system governed by control | Production change approval <br>`CTL-CHG-APPROVAL` | enforced by |
| Installment loan servicing platform <br>`SYS-LOAN-SVC` | system governed by control | Ancillary product refund on early termination <br>`CTL-ANCILLARY-REFUND` | enforced by |
| Installment loan servicing platform <br>`SYS-LOAN-SVC` | system governed by control | Payment posting timeliness <br>`CTL-PMT-POSTING` | enforced by |
| IT service management <br>`SYS-ITSM` | system governed by control | Production change approval <br>`CTL-CHG-APPROVAL` | enforced by |
| IVR and self-service voice <br>`SYS-IVR` | system governed by control | Cardholder authentication to policy <br>`CTL-AUTH-POLICY` | enforced by |
| Merchant acquiring platform <br>`SYS-MERCH-ACQ` | system governed by control | Cardholder data scope and evidence maintenance <br>`CTL-PCI-EVIDENCE` | enforced by |
| Merchant acquiring platform <br>`SYS-MERCH-ACQ` | system governed by control | Daily settlement and clearing reconciliation <br>`CTL-DAILY-RECON` | enforced by |
| Merchant risk monitoring <br>`SYS-MERCH-RISK` | system governed by control | Merchant exposure limit monitoring <br>`CTL-MERCH-EXPOSURE` | enforced by |
| Merchant risk monitoring <br>`SYS-MERCH-RISK` | system governed by control | Merchant screening before boarding <br>`CTL-MERCH-SCREEN` | enforced by |
| Model platform <br>`SYS-MODEL` | system governed by control | Adverse action notice completeness <br>`CTL-ADVERSE-ACT` | enforced by |
| Model platform <br>`SYS-MODEL` | system governed by control | Treatment strategy approval <br>`CTL-TREATMENT-APPR` | enforced by |
| NICE Actimize Screening <br>`SYS-SCREENING-VENDOR` | system governed by control | Sanctions and watchlist screening <br>`CTL-SANCTIONS` | enforced by |
| NICE Actimize Screening <br>`SYS-SCREENING-VENDOR` | system governed by control | Third-party due diligence before onboarding <br>`CTL-TPRM-DD` | enforced by |
| NICE Actimize Screening Identity Federation <br>`SYS-SCREENING-FEDERATION` | system governed by control | Periodic access certification <br>`CTL-ACCESS-CERT` | enforced by |
| NICE Actimize Screening Integration Gateway <br>`SYS-SCREENING-GATEWAY` | system governed by control | Sanctions and watchlist screening <br>`CTL-SANCTIONS` | enforced by |
| Observability platform <br>`SYS-OBSERV` | system governed by control | Security incident response execution <br>`CTL-IR-PLAYBOOK` | enforced by |
| Open Banking Affordability <br>`SYS-OBAFF-VENDOR` | system governed by control | Third-party due diligence before onboarding <br>`CTL-TPRM-DD` | enforced by |
| Open Banking Affordability Integration Gateway <br>`SYS-OBAFF-GATEWAY` | system governed by control | Consumer privacy request fulfillment <br>`CTL-PRIV-REQ` | enforced by |
| Open Banking Affordability Integration Gateway <br>`SYS-OBAFF-GATEWAY` | system governed by control | Third-party due diligence before onboarding <br>`CTL-TPRM-DD` | enforced by |
| Open Banking Affordability Private Egress <br>`SYS-OBAFF-EGRESS` | system governed by control | Periodic access certification <br>`CTL-ACCESS-CERT` | enforced by |
| Open Banking Affordability Webhook Listener <br>`SYS-OBAFF-WEBHOOKS` | system governed by control | Security incident response execution <br>`CTL-IR-PLAYBOOK` | enforced by |
| Originations decision engine <br>`SYS-ORIG-DECISION` | system governed by control | Adverse action notice completeness <br>`CTL-ADVERSE-ACT` | enforced by |
| Originations decision engine <br>`SYS-ORIG-DECISION` | system governed by control | Application completeness and disclosure <br>`CTL-APP-INTAKE` | enforced by |
| Outbound contact platform <br>`SYS-DIALER` | system governed by control | Collections contact limits <br>`CTL-CONTACT-LIM` | enforced by |
| Payment capture gateway <br>`SYS-PAYMENT-GW` | system governed by control | Cardholder data scope and evidence maintenance <br>`CTL-PCI-EVIDENCE` | enforced by |
| Payment capture gateway <br>`SYS-PAYMENT-GW` | system governed by control | Payment posting timeliness <br>`CTL-PMT-POSTING` | enforced by |
| Pega Smart Dispute <br>`SYS-DISPUTES-SAAS` | system governed by control | Dispute acknowledgment timeliness <br>`CTL-REGE-ACK` | enforced by |
| Pega Smart Dispute <br>`SYS-DISPUTES-SAAS` | system governed by control | Dispute determination timeliness and notice <br>`CTL-REGE-DETERM` | enforced by |
| Pega Smart Dispute <br>`SYS-DISPUTES-SAAS` | system governed by control | Provisional credit within regulatory window <br>`CTL-REGE-PROVCR` | enforced by |
| Pega Smart Dispute <br>`SYS-DISPUTES-SAAS` | system governed by control | Third-party due diligence before onboarding <br>`CTL-TPRM-DD` | enforced by |
| Prospect and marketing data services <br>`SYS-PROSPECT-DATA` | system governed by control | Consumer privacy request fulfillment <br>`CTL-PRIV-REQ` | enforced by |
| Reconciliation platform <br>`SYS-RECON` | system governed by control | Close reconciliation sign-off <br>`CTL-CLOSE-SIGNOFF` | enforced by |
| Reconciliation platform <br>`SYS-RECON` | system governed by control | Daily settlement and clearing reconciliation <br>`CTL-DAILY-RECON` | enforced by |
| Regulatory Reporting Engine <br>`SYS-REG-REPORTING` | system governed by control | Close reconciliation sign-off <br>`CTL-CLOSE-SIGNOFF` | enforced by |
| Regulatory Reporting Engine <br>`SYS-REG-REPORTING` | system governed by control | Regulatory report certification <br>`CTL-REGRPT-CERT` | enforced by |
| Repossession and remarketing management <br>`SYS-REMARKET` | system governed by control | Repossession and disposition notices <br>`CTL-REPO-NOTICE` | enforced by |
| Security Monitoring <br>`SYS-SIEM` | system governed by control | Periodic access certification <br>`CTL-ACCESS-CERT` | enforced by |
| Security Monitoring <br>`SYS-SIEM` | system governed by control | Retention schedule enforcement <br>`CTL-RETENTION` | enforced by |
| Security Monitoring <br>`SYS-SIEM` | system governed by control | Security incident response execution <br>`CTL-IR-PLAYBOOK` | enforced by |
| Servicing client portal <br>`SYS-CLIENT-PORTAL` | system governed by control | Client reporting and feed monitoring <br>`CTL-CLIENT-SLA` | enforced by |
| Source control and CI/CD pipeline <br>`SYS-SCM` | system governed by control | Production change approval <br>`CTL-CHG-APPROVAL` | enforced by |
| Statement Generation <br>`SYS-STATEMENTS` | system governed by control | Cycle assessment validation <br>`CTL-CYCLE-VALID` | enforced by |
| Statement Generation <br>`SYS-STATEMENTS` | system governed by control | Notice content and delivery evidence <br>`CTL-NOTICE-CONTENT` | enforced by |
| Test management and automation <br>`SYS-TESTMGMT` | system governed by control | Masked data outside production <br>`CTL-MASK-NONPROD` | enforced by |
| Title and lien management <br>`SYS-TITLE` | system governed by control | Lien perfection within policy window <br>`CTL-LIEN-PERFECT` | enforced by |
| Title and lien management <br>`SYS-TITLE` | system governed by control | Title release within statutory deadline <br>`CTL-LIEN-RELEASE` | enforced by |
| Tokenization and credential management <br>`SYS-TOKEN` | system governed by control | Cardholder data scope and evidence maintenance <br>`CTL-PCI-EVIDENCE` | enforced by |
| Transaction fraud detection <br>`SYS-FRAUD-DETECT` | system governed by control | Fraud alert handling service level <br>`CTL-FRAUD-SLA` | enforced by |
| Treasury management <br>`SYS-TREASURY` | system governed by control | Settlement funding confirmation <br>`CTL-FUNDING-CONF` | enforced by |
| Work and change tracking <br>`SYS-WORKTRACK` | system governed by control | Regulatory change implementation tracking <br>`CTL-REGCHANGE-TRACK` | enforced by |

372 relationships across 263 entities. Generated from the model; this is a report rather than a diagram, so it is a table.
