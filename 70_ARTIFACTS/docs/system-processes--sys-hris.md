# Human resources information system — Processes and Capabilities

One system, every process that uses it and in what role, and the capabilities those processes support. This shows the business impact of changing the system. A long list against a low criticality rating is worth a second look.

```mermaid
%%{init: {'flowchart': {'curve': 'basis'}} }%%
flowchart LR
  %% Human resources information system — Processes and Capabilities
  %% Generated from the model by `terrane render`. Do not edit by hand.

  subgraph grp_Capability["Capability"]
    direction LR
    CAP_CORP_07{{"Compensation Management"}}
    CAP_CORP_02{{"Competency Management"}}
    CAP_CORP_05{{"Corporate Communications"}}
    CAP_CORP_01{{"Employee Lifecycle<br/>Management"}}
    CAP_FACILITY_01{{"Physical Security<br/>Management"}}
    CAP_RGOV_11{{"Policy Management"}}
    CAP_SEC_07{{"Security Awareness"}}
    CAP_TECH_07_02{{"Service Request Management"}}
    CAP_CORP_06{{"Workforce Planning"}}
  end

  subgraph grp_Process["Process"]
    direction LR
    P_COMPLIANCE_009[\"Assign and track required<br/>training"/]
    P_STRATEGY_003[\"Build the annual headcount<br/>and location plan"/]
    P_TECH_017[\"Fulfill a standard<br/>technology request"/]
    P_INFOSEC_006[\"Grant and revoke site<br/>badge access"/]
    P_STRATEGY_002[\"Prepare, approve and<br/>release corporate<br/>announcements"/]
    P_INFOSEC_005[\"Process employee hires,<br/>transfers and terminations"/]
    P_FINANCE_004[\"Run payroll and post it to<br/>the ledger"/]
    P_INFOSEC_014[\"Run phishing simulations<br/>and assign follow-up<br/>training"/]
    P_RISK_007[\"Run the annual policy<br/>review and attestation<br/>cycle"/]
  end

  subgraph grp_System["System"]
    direction LR
    SYS_HRIS["Human resources<br/>information system"]
  end

  P_COMPLIANCE_009 -->|"Supporting"| SYS_HRIS
  P_FINANCE_004 -->|"Primary"| SYS_HRIS
  P_INFOSEC_005 -->|"Primary"| SYS_HRIS
  P_INFOSEC_006 -->|"Supporting"| SYS_HRIS
  P_INFOSEC_014 -->|"Supporting"| SYS_HRIS
  P_RISK_007 -->|"Supporting"| SYS_HRIS
  P_STRATEGY_002 -->|"Supporting"| SYS_HRIS
  P_STRATEGY_003 -->|"Primary"| SYS_HRIS
  P_TECH_017 -->|"Supporting"| SYS_HRIS
  P_COMPLIANCE_009 -->|"supports"| CAP_CORP_02
  P_FINANCE_004 -->|"supports"| CAP_CORP_07
  P_INFOSEC_005 -->|"supports"| CAP_CORP_01
  P_INFOSEC_006 -->|"supports"| CAP_FACILITY_01
  P_INFOSEC_014 -->|"supports"| CAP_SEC_07
  P_RISK_007 -->|"supports"| CAP_RGOV_11
  P_STRATEGY_002 -->|"supports"| CAP_CORP_05
  P_STRATEGY_003 -->|"supports"| CAP_CORP_06
  P_TECH_017 -->|"supports"| CAP_TECH_07_02

  classDef s_capabilities__capabilities fill:#ddd6fe,stroke:#6d28d9,color:#0f172a,stroke-width:1.4px;
  classDef s_processes__processes fill:#bae6fd,stroke:#0369a1,color:#0f172a,stroke-width:1.4px;
  classDef s_systems__systems fill:#c7d6ff,stroke:#4338ca,color:#0f172a,stroke-width:1.4px;
  class CAP_CORP_01,CAP_CORP_02,CAP_CORP_05,CAP_CORP_06,CAP_CORP_07,CAP_FACILITY_01,CAP_RGOV_11,CAP_SEC_07,CAP_TECH_07_02 s_capabilities__capabilities;
  class P_COMPLIANCE_009,P_FINANCE_004,P_INFOSEC_005,P_INFOSEC_006,P_INFOSEC_014,P_RISK_007,P_STRATEGY_002,P_STRATEGY_003,P_TECH_017 s_processes__processes;
  class SYS_HRIS s_systems__systems;
  classDef boundary1 fill:#f3f5fb,stroke:#8f9bb5,color:#3b4a6b;
  class grp_Capability,grp_Process,grp_System boundary1;
```

The same view as the app draws it, written beside the Mermaid by `terrane render`:

![Human resources information system — Processes and Capabilities](../svg/system-processes--sys-hris.svg)

**Hue is the entity type.**

| | Entity type |
|---|---|
| `#6d28d9` | capabilities |
| `#0369a1` | processes |
| `#4338ca` | systems |

19 entities, 18 relationships. Generated from the model; edit the model, not this file.
