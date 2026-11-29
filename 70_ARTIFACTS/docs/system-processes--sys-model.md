# Model platform — Processes and Capabilities

One system, every process that uses it and in what role, and the capabilities those processes support. This shows the business impact of changing the system. A long list against a low criticality rating is worth a second look.

```mermaid
%%{init: {'flowchart': {'curve': 'basis'}} }%%
flowchart LR
  %% Model platform — Processes and Capabilities
  %% Generated from the model by `terrane render`. Do not edit by hand.

  subgraph grp_Capability["Capability"]
    direction LR
    CAP_DATA_06{{"AI/ML Model Operations"}}
    CAP_CRED_05{{"Credit Loss Forecasting"}}
    CAP_CRED_02{{"Credit Model Development"}}
    CAP_CRED_01{{"Credit Strategy Management"}}
    CAP_FRAUD_08{{"First-Party Fraud<br/>Management"}}
    CAP_LEND_02_02{{"Indirect Credit Decision"}}
    CAP_LEND_02{{"Indirect Loan Origination"}}
    CAP_RGOV_08{{"Model Risk Governance"}}
    CAP_ACQ_02_02{{"Product Matching"}}
    CAP_FRAUD_01{{"Transaction Fraud<br/>Detection"}}
  end

  subgraph grp_Process["Process"]
    direction LR
    P_MARKETING_006[\"Assign each prospect the<br/>product and offer tier<br/>they qualify for"/]
    P_LENDING_004[\"Decide indirect loan and<br/>return terms"/]
    P_DATAENG_002[\"Deploy and monitor<br/>production model"/]
    P_FRAUD_007[\"Detect and act on<br/>first-party fraud and<br/>bust-out"/]
    P_CREDIT_002[\"Develop and validate<br/>credit model"/]
    P_FRAUD_008[\"Investigate synthetic<br/>identity"/]
    P_FRAUD_006[\"Maintain fraud detection<br/>strategy"/]
    P_CREDIT_006[\"Produce loss forecast and<br/>allowance"/]
    P_CREDIT_001[\"Set and deploy credit<br/>decision strategy"/]
    P_RISK_002[\"Validate model<br/>independently"/]
  end

  subgraph grp_System["System"]
    direction LR
    SYS_MODEL["Model platform"]
  end

  P_CREDIT_001 -->|"Supporting"| SYS_MODEL
  P_CREDIT_002 -->|"Primary"| SYS_MODEL
  P_CREDIT_006 -->|"Primary"| SYS_MODEL
  P_FRAUD_006 -->|"Supporting"| SYS_MODEL
  P_RISK_002 -->|"Primary"| SYS_MODEL
  P_DATAENG_002 -->|"Primary"| SYS_MODEL
  P_LENDING_004 -->|"Supporting"| SYS_MODEL
  P_FRAUD_007 -->|"Supporting"| SYS_MODEL
  P_FRAUD_008 -->|"Supporting"| SYS_MODEL
  P_MARKETING_006 -->|"Supporting"| SYS_MODEL
  P_CREDIT_001 -->|"supports"| CAP_CRED_01
  P_CREDIT_002 -->|"supports"| CAP_CRED_02
  P_CREDIT_002 -->|"supports"| CAP_RGOV_08
  P_CREDIT_006 -->|"supports"| CAP_CRED_05
  P_FRAUD_006 -->|"supports"| CAP_FRAUD_01
  P_RISK_002 -->|"supports"| CAP_RGOV_08
  P_DATAENG_002 -->|"supports"| CAP_DATA_06
  P_LENDING_004 -->|"supports"| CAP_LEND_02_02
  P_FRAUD_007 -->|"supports"| CAP_FRAUD_08
  P_FRAUD_008 -->|"supports"| CAP_FRAUD_08
  P_LENDING_004 -->|"supports"| CAP_LEND_02
  P_MARKETING_006 -->|"supports"| CAP_ACQ_02_02

  classDef s_capabilities__capabilities fill:#ddd6fe,stroke:#6d28d9,color:#0f172a,stroke-width:1.4px;
  classDef s_processes__processes fill:#bae6fd,stroke:#0369a1,color:#0f172a,stroke-width:1.4px;
  classDef s_systems__systems fill:#c7d6ff,stroke:#4338ca,color:#0f172a,stroke-width:1.4px;
  class CAP_ACQ_02_02,CAP_CRED_01,CAP_CRED_02,CAP_CRED_05,CAP_DATA_06,CAP_FRAUD_01,CAP_FRAUD_08,CAP_LEND_02,CAP_LEND_02_02,CAP_RGOV_08 s_capabilities__capabilities;
  class P_CREDIT_001,P_CREDIT_002,P_CREDIT_006,P_DATAENG_002,P_FRAUD_006,P_FRAUD_007,P_FRAUD_008,P_LENDING_004,P_MARKETING_006,P_RISK_002 s_processes__processes;
  class SYS_MODEL s_systems__systems;
  classDef boundary1 fill:#f3f5fb,stroke:#8f9bb5,color:#3b4a6b;
  class grp_Capability,grp_Process,grp_System boundary1;
```

The same view as the app draws it, written beside the Mermaid by `terrane render`:

![Model platform — Processes and Capabilities](../svg/system-processes--sys-model.svg)

**Hue is the entity type.**

| | Entity type |
|---|---|
| `#6d28d9` | capabilities |
| `#0369a1` | processes |
| `#4338ca` | systems |

21 entities, 22 relationships. Generated from the model; edit the model, not this file.
