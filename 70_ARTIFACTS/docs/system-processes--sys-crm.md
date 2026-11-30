# Dynamics 365 Customer Service — Processes and Capabilities

One system, every process that uses it grouped by its role, Primary or Supporting, and the capabilities those processes support: what changing the system would touch.

```mermaid
%%{init: {'flowchart': {'curve': 'basis'}} }%%
flowchart LR
  %% Dynamics 365 Customer Service — Processes and Capabilities
  %% Generated from the model by `terrane render`. Do not edit by hand.

  subgraph grp_Capability["Capability"]
    direction LR
    CAP_SEC_01{{"Access Management"}}
    CAP_SERV_02{{"Account Maintenance"}}
    CAP_FRAUD_06{{"Account Takeover Response"}}
    CAP_BILL_05{{"Balance Adjustment"}}
    CAP_SERV_05{{"Complaint Management"}}
    CAP_RGOV_06{{"Complaint Oversight"}}
    CAP_SERV_01_01{{"Contact Center Operations"}}
    CAP_SERV_01_02{{"Contact Routing"}}
    CAP_COLL_09{{"Credit Report Dispute<br/>Resolution"}}
    CAP_SERV_01{{"Customer Contact<br/>Management"}}
    CAP_SERV_09{{"Customer Retention"}}
    CAP_FRAUD_03{{"Dispute Intake"}}
    CAP_FRAUD_02{{"Fraud Case Investigation"}}
    CAP_SERV_02_01{{"General Account<br/>Maintenance"}}
    CAP_SERV_07{{"Hardship Program<br/>Management"}}
    CAP_LEND_05{{"Installment Loan Servicing"}}
    CAP_SEC_05{{"Privacy Management"}}
    CAP_SERV_06{{"Servicing Knowledge<br/>Management"}}
  end

  subgraph grp_Process["Process"]
    direction LR
    subgraph grp_Process__Primary["Primary"]
      direction LR
      P_SERVICING_006[\"Capture and resolve<br/>complaint"/]
      P_SERVICING_009[\"Maintain servicing<br/>knowledge content"/]
      P_SERVICING_014[\"Retain account at closure<br/>request"/]
    end
    subgraph grp_Process__Supporting["Supporting"]
      direction LR
      P_COMPLIANCE_005[\"Analyze complaint signal<br/>for conduct risk"/]
      P_SERVICING_005[\"Authenticate cardholder"/]
      P_SERVICING_008[\"Enroll account in hardship<br/>or assistance program"/]
      P_SERVICING_004[\"Execute account<br/>maintenance request"/]
      P_PRIVACY_001[\"Fulfill consumer privacy<br/>request"/]
      P_CUST_INQ_001[\"Handle cardholder inquiry"/]
      P_COLLECTIONS_006[\"Handle credit reporting<br/>dispute"/]
      P_FRAUD_002[\"Investigate and adjudicate<br/>fraud case"/]
      P_SERVICING_003[\"Process billing adjustment<br/>or goodwill credit"/]
      P_DISPUTE_001[\"Process cardholder dispute<br/>claim"/]
      P_FRAUD_003[\"Respond to account<br/>takeover event"/]
      P_LENDING_010[\"Service installment loan<br/>account requests"/]
    end
  end

  subgraph grp_System["System"]
    direction LR
    SYS_CRM["Dynamics 365 Customer<br/>Service<br/>[Microsoft]"]
  end

  P_SERVICING_003 -->|"supports"| CAP_BILL_05
  P_CUST_INQ_001 -->|"supports"| CAP_SERV_01
  P_CUST_INQ_001 -->|"supports"| CAP_SERV_02
  P_SERVICING_004 -->|"supports"| CAP_SERV_02
  P_SERVICING_005 -->|"supports"| CAP_SEC_01
  P_SERVICING_005 -->|"supports"| CAP_FRAUD_06
  P_SERVICING_006 -->|"supports"| CAP_SERV_05
  P_SERVICING_006 -->|"supports"| CAP_RGOV_06
  P_SERVICING_008 -->|"supports"| CAP_SERV_07
  P_SERVICING_009 -->|"supports"| CAP_SERV_06
  P_FRAUD_002 -->|"supports"| CAP_FRAUD_02
  P_FRAUD_003 -->|"supports"| CAP_FRAUD_06
  P_DISPUTE_001 -->|"supports"| CAP_FRAUD_03
  P_COLLECTIONS_006 -->|"supports"| CAP_COLL_09
  P_COMPLIANCE_005 -->|"supports"| CAP_RGOV_06
  P_PRIVACY_001 -->|"supports"| CAP_SEC_05
  P_LENDING_010 -->|"supports"| CAP_LEND_05
  P_SERVICING_014 -->|"supports"| CAP_SERV_09
  P_SERVICING_004 -->|"supports"| CAP_SERV_02_01
  P_CUST_INQ_001 -->|"supports"| CAP_SERV_01_01
  P_CUST_INQ_001 -->|"supports"| CAP_SERV_01_02

  classDef s_capabilities__capabilities fill:#ddd6fe,stroke:#6d28d9,color:#0f172a,stroke-width:1.4px;
  classDef s_processes__processes fill:#bae6fd,stroke:#0369a1,color:#0f172a,stroke-width:1.4px;
  classDef s_systems__systems fill:#c7d6ff,stroke:#4338ca,color:#0f172a,stroke-width:1.4px;
  class CAP_BILL_05,CAP_COLL_09,CAP_FRAUD_02,CAP_FRAUD_03,CAP_FRAUD_06,CAP_LEND_05,CAP_RGOV_06,CAP_SEC_01,CAP_SEC_05,CAP_SERV_01,CAP_SERV_01_01,CAP_SERV_01_02,CAP_SERV_02,CAP_SERV_02_01,CAP_SERV_05,CAP_SERV_06,CAP_SERV_07,CAP_SERV_09 s_capabilities__capabilities;
  class P_COLLECTIONS_006,P_COMPLIANCE_005,P_CUST_INQ_001,P_DISPUTE_001,P_FRAUD_002,P_FRAUD_003,P_LENDING_010,P_PRIVACY_001,P_SERVICING_003,P_SERVICING_004,P_SERVICING_005,P_SERVICING_006,P_SERVICING_008,P_SERVICING_009,P_SERVICING_014 s_processes__processes;
  class SYS_CRM s_systems__systems;
  classDef boundary1 fill:#e7ebf6,stroke:#8f9bb5,color:#3b4a6b;
  class grp_Process__Primary,grp_Process__Supporting boundary1;
  classDef boundary2 fill:#f3f5fb,stroke:#8f9bb5,color:#3b4a6b;
  class grp_Capability,grp_Process,grp_System boundary2;
```

The same view as the app draws it, written beside the Mermaid by `terrane render`:

![Dynamics 365 Customer Service — Processes and Capabilities](../svg/system-processes--sys-crm.svg)

**Hue is the entity type.**

| | Entity type |
|---|---|
| `#6d28d9` | capabilities |
| `#0369a1` | processes |
| `#4338ca` | systems |

34 entities, 21 relationships. Generated from the model; edit the model, not this file.
