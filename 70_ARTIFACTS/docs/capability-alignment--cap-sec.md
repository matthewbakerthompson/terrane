# Information Security Management — Frameworks, Controls, Systems

One capability domain and what it answers to and what does it: its level-1 capabilities, the frameworks it follows and is placed in, the controls that govern it, and the systems that realize it. Links to its level-2 capabilities are on their own drawings; a domain with no framework or control shows none. Click any capability to continue from there.

```mermaid
%%{init: {'flowchart': {'curve': 'basis'}} }%%
flowchart LR
  %% Information Security Management — Frameworks, Controls, Systems
  %% Generated from the model by `terrane render`. Do not edit by hand.

  subgraph grp_Capability["Capability"]
    direction LR
    CAP_SEC_01{{"Access Management"}}
    CAP_SEC_10{{"Cyber Incident Recovery"}}
    CAP_SEC_06{{"Cyber Risk Management"}}
    CAP_SEC_04{{"Data Protection"}}
    CAP_SEC{{"Information Security<br/>Management"}}
    CAP_SEC_09{{"Network Security"}}
    CAP_SEC_08{{"Platform Security"}}
    CAP_SEC_05{{"Privacy Management"}}
    CAP_SEC_11{{"Security Assessment"}}
    CAP_SEC_07{{"Security Awareness"}}
    CAP_SEC_02{{"Threat Management"}}
    CAP_SEC_03{{"Vulnerability Management"}}
  end

  subgraph grp_Control["Control"]
    direction LR
    CTL_AUTH_POLICY[["Cardholder authentication<br/>to policy"]]
    CTL_PCI_EVIDENCE[["Cardholder data scope and<br/>evidence maintenance"]]
    CTL_PRIV_REQ[["Consumer privacy request<br/>fulfillment"]]
    CTL_MASK_NONPROD[["Masked data outside<br/>production"]]
    CTL_ACCESS_CERT[["Periodic access<br/>certification"]]
    CTL_IR_PLAYBOOK[["Security incident response<br/>execution"]]
    CTL_VULN_SLA[["Vulnerability remediation<br/>service level"]]
  end

  subgraph grp_Framework["Framework"]
    direction LR
    FW_CRI["CRI Profile"]
    FW_DMBOK["DAMA-DMBOK"]
    FW_ISO27001["ISO/IEC 27001"]
    FW_ITIL["ITIL 4"]
    FW_NIST_CSF["NIST Cybersecurity<br/>Framework"]
    FW_PCI_DSS["PCI DSS"]
  end

  subgraph grp_System["System"]
    direction LR
    SYS_BACKUP["Backup and recovery"]
    SYS_IDENTITY_SVC["Customer Identity Service<br/>[AKS]"]
    SYS_GRC["Governance, risk and<br/>compliance platform"]
    SYS_IAM["Identity and access<br/>management"]
    SYS_ITSM["IT service management<br/>[SaaS]"]
    SYS_NETSEC["Network security policy<br/>management"]
    SYS_CONFIG["Patch and hardening<br/>management"]
    SYS_AWARENESS["Security awareness and<br/>phishing simulation"]
    SYS_SCM["Source control and CI/CD<br/>pipeline<br/>[SaaS]"]
    SYS_TESTMGMT["Test management and<br/>automation<br/>[SaaS]"]
  end

  CAP_SEC_01 -->|"part of"| CAP_SEC
  CAP_SEC_02 -->|"part of"| CAP_SEC
  CAP_SEC_03 -->|"part of"| CAP_SEC
  CAP_SEC_04 -->|"part of"| CAP_SEC
  CAP_SEC_05 -->|"part of"| CAP_SEC
  CAP_SEC_06 -->|"part of"| CAP_SEC
  CAP_SEC_07 -->|"part of"| CAP_SEC
  CAP_SEC_08 -->|"part of"| CAP_SEC
  CAP_SEC_09 -->|"part of"| CAP_SEC
  CAP_SEC_10 -->|"part of"| CAP_SEC
  CAP_SEC_11 -->|"part of"| CAP_SEC
  CAP_SEC -->|"stance: Aligned to"| FW_NIST_CSF
  CAP_SEC -->|"stance: Governed by"| FW_ISO27001
  CAP_SEC -->|"stance: Governed by"| FW_PCI_DSS
  CAP_SEC -->|"stance: Governed by"| FW_CRI
  CAP_SEC_01 -->|"Identity Management,<br/>Authentication, and Access Control…"| FW_CRI
  CAP_SEC_02 -->|"Continuous Monitoring<br/>(DE.CM)"| FW_CRI
  CAP_SEC_03 -->|"Risk Assessment (ID.RA)"| FW_CRI
  CAP_SEC_04 -->|"Data Security (PR.DS)"| FW_CRI
  CAP_SEC_04 -->|"Data Security"| FW_DMBOK
  CAP_SEC_05 -->|"Policy (GV.PO)"| FW_CRI
  CAP_SEC_06 -->|"Risk Management Strategy<br/>(GV.RM)"| FW_CRI
  CAP_SEC_06 -->|"Information Security<br/>Management"| FW_ITIL
  CAP_SEC_07 -->|"Awareness and Training<br/>(PR.AT)"| FW_CRI
  CAP_SEC_08 -->|"Platform Security<br/>(PR.PS)"| FW_CRI
  CAP_SEC_09 -->|"Technology<br/>Infrastructure Resilience (PR.IR)"| FW_CRI
  CAP_SEC_10 -->|"Incident Recovery Plan<br/>Execution (RC.RP)"| FW_CRI
  CAP_SEC_11 -->|"Improvement (ID.IM)"| FW_CRI
  CAP_SEC -->|"governed by"| CTL_ACCESS_CERT
  CAP_SEC -->|"governed by"| CTL_AUTH_POLICY
  CAP_SEC -->|"governed by"| CTL_IR_PLAYBOOK
  CAP_SEC -->|"governed by"| CTL_MASK_NONPROD
  CAP_SEC -->|"governed by"| CTL_PCI_EVIDENCE
  CAP_SEC -->|"governed by"| CTL_PRIV_REQ
  CAP_SEC -->|"governed by"| CTL_VULN_SLA
  CAP_SEC_01 -->|"governed by"| CTL_ACCESS_CERT
  CAP_SEC_01 -->|"governed by"| CTL_AUTH_POLICY
  CAP_SEC_02 -->|"governed by"| CTL_IR_PLAYBOOK
  CAP_SEC_03 -->|"governed by"| CTL_VULN_SLA
  CAP_SEC_04 -->|"governed by"| CTL_MASK_NONPROD
  CAP_SEC_04 -->|"governed by"| CTL_PCI_EVIDENCE
  CAP_SEC_05 -->|"governed by"| CTL_PRIV_REQ
  SYS_IDENTITY_SVC -->|"realizes"| CAP_SEC_01
  SYS_AWARENESS -->|"realizes"| CAP_SEC_07
  SYS_BACKUP -->|"realizes"| CAP_SEC_10
  SYS_CONFIG -->|"realizes"| CAP_SEC_08
  SYS_GRC -->|"realizes"| CAP_SEC_04
  SYS_GRC -->|"realizes"| CAP_SEC_05
  SYS_GRC -->|"realizes"| CAP_SEC_06
  SYS_GRC -->|"realizes"| CAP_SEC_11
  SYS_IAM -->|"realizes"| CAP_SEC_01
  SYS_ITSM -->|"realizes"| CAP_SEC_02
  SYS_ITSM -->|"realizes"| CAP_SEC_03
  SYS_NETSEC -->|"realizes"| CAP_SEC_09
  SYS_SCM -->|"realizes"| CAP_SEC_03
  SYS_TESTMGMT -->|"realizes"| CAP_SEC_04

  classDef s_capabilities__capabilities fill:#ddd6fe,stroke:#6d28d9,color:#0f172a,stroke-width:1.4px;
  classDef s_controls__controls fill:#fca5a5,stroke:#b91c1c,color:#0f172a,stroke-width:1.4px;
  classDef s_frameworks__frameworks fill:#d9f99d,stroke:#4d7c0f,color:#0f172a,stroke-width:1.4px;
  classDef s_systems__systems fill:#c7d6ff,stroke:#4338ca,color:#0f172a,stroke-width:1.4px;
  class CAP_SEC,CAP_SEC_01,CAP_SEC_02,CAP_SEC_03,CAP_SEC_04,CAP_SEC_05,CAP_SEC_06,CAP_SEC_07,CAP_SEC_08,CAP_SEC_09,CAP_SEC_10,CAP_SEC_11 s_capabilities__capabilities;
  class CTL_ACCESS_CERT,CTL_AUTH_POLICY,CTL_IR_PLAYBOOK,CTL_MASK_NONPROD,CTL_PCI_EVIDENCE,CTL_PRIV_REQ,CTL_VULN_SLA s_controls__controls;
  class FW_CRI,FW_DMBOK,FW_ISO27001,FW_ITIL,FW_NIST_CSF,FW_PCI_DSS s_frameworks__frameworks;
  class SYS_AWARENESS,SYS_BACKUP,SYS_CONFIG,SYS_GRC,SYS_IAM,SYS_IDENTITY_SVC,SYS_ITSM,SYS_NETSEC,SYS_SCM,SYS_TESTMGMT s_systems__systems;
  classDef boundary1 fill:#f3f5fb,stroke:#8f9bb5,color:#3b4a6b;
  class grp_Capability,grp_Control,grp_Framework,grp_System boundary1;
```

The same view as the app draws it, written beside the Mermaid by `terrane render`:

![Information Security Management — Frameworks, Controls, Systems](../svg/capability-alignment--cap-sec.svg)

**Hue is the entity type.**

| | Entity type |
|---|---|
| `#6d28d9` | capabilities |
| `#b91c1c` | controls |
| `#4d7c0f` | frameworks |
| `#4338ca` | systems |

35 entities, 56 relationships. Generated from the model; edit the model, not this file.
