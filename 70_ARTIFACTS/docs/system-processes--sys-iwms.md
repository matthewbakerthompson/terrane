# Integrated workplace management system — Processes and Capabilities

One system, every process that uses it and in what role, and the capabilities those processes support. This shows the business impact of changing the system. A long list against a low criticality rating is worth a second look.

```mermaid
%%{init: {'flowchart': {'curve': 'basis'}} }%%
flowchart LR
  %% Integrated workplace management system — Processes and Capabilities
  %% Generated from the model by `terrane render`. Do not edit by hand.

  subgraph grp_Capability["Capability"]
    direction LR
    CAP_CORP_04{{"Facility Operations"}}
    CAP_FACILITY_02{{"Real Estate Management"}}
  end

  subgraph grp_Process["Process"]
    direction LR
    P_FINANCE_005[\"Administer site leases and<br/>critical dates"/]
    P_TECH_005[\"Plan and dispatch site<br/>maintenance"/]
  end

  subgraph grp_System["System"]
    direction LR
    SYS_IWMS["Integrated workplace<br/>management system"]
  end

  P_FINANCE_005 -->|"Primary"| SYS_IWMS
  P_TECH_005 -->|"Primary"| SYS_IWMS
  P_FINANCE_005 -->|"supports"| CAP_FACILITY_02
  P_TECH_005 -->|"supports"| CAP_CORP_04

  classDef s_capabilities__capabilities fill:#ddd6fe,stroke:#6d28d9,color:#0f172a,stroke-width:1.4px;
  classDef s_processes__processes fill:#bae6fd,stroke:#0369a1,color:#0f172a,stroke-width:1.4px;
  classDef s_systems__systems fill:#c7d6ff,stroke:#4338ca,color:#0f172a,stroke-width:1.4px;
  class CAP_CORP_04,CAP_FACILITY_02 s_capabilities__capabilities;
  class P_FINANCE_005,P_TECH_005 s_processes__processes;
  class SYS_IWMS s_systems__systems;
  classDef boundary1 fill:#f3f5fb,stroke:#8f9bb5,color:#3b4a6b;
  class grp_Capability,grp_Process,grp_System boundary1;
```

The same view as the app draws it, written beside the Mermaid by `terrane render`:

![Integrated workplace management system — Processes and Capabilities](../svg/system-processes--sys-iwms.svg)

**Hue is the entity type.**

| | Entity type |
|---|---|
| `#6d28d9` | capabilities |
| `#0369a1` | processes |
| `#4338ca` | systems |

5 entities, 4 relationships. Generated from the model; edit the model, not this file.
