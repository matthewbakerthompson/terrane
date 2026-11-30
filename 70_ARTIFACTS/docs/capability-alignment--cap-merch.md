# Merchant Management — Frameworks, Controls, Systems

One capability domain and what it answers to and what does it: its level-1 capabilities, the frameworks it follows and is placed in, the controls that govern it, and the systems that realize it. Links to its level-2 capabilities are on their own drawings; a domain with no framework or control shows none. Click any capability to continue from there.

```mermaid
%%{init: {'flowchart': {'curve': 'basis'}} }%%
flowchart LR
  %% Merchant Management — Frameworks, Controls, Systems
  %% Generated from the model by `terrane render`. Do not edit by hand.

  subgraph grp_Capability["Capability"]
    direction LR
    CAP_MERCH_01{{"ISO Program Management"}}
    CAP_MERCH_03{{"Merchant Boarding"}}
    CAP_MERCH_05{{"Merchant Chargeback<br/>Processing"}}
    CAP_MERCH_06{{"Merchant Exposure<br/>Monitoring"}}
    CAP_MERCH{{"Merchant Management"}}
    CAP_MERCH_07{{"Merchant Servicing"}}
    CAP_MERCH_04{{"Merchant Settlement"}}
    CAP_MERCH_02{{"Merchant Underwriting"}}
  end

  subgraph grp_Control["Control"]
    direction LR
    CTL_DAILY_RECON[["Daily settlement and<br/>clearing reconciliation"]]
    CTL_MERCH_EXPOSURE[["Merchant exposure limit<br/>monitoring"]]
    CTL_MERCH_SCREEN[["Merchant screening before<br/>boarding"]]
    CTL_SANCTIONS[["Sanctions and watchlist<br/>screening"]]
    CTL_FUNDING_CONF[["Settlement funding<br/>confirmation"]]
    CTL_TPRM_DD[["Third-party due diligence<br/>before onboarding"]]
  end

  subgraph grp_Framework["Framework"]
    direction LR
    FW_BIAN["BIAN"]
    FW_PCI_DSS["PCI DSS"]
  end

  subgraph grp_System["System"]
    direction LR
    SYS_MERCH_ACQ["Merchant acquiring<br/>platform<br/>[external]"]
    SYS_MERCHANT_WEB["Merchant Portal Web<br/>[AKS]"]
    SYS_MERCH_RISK["Merchant risk monitoring"]
    SYS_SCREENING_VENDOR["NICE Actimize Screening<br/>[NICE Actimize]"]
  end

  CAP_MERCH_01 -->|"part of"| CAP_MERCH
  CAP_MERCH_02 -->|"part of"| CAP_MERCH
  CAP_MERCH_03 -->|"part of"| CAP_MERCH
  CAP_MERCH_04 -->|"part of"| CAP_MERCH
  CAP_MERCH_05 -->|"part of"| CAP_MERCH
  CAP_MERCH_06 -->|"part of"| CAP_MERCH
  CAP_MERCH_07 -->|"part of"| CAP_MERCH
  CAP_MERCH -->|"stance: Aligned to"| FW_BIAN
  CAP_MERCH -->|"stance: Governed by"| FW_PCI_DSS
  CAP_MERCH_01 -->|"Partner Administration"| FW_BIAN
  CAP_MERCH_02 -->|"Merchant Relations"| FW_BIAN
  CAP_MERCH_03 -->|"Merchant Acquiring<br/>Facility"| FW_BIAN
  CAP_MERCH_04 -->|"Account Reconciliation"| FW_BIAN
  CAP_MERCH_05 -->|"Card Case"| FW_BIAN
  CAP_MERCH_06 -->|"Fraud Evaluation"| FW_BIAN
  CAP_MERCH_07 -->|"Merchant Acquiring<br/>Facility"| FW_BIAN
  CAP_MERCH -->|"governed by"| CTL_DAILY_RECON
  CAP_MERCH -->|"governed by"| CTL_FUNDING_CONF
  CAP_MERCH -->|"governed by"| CTL_MERCH_EXPOSURE
  CAP_MERCH -->|"governed by"| CTL_MERCH_SCREEN
  CAP_MERCH -->|"governed by"| CTL_SANCTIONS
  CAP_MERCH -->|"governed by"| CTL_TPRM_DD
  CAP_MERCH_01 -->|"governed by"| CTL_TPRM_DD
  CAP_MERCH_02 -->|"governed by"| CTL_MERCH_EXPOSURE
  CAP_MERCH_02 -->|"governed by"| CTL_MERCH_SCREEN
  CAP_MERCH_02 -->|"governed by"| CTL_SANCTIONS
  CAP_MERCH_03 -->|"governed by"| CTL_MERCH_SCREEN
  CAP_MERCH_04 -->|"governed by"| CTL_DAILY_RECON
  CAP_MERCH_04 -->|"governed by"| CTL_FUNDING_CONF
  CAP_MERCH_04 -->|"governed by"| CTL_MERCH_EXPOSURE
  CAP_MERCH_06 -->|"governed by"| CTL_MERCH_EXPOSURE
  SYS_MERCH_ACQ -->|"realizes"| CAP_MERCH_01
  SYS_MERCH_ACQ -->|"realizes"| CAP_MERCH_03
  SYS_MERCH_ACQ -->|"realizes"| CAP_MERCH_04
  SYS_MERCH_ACQ -->|"realizes"| CAP_MERCH_05
  SYS_MERCH_RISK -->|"realizes"| CAP_MERCH_02
  SYS_MERCH_RISK -->|"realizes"| CAP_MERCH_04
  SYS_MERCH_RISK -->|"realizes"| CAP_MERCH_06
  SYS_MERCHANT_WEB -->|"realizes"| CAP_MERCH_02
  SYS_MERCHANT_WEB -->|"realizes"| CAP_MERCH_07
  SYS_SCREENING_VENDOR -->|"realizes"| CAP_MERCH_02

  classDef s_capabilities__capabilities fill:#ddd6fe,stroke:#6d28d9,color:#0f172a,stroke-width:1.4px;
  classDef s_controls__controls fill:#fca5a5,stroke:#b91c1c,color:#0f172a,stroke-width:1.4px;
  classDef s_frameworks__frameworks fill:#d9f99d,stroke:#4d7c0f,color:#0f172a,stroke-width:1.4px;
  classDef s_systems__systems fill:#c7d6ff,stroke:#4338ca,color:#0f172a,stroke-width:1.4px;
  class CAP_MERCH,CAP_MERCH_01,CAP_MERCH_02,CAP_MERCH_03,CAP_MERCH_04,CAP_MERCH_05,CAP_MERCH_06,CAP_MERCH_07 s_capabilities__capabilities;
  class CTL_DAILY_RECON,CTL_FUNDING_CONF,CTL_MERCH_EXPOSURE,CTL_MERCH_SCREEN,CTL_SANCTIONS,CTL_TPRM_DD s_controls__controls;
  class FW_BIAN,FW_PCI_DSS s_frameworks__frameworks;
  class SYS_MERCH_ACQ,SYS_MERCH_RISK,SYS_MERCHANT_WEB,SYS_SCREENING_VENDOR s_systems__systems;
  classDef boundary1 fill:#f3f5fb,stroke:#8f9bb5,color:#3b4a6b;
  class grp_Capability,grp_Control,grp_Framework,grp_System boundary1;
```

The same view as the app draws it, written beside the Mermaid by `terrane render`:

![Merchant Management — Frameworks, Controls, Systems](../svg/capability-alignment--cap-merch.svg)

**Hue is the entity type.**

| | Entity type |
|---|---|
| `#6d28d9` | capabilities |
| `#b91c1c` | controls |
| `#4d7c0f` | frameworks |
| `#4338ca` | systems |

20 entities, 41 relationships. Generated from the model; edit the model, not this file.
