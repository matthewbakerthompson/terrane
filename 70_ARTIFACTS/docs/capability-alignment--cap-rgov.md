# Risk Management — Frameworks, Controls, Systems

One capability domain and everything connected to it: its level-1 capabilities, the frameworks it aligns to, the controls that govern it, and the systems that realize it. Click any capability to continue from there.

```mermaid
%%{init: {'flowchart': {'curve': 'basis'}} }%%
flowchart LR
  %% Risk Management — Frameworks, Controls, Systems
  %% Generated from the model by `terrane render`. Do not edit by hand.

  subgraph grp_Capability["Capability"]
    direction LR
    CAP_RGOV_10{{"Internal Audit"}}
    CAP_RGOV_04{{"Issue Management"}}
    CAP_RGOV_08{{"Model Risk Governance"}}
    CAP_RGOV_11{{"Policy Management"}}
    CAP_RGOV_01{{"Risk Appetite Management"}}
    CAP_RGOV{{"Risk Management"}}
  end

  subgraph grp_Framework["Framework"]
    direction LR
    FW_BIAN["BIAN"]
    FW_COBIT["COBIT 2019"]
  end

  subgraph grp_Process["Process"]
    direction LR
    P_RISK_005[\"Calibrate risk appetite<br/>limits and escalate<br/>breaches"/]
    P_CREDIT_002[\"Develop and validate<br/>credit model"/]
    P_EA_003[\"Grant or decline an<br/>architecture exception"/]
    P_RISK_001[\"Manage issue and<br/>remediation to closure"/]
    P_RISK_006[\"Plan and execute<br/>risk-based audit<br/>engagements"/]
    P_RISK_007[\"Run the annual policy<br/>review and attestation<br/>cycle"/]
    P_RISK_002[\"Validate model<br/>independently"/]
  end

  subgraph grp_System["System"]
    direction LR
    SYS_ARCHREPO["Architecture repository<br/>[SaaS]"]
    SYS_GRC["Governance, risk and<br/>compliance platform"]
    SYS_MODEL["Model platform"]
  end

  CAP_RGOV_01 -->|"part of"| CAP_RGOV
  CAP_RGOV_04 -->|"part of"| CAP_RGOV
  CAP_RGOV_08 -->|"part of"| CAP_RGOV
  CAP_RGOV_10 -->|"part of"| CAP_RGOV
  CAP_RGOV_11 -->|"part of"| CAP_RGOV
  CAP_RGOV -->|"Aligned to"| FW_COBIT
  CAP_RGOV_01 -->|"Risk and Compliance #gt…"| FW_BIAN
  CAP_RGOV_04 -->|"Risk and Compliance #gt…"| FW_BIAN
  CAP_RGOV_08 -->|"Risk and Compliance #gt…"| FW_BIAN
  CAP_RGOV_10 -->|"Business Support #gt; N…"| FW_BIAN
  CAP_RGOV_11 -->|"Risk and Compliance #gt…"| FW_BIAN
  P_CREDIT_002 -->|"supported by"| CAP_RGOV_08
  P_RISK_001 -->|"supported by"| CAP_RGOV_04
  P_RISK_002 -->|"supported by"| CAP_RGOV_08
  P_EA_003 -->|"supported by"| CAP_RGOV_04
  P_RISK_005 -->|"supported by"| CAP_RGOV_01
  P_RISK_006 -->|"supported by"| CAP_RGOV_10
  P_RISK_007 -->|"supported by"| CAP_RGOV_11
  SYS_ARCHREPO -->|"realizes"| CAP_RGOV_04
  SYS_GRC -->|"realizes"| CAP_RGOV_01
  SYS_GRC -->|"realizes"| CAP_RGOV_04
  SYS_GRC -->|"realizes"| CAP_RGOV_10
  SYS_GRC -->|"realizes"| CAP_RGOV_11
  SYS_MODEL -->|"realizes"| CAP_RGOV_08

  classDef s_capabilities__capabilities fill:#ddd6fe,stroke:#6d28d9,color:#0f172a,stroke-width:1.4px;
  classDef s_frameworks__frameworks fill:#d9f99d,stroke:#4d7c0f,color:#0f172a,stroke-width:1.4px;
  classDef s_processes__processes fill:#bae6fd,stroke:#0369a1,color:#0f172a,stroke-width:1.4px;
  classDef s_systems__systems fill:#c7d6ff,stroke:#4338ca,color:#0f172a,stroke-width:1.4px;
  class CAP_RGOV,CAP_RGOV_01,CAP_RGOV_04,CAP_RGOV_08,CAP_RGOV_10,CAP_RGOV_11 s_capabilities__capabilities;
  class FW_BIAN,FW_COBIT s_frameworks__frameworks;
  class P_CREDIT_002,P_EA_003,P_RISK_001,P_RISK_002,P_RISK_005,P_RISK_006,P_RISK_007 s_processes__processes;
  class SYS_ARCHREPO,SYS_GRC,SYS_MODEL s_systems__systems;
  classDef boundary1 fill:#f3f5fb,stroke:#8f9bb5,color:#3b4a6b;
  class grp_Capability,grp_Framework,grp_Process,grp_System boundary1;
```

The same view as the app draws it, written beside the Mermaid by `terrane render`:

![Risk Management — Frameworks, Controls, Systems](../svg/capability-alignment--cap-rgov.svg)

**Hue is the entity type.**

| | Entity type |
|---|---|
| `#6d28d9` | capabilities |
| `#4d7c0f` | frameworks |
| `#0369a1` | processes |
| `#4338ca` | systems |

18 entities, 24 relationships. Generated from the model; edit the model, not this file.
