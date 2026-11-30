# Loan Management — Frameworks, Controls, Systems

One capability domain and what it answers to and what does it: its level-1 capabilities, the frameworks it follows and is placed in, the controls that govern it, and the systems that realize it. Links to its level-2 capabilities are on their own drawings; a domain with no framework or control shows none. Click any capability to continue from there.

```mermaid
%%{init: {'flowchart': {'curve': 'basis'}} }%%
flowchart LR
  %% Loan Management — Frameworks, Controls, Systems
  %% Generated from the model by `terrane render`. Do not edit by hand.

  subgraph grp_Capability["Capability"]
    direction LR
    CAP_LEND_04{{"Collateral Management"}}
    CAP_LEND_01{{"Dealer Program Management"}}
    CAP_LEND_07{{"Dealer Reserve<br/>Administration"}}
    CAP_LEND_02{{"Indirect Loan Origination"}}
    CAP_LEND_05{{"Installment Loan Servicing"}}
    CAP_LEND_03{{"Loan Boarding"}}
    CAP_LEND{{"Loan Management"}}
    CAP_LEND_06{{"Repossession Management"}}
  end

  subgraph grp_Control["Control"]
    direction LR
    CTL_ADVERSE_ACT[["Adverse action notice<br/>completeness"]]
    CTL_ANCILLARY_REFUND[["Ancillary product refund<br/>on early termination"]]
    CTL_APP_INTAKE[["Application completeness<br/>and disclosure"]]
    CTL_CONTACT_LIM[["Collections contact limits"]]
    CTL_DEALER_MON[["Dealer program and markup<br/>monitoring"]]
    CTL_LIEN_PERFECT[["Lien perfection within<br/>policy window"]]
    CTL_PMT_POSTING[["Payment posting timeliness"]]
    CTL_REPO_NOTICE[["Repossession and<br/>disposition notices"]]
    CTL_SANCTIONS[["Sanctions and watchlist<br/>screening"]]
    CTL_FUNDING_CONF[["Settlement funding<br/>confirmation"]]
    CTL_FUND_STIPS[["Stipulations cleared<br/>before funding"]]
    CTL_TPRM_DD[["Third-party due diligence<br/>before onboarding"]]
    CTL_LIEN_RELEASE[["Title release within<br/>statutory deadline"]]
  end

  subgraph grp_Framework["Framework"]
    direction LR
    FW_BIAN["BIAN"]
  end

  subgraph grp_System["System"]
    direction LR
    SYS_COLLECT_API["Collections Workspace<br/>Service<br/>[AKS · Collections Workspace Cache]"]
    SYS_DEALER_PORTAL["Dealer portal<br/>[SaaS]"]
    SYS_LOS["Indirect loan origination<br/>system"]
    SYS_LENDING_API["Installment Lending<br/>Service<br/>[EKS · Installment Lending Cache]"]
    SYS_LOAN_SVC["Installment loan servicing<br/>platform"]
    SYS_LENDPERF_SEMANTIC["Lending Portfolio<br/>Performance Semantic Layer<br/>[BigQuery · Looker]"]
    SYS_POSFIN_API["Point-of-Sale Finance<br/>Service<br/>[GKE · Point-of-Sale Finance Cache]"]
    SYS_REMARKET["Repossession and<br/>remarketing management<br/>[external]"]
    SYS_TITLE["Title and lien management<br/>[external]"]
  end

  CAP_LEND_01 -->|"part of"| CAP_LEND
  CAP_LEND_02 -->|"part of"| CAP_LEND
  CAP_LEND_03 -->|"part of"| CAP_LEND
  CAP_LEND_04 -->|"part of"| CAP_LEND
  CAP_LEND_05 -->|"part of"| CAP_LEND
  CAP_LEND_06 -->|"part of"| CAP_LEND
  CAP_LEND_07 -->|"part of"| CAP_LEND
  CAP_LEND -->|"stance: Aligned to"| FW_BIAN
  CAP_LEND_01 -->|"Partner Administration"| FW_BIAN
  CAP_LEND_02 -->|"Consumer Loan"| FW_BIAN
  CAP_LEND_03 -->|"Merchandising Loan"| FW_BIAN
  CAP_LEND_04 -->|"Collateral Asset<br/>Administration"| FW_BIAN
  CAP_LEND_05 -->|"Consumer Loan"| FW_BIAN
  CAP_LEND_06 -->|"Account Recovery"| FW_BIAN
  CAP_LEND_07 -->|"Product Combination"| FW_BIAN
  CAP_LEND -->|"governed by"| CTL_ADVERSE_ACT
  CAP_LEND -->|"governed by"| CTL_ANCILLARY_REFUND
  CAP_LEND -->|"governed by"| CTL_APP_INTAKE
  CAP_LEND -->|"governed by"| CTL_CONTACT_LIM
  CAP_LEND -->|"governed by"| CTL_DEALER_MON
  CAP_LEND -->|"governed by"| CTL_FUND_STIPS
  CAP_LEND -->|"governed by"| CTL_FUNDING_CONF
  CAP_LEND -->|"governed by"| CTL_LIEN_PERFECT
  CAP_LEND -->|"governed by"| CTL_LIEN_RELEASE
  CAP_LEND -->|"governed by"| CTL_PMT_POSTING
  CAP_LEND -->|"governed by"| CTL_REPO_NOTICE
  CAP_LEND -->|"governed by"| CTL_SANCTIONS
  CAP_LEND -->|"governed by"| CTL_TPRM_DD
  CAP_LEND_01 -->|"governed by"| CTL_DEALER_MON
  CAP_LEND_01 -->|"governed by"| CTL_TPRM_DD
  CAP_LEND_02 -->|"governed by"| CTL_ADVERSE_ACT
  CAP_LEND_02 -->|"governed by"| CTL_APP_INTAKE
  CAP_LEND_02 -->|"governed by"| CTL_SANCTIONS
  CAP_LEND_03 -->|"governed by"| CTL_FUND_STIPS
  CAP_LEND_03 -->|"governed by"| CTL_FUNDING_CONF
  CAP_LEND_04 -->|"governed by"| CTL_LIEN_PERFECT
  CAP_LEND_04 -->|"governed by"| CTL_LIEN_RELEASE
  CAP_LEND_05 -->|"governed by"| CTL_CONTACT_LIM
  CAP_LEND_05 -->|"governed by"| CTL_PMT_POSTING
  CAP_LEND_06 -->|"governed by"| CTL_REPO_NOTICE
  CAP_LEND_07 -->|"governed by"| CTL_ANCILLARY_REFUND
  CAP_LEND_07 -->|"governed by"| CTL_DEALER_MON
  SYS_COLLECT_API -->|"realizes"| CAP_LEND_05
  SYS_DEALER_PORTAL -->|"realizes"| CAP_LEND_01
  SYS_LENDING_API -->|"realizes"| CAP_LEND_05
  SYS_LENDPERF_SEMANTIC -->|"realizes"| CAP_LEND_01
  SYS_LOAN_SVC -->|"realizes"| CAP_LEND_03
  SYS_LOAN_SVC -->|"realizes"| CAP_LEND_05
  SYS_LOAN_SVC -->|"realizes"| CAP_LEND_07
  SYS_LOS -->|"realizes"| CAP_LEND_02
  SYS_LOS -->|"realizes"| CAP_LEND_03
  SYS_POSFIN_API -->|"realizes"| CAP_LEND_02
  SYS_REMARKET -->|"realizes"| CAP_LEND_06
  SYS_TITLE -->|"realizes"| CAP_LEND_04

  classDef s_capabilities__capabilities fill:#ddd6fe,stroke:#6d28d9,color:#0f172a,stroke-width:1.4px;
  classDef s_controls__controls fill:#fca5a5,stroke:#b91c1c,color:#0f172a,stroke-width:1.4px;
  classDef s_frameworks__frameworks fill:#d9f99d,stroke:#4d7c0f,color:#0f172a,stroke-width:1.4px;
  classDef s_systems__systems fill:#c7d6ff,stroke:#4338ca,color:#0f172a,stroke-width:1.4px;
  class CAP_LEND,CAP_LEND_01,CAP_LEND_02,CAP_LEND_03,CAP_LEND_04,CAP_LEND_05,CAP_LEND_06,CAP_LEND_07 s_capabilities__capabilities;
  class CTL_ADVERSE_ACT,CTL_ANCILLARY_REFUND,CTL_APP_INTAKE,CTL_CONTACT_LIM,CTL_DEALER_MON,CTL_FUND_STIPS,CTL_FUNDING_CONF,CTL_LIEN_PERFECT,CTL_LIEN_RELEASE,CTL_PMT_POSTING,CTL_REPO_NOTICE,CTL_SANCTIONS,CTL_TPRM_DD s_controls__controls;
  class FW_BIAN s_frameworks__frameworks;
  class SYS_COLLECT_API,SYS_DEALER_PORTAL,SYS_LENDING_API,SYS_LENDPERF_SEMANTIC,SYS_LOAN_SVC,SYS_LOS,SYS_POSFIN_API,SYS_REMARKET,SYS_TITLE s_systems__systems;
  classDef boundary1 fill:#f3f5fb,stroke:#8f9bb5,color:#3b4a6b;
  class grp_Capability,grp_Control,grp_Framework,grp_System boundary1;
```

The same view as the app draws it, written beside the Mermaid by `terrane render`:

![Loan Management — Frameworks, Controls, Systems](../svg/capability-alignment--cap-lend.svg)

**Hue is the entity type.**

| | Entity type |
|---|---|
| `#6d28d9` | capabilities |
| `#b91c1c` | controls |
| `#4d7c0f` | frameworks |
| `#4338ca` | systems |

31 entities, 54 relationships. Generated from the model; edit the model, not this file.
