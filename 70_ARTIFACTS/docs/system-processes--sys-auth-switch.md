# Authorization Switch — Processes and Capabilities

One system, every process that uses it grouped by its role, Primary or Supporting, and the capabilities those processes support: what changing the system would touch.

```mermaid
%%{init: {'flowchart': {'curve': 'basis'}} }%%
flowchart LR
  %% Authorization Switch — Processes and Capabilities
  %% Generated from the model by `terrane render`. Do not edit by hand.

  subgraph grp_Capability["Capability"]
    direction LR
    CAP_PAY_01_02{{"Authorization Fraud<br/>Screening"}}
    CAP_PAY_01{{"Authorization Processing"}}
    CAP_CRED_06{{"Authorization Strategy<br/>Management"}}
    CAP_PAY_01_01{{"Credential Authentication"}}
    CAP_PAY_01_03{{"Credit Limit Check"}}
    CAP_SEC_04_03{{"Cryptographic Key<br/>Management"}}
    CAP_RGOV_07{{"Financial Crime Compliance"}}
    CAP_RGOV_07_01{{"Sanctions Screening"}}
    CAP_PAY_01_04{{"Stand-In Processing"}}
    CAP_PAY_01_05{{"Transaction Switching"}}
  end

  subgraph grp_Process["Process"]
    direction LR
    subgraph grp_Process__Primary["Primary"]
      direction LR
      P_PAYMENTS_007[\"Maintain authorization<br/>routing and network<br/>connectivity"/]
      P_PAYMENTS_006[\"Operate stand-in<br/>authorization during a<br/>host outage"/]
    end
    subgraph grp_Process__Supporting["Supporting"]
      direction LR
      P_PAYMENTS_001[\"Process authorization<br/>request"/]
      P_INFOSEC_012[\"Rotate and retire<br/>cardholder data encryption<br/>keys"/]
      P_COMPLIANCE_008[\"Screen transactions and<br/>parties against sanctions<br/>in line"/]
    end
  end

  subgraph grp_System["System"]
    direction LR
    SYS_AUTH_SWITCH["Authorization Switch"]
  end

  P_PAYMENTS_001 -->|"supports"| CAP_PAY_01
  P_PAYMENTS_001 -->|"supports"| CAP_CRED_06
  P_PAYMENTS_006 -->|"supports"| CAP_PAY_01_04
  P_PAYMENTS_007 -->|"supports"| CAP_PAY_01_05
  P_COMPLIANCE_008 -->|"supports"| CAP_RGOV_07_01
  P_PAYMENTS_001 -->|"supports"| CAP_PAY_01_01
  P_PAYMENTS_001 -->|"supports"| CAP_PAY_01_02
  P_PAYMENTS_001 -->|"supports"| CAP_PAY_01_03
  P_PAYMENTS_001 -->|"supports"| CAP_PAY_01_05
  P_PAYMENTS_006 -->|"supports"| CAP_PAY_01
  P_PAYMENTS_007 -->|"supports"| CAP_PAY_01
  P_COMPLIANCE_008 -->|"supports"| CAP_RGOV_07
  P_INFOSEC_012 -->|"supports"| CAP_SEC_04_03

  classDef s_capabilities__capabilities fill:#ddd6fe,stroke:#6d28d9,color:#0f172a,stroke-width:1.4px;
  classDef s_processes__processes fill:#bae6fd,stroke:#0369a1,color:#0f172a,stroke-width:1.4px;
  classDef s_systems__systems fill:#c7d6ff,stroke:#4338ca,color:#0f172a,stroke-width:1.4px;
  class CAP_CRED_06,CAP_PAY_01,CAP_PAY_01_01,CAP_PAY_01_02,CAP_PAY_01_03,CAP_PAY_01_04,CAP_PAY_01_05,CAP_RGOV_07,CAP_RGOV_07_01,CAP_SEC_04_03 s_capabilities__capabilities;
  class P_COMPLIANCE_008,P_INFOSEC_012,P_PAYMENTS_001,P_PAYMENTS_006,P_PAYMENTS_007 s_processes__processes;
  class SYS_AUTH_SWITCH s_systems__systems;
  classDef boundary1 fill:#e7ebf6,stroke:#8f9bb5,color:#3b4a6b;
  class grp_Process__Primary,grp_Process__Supporting boundary1;
  classDef boundary2 fill:#f3f5fb,stroke:#8f9bb5,color:#3b4a6b;
  class grp_Capability,grp_Process,grp_System boundary2;
```

The same view as the app draws it, written beside the Mermaid by `terrane render`:

![Authorization Switch — Processes and Capabilities](../svg/system-processes--sys-auth-switch.svg)

**Hue is the entity type.**

| | Entity type |
|---|---|
| `#6d28d9` | capabilities |
| `#0369a1` | processes |
| `#4338ca` | systems |

16 entities, 13 relationships. Generated from the model; edit the model, not this file.
