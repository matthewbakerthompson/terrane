# Governance, risk and compliance platform — Processes and Capabilities

One system, every process that uses it and in what role, and the capabilities those processes support. This shows the business impact of changing the system. A long list against a low criticality rating is worth a second look.

```mermaid
%%{init: {'flowchart': {'curve': 'basis'}} }%%
flowchart LR
  %% Governance, risk and compliance platform — Processes and Capabilities
  %% Generated from the model by `terrane render`. Do not edit by hand.

  subgraph grp_Capability["Capability"]
    direction LR
    CAP_TPS_05{{"Client Oversight Support"}}
    CAP_PART_05{{"Co-Brand Partner<br/>Management"}}
    CAP_CORP_02{{"Competency Management"}}
    CAP_SERV_05{{"Complaint Management"}}
    CAP_RGOV_06{{"Complaint Oversight"}}
    CAP_RGOV_03{{"Compliance Testing"}}
    CAP_SEC_06{{"Cyber Risk Management"}}
    CAP_SEC_04{{"Data Protection"}}
    CAP_SEC_04_01{{"Data-at-Rest Protection"}}
    CAP_LEND_01{{"Dealer Program Management"}}
    CAP_STRAT_04{{"Enterprise Architecture<br/>Management"}}
    CAP_RGOV_09{{"Fair Lending Monitoring"}}
    CAP_RGOV_10{{"Internal Audit"}}
    CAP_MERCH_01{{"ISO Program Management"}}
    CAP_RGOV_04{{"Issue Management"}}
    CAP_RGOV_08{{"Model Risk Governance"}}
    CAP_TPRM_03_01{{"Ongoing Third-Party<br/>Monitoring"}}
    CAP_TPRM_03{{"Ongoing Vendor Risk<br/>Monitoring"}}
    CAP_PART_05_01{{"Partner Agreement<br/>Management"}}
    CAP_SEC_08{{"Platform Security"}}
    CAP_RGOV_11{{"Policy Management"}}
    CAP_SEC_05{{"Privacy Management"}}
    CAP_PROD_03{{"Product Terms Management"}}
    CAP_RGOV_02{{"Regulatory Change<br/>Management"}}
    CAP_RGOV_05{{"Regulatory Examination<br/>Management"}}
    CAP_RGOV_01{{"Risk Appetite Management"}}
    CAP_TECH_01_02{{"Secure Development"}}
    CAP_SEC_11{{"Security Assessment"}}
    CAP_TECH_05{{"Service Continuity<br/>Management"}}
    CAP_PART_03{{"Servicing Client<br/>Contracting"}}
    CAP_TECH_01{{"Solution Delivery"}}
    CAP_PART_01{{"Sponsor Bank Relationship"}}
    CAP_TPRM_03_02{{"Third-Party Performance<br/>Review"}}
    CAP_TPRM_02{{"Vendor Contract Management"}}
    CAP_TPRM_01{{"Vendor Due Diligence"}}
    CAP_TPRM_04{{"Vendor Exit Planning"}}
    CAP_SEC_03{{"Vulnerability Management"}}
  end

  subgraph grp_Process["Process"]
    direction LR
    P_COMPLIANCE_005[\"Analyze complaint signal<br/>for conduct risk"/]
    P_COMPLIANCE_001[\"Assess and land regulatory<br/>change"/]
    P_INFOSEC_013[\"Assess cyber risk<br/>scenarios against the<br/>board's appetite"/]
    P_COMPLIANCE_009[\"Assign and track required<br/>training"/]
    P_PRODUCT_002[\"Author and version<br/>disclosure"/]
    P_RISK_005[\"Calibrate risk appetite<br/>limits and escalate<br/>breaches"/]
    P_SERVICING_006[\"Capture and resolve<br/>complaint"/]
    P_INFOSEC_015[\"Check configurations<br/>against hardening<br/>baselines and fix drift"/]
    P_INFOSEC_017[\"Commission penetration<br/>tests and track findings<br/>to closure"/]
    P_INFOSEC_010[\"Confirm encryption at rest<br/>for sensitive data stores"/]
    P_RISK_003[\"Coordinate regulatory<br/>examination"/]
    P_EA_008[\"Evaluate and select a<br/>technology or platform"/]
    P_COMPLIANCE_002[\"Execute compliance<br/>monitoring test"/]
    P_TECH_003[\"Execute disaster recovery<br/>test"/]
    P_VENDORMGMT_003[\"Execute supplier exit"/]
    P_PRIVACY_001[\"Fulfill consumer privacy<br/>request"/]
    P_PARTNERSHIPS_001[\"Fulfill issuing bank<br/>oversight obligations"/]
    P_EA_003[\"Grant or decline an<br/>architecture exception"/]
    P_INFOSEC_004[\"Maintain cardholder data<br/>scope and evidence"/]
    P_PARTNERSHIPS_002[\"Manage co-brand program<br/>agreement"/]
    P_RISK_001[\"Manage issue and<br/>remediation to closure"/]
    P_VENDORMGMT_002[\"Monitor supplier risk and<br/>performance"/]
    P_VENDORMGMT_001[\"Onboard and diligence<br/>supplier"/]
    P_MERCHANT_001[\"Onboard and oversee ISO or<br/>agent"/]
    P_RISK_006[\"Plan and execute<br/>risk-based audit<br/>engagements"/]
    P_CLIENTMGMT_001[\"Qualify, price, and<br/>contract servicing client"/]
    P_LENDING_001[\"Recruit, vet, and contract<br/>dealer"/]
    P_RISK_007[\"Run the annual policy<br/>review and attestation<br/>cycle"/]
    P_APPDEV_005[\"Scan code and dependencies<br/>for security defects"/]
    P_VENDORMGMT_005[\"Score supplier service<br/>levels and claim service<br/>credits"/]
    P_TPS_007[\"Support client audit or<br/>examination"/]
    P_COMPLIANCE_006[\"Test credit decisions and<br/>pricing for fair lending"/]
    P_APPDEV_011[\"Threat-model a design<br/>before build"/]
    P_VENDORMGMT_004[\"Triage third-party risk<br/>alerts between assessments"/]
    P_RISK_002[\"Validate model<br/>independently"/]
  end

  subgraph grp_System["System"]
    direction LR
    SYS_GRC["Governance, risk and<br/>compliance platform"]
  end

  P_SERVICING_006 -->|"Supporting"| SYS_GRC
  P_TPS_007 -->|"Primary"| SYS_GRC
  P_COMPLIANCE_001 -->|"Primary"| SYS_GRC
  P_COMPLIANCE_002 -->|"Primary"| SYS_GRC
  P_COMPLIANCE_005 -->|"Primary"| SYS_GRC
  P_RISK_001 -->|"Primary"| SYS_GRC
  P_RISK_002 -->|"Supporting"| SYS_GRC
  P_RISK_003 -->|"Primary"| SYS_GRC
  P_TECH_003 -->|"Supporting"| SYS_GRC
  P_INFOSEC_004 -->|"Primary"| SYS_GRC
  P_PRIVACY_001 -->|"Primary"| SYS_GRC
  P_VENDORMGMT_001 -->|"Primary"| SYS_GRC
  P_VENDORMGMT_002 -->|"Primary"| SYS_GRC
  P_VENDORMGMT_003 -->|"Primary"| SYS_GRC
  P_PRODUCT_002 -->|"Supporting"| SYS_GRC
  P_PARTNERSHIPS_001 -->|"Primary"| SYS_GRC
  P_EA_003 -->|"Supporting"| SYS_GRC
  P_EA_008 -->|"Supporting"| SYS_GRC
  P_APPDEV_005 -->|"Supporting"| SYS_GRC
  P_LENDING_001 -->|"Supporting"| SYS_GRC
  P_MERCHANT_001 -->|"Supporting"| SYS_GRC
  P_PARTNERSHIPS_002 -->|"Primary"| SYS_GRC
  P_CLIENTMGMT_001 -->|"Supporting"| SYS_GRC
  P_COMPLIANCE_006 -->|"Supporting"| SYS_GRC
  P_APPDEV_011 -->|"Supporting"| SYS_GRC
  P_COMPLIANCE_009 -->|"Supporting"| SYS_GRC
  P_INFOSEC_010 -->|"Supporting"| SYS_GRC
  P_INFOSEC_013 -->|"Primary"| SYS_GRC
  P_INFOSEC_015 -->|"Supporting"| SYS_GRC
  P_INFOSEC_017 -->|"Primary"| SYS_GRC
  P_RISK_005 -->|"Primary"| SYS_GRC
  P_RISK_006 -->|"Primary"| SYS_GRC
  P_RISK_007 -->|"Primary"| SYS_GRC
  P_VENDORMGMT_004 -->|"Primary"| SYS_GRC
  P_VENDORMGMT_005 -->|"Primary"| SYS_GRC
  P_SERVICING_006 -->|"supports"| CAP_SERV_05
  P_SERVICING_006 -->|"supports"| CAP_RGOV_06
  P_TPS_007 -->|"supports"| CAP_TPS_05
  P_COMPLIANCE_001 -->|"supports"| CAP_RGOV_02
  P_COMPLIANCE_002 -->|"supports"| CAP_RGOV_03
  P_COMPLIANCE_005 -->|"supports"| CAP_RGOV_06
  P_RISK_001 -->|"supports"| CAP_RGOV_04
  P_RISK_002 -->|"supports"| CAP_RGOV_08
  P_RISK_003 -->|"supports"| CAP_RGOV_05
  P_TECH_003 -->|"supports"| CAP_TECH_05
  P_INFOSEC_004 -->|"supports"| CAP_SEC_04
  P_PRIVACY_001 -->|"supports"| CAP_SEC_05
  P_VENDORMGMT_001 -->|"supports"| CAP_TPRM_01
  P_VENDORMGMT_001 -->|"supports"| CAP_TPRM_02
  P_VENDORMGMT_002 -->|"supports"| CAP_TPRM_03
  P_VENDORMGMT_003 -->|"supports"| CAP_TPRM_04
  P_PRODUCT_002 -->|"supports"| CAP_PROD_03
  P_PARTNERSHIPS_001 -->|"supports"| CAP_PART_01
  P_EA_003 -->|"supports"| CAP_STRAT_04
  P_EA_003 -->|"supports"| CAP_RGOV_04
  P_EA_008 -->|"supports"| CAP_STRAT_04
  P_EA_008 -->|"supports"| CAP_TPRM_01
  P_APPDEV_005 -->|"supports"| CAP_TECH_01
  P_APPDEV_005 -->|"supports"| CAP_SEC_03
  P_LENDING_001 -->|"supports"| CAP_LEND_01
  P_MERCHANT_001 -->|"supports"| CAP_MERCH_01
  P_PARTNERSHIPS_002 -->|"supports"| CAP_PART_05_01
  P_CLIENTMGMT_001 -->|"supports"| CAP_PART_03
  P_COMPLIANCE_006 -->|"supports"| CAP_RGOV_09
  P_PARTNERSHIPS_002 -->|"supports"| CAP_PART_05
  P_APPDEV_011 -->|"supports"| CAP_TECH_01_02
  P_COMPLIANCE_009 -->|"supports"| CAP_CORP_02
  P_INFOSEC_010 -->|"supports"| CAP_SEC_04_01
  P_INFOSEC_013 -->|"supports"| CAP_SEC_06
  P_INFOSEC_015 -->|"supports"| CAP_SEC_08
  P_INFOSEC_017 -->|"supports"| CAP_SEC_11
  P_RISK_005 -->|"supports"| CAP_RGOV_01
  P_RISK_006 -->|"supports"| CAP_RGOV_10
  P_RISK_007 -->|"supports"| CAP_RGOV_11
  P_VENDORMGMT_004 -->|"supports"| CAP_TPRM_03_01
  P_VENDORMGMT_005 -->|"supports"| CAP_TPRM_03_02

  classDef s_capabilities__capabilities fill:#ddd6fe,stroke:#6d28d9,color:#0f172a,stroke-width:1.4px;
  classDef s_processes__processes fill:#bae6fd,stroke:#0369a1,color:#0f172a,stroke-width:1.4px;
  classDef s_systems__systems fill:#c7d6ff,stroke:#4338ca,color:#0f172a,stroke-width:1.4px;
  class CAP_CORP_02,CAP_LEND_01,CAP_MERCH_01,CAP_PART_01,CAP_PART_03,CAP_PART_05,CAP_PART_05_01,CAP_PROD_03,CAP_RGOV_01,CAP_RGOV_02,CAP_RGOV_03,CAP_RGOV_04,CAP_RGOV_05,CAP_RGOV_06,CAP_RGOV_08,CAP_RGOV_09,CAP_RGOV_10,CAP_RGOV_11,CAP_SEC_03,CAP_SEC_04,CAP_SEC_04_01,CAP_SEC_05,CAP_SEC_06,CAP_SEC_08,CAP_SEC_11,CAP_SERV_05,CAP_STRAT_04,CAP_TECH_01,CAP_TECH_01_02,CAP_TECH_05,CAP_TPRM_01,CAP_TPRM_02,CAP_TPRM_03,CAP_TPRM_03_01,CAP_TPRM_03_02,CAP_TPRM_04,CAP_TPS_05 s_capabilities__capabilities;
  class P_APPDEV_005,P_APPDEV_011,P_CLIENTMGMT_001,P_COMPLIANCE_001,P_COMPLIANCE_002,P_COMPLIANCE_005,P_COMPLIANCE_006,P_COMPLIANCE_009,P_EA_003,P_EA_008,P_INFOSEC_004,P_INFOSEC_010,P_INFOSEC_013,P_INFOSEC_015,P_INFOSEC_017,P_LENDING_001,P_MERCHANT_001,P_PARTNERSHIPS_001,P_PARTNERSHIPS_002,P_PRIVACY_001,P_PRODUCT_002,P_RISK_001,P_RISK_002,P_RISK_003,P_RISK_005,P_RISK_006,P_RISK_007,P_SERVICING_006,P_TECH_003,P_TPS_007,P_VENDORMGMT_001,P_VENDORMGMT_002,P_VENDORMGMT_003,P_VENDORMGMT_004,P_VENDORMGMT_005 s_processes__processes;
  class SYS_GRC s_systems__systems;
  classDef boundary1 fill:#f3f5fb,stroke:#8f9bb5,color:#3b4a6b;
  class grp_Capability,grp_Process,grp_System boundary1;
```

The same view as the app draws it, written beside the Mermaid by `terrane render`:

![Governance, risk and compliance platform — Processes and Capabilities](../svg/system-processes--sys-grc.svg)

**Hue is the entity type.**

| | Entity type |
|---|---|
| `#6d28d9` | capabilities |
| `#0369a1` | processes |
| `#4338ca` | systems |

73 entities, 76 relationships. Generated from the model; edit the model, not this file.

> 73 entities on an architecture diagram. Past about 40 this has become a landscape: narrow the scope, or mark it `kind: map`.
