# Card Account Management — Frameworks, Controls, Systems

One capability domain and everything connected to it: its level-1 capabilities, the frameworks it aligns to, the controls that govern it, and the systems that realize it. Click any capability to continue from there.

```mermaid
%%{init: {'flowchart': {'curve': 'basis'}} }%%
flowchart LR
  %% Card Account Management — Frameworks, Controls, Systems
  %% Generated from the model by `terrane render`. Do not edit by hand.

  subgraph grp_Capability["Capability"]
    direction LR
    CAP_SERV_11{{"Account Closure"}}
    CAP_ORIG_06{{"Account Establishment"}}
    CAP_SERV_02{{"Account Maintenance"}}
    CAP_SERV_10{{"Account Product Change"}}
    CAP_ACCT{{"Card Account Management"}}
    CAP_SERV_07{{"Hardship Program<br/>Management"}}
  end

  subgraph grp_Control["Control"]
    direction LR
    CTL_BUREAU_ACC[["Bureau furnishing accuracy"]]
    CTL_AUTH_POLICY[["Cardholder authentication<br/>to policy"]]
    CTL_NOTICE_CONTENT[["Notice content and<br/>delivery evidence"]]
    CTL_SCRA_MLA[["Servicemember protections<br/>screening"]]
  end

  subgraph grp_Framework["Framework"]
    direction LR
    FW_BIAN["BIAN"]
  end

  subgraph grp_Process["Process"]
    direction LR
    P_SERVICING_011[\"Administer secured card<br/>deposit lifecycle"/]
    P_SERVICING_012[\"Apply servicemember and<br/>military lending<br/>protections"/]
    P_SERVICING_015[\"Close account and settle<br/>final balance"/]
    P_SERVICING_008[\"Enroll account in hardship<br/>or assistance program"/]
    P_ORIG_006[\"Establish account and<br/>issue credentials"/]
    P_SERVICING_004[\"Execute account<br/>maintenance request"/]
    P_CUST_INQ_001[\"Handle cardholder inquiry"/]
    P_SERVICING_013[\"Process product change or<br/>upgrade"/]
  end

  subgraph grp_System["System"]
    direction LR
    SYS_CARDSVC_API["Card Servicing Service<br/>[AKS · Card Servicing Cache]"]
    SYS_COLLECT_API["Collections Workspace<br/>Service<br/>[AKS · Collections Workspace Cache]"]
    SYS_CONTACT["Contact center platform"]
    SYS_CORE_LEDGER["Core Card Ledger"]
  end

  CAP_ORIG_06 -->|"part of"| CAP_ACCT
  CAP_SERV_02 -->|"part of"| CAP_ACCT
  CAP_SERV_07 -->|"part of"| CAP_ACCT
  CAP_SERV_10 -->|"part of"| CAP_ACCT
  CAP_SERV_11 -->|"part of"| CAP_ACCT
  CAP_ACCT -->|"Aligned to"| FW_BIAN
  CAP_ORIG_06 -->|"Operations and Executio…"| FW_BIAN
  CAP_SERV_02 -->|"Sales and Service #gt;…"| FW_BIAN
  CAP_SERV_07 -->|"Operations and Executio…"| FW_BIAN
  CAP_SERV_10 -->|"Sales and Service #gt;…"| FW_BIAN
  CAP_SERV_11 -->|"Sales and Service #gt;…"| FW_BIAN
  P_ORIG_006 -->|"supported by"| CAP_ORIG_06
  P_CUST_INQ_001 -->|"supported by"| CAP_SERV_02
  P_SERVICING_004 -->|"supported by"| CAP_SERV_02
  P_SERVICING_008 -->|"supported by"| CAP_SERV_07
  P_SERVICING_011 -->|"supported by"| CAP_SERV_02
  P_SERVICING_012 -->|"supported by"| CAP_SERV_02
  P_SERVICING_013 -->|"supported by"| CAP_SERV_10
  P_SERVICING_015 -->|"supported by"| CAP_SERV_11
  CAP_ACCT -->|"governed by"| CTL_AUTH_POLICY
  CAP_ACCT -->|"governed by"| CTL_BUREAU_ACC
  CAP_ACCT -->|"governed by"| CTL_NOTICE_CONTENT
  CAP_ACCT -->|"governed by"| CTL_SCRA_MLA
  CAP_ORIG_06 -->|"governed by"| CTL_AUTH_POLICY
  CAP_SERV_02 -->|"governed by"| CTL_SCRA_MLA
  CAP_SERV_10 -->|"governed by"| CTL_NOTICE_CONTENT
  CAP_SERV_11 -->|"governed by"| CTL_BUREAU_ACC
  SYS_CORE_LEDGER -->|"realizes"| CAP_ORIG_06
  SYS_CARDSVC_API -->|"realizes"| CAP_SERV_10
  SYS_COLLECT_API -->|"realizes"| CAP_SERV_07
  SYS_CONTACT -->|"realizes"| CAP_SERV_02
  SYS_CORE_LEDGER -->|"realizes"| CAP_SERV_02
  SYS_CORE_LEDGER -->|"realizes"| CAP_SERV_11

  classDef s_capabilities__capabilities fill:#ddd6fe,stroke:#6d28d9,color:#0f172a,stroke-width:1.4px;
  classDef s_controls__controls fill:#fca5a5,stroke:#b91c1c,color:#0f172a,stroke-width:1.4px;
  classDef s_frameworks__frameworks fill:#d9f99d,stroke:#4d7c0f,color:#0f172a,stroke-width:1.4px;
  classDef s_processes__processes fill:#bae6fd,stroke:#0369a1,color:#0f172a,stroke-width:1.4px;
  classDef s_systems__systems fill:#c7d6ff,stroke:#4338ca,color:#0f172a,stroke-width:1.4px;
  class CAP_ACCT,CAP_ORIG_06,CAP_SERV_02,CAP_SERV_07,CAP_SERV_10,CAP_SERV_11 s_capabilities__capabilities;
  class CTL_AUTH_POLICY,CTL_BUREAU_ACC,CTL_NOTICE_CONTENT,CTL_SCRA_MLA s_controls__controls;
  class FW_BIAN s_frameworks__frameworks;
  class P_CUST_INQ_001,P_ORIG_006,P_SERVICING_004,P_SERVICING_008,P_SERVICING_011,P_SERVICING_012,P_SERVICING_013,P_SERVICING_015 s_processes__processes;
  class SYS_CARDSVC_API,SYS_COLLECT_API,SYS_CONTACT,SYS_CORE_LEDGER s_systems__systems;
  classDef boundary1 fill:#f3f5fb,stroke:#8f9bb5,color:#3b4a6b;
  class grp_Capability,grp_Control,grp_Framework,grp_Process,grp_System boundary1;
```

The same view as the app draws it, written beside the Mermaid by `terrane render`:

![Card Account Management — Frameworks, Controls, Systems](../svg/capability-alignment--cap-acct.svg)

**Hue is the entity type.**

| | Entity type |
|---|---|
| `#6d28d9` | capabilities |
| `#b91c1c` | controls |
| `#4d7c0f` | frameworks |
| `#0369a1` | processes |
| `#4338ca` | systems |

23 entities, 33 relationships. Generated from the model; edit the model, not this file.
