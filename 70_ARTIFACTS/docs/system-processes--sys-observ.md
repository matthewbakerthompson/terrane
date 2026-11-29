# Observability platform — Processes and Capabilities

One system, every process that uses it and in what role, and the capabilities those processes support. This shows the business impact of changing the system. A long list against a low criticality rating is worth a second look.

```mermaid
%%{init: {'flowchart': {'curve': 'basis'}} }%%
flowchart LR
  %% Observability platform — Processes and Capabilities
  %% Generated from the model by `terrane render`. Do not edit by hand.

  subgraph grp_Capability["Capability"]
    direction LR
    CAP_PAY_01{{"Authorization Processing"}}
    CAP_TECH_11{{"Availability Management"}}
    CAP_TECH_02_02{{"Capacity Management"}}
    CAP_SEC_10{{"Cyber Incident Recovery"}}
    CAP_TECH_04_03{{"Deployment Management"}}
    CAP_TECH_03_02{{"Incident Management"}}
    CAP_TECH_02{{"Infrastructure Management"}}
    CAP_TECH_02_01{{"Platform Management"}}
    CAP_TECH_03_03{{"Problem Management"}}
    CAP_TECH_08{{"Quality Engineering"}}
    CAP_SEC_02_01{{"Security Monitoring"}}
    CAP_TECH_09{{"Service Configuration<br/>Management"}}
    CAP_TECH_01{{"Solution Delivery"}}
    CAP_PAY_01_04{{"Stand-In Processing"}}
    CAP_TECH_04{{"Technology Change<br/>Management"}}
    CAP_TECH_10{{"Technology Event<br/>Management"}}
    CAP_TECH_12{{"Technology Service Level<br/>Management"}}
    CAP_TECH_03{{"Technology Service Support"}}
  end

  subgraph grp_Process["Process"]
    direction LR
    P_TECH_011[\"Command a major incident<br/>and its communications"/]
    P_TECH_019[\"Correlate monitoring<br/>events and route<br/>actionable alerts"/]
    P_QE_004[\"Execute performance and<br/>resilience testing"/]
    P_TECH_009[\"Forecast capacity for peak<br/>transaction periods"/]
    P_TECH_012[\"Investigate root cause and<br/>track the permanent fix"/]
    P_TECH_018[\"Map business services to<br/>their configuration items"/]
    P_PAYMENTS_006[\"Operate stand-in<br/>authorization during a<br/>host outage"/]
    P_TECH_008[\"Provision a hosting<br/>environment from standard<br/>patterns"/]
    P_TECH_007[\"Restore systems from clean<br/>backups after a cyber<br/>incident"/]
    P_TECH_020[\"Review critical services<br/>against availability<br/>targets"/]
    P_TECH_021[\"Review service level<br/>results with business<br/>owners"/]
    P_TECH_015[\"Roll out a release to<br/>production in stages"/]
    P_APPDEV_008[\"Support a production<br/>application"/]
    P_INFOSEC_007[\"Triage security alerts and<br/>declare incidents"/]
    P_QE_009[\"Verify a release in<br/>production"/]
  end

  subgraph grp_System["System"]
    direction LR
    SYS_OBSERV["Observability platform<br/>[SaaS]"]
  end

  P_QE_004 -->|"Supporting"| SYS_OBSERV
  P_QE_009 -->|"Primary"| SYS_OBSERV
  P_APPDEV_008 -->|"Supporting"| SYS_OBSERV
  P_PAYMENTS_006 -->|"Supporting"| SYS_OBSERV
  P_INFOSEC_007 -->|"Supporting"| SYS_OBSERV
  P_TECH_007 -->|"Supporting"| SYS_OBSERV
  P_TECH_008 -->|"Supporting"| SYS_OBSERV
  P_TECH_009 -->|"Primary"| SYS_OBSERV
  P_TECH_011 -->|"Supporting"| SYS_OBSERV
  P_TECH_012 -->|"Supporting"| SYS_OBSERV
  P_TECH_015 -->|"Supporting"| SYS_OBSERV
  P_TECH_018 -->|"Supporting"| SYS_OBSERV
  P_TECH_019 -->|"Primary"| SYS_OBSERV
  P_TECH_020 -->|"Primary"| SYS_OBSERV
  P_TECH_021 -->|"Supporting"| SYS_OBSERV
  P_QE_004 -->|"supports"| CAP_TECH_08
  P_QE_004 -->|"supports"| CAP_TECH_02
  P_QE_009 -->|"supports"| CAP_TECH_08
  P_QE_009 -->|"supports"| CAP_TECH_04
  P_APPDEV_008 -->|"supports"| CAP_TECH_01
  P_APPDEV_008 -->|"supports"| CAP_TECH_03
  P_PAYMENTS_006 -->|"supports"| CAP_PAY_01_04
  P_PAYMENTS_006 -->|"supports"| CAP_PAY_01
  P_INFOSEC_007 -->|"supports"| CAP_SEC_02_01
  P_TECH_007 -->|"supports"| CAP_SEC_10
  P_TECH_008 -->|"supports"| CAP_TECH_02_01
  P_TECH_009 -->|"supports"| CAP_TECH_02_02
  P_TECH_011 -->|"supports"| CAP_TECH_03_02
  P_TECH_012 -->|"supports"| CAP_TECH_03_03
  P_TECH_015 -->|"supports"| CAP_TECH_04_03
  P_TECH_018 -->|"supports"| CAP_TECH_09
  P_TECH_019 -->|"supports"| CAP_TECH_10
  P_TECH_020 -->|"supports"| CAP_TECH_11
  P_TECH_021 -->|"supports"| CAP_TECH_12

  classDef s_capabilities__capabilities fill:#ddd6fe,stroke:#6d28d9,color:#0f172a,stroke-width:1.4px;
  classDef s_processes__processes fill:#bae6fd,stroke:#0369a1,color:#0f172a,stroke-width:1.4px;
  classDef s_systems__systems fill:#c7d6ff,stroke:#4338ca,color:#0f172a,stroke-width:1.4px;
  class CAP_PAY_01,CAP_PAY_01_04,CAP_SEC_02_01,CAP_SEC_10,CAP_TECH_01,CAP_TECH_02,CAP_TECH_02_01,CAP_TECH_02_02,CAP_TECH_03,CAP_TECH_03_02,CAP_TECH_03_03,CAP_TECH_04,CAP_TECH_04_03,CAP_TECH_08,CAP_TECH_09,CAP_TECH_10,CAP_TECH_11,CAP_TECH_12 s_capabilities__capabilities;
  class P_APPDEV_008,P_INFOSEC_007,P_PAYMENTS_006,P_QE_004,P_QE_009,P_TECH_007,P_TECH_008,P_TECH_009,P_TECH_011,P_TECH_012,P_TECH_015,P_TECH_018,P_TECH_019,P_TECH_020,P_TECH_021 s_processes__processes;
  class SYS_OBSERV s_systems__systems;
  classDef boundary1 fill:#f3f5fb,stroke:#8f9bb5,color:#3b4a6b;
  class grp_Capability,grp_Process,grp_System boundary1;
```

The same view as the app draws it, written beside the Mermaid by `terrane render`:

![Observability platform — Processes and Capabilities](../svg/system-processes--sys-observ.svg)

**Hue is the entity type.**

| | Entity type |
|---|---|
| `#6d28d9` | capabilities |
| `#0369a1` | processes |
| `#4338ca` | systems |

34 entities, 34 relationships. Generated from the model; edit the model, not this file.
