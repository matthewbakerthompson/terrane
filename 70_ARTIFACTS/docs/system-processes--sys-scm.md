# Source control and CI/CD pipeline — Processes and Capabilities

One system, every process that uses it and in what role, and the capabilities those processes support. This shows the business impact of changing the system. A long list against a low criticality rating is worth a second look.

```mermaid
%%{init: {'flowchart': {'curve': 'basis'}} }%%
flowchart LR
  %% Source control and CI/CD pipeline — Processes and Capabilities
  %% Generated from the model by `terrane render`. Do not edit by hand.

  subgraph grp_Capability["Capability"]
    direction LR
    CAP_DATA_09{{"Data Model Management"}}
    CAP_SEC_04{{"Data Protection"}}
    CAP_TECH_04_03{{"Deployment Management"}}
    CAP_TECH_02{{"Infrastructure Management"}}
    CAP_TECH_02_01{{"Platform Management"}}
    CAP_TECH_08{{"Quality Engineering"}}
    CAP_TECH_01_01{{"Software Development"}}
    CAP_TECH_01{{"Solution Delivery"}}
    CAP_TECH_04{{"Technology Change<br/>Management"}}
    CAP_TECH_03{{"Technology Service Support"}}
    CAP_SEC_03{{"Vulnerability Management"}}
  end

  subgraph grp_Process["Process"]
    direction LR
    P_QE_002[\"Build and maintain the<br/>automated regression suite"/]
    P_APPDEV_002[\"Design and build a<br/>software increment"/]
    P_QE_003[\"Execute functional and<br/>regression testing"/]
    P_DATAGOV_006[\"Extend and approve logical<br/>data model changes"/]
    P_APPDEV_007[\"Manage application<br/>configuration and feature<br/>flags"/]
    P_TECH_008[\"Provision a hosting<br/>environment from standard<br/>patterns"/]
    P_QE_007[\"Provision test<br/>environments and masked<br/>data"/]
    P_APPDEV_003[\"Review and merge code"/]
    P_TECH_015[\"Roll out a release to<br/>production in stages"/]
    P_APPDEV_004[\"Run the build and<br/>deployment pipeline"/]
    P_APPDEV_005[\"Scan code and dependencies<br/>for security defects"/]
    P_APPDEV_008[\"Support a production<br/>application"/]
    P_APPDEV_010[\"Upgrade application<br/>runtimes and frameworks"/]
  end

  subgraph grp_System["System"]
    direction LR
    SYS_SCM["Source control and CI/CD<br/>pipeline<br/>[SaaS]"]
  end

  P_QE_002 -->|"Supporting"| SYS_SCM
  P_QE_003 -->|"Supporting"| SYS_SCM
  P_QE_007 -->|"Supporting"| SYS_SCM
  P_APPDEV_002 -->|"Primary"| SYS_SCM
  P_APPDEV_003 -->|"Primary"| SYS_SCM
  P_APPDEV_004 -->|"Primary"| SYS_SCM
  P_APPDEV_005 -->|"Primary"| SYS_SCM
  P_APPDEV_007 -->|"Primary"| SYS_SCM
  P_APPDEV_008 -->|"Supporting"| SYS_SCM
  P_APPDEV_010 -->|"Primary"| SYS_SCM
  P_DATAGOV_006 -->|"Supporting"| SYS_SCM
  P_TECH_008 -->|"Supporting"| SYS_SCM
  P_TECH_015 -->|"Primary"| SYS_SCM
  P_QE_002 -->|"supports"| CAP_TECH_08
  P_QE_003 -->|"supports"| CAP_TECH_08
  P_QE_007 -->|"supports"| CAP_TECH_08
  P_QE_007 -->|"supports"| CAP_TECH_02
  P_QE_007 -->|"supports"| CAP_SEC_04
  P_APPDEV_002 -->|"supports"| CAP_TECH_01
  P_APPDEV_003 -->|"supports"| CAP_TECH_01
  P_APPDEV_004 -->|"supports"| CAP_TECH_01
  P_APPDEV_004 -->|"supports"| CAP_TECH_04
  P_APPDEV_005 -->|"supports"| CAP_TECH_01
  P_APPDEV_005 -->|"supports"| CAP_SEC_03
  P_APPDEV_007 -->|"supports"| CAP_TECH_01
  P_APPDEV_007 -->|"supports"| CAP_TECH_04
  P_APPDEV_008 -->|"supports"| CAP_TECH_01
  P_APPDEV_008 -->|"supports"| CAP_TECH_03
  P_APPDEV_010 -->|"supports"| CAP_TECH_01_01
  P_DATAGOV_006 -->|"supports"| CAP_DATA_09
  P_TECH_008 -->|"supports"| CAP_TECH_02_01
  P_TECH_015 -->|"supports"| CAP_TECH_04_03

  classDef s_capabilities__capabilities fill:#ddd6fe,stroke:#6d28d9,color:#0f172a,stroke-width:1.4px;
  classDef s_processes__processes fill:#bae6fd,stroke:#0369a1,color:#0f172a,stroke-width:1.4px;
  classDef s_systems__systems fill:#c7d6ff,stroke:#4338ca,color:#0f172a,stroke-width:1.4px;
  class CAP_DATA_09,CAP_SEC_03,CAP_SEC_04,CAP_TECH_01,CAP_TECH_01_01,CAP_TECH_02,CAP_TECH_02_01,CAP_TECH_03,CAP_TECH_04,CAP_TECH_04_03,CAP_TECH_08 s_capabilities__capabilities;
  class P_APPDEV_002,P_APPDEV_003,P_APPDEV_004,P_APPDEV_005,P_APPDEV_007,P_APPDEV_008,P_APPDEV_010,P_DATAGOV_006,P_QE_002,P_QE_003,P_QE_007,P_TECH_008,P_TECH_015 s_processes__processes;
  class SYS_SCM s_systems__systems;
  classDef boundary1 fill:#f3f5fb,stroke:#8f9bb5,color:#3b4a6b;
  class grp_Capability,grp_Process,grp_System boundary1;
```

The same view as the app draws it, written beside the Mermaid by `terrane render`:

![Source control and CI/CD pipeline — Processes and Capabilities](../svg/system-processes--sys-scm.svg)

**Hue is the entity type.**

| | Entity type |
|---|---|
| `#6d28d9` | capabilities |
| `#0369a1` | processes |
| `#4338ca` | systems |

25 entities, 32 relationships. Generated from the model; edit the model, not this file.
