# Identity and access management — Processes and Capabilities

One system, every process that uses it and in what role, and the capabilities those processes support. This shows the business impact of changing the system. A long list against a low criticality rating is worth a second look.

```mermaid
%%{init: {'flowchart': {'curve': 'basis'}} }%%
flowchart LR
  %% Identity and access management — Processes and Capabilities
  %% Generated from the model by `terrane render`. Do not edit by hand.

  subgraph grp_Capability["Capability"]
    direction LR
    CAP_SEC_01{{"Access Management"}}
    CAP_FRAUD_06{{"Account Takeover Response"}}
    CAP_SERV_03{{"Digital Self-Service"}}
    CAP_FRAUD_03{{"Dispute Intake"}}
    CAP_CORP_01{{"Employee Lifecycle<br/>Management"}}
    CAP_STRAT_04{{"Enterprise Architecture<br/>Management"}}
    CAP_DATA_07{{"Records Management"}}
    CAP_SEC_02_02{{"Security Incident Response"}}
    CAP_SEC_02_01{{"Security Monitoring"}}
    CAP_TECH_03_01{{"Service Desk"}}
    CAP_TECH_07_02{{"Service Request Management"}}
    CAP_TECH_01{{"Solution Delivery"}}
    CAP_SEC_02{{"Threat Management"}}
  end

  subgraph grp_Process["Process"]
    direction LR
    P_SERVICING_005[\"Authenticate cardholder"/]
    P_INFOSEC_008[\"Contain and eradicate a<br/>declared security incident"/]
    P_APPDEV_009[\"Decommission an<br/>application"/]
    P_INFOSEC_002[\"Detect and respond to<br/>security event"/]
    P_DIGITAL_001[\"Enroll cardholder in<br/>digital servicing"/]
    P_TECH_017[\"Fulfill a standard<br/>technology request"/]
    P_TECH_010[\"Log and route a user<br/>contact"/]
    P_DISPUTE_001[\"Process cardholder dispute<br/>claim"/]
    P_INFOSEC_005[\"Process employee hires,<br/>transfers and terminations"/]
    P_INFOSEC_001[\"Provision and certify<br/>access"/]
    P_FRAUD_003[\"Respond to account<br/>takeover event"/]
    P_INFOSEC_007[\"Triage security alerts and<br/>declare incidents"/]
  end

  subgraph grp_System["System"]
    direction LR
    SYS_IAM["Identity and access<br/>management"]
  end

  P_SERVICING_005 -->|"Primary"| SYS_IAM
  P_DIGITAL_001 -->|"Supporting"| SYS_IAM
  P_FRAUD_003 -->|"Supporting"| SYS_IAM
  P_DISPUTE_001 -->|"Supporting"| SYS_IAM
  P_INFOSEC_001 -->|"Primary"| SYS_IAM
  P_INFOSEC_002 -->|"Supporting"| SYS_IAM
  P_APPDEV_009 -->|"Supporting"| SYS_IAM
  P_INFOSEC_005 -->|"Supporting"| SYS_IAM
  P_INFOSEC_007 -->|"Supporting"| SYS_IAM
  P_INFOSEC_008 -->|"Supporting"| SYS_IAM
  P_TECH_010 -->|"Supporting"| SYS_IAM
  P_TECH_017 -->|"Supporting"| SYS_IAM
  P_SERVICING_005 -->|"supports"| CAP_SEC_01
  P_SERVICING_005 -->|"supports"| CAP_FRAUD_06
  P_DIGITAL_001 -->|"supports"| CAP_SERV_03
  P_FRAUD_003 -->|"supports"| CAP_FRAUD_06
  P_DISPUTE_001 -->|"supports"| CAP_FRAUD_03
  P_INFOSEC_001 -->|"supports"| CAP_SEC_01
  P_INFOSEC_002 -->|"supports"| CAP_SEC_02
  P_APPDEV_009 -->|"supports"| CAP_TECH_01
  P_APPDEV_009 -->|"supports"| CAP_STRAT_04
  P_APPDEV_009 -->|"supports"| CAP_DATA_07
  P_INFOSEC_005 -->|"supports"| CAP_CORP_01
  P_INFOSEC_007 -->|"supports"| CAP_SEC_02_01
  P_INFOSEC_008 -->|"supports"| CAP_SEC_02_02
  P_TECH_010 -->|"supports"| CAP_TECH_03_01
  P_TECH_017 -->|"supports"| CAP_TECH_07_02

  classDef s_capabilities__capabilities fill:#ddd6fe,stroke:#6d28d9,color:#0f172a,stroke-width:1.4px;
  classDef s_processes__processes fill:#bae6fd,stroke:#0369a1,color:#0f172a,stroke-width:1.4px;
  classDef s_systems__systems fill:#c7d6ff,stroke:#4338ca,color:#0f172a,stroke-width:1.4px;
  class CAP_CORP_01,CAP_DATA_07,CAP_FRAUD_03,CAP_FRAUD_06,CAP_SEC_01,CAP_SEC_02,CAP_SEC_02_01,CAP_SEC_02_02,CAP_SERV_03,CAP_STRAT_04,CAP_TECH_01,CAP_TECH_03_01,CAP_TECH_07_02 s_capabilities__capabilities;
  class P_APPDEV_009,P_DIGITAL_001,P_DISPUTE_001,P_FRAUD_003,P_INFOSEC_001,P_INFOSEC_002,P_INFOSEC_005,P_INFOSEC_007,P_INFOSEC_008,P_SERVICING_005,P_TECH_010,P_TECH_017 s_processes__processes;
  class SYS_IAM s_systems__systems;
  classDef boundary1 fill:#f3f5fb,stroke:#8f9bb5,color:#3b4a6b;
  class grp_Capability,grp_Process,grp_System boundary1;
```

The same view as the app draws it, written beside the Mermaid by `terrane render`:

![Identity and access management — Processes and Capabilities](../svg/system-processes--sys-iam.svg)

**Hue is the entity type.**

| | Entity type |
|---|---|
| `#6d28d9` | capabilities |
| `#0369a1` | processes |
| `#4338ca` | systems |

26 entities, 27 relationships. Generated from the model; edit the model, not this file.
