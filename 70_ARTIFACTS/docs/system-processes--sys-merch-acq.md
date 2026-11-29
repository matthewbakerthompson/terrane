# Merchant acquiring platform — Processes and Capabilities

One system, every process that uses it and in what role, and the capabilities those processes support. This shows the business impact of changing the system. A long list against a low criticality rating is worth a second look.

```mermaid
%%{init: {'flowchart': {'curve': 'basis'}} }%%
flowchart LR
  %% Merchant acquiring platform — Processes and Capabilities
  %% Generated from the model by `terrane render`. Do not edit by hand.

  subgraph grp_Capability["Capability"]
    direction LR
    CAP_MERCH_01{{"ISO Program Management"}}
    CAP_DATA_10{{"Master Data Management"}}
    CAP_MERCH_03{{"Merchant Boarding"}}
    CAP_MERCH_05{{"Merchant Chargeback<br/>Processing"}}
    CAP_MERCH_02_01{{"Merchant Credit<br/>Underwriting"}}
    CAP_MERCH_06{{"Merchant Exposure<br/>Monitoring"}}
    CAP_MERCH_04_01{{"Merchant Funding"}}
    CAP_MERCH_04_02{{"Merchant Reserve<br/>Management"}}
    CAP_MERCH_07{{"Merchant Servicing"}}
    CAP_MERCH_04{{"Merchant Settlement"}}
    CAP_MERCH_02{{"Merchant Underwriting"}}
  end

  subgraph grp_Process["Process"]
    direction LR
    P_MERCHANT_011[\"Bill merchant fees and<br/>serve statements"/]
    P_MERCHANT_005[\"Board merchant and<br/>register with networks"/]
    P_MERCHANT_002[\"Capture merchant<br/>application"/]
    P_DATAGOV_007[\"Match and steward party<br/>master records"/]
    P_MERCHANT_009[\"Monitor merchant exposure<br/>and activity"/]
    P_MERCHANT_001[\"Onboard and oversee ISO or<br/>agent"/]
    P_MERCHANT_008[\"Process acquiring<br/>chargeback"/]
    P_MERCHANT_007[\"Set and adjust merchant<br/>reserve"/]
    P_MERCHANT_006[\"Settle and fund merchants"/]
    P_MERCHANT_010[\"Terminate merchant and<br/>report to network list"/]
    P_MERCHANT_003[\"Underwrite merchant"/]
  end

  subgraph grp_System["System"]
    direction LR
    SYS_MERCH_ACQ["Merchant acquiring<br/>platform<br/>[external]"]
  end

  P_MERCHANT_001 -->|"Primary"| SYS_MERCH_ACQ
  P_MERCHANT_002 -->|"Supporting"| SYS_MERCH_ACQ
  P_MERCHANT_003 -->|"Supporting"| SYS_MERCH_ACQ
  P_MERCHANT_005 -->|"Primary"| SYS_MERCH_ACQ
  P_MERCHANT_006 -->|"Primary"| SYS_MERCH_ACQ
  P_MERCHANT_007 -->|"Supporting"| SYS_MERCH_ACQ
  P_MERCHANT_008 -->|"Primary"| SYS_MERCH_ACQ
  P_MERCHANT_009 -->|"Supporting"| SYS_MERCH_ACQ
  P_MERCHANT_010 -->|"Supporting"| SYS_MERCH_ACQ
  P_MERCHANT_011 -->|"Supporting"| SYS_MERCH_ACQ
  P_DATAGOV_007 -->|"Supporting"| SYS_MERCH_ACQ
  P_MERCHANT_001 -->|"supports"| CAP_MERCH_01
  P_MERCHANT_002 -->|"supports"| CAP_MERCH_02_01
  P_MERCHANT_003 -->|"supports"| CAP_MERCH_02_01
  P_MERCHANT_005 -->|"supports"| CAP_MERCH_03
  P_MERCHANT_006 -->|"supports"| CAP_MERCH_04_01
  P_MERCHANT_007 -->|"supports"| CAP_MERCH_04_02
  P_MERCHANT_008 -->|"supports"| CAP_MERCH_05
  P_MERCHANT_009 -->|"supports"| CAP_MERCH_06
  P_MERCHANT_010 -->|"supports"| CAP_MERCH_06
  P_MERCHANT_011 -->|"supports"| CAP_MERCH_07
  P_MERCHANT_002 -->|"supports"| CAP_MERCH_02
  P_MERCHANT_003 -->|"supports"| CAP_MERCH_02
  P_MERCHANT_006 -->|"supports"| CAP_MERCH_04
  P_MERCHANT_007 -->|"supports"| CAP_MERCH_04
  P_DATAGOV_007 -->|"supports"| CAP_DATA_10

  classDef s_capabilities__capabilities fill:#ddd6fe,stroke:#6d28d9,color:#0f172a,stroke-width:1.4px;
  classDef s_processes__processes fill:#bae6fd,stroke:#0369a1,color:#0f172a,stroke-width:1.4px;
  classDef s_systems__systems fill:#c7d6ff,stroke:#4338ca,color:#0f172a,stroke-width:1.4px;
  class CAP_DATA_10,CAP_MERCH_01,CAP_MERCH_02,CAP_MERCH_02_01,CAP_MERCH_03,CAP_MERCH_04,CAP_MERCH_04_01,CAP_MERCH_04_02,CAP_MERCH_05,CAP_MERCH_06,CAP_MERCH_07 s_capabilities__capabilities;
  class P_DATAGOV_007,P_MERCHANT_001,P_MERCHANT_002,P_MERCHANT_003,P_MERCHANT_005,P_MERCHANT_006,P_MERCHANT_007,P_MERCHANT_008,P_MERCHANT_009,P_MERCHANT_010,P_MERCHANT_011 s_processes__processes;
  class SYS_MERCH_ACQ s_systems__systems;
  classDef boundary1 fill:#f3f5fb,stroke:#8f9bb5,color:#3b4a6b;
  class grp_Capability,grp_Process,grp_System boundary1;
```

The same view as the app draws it, written beside the Mermaid by `terrane render`:

![Merchant acquiring platform — Processes and Capabilities](../svg/system-processes--sys-merch-acq.svg)

**Hue is the entity type.**

| | Entity type |
|---|---|
| `#6d28d9` | capabilities |
| `#0369a1` | processes |
| `#4338ca` | systems |

23 entities, 26 relationships. Generated from the model; edit the model, not this file.
