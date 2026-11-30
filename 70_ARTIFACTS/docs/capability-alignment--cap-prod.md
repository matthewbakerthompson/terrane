# Product Management — Frameworks, Controls, Systems

One capability domain and what it answers to and what does it: its level-1 capabilities, the frameworks it follows and is placed in, the controls that govern it, and the systems that realize it. Links to its level-2 capabilities are on their own drawings; a domain with no framework or control shows none. Click any capability to continue from there.

```mermaid
%%{init: {'flowchart': {'curve': 'basis'}} }%%
flowchart LR
  %% Product Management — Frameworks, Controls, Systems
  %% Generated from the model by `terrane render`. Do not edit by hand.

  subgraph grp_Capability["Capability"]
    direction LR
    CAP_PROD_01{{"Product Design"}}
    CAP_PROD_05{{"Product Lifecycle<br/>Management"}}
    CAP_PROD{{"Product Management"}}
    CAP_PROD_02{{"Product Pricing"}}
    CAP_PROD_03{{"Product Terms Management"}}
    CAP_PROD_04{{"Rewards Program Design"}}
  end

  subgraph grp_Control["Control"]
    direction LR
    CTL_MKT_REVIEW[["Marketing material<br/>compliance review"]]
    CTL_NOTICE_CONTENT[["Notice content and<br/>delivery evidence"]]
  end

  subgraph grp_Framework["Framework"]
    direction LR
    FW_BIAN["BIAN"]
  end

  subgraph grp_System["System"]
    direction LR
    SYS_CORE_LEDGER["Core Card Ledger"]
    SYS_DOC["Document management and<br/>archive"]
    SYS_REWARDS["Rewards ledger"]
  end

  CAP_PROD_01 -->|"part of"| CAP_PROD
  CAP_PROD_02 -->|"part of"| CAP_PROD
  CAP_PROD_03 -->|"part of"| CAP_PROD
  CAP_PROD_04 -->|"part of"| CAP_PROD
  CAP_PROD_05 -->|"part of"| CAP_PROD
  CAP_PROD -->|"stance: Aligned to"| FW_BIAN
  CAP_PROD_01 -->|"Product Deployment"| FW_BIAN
  CAP_PROD_02 -->|"Product Directory"| FW_BIAN
  CAP_PROD_03 -->|"Product Directory"| FW_BIAN
  CAP_PROD_04 -->|"Reward Points Awards And<br/>Redemption"| FW_BIAN
  CAP_PROD_05 -->|"Product Deployment"| FW_BIAN
  CAP_PROD -->|"governed by"| CTL_MKT_REVIEW
  CAP_PROD -->|"governed by"| CTL_NOTICE_CONTENT
  CAP_PROD_03 -->|"governed by"| CTL_NOTICE_CONTENT
  CAP_PROD_04 -->|"governed by"| CTL_MKT_REVIEW
  SYS_CORE_LEDGER -->|"realizes"| CAP_PROD_01
  SYS_CORE_LEDGER -->|"realizes"| CAP_PROD_02
  SYS_CORE_LEDGER -->|"realizes"| CAP_PROD_05
  SYS_DOC -->|"realizes"| CAP_PROD_03
  SYS_REWARDS -->|"realizes"| CAP_PROD_04

  classDef s_capabilities__capabilities fill:#ddd6fe,stroke:#6d28d9,color:#0f172a,stroke-width:1.4px;
  classDef s_controls__controls fill:#fca5a5,stroke:#b91c1c,color:#0f172a,stroke-width:1.4px;
  classDef s_frameworks__frameworks fill:#d9f99d,stroke:#4d7c0f,color:#0f172a,stroke-width:1.4px;
  classDef s_systems__systems fill:#c7d6ff,stroke:#4338ca,color:#0f172a,stroke-width:1.4px;
  class CAP_PROD,CAP_PROD_01,CAP_PROD_02,CAP_PROD_03,CAP_PROD_04,CAP_PROD_05 s_capabilities__capabilities;
  class CTL_MKT_REVIEW,CTL_NOTICE_CONTENT s_controls__controls;
  class FW_BIAN s_frameworks__frameworks;
  class SYS_CORE_LEDGER,SYS_DOC,SYS_REWARDS s_systems__systems;
  classDef boundary1 fill:#f3f5fb,stroke:#8f9bb5,color:#3b4a6b;
  class grp_Capability,grp_Control,grp_Framework,grp_System boundary1;
```

The same view as the app draws it, written beside the Mermaid by `terrane render`:

![Product Management — Frameworks, Controls, Systems](../svg/capability-alignment--cap-prod.svg)

**Hue is the entity type.**

| | Entity type |
|---|---|
| `#6d28d9` | capabilities |
| `#b91c1c` | controls |
| `#4d7c0f` | frameworks |
| `#4338ca` | systems |

12 entities, 20 relationships. Generated from the model; edit the model, not this file.
