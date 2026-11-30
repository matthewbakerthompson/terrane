# Fraud Management — Frameworks, Controls, Systems

One capability domain and what it answers to and what does it: its level-1 capabilities, the frameworks it follows and is placed in, the controls that govern it, and the systems that realize it. Links to its level-2 capabilities are on their own drawings; a domain with no framework or control shows none. Click any capability to continue from there.

```mermaid
%%{init: {'flowchart': {'curve': 'basis'}} }%%
flowchart LR
  %% Fraud Management — Frameworks, Controls, Systems
  %% Generated from the model by `terrane render`. Do not edit by hand.

  subgraph grp_Capability["Capability"]
    direction LR
    CAP_FRAUD_06{{"Account Takeover Response"}}
    CAP_FRAUD_08{{"First-Party Fraud<br/>Management"}}
    CAP_FRAUD_02{{"Fraud Case Investigation"}}
    CAP_FRAUD_05{{"Fraud Loss Recovery"}}
    CAP_FRAUD{{"Fraud Management"}}
    CAP_FRAUD_07{{"Network Fraud Reporting"}}
    CAP_FRAUD_01{{"Transaction Fraud<br/>Detection"}}
  end

  subgraph grp_Control["Control"]
    direction LR
    CTL_AUTH_POLICY[["Cardholder authentication<br/>to policy"]]
    CTL_FRAUD_SLA[["Fraud alert handling<br/>service level"]]
    CTL_IR_PLAYBOOK[["Security incident response<br/>execution"]]
  end

  subgraph grp_Framework["Framework"]
    direction LR
    FW_BIAN["BIAN"]
    FW_PCI_DSS["PCI DSS"]
  end

  subgraph grp_System["System"]
    direction LR
    SYS_APPFRAUD["Application fraud<br/>screening"]
    SYS_IAM["Identity and access<br/>management"]
    SYS_DISPUTES_SAAS["Pega Smart Dispute<br/>[Pegasystems]"]
    SYS_FRAUD_DETECT["Transaction fraud<br/>detection"]
  end

  CAP_FRAUD_01 -->|"part of"| CAP_FRAUD
  CAP_FRAUD_02 -->|"part of"| CAP_FRAUD
  CAP_FRAUD_05 -->|"part of"| CAP_FRAUD
  CAP_FRAUD_06 -->|"part of"| CAP_FRAUD
  CAP_FRAUD_07 -->|"part of"| CAP_FRAUD
  CAP_FRAUD_08 -->|"part of"| CAP_FRAUD
  CAP_FRAUD -->|"stance: Aligned to"| FW_BIAN
  CAP_FRAUD -->|"stance: Governed by"| FW_PCI_DSS
  CAP_FRAUD_01 -->|"Card Authorization"| FW_BIAN
  CAP_FRAUD_02 -->|"Fraud Diagnosis"| FW_BIAN
  CAP_FRAUD_05 -->|"Fraud Resolution"| FW_BIAN
  CAP_FRAUD_06 -->|"Fraud Resolution"| FW_BIAN
  CAP_FRAUD_07 -->|"Fraud Diagnosis"| FW_BIAN
  CAP_FRAUD_08 -->|"Fraud Diagnosis"| FW_BIAN
  CAP_FRAUD -->|"governed by"| CTL_AUTH_POLICY
  CAP_FRAUD -->|"governed by"| CTL_FRAUD_SLA
  CAP_FRAUD -->|"governed by"| CTL_IR_PLAYBOOK
  CAP_FRAUD_01 -->|"governed by"| CTL_FRAUD_SLA
  CAP_FRAUD_02 -->|"governed by"| CTL_FRAUD_SLA
  CAP_FRAUD_06 -->|"governed by"| CTL_AUTH_POLICY
  CAP_FRAUD_06 -->|"governed by"| CTL_IR_PLAYBOOK
  CAP_FRAUD_08 -->|"governed by"| CTL_FRAUD_SLA
  SYS_DISPUTES_SAAS -->|"realizes"| CAP_FRAUD
  SYS_APPFRAUD -->|"realizes"| CAP_FRAUD_08
  SYS_DISPUTES_SAAS -->|"realizes"| CAP_FRAUD_02
  SYS_DISPUTES_SAAS -->|"realizes"| CAP_FRAUD_05
  SYS_DISPUTES_SAAS -->|"realizes"| CAP_FRAUD_06
  SYS_DISPUTES_SAAS -->|"realizes"| CAP_FRAUD_07
  SYS_FRAUD_DETECT -->|"realizes"| CAP_FRAUD_01
  SYS_FRAUD_DETECT -->|"realizes"| CAP_FRAUD_08
  SYS_IAM -->|"realizes"| CAP_FRAUD_06

  classDef s_capabilities__capabilities fill:#ddd6fe,stroke:#6d28d9,color:#0f172a,stroke-width:1.4px;
  classDef s_controls__controls fill:#fca5a5,stroke:#b91c1c,color:#0f172a,stroke-width:1.4px;
  classDef s_frameworks__frameworks fill:#d9f99d,stroke:#4d7c0f,color:#0f172a,stroke-width:1.4px;
  classDef s_systems__systems fill:#c7d6ff,stroke:#4338ca,color:#0f172a,stroke-width:1.4px;
  class CAP_FRAUD,CAP_FRAUD_01,CAP_FRAUD_02,CAP_FRAUD_05,CAP_FRAUD_06,CAP_FRAUD_07,CAP_FRAUD_08 s_capabilities__capabilities;
  class CTL_AUTH_POLICY,CTL_FRAUD_SLA,CTL_IR_PLAYBOOK s_controls__controls;
  class FW_BIAN,FW_PCI_DSS s_frameworks__frameworks;
  class SYS_APPFRAUD,SYS_DISPUTES_SAAS,SYS_FRAUD_DETECT,SYS_IAM s_systems__systems;
  classDef boundary1 fill:#f3f5fb,stroke:#8f9bb5,color:#3b4a6b;
  class grp_Capability,grp_Control,grp_Framework,grp_System boundary1;
```

The same view as the app draws it, written beside the Mermaid by `terrane render`:

![Fraud Management — Frameworks, Controls, Systems](../svg/capability-alignment--cap-fraud.svg)

**Hue is the entity type.**

| | Entity type |
|---|---|
| `#6d28d9` | capabilities |
| `#b91c1c` | controls |
| `#4d7c0f` | frameworks |
| `#4338ca` | systems |

16 entities, 31 relationships. Generated from the model; edit the model, not this file.
