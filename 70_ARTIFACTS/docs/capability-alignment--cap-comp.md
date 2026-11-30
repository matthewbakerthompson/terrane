# Compliance Management — Frameworks, Controls, Systems

One capability domain and what it answers to and what does it: its level-1 capabilities, the frameworks it follows and is placed in, the controls that govern it, and the systems that realize it. Links to its level-2 capabilities are on their own drawings; a domain with no framework or control shows none. Click any capability to continue from there.

```mermaid
%%{init: {'flowchart': {'curve': 'basis'}} }%%
flowchart LR
  %% Compliance Management — Frameworks, Controls, Systems
  %% Generated from the model by `terrane render`. Do not edit by hand.

  subgraph grp_Capability["Capability"]
    direction LR
    CAP_RGOV_06{{"Complaint Oversight"}}
    CAP_COMP{{"Compliance Management"}}
    CAP_RGOV_03{{"Compliance Testing"}}
    CAP_RGOV_09{{"Fair Lending Monitoring"}}
    CAP_RGOV_07{{"Financial Crime Compliance"}}
    CAP_RGOV_02{{"Regulatory Change<br/>Management"}}
    CAP_RGOV_05{{"Regulatory Examination<br/>Management"}}
  end

  subgraph grp_Control["Control"]
    direction LR
    CTL_COMPLAINT_REG[["Complaint regulatory<br/>routing"]]
    CTL_FAIR_LEND_TEST[["Fair lending testing"]]
    CTL_REGCHANGE_TRACK[["Regulatory change<br/>implementation tracking"]]
    CTL_REGRPT_CERT[["Regulatory report<br/>certification"]]
    CTL_SANCTIONS[["Sanctions and watchlist<br/>screening"]]
    CTL_SAR_FILING[["Suspicious activity<br/>investigation and filing"]]
  end

  subgraph grp_Framework["Framework"]
    direction LR
    FW_BIAN["BIAN"]
  end

  subgraph grp_System["System"]
    direction LR
    SYS_CREDIT_DATA["Credit data and<br/>decisioning environment<br/>[Snowflake Data Cloud]"]
    SYS_CRM["Dynamics 365 Customer<br/>Service<br/>[Microsoft]"]
    SYS_AML["Financial crimes platform"]
    SYS_GRC["Governance, risk and<br/>compliance platform"]
    SYS_KYC["Identity verification"]
    SYS_SCREENING_VENDOR["NICE Actimize Screening<br/>[NICE Actimize]"]
  end

  CAP_RGOV_02 -->|"part of"| CAP_COMP
  CAP_RGOV_03 -->|"part of"| CAP_COMP
  CAP_RGOV_05 -->|"part of"| CAP_COMP
  CAP_RGOV_06 -->|"part of"| CAP_COMP
  CAP_RGOV_07 -->|"part of"| CAP_COMP
  CAP_RGOV_09 -->|"part of"| CAP_COMP
  CAP_COMP -->|"stance: Aligned to"| FW_BIAN
  CAP_RGOV_02 -->|"Regulatory Compliance"| FW_BIAN
  CAP_RGOV_03 -->|"Compliance Reporting"| FW_BIAN
  CAP_RGOV_05 -->|"Regulatory Compliance"| FW_BIAN
  CAP_RGOV_06 -->|"Customer Case Management"| FW_BIAN
  CAP_RGOV_07 -->|"Regulatory Compliance"| FW_BIAN
  CAP_RGOV_09 -->|"Compliance Reporting"| FW_BIAN
  CAP_COMP -->|"governed by"| CTL_COMPLAINT_REG
  CAP_COMP -->|"governed by"| CTL_FAIR_LEND_TEST
  CAP_COMP -->|"governed by"| CTL_REGCHANGE_TRACK
  CAP_COMP -->|"governed by"| CTL_REGRPT_CERT
  CAP_COMP -->|"governed by"| CTL_SANCTIONS
  CAP_COMP -->|"governed by"| CTL_SAR_FILING
  CAP_RGOV_02 -->|"governed by"| CTL_REGCHANGE_TRACK
  CAP_RGOV_05 -->|"governed by"| CTL_REGRPT_CERT
  CAP_RGOV_06 -->|"governed by"| CTL_COMPLAINT_REG
  CAP_RGOV_07 -->|"governed by"| CTL_SANCTIONS
  CAP_RGOV_07 -->|"governed by"| CTL_SAR_FILING
  CAP_RGOV_09 -->|"governed by"| CTL_FAIR_LEND_TEST
  SYS_AML -->|"realizes"| CAP_RGOV_07
  SYS_CREDIT_DATA -->|"realizes"| CAP_RGOV_09
  SYS_CRM -->|"realizes"| CAP_RGOV_06
  SYS_GRC -->|"realizes"| CAP_RGOV_02
  SYS_GRC -->|"realizes"| CAP_RGOV_03
  SYS_GRC -->|"realizes"| CAP_RGOV_05
  SYS_GRC -->|"realizes"| CAP_RGOV_06
  SYS_KYC -->|"realizes"| CAP_RGOV_07
  SYS_SCREENING_VENDOR -->|"realizes"| CAP_RGOV_07

  classDef s_capabilities__capabilities fill:#ddd6fe,stroke:#6d28d9,color:#0f172a,stroke-width:1.4px;
  classDef s_controls__controls fill:#fca5a5,stroke:#b91c1c,color:#0f172a,stroke-width:1.4px;
  classDef s_frameworks__frameworks fill:#d9f99d,stroke:#4d7c0f,color:#0f172a,stroke-width:1.4px;
  classDef s_systems__systems fill:#c7d6ff,stroke:#4338ca,color:#0f172a,stroke-width:1.4px;
  class CAP_COMP,CAP_RGOV_02,CAP_RGOV_03,CAP_RGOV_05,CAP_RGOV_06,CAP_RGOV_07,CAP_RGOV_09 s_capabilities__capabilities;
  class CTL_COMPLAINT_REG,CTL_FAIR_LEND_TEST,CTL_REGCHANGE_TRACK,CTL_REGRPT_CERT,CTL_SANCTIONS,CTL_SAR_FILING s_controls__controls;
  class FW_BIAN s_frameworks__frameworks;
  class SYS_AML,SYS_CREDIT_DATA,SYS_CRM,SYS_GRC,SYS_KYC,SYS_SCREENING_VENDOR s_systems__systems;
  classDef boundary1 fill:#f3f5fb,stroke:#8f9bb5,color:#3b4a6b;
  class grp_Capability,grp_Control,grp_Framework,grp_System boundary1;
```

The same view as the app draws it, written beside the Mermaid by `terrane render`:

![Compliance Management — Frameworks, Controls, Systems](../svg/capability-alignment--cap-comp.svg)

**Hue is the entity type.**

| | Entity type |
|---|---|
| `#6d28d9` | capabilities |
| `#b91c1c` | controls |
| `#4d7c0f` | frameworks |
| `#4338ca` | systems |

20 entities, 34 relationships. Generated from the model; edit the model, not this file.
