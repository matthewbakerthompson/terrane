# NICE Actimize Screening — Processes and Capabilities

One system, every process that uses it grouped by its role, Primary or Supporting, and the capabilities those processes support: what changing the system would touch.

```mermaid
%%{init: {'flowchart': {'curve': 'basis'}} }%%
flowchart LR
  %% NICE Actimize Screening — Processes and Capabilities
  %% Generated from the model by `terrane render`. Do not edit by hand.

  subgraph grp_Capability["Capability"]
    direction LR
    CAP_DEP_02{{"Deposit Account Opening"}}
    CAP_RGOV_07{{"Financial Crime Compliance"}}
    CAP_MERCH_02_02{{"Merchant Screening"}}
    CAP_MERCH_02{{"Merchant Underwriting"}}
    CAP_TPRM_03_01{{"Ongoing Third-Party<br/>Monitoring"}}
    CAP_RGOV_07_01{{"Sanctions Screening"}}
  end

  subgraph grp_Process["Process"]
    direction LR
    subgraph grp_Process__Primary["Primary"]
      direction LR
      P_MERCHANT_004[\"Screen merchant against<br/>sanctions and network<br/>lists"/]
      P_COMPLIANCE_008[\"Screen transactions and<br/>parties against sanctions<br/>in line"/]
    end
    subgraph grp_Process__Supporting["Supporting"]
      direction LR
      P_DEPOSITS_002[\"Open and fund direct<br/>deposit account"/]
      P_VENDORMGMT_004[\"Triage third-party risk<br/>alerts between assessments"/]
    end
  end

  subgraph grp_System["System"]
    direction LR
    SYS_SCREENING_VENDOR["NICE Actimize Screening<br/>[NICE Actimize]"]
  end

  P_MERCHANT_004 -->|"supports"| CAP_MERCH_02_02
  P_DEPOSITS_002 -->|"supports"| CAP_DEP_02
  P_COMPLIANCE_008 -->|"supports"| CAP_RGOV_07_01
  P_COMPLIANCE_008 -->|"supports"| CAP_RGOV_07
  P_MERCHANT_004 -->|"supports"| CAP_MERCH_02
  P_VENDORMGMT_004 -->|"supports"| CAP_TPRM_03_01

  classDef s_capabilities__capabilities fill:#ddd6fe,stroke:#6d28d9,color:#0f172a,stroke-width:1.4px;
  classDef s_processes__processes fill:#bae6fd,stroke:#0369a1,color:#0f172a,stroke-width:1.4px;
  classDef s_systems__systems fill:#c7d6ff,stroke:#4338ca,color:#0f172a,stroke-width:1.4px;
  class CAP_DEP_02,CAP_MERCH_02,CAP_MERCH_02_02,CAP_RGOV_07,CAP_RGOV_07_01,CAP_TPRM_03_01 s_capabilities__capabilities;
  class P_COMPLIANCE_008,P_DEPOSITS_002,P_MERCHANT_004,P_VENDORMGMT_004 s_processes__processes;
  class SYS_SCREENING_VENDOR s_systems__systems;
  classDef boundary1 fill:#e7ebf6,stroke:#8f9bb5,color:#3b4a6b;
  class grp_Process__Primary,grp_Process__Supporting boundary1;
  classDef boundary2 fill:#f3f5fb,stroke:#8f9bb5,color:#3b4a6b;
  class grp_Capability,grp_Process,grp_System boundary2;
```

The same view as the app draws it, written beside the Mermaid by `terrane render`:

![NICE Actimize Screening — Processes and Capabilities](../svg/system-processes--sys-screening-vendor.svg)

**Hue is the entity type.**

| | Entity type |
|---|---|
| `#6d28d9` | capabilities |
| `#0369a1` | processes |
| `#4338ca` | systems |

11 entities, 6 relationships. Generated from the model; edit the model, not this file.
