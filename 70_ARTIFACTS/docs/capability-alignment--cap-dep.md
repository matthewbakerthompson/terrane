# Deposit Management — Frameworks, Controls, Systems

One capability domain and what it answers to and what does it: its level-1 capabilities, the frameworks it follows and is placed in, the controls that govern it, and the systems that realize it. Links to its level-2 capabilities are on their own drawings; a domain with no framework or control shows none. Click any capability to continue from there.

```mermaid
%%{init: {'flowchart': {'curve': 'basis'}} }%%
flowchart LR
  %% Deposit Management — Frameworks, Controls, Systems
  %% Generated from the model by `terrane render`. Do not edit by hand.

  subgraph grp_Capability["Capability"]
    direction LR
    CAP_DEP_03{{"Brokered CD Program<br/>Management"}}
    CAP_DEP_02{{"Deposit Account Opening"}}
    CAP_DEP_04{{"Deposit Account Servicing"}}
    CAP_DEP_05{{"Deposit Insurance<br/>Administration"}}
    CAP_DEP{{"Deposit Management"}}
    CAP_DEP_01{{"Deposit Product Management"}}
  end

  subgraph grp_Control["Control"]
    direction LR
    CTL_BROKERED_RECON[["Brokered deposit position<br/>reconciliation"]]
    CTL_TAX_REPORT[["Deposit interest tax<br/>reporting"]]
    CTL_MKT_REVIEW[["Marketing material<br/>compliance review"]]
    CTL_RETENTION[["Retention schedule<br/>enforcement"]]
    CTL_SANCTIONS[["Sanctions and watchlist<br/>screening"]]
  end

  subgraph grp_Framework["Framework"]
    direction LR
    FW_BIAN["BIAN"]
    FW_CRI["CRI Profile"]
  end

  subgraph grp_System["System"]
    direction LR
    SYS_BROKER_GW["Brokered deposit<br/>settlement gateway"]
    SYS_DEPOSIT["Deposit platform"]
  end

  CAP_DEP_01 -->|"part of"| CAP_DEP
  CAP_DEP_02 -->|"part of"| CAP_DEP
  CAP_DEP_03 -->|"part of"| CAP_DEP
  CAP_DEP_04 -->|"part of"| CAP_DEP
  CAP_DEP_05 -->|"part of"| CAP_DEP
  CAP_DEP -->|"stance: Aligned to"| FW_BIAN
  CAP_DEP_01 -->|"Sales Product"| FW_BIAN
  CAP_DEP_02 -->|"Term Deposit"| FW_BIAN
  CAP_DEP_03 -->|"Brokered Product Proxy"| FW_BIAN
  CAP_DEP_04 -->|"Term Deposit"| FW_BIAN
  CAP_DEP_05 -->|"Organizational Context<br/>(GV.OC)"| FW_CRI
  CAP_DEP -->|"governed by"| CTL_BROKERED_RECON
  CAP_DEP -->|"governed by"| CTL_MKT_REVIEW
  CAP_DEP -->|"governed by"| CTL_RETENTION
  CAP_DEP -->|"governed by"| CTL_SANCTIONS
  CAP_DEP -->|"governed by"| CTL_TAX_REPORT
  CAP_DEP_01 -->|"governed by"| CTL_MKT_REVIEW
  CAP_DEP_02 -->|"governed by"| CTL_SANCTIONS
  CAP_DEP_03 -->|"governed by"| CTL_BROKERED_RECON
  CAP_DEP_04 -->|"governed by"| CTL_TAX_REPORT
  CAP_DEP_05 -->|"governed by"| CTL_RETENTION
  SYS_BROKER_GW -->|"realizes"| CAP_DEP_03
  SYS_DEPOSIT -->|"realizes"| CAP_DEP_01
  SYS_DEPOSIT -->|"realizes"| CAP_DEP_02
  SYS_DEPOSIT -->|"realizes"| CAP_DEP_03
  SYS_DEPOSIT -->|"realizes"| CAP_DEP_04
  SYS_DEPOSIT -->|"realizes"| CAP_DEP_05

  classDef s_capabilities__capabilities fill:#ddd6fe,stroke:#6d28d9,color:#0f172a,stroke-width:1.4px;
  classDef s_controls__controls fill:#fca5a5,stroke:#b91c1c,color:#0f172a,stroke-width:1.4px;
  classDef s_frameworks__frameworks fill:#d9f99d,stroke:#4d7c0f,color:#0f172a,stroke-width:1.4px;
  classDef s_systems__systems fill:#c7d6ff,stroke:#4338ca,color:#0f172a,stroke-width:1.4px;
  class CAP_DEP,CAP_DEP_01,CAP_DEP_02,CAP_DEP_03,CAP_DEP_04,CAP_DEP_05 s_capabilities__capabilities;
  class CTL_BROKERED_RECON,CTL_MKT_REVIEW,CTL_RETENTION,CTL_SANCTIONS,CTL_TAX_REPORT s_controls__controls;
  class FW_BIAN,FW_CRI s_frameworks__frameworks;
  class SYS_BROKER_GW,SYS_DEPOSIT s_systems__systems;
  classDef boundary1 fill:#f3f5fb,stroke:#8f9bb5,color:#3b4a6b;
  class grp_Capability,grp_Control,grp_Framework,grp_System boundary1;
```

The same view as the app draws it, written beside the Mermaid by `terrane render`:

![Deposit Management — Frameworks, Controls, Systems](../svg/capability-alignment--cap-dep.svg)

**Hue is the entity type.**

| | Entity type |
|---|---|
| `#6d28d9` | capabilities |
| `#b91c1c` | controls |
| `#4d7c0f` | frameworks |
| `#4338ca` | systems |

15 entities, 27 relationships. Generated from the model; edit the model, not this file.
