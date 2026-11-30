# Vendor Management — Frameworks, Controls, Systems

One capability domain and what it answers to and what does it: its level-1 capabilities, the frameworks it follows and is placed in, the controls that govern it, and the systems that realize it. Links to its level-2 capabilities are on their own drawings; a domain with no framework or control shows none. Click any capability to continue from there.

```mermaid
%%{init: {'flowchart': {'curve': 'basis'}} }%%
flowchart LR
  %% Vendor Management — Frameworks, Controls, Systems
  %% Generated from the model by `terrane render`. Do not edit by hand.

  subgraph grp_Capability["Capability"]
    direction LR
    CAP_TPRM_03{{"Ongoing Vendor Risk<br/>Monitoring"}}
    CAP_TPRM_02{{"Vendor Contract Management"}}
    CAP_TPRM_01{{"Vendor Due Diligence"}}
    CAP_TPRM_04{{"Vendor Exit Planning"}}
    CAP_TPRM{{"Vendor Management"}}
  end

  subgraph grp_Control["Control"]
    direction LR
    CTL_TPRM_DD[["Third-party due diligence<br/>before onboarding"]]
  end

  subgraph grp_Framework["Framework"]
    direction LR
    FW_APQC["APQC Process<br/>Classification Framework"]
    FW_BIAN["BIAN"]
    FW_CRI["CRI Profile"]
  end

  subgraph grp_System["System"]
    direction LR
    SYS_ARCHREPO["Architecture repository<br/>[SaaS]"]
    SYS_GRC["Governance, risk and<br/>compliance platform"]
  end

  CAP_TPRM_01 -->|"part of"| CAP_TPRM
  CAP_TPRM_02 -->|"part of"| CAP_TPRM
  CAP_TPRM_03 -->|"part of"| CAP_TPRM
  CAP_TPRM_04 -->|"part of"| CAP_TPRM
  CAP_TPRM -->|"stance: Informed by"| FW_APQC
  CAP_TPRM_01 -->|"EX.DD"| FW_CRI
  CAP_TPRM_02 -->|"Contractor and Supplier<br/>Agreement"| FW_BIAN
  CAP_TPRM_02 -->|"EX.CN"| FW_CRI
  CAP_TPRM_03 -->|"EX.MM"| FW_CRI
  CAP_TPRM_04 -->|"EX.TR"| FW_CRI
  CAP_TPRM -->|"governed by"| CTL_TPRM_DD
  CAP_TPRM_01 -->|"governed by"| CTL_TPRM_DD
  CAP_TPRM_02 -->|"governed by"| CTL_TPRM_DD
  SYS_ARCHREPO -->|"realizes"| CAP_TPRM_01
  SYS_GRC -->|"realizes"| CAP_TPRM_01
  SYS_GRC -->|"realizes"| CAP_TPRM_02
  SYS_GRC -->|"realizes"| CAP_TPRM_03
  SYS_GRC -->|"realizes"| CAP_TPRM_04

  classDef s_capabilities__capabilities fill:#ddd6fe,stroke:#6d28d9,color:#0f172a,stroke-width:1.4px;
  classDef s_controls__controls fill:#fca5a5,stroke:#b91c1c,color:#0f172a,stroke-width:1.4px;
  classDef s_frameworks__frameworks fill:#d9f99d,stroke:#4d7c0f,color:#0f172a,stroke-width:1.4px;
  classDef s_systems__systems fill:#c7d6ff,stroke:#4338ca,color:#0f172a,stroke-width:1.4px;
  class CAP_TPRM,CAP_TPRM_01,CAP_TPRM_02,CAP_TPRM_03,CAP_TPRM_04 s_capabilities__capabilities;
  class CTL_TPRM_DD s_controls__controls;
  class FW_APQC,FW_BIAN,FW_CRI s_frameworks__frameworks;
  class SYS_ARCHREPO,SYS_GRC s_systems__systems;
  classDef boundary1 fill:#f3f5fb,stroke:#8f9bb5,color:#3b4a6b;
  class grp_Capability,grp_Control,grp_Framework,grp_System boundary1;
```

The same view as the app draws it, written beside the Mermaid by `terrane render`:

![Vendor Management — Frameworks, Controls, Systems](../svg/capability-alignment--cap-tprm.svg)

**Hue is the entity type.**

| | Entity type |
|---|---|
| `#6d28d9` | capabilities |
| `#b91c1c` | controls |
| `#4d7c0f` | frameworks |
| `#4338ca` | systems |

11 entities, 18 relationships. Generated from the model; edit the model, not this file.
