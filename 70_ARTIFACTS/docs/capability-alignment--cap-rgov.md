# Risk Management — Frameworks, Controls, Systems

One capability domain and what it answers to and what does it: its level-1 capabilities, the frameworks it follows and is placed in, the controls that govern it, and the systems that realize it. Links to its level-2 capabilities are on their own drawings; a domain with no framework or control shows none. Click any capability to continue from there.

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
  CAP_RGOV -->|"stance: Aligned to"| FW_COBIT
  CAP_RGOV_01 -->|"Guideline Compliance"| FW_BIAN
  CAP_RGOV_04 -->|"Guideline Compliance"| FW_BIAN
  CAP_RGOV_08 -->|"Credit Risk Models"| FW_BIAN
  CAP_RGOV_10 -->|"Internal Audit"| FW_BIAN
  CAP_RGOV_11 -->|"Guideline Compliance"| FW_BIAN
  SYS_ARCHREPO -->|"realizes"| CAP_RGOV_04
  SYS_GRC -->|"realizes"| CAP_RGOV_01
  SYS_GRC -->|"realizes"| CAP_RGOV_04
  SYS_GRC -->|"realizes"| CAP_RGOV_10
  SYS_GRC -->|"realizes"| CAP_RGOV_11
  SYS_MODEL -->|"realizes"| CAP_RGOV_08

  classDef s_capabilities__capabilities fill:#ddd6fe,stroke:#6d28d9,color:#0f172a,stroke-width:1.4px;
  classDef s_frameworks__frameworks fill:#d9f99d,stroke:#4d7c0f,color:#0f172a,stroke-width:1.4px;
  classDef s_systems__systems fill:#c7d6ff,stroke:#4338ca,color:#0f172a,stroke-width:1.4px;
  class CAP_RGOV,CAP_RGOV_01,CAP_RGOV_04,CAP_RGOV_08,CAP_RGOV_10,CAP_RGOV_11 s_capabilities__capabilities;
  class FW_BIAN,FW_COBIT s_frameworks__frameworks;
  class SYS_ARCHREPO,SYS_GRC,SYS_MODEL s_systems__systems;
  classDef boundary1 fill:#f3f5fb,stroke:#8f9bb5,color:#3b4a6b;
  class grp_Capability,grp_Framework,grp_System boundary1;
```

The same view as the app draws it, written beside the Mermaid by `terrane render`:

![Risk Management — Frameworks, Controls, Systems](../svg/capability-alignment--cap-rgov.svg)

**Hue is the entity type.**

| | Entity type |
|---|---|
| `#6d28d9` | capabilities |
| `#4d7c0f` | frameworks |
| `#4338ca` | systems |

11 entities, 17 relationships. Generated from the model; edit the model, not this file.
