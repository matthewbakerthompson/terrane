# Collection Management — Frameworks, Controls, Systems

One capability domain and what it answers to and what does it: its level-1 capabilities, the frameworks it follows and is placed in, the controls that govern it, and the systems that realize it. Links to its level-2 capabilities are on their own drawings; a domain with no framework or control shows none. Click any capability to continue from there.

```mermaid
%%{init: {'flowchart': {'curve': 'basis'}} }%%
flowchart LR
  %% Collection Management — Frameworks, Controls, Systems
  %% Generated from the model by `terrane render`. Do not edit by hand.

  subgraph grp_Capability["Capability"]
    direction LR
    CAP_COLL_06{{"Account Legal Status<br/>Management"}}
    CAP_COLL_04{{"Charge-Off Processing"}}
    CAP_COLL_05{{"Charged-Off Debt Recovery"}}
    CAP_COLL{{"Collection Management"}}
    CAP_COLL_07{{"Collections Compliance<br/>Oversight"}}
    CAP_COLL_08{{"Credit Bureau Reporting"}}
    CAP_COLL_09{{"Credit Report Dispute<br/>Resolution"}}
    CAP_COLL_03{{"Debt Resolution Management"}}
    CAP_COLL_01{{"Delinquency Treatment<br/>Strategy"}}
    CAP_COLL_02{{"Outbound Contact<br/>Operations"}}
  end

  subgraph grp_Control["Control"]
    direction LR
    CTL_BUREAU_ACC[["Bureau furnishing accuracy"]]
    CTL_CHARGEOFF_TIME[["Charge-off timing to<br/>policy"]]
    CTL_CLIENT_SLA[["Client reporting and feed<br/>monitoring"]]
    CTL_CONTACT_LIM[["Collections contact limits"]]
    CTL_METRO2_RECON[["Furnishing and bucketing<br/>reconciliation"]]
    CTL_FDCPA_NOTICE[["Statutory collections<br/>notices"]]
    CTL_TREATMENT_APPR[["Treatment strategy<br/>approval"]]
  end

  subgraph grp_Framework["Framework"]
    direction LR
    FW_BIAN["BIAN"]
  end

  subgraph grp_System["System"]
    direction LR
    SYS_COLLECT_API["Collections Workspace<br/>Service<br/>[AKS · Collections Workspace Cache]"]
    SYS_COLLECT_WEB["Collections Workspace Web<br/>[AKS]"]
    SYS_CORE_LEDGER["Core Card Ledger"]
    SYS_BUREAU_GW["Credit bureau gateway"]
    SYS_DOC["Document management and<br/>archive"]
    SYS_LEGAL_MATTER["Legal matter management<br/>[SaaS]"]
    SYS_DIALER["Outbound contact platform"]
  end

  CAP_COLL_01 -->|"part of"| CAP_COLL
  CAP_COLL_02 -->|"part of"| CAP_COLL
  CAP_COLL_03 -->|"part of"| CAP_COLL
  CAP_COLL_04 -->|"part of"| CAP_COLL
  CAP_COLL_05 -->|"part of"| CAP_COLL
  CAP_COLL_06 -->|"part of"| CAP_COLL
  CAP_COLL_07 -->|"part of"| CAP_COLL
  CAP_COLL_08 -->|"part of"| CAP_COLL
  CAP_COLL_09 -->|"part of"| CAP_COLL
  CAP_COLL -->|"stance: Aligned to"| FW_BIAN
  CAP_COLL_01 -->|"Card Collections"| FW_BIAN
  CAP_COLL_02 -->|"Contact Center<br/>Operations"| FW_BIAN
  CAP_COLL_03 -->|"Card Collections"| FW_BIAN
  CAP_COLL_04 -->|"Account Recovery"| FW_BIAN
  CAP_COLL_05 -->|"Account Recovery"| FW_BIAN
  CAP_COLL_06 -->|"Account Recovery"| FW_BIAN
  CAP_COLL_07 -->|"Regulatory Compliance"| FW_BIAN
  CAP_COLL_08 -->|"Customer Credit Rating"| FW_BIAN
  CAP_COLL_09 -->|"Customer Credit Rating"| FW_BIAN
  CAP_COLL -->|"governed by"| CTL_BUREAU_ACC
  CAP_COLL -->|"governed by"| CTL_CHARGEOFF_TIME
  CAP_COLL -->|"governed by"| CTL_CLIENT_SLA
  CAP_COLL -->|"governed by"| CTL_CONTACT_LIM
  CAP_COLL -->|"governed by"| CTL_FDCPA_NOTICE
  CAP_COLL -->|"governed by"| CTL_METRO2_RECON
  CAP_COLL -->|"governed by"| CTL_TREATMENT_APPR
  CAP_COLL_01 -->|"governed by"| CTL_METRO2_RECON
  CAP_COLL_01 -->|"governed by"| CTL_TREATMENT_APPR
  CAP_COLL_02 -->|"governed by"| CTL_CLIENT_SLA
  CAP_COLL_02 -->|"governed by"| CTL_CONTACT_LIM
  CAP_COLL_02 -->|"governed by"| CTL_FDCPA_NOTICE
  CAP_COLL_03 -->|"governed by"| CTL_TREATMENT_APPR
  CAP_COLL_04 -->|"governed by"| CTL_CHARGEOFF_TIME
  CAP_COLL_06 -->|"governed by"| CTL_FDCPA_NOTICE
  CAP_COLL_07 -->|"governed by"| CTL_CONTACT_LIM
  CAP_COLL_07 -->|"governed by"| CTL_FDCPA_NOTICE
  CAP_COLL_08 -->|"governed by"| CTL_BUREAU_ACC
  CAP_COLL_09 -->|"governed by"| CTL_METRO2_RECON
  SYS_COLLECT_API -->|"realizes"| CAP_COLL
  SYS_COLLECT_WEB -->|"realizes"| CAP_COLL_02
  SYS_COLLECT_WEB -->|"realizes"| CAP_COLL_03
  SYS_BUREAU_GW -->|"realizes"| CAP_COLL_08
  SYS_BUREAU_GW -->|"realizes"| CAP_COLL_09
  SYS_COLLECT_API -->|"realizes"| CAP_COLL_01
  SYS_COLLECT_API -->|"realizes"| CAP_COLL_02
  SYS_COLLECT_API -->|"realizes"| CAP_COLL_03
  SYS_COLLECT_API -->|"realizes"| CAP_COLL_05
  SYS_COLLECT_API -->|"realizes"| CAP_COLL_06
  SYS_CORE_LEDGER -->|"realizes"| CAP_COLL_01
  SYS_CORE_LEDGER -->|"realizes"| CAP_COLL_04
  SYS_DIALER -->|"realizes"| CAP_COLL_02
  SYS_DIALER -->|"realizes"| CAP_COLL_07
  SYS_DOC -->|"realizes"| CAP_COLL_07
  SYS_LEGAL_MATTER -->|"realizes"| CAP_COLL_06

  classDef s_capabilities__capabilities fill:#ddd6fe,stroke:#6d28d9,color:#0f172a,stroke-width:1.4px;
  classDef s_controls__controls fill:#fca5a5,stroke:#b91c1c,color:#0f172a,stroke-width:1.4px;
  classDef s_frameworks__frameworks fill:#d9f99d,stroke:#4d7c0f,color:#0f172a,stroke-width:1.4px;
  classDef s_systems__systems fill:#c7d6ff,stroke:#4338ca,color:#0f172a,stroke-width:1.4px;
  class CAP_COLL,CAP_COLL_01,CAP_COLL_02,CAP_COLL_03,CAP_COLL_04,CAP_COLL_05,CAP_COLL_06,CAP_COLL_07,CAP_COLL_08,CAP_COLL_09 s_capabilities__capabilities;
  class CTL_BUREAU_ACC,CTL_CHARGEOFF_TIME,CTL_CLIENT_SLA,CTL_CONTACT_LIM,CTL_FDCPA_NOTICE,CTL_METRO2_RECON,CTL_TREATMENT_APPR s_controls__controls;
  class FW_BIAN s_frameworks__frameworks;
  class SYS_BUREAU_GW,SYS_COLLECT_API,SYS_COLLECT_WEB,SYS_CORE_LEDGER,SYS_DIALER,SYS_DOC,SYS_LEGAL_MATTER s_systems__systems;
  classDef boundary1 fill:#f3f5fb,stroke:#8f9bb5,color:#3b4a6b;
  class grp_Capability,grp_Control,grp_Framework,grp_System boundary1;
```

The same view as the app draws it, written beside the Mermaid by `terrane render`:

![Collection Management — Frameworks, Controls, Systems](../svg/capability-alignment--cap-coll.svg)

**Hue is the entity type.**

| | Entity type |
|---|---|
| `#6d28d9` | capabilities |
| `#b91c1c` | controls |
| `#4d7c0f` | frameworks |
| `#4338ca` | systems |

25 entities, 54 relationships. Generated from the model; edit the model, not this file.
