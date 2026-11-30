# Identity verification — Processes and Capabilities

One system, every process that uses it grouped by its role, Primary or Supporting, and the capabilities those processes support: what changing the system would touch.

```mermaid
%%{init: {'flowchart': {'curve': 'basis'}} }%%
flowchart LR
  %% Identity verification — Processes and Capabilities
  %% Generated from the model by `terrane render`. Do not edit by hand.

  subgraph grp_Capability["Capability"]
    direction LR
    CAP_SERV_02{{"Account Maintenance"}}
    CAP_ORIG_02{{"Applicant Identity<br/>Verification"}}
    CAP_LEND_02_01{{"Dealer Application Intake"}}
    CAP_DEP_02{{"Deposit Account Opening"}}
    CAP_RGOV_07{{"Financial Crime Compliance"}}
    CAP_FRAUD_08{{"First-Party Fraud<br/>Management"}}
    CAP_LEND_02{{"Indirect Loan Origination"}}
    CAP_RGOV_07_01{{"Sanctions Screening"}}
    CAP_SERV_02_02{{"Servicemember Protections"}}
  end

  subgraph grp_Process["Process"]
    direction LR
    subgraph grp_Process__Primary["Primary"]
      direction LR
      P_ORIG_002[\"Verify applicant identity<br/>and satisfy CIP"/]
    end
    subgraph grp_Process__Supporting["Supporting"]
      direction LR
      P_SERVICING_012[\"Apply servicemember and<br/>military lending<br/>protections"/]
      P_FRAUD_008[\"Investigate synthetic<br/>identity"/]
      P_DEPOSITS_002[\"Open and fund direct<br/>deposit account"/]
      P_LENDING_003[\"Receive and validate<br/>dealer-submitted<br/>application"/]
      P_COMPLIANCE_003[\"Screen for sanctions and<br/>watchlists"/]
    end
  end

  subgraph grp_System["System"]
    direction LR
    SYS_KYC["Identity verification"]
  end

  P_ORIG_002 -->|"supports"| CAP_ORIG_02
  P_ORIG_002 -->|"supports"| CAP_RGOV_07
  P_COMPLIANCE_003 -->|"supports"| CAP_RGOV_07
  P_SERVICING_012 -->|"supports"| CAP_SERV_02
  P_LENDING_003 -->|"supports"| CAP_LEND_02_01
  P_DEPOSITS_002 -->|"supports"| CAP_DEP_02
  P_FRAUD_008 -->|"supports"| CAP_FRAUD_08
  P_COMPLIANCE_003 -->|"supports"| CAP_RGOV_07_01
  P_SERVICING_012 -->|"supports"| CAP_SERV_02_02
  P_LENDING_003 -->|"supports"| CAP_LEND_02

  classDef s_capabilities__capabilities fill:#ddd6fe,stroke:#6d28d9,color:#0f172a,stroke-width:1.4px;
  classDef s_processes__processes fill:#bae6fd,stroke:#0369a1,color:#0f172a,stroke-width:1.4px;
  classDef s_systems__systems fill:#c7d6ff,stroke:#4338ca,color:#0f172a,stroke-width:1.4px;
  class CAP_DEP_02,CAP_FRAUD_08,CAP_LEND_02,CAP_LEND_02_01,CAP_ORIG_02,CAP_RGOV_07,CAP_RGOV_07_01,CAP_SERV_02,CAP_SERV_02_02 s_capabilities__capabilities;
  class P_COMPLIANCE_003,P_DEPOSITS_002,P_FRAUD_008,P_LENDING_003,P_ORIG_002,P_SERVICING_012 s_processes__processes;
  class SYS_KYC s_systems__systems;
  classDef boundary1 fill:#e7ebf6,stroke:#8f9bb5,color:#3b4a6b;
  class grp_Process__Primary,grp_Process__Supporting boundary1;
  classDef boundary2 fill:#f3f5fb,stroke:#8f9bb5,color:#3b4a6b;
  class grp_Capability,grp_Process,grp_System boundary2;
```

The same view as the app draws it, written beside the Mermaid by `terrane render`:

![Identity verification — Processes and Capabilities](../svg/system-processes--sys-kyc.svg)

**Hue is the entity type.**

| | Entity type |
|---|---|
| `#6d28d9` | capabilities |
| `#0369a1` | processes |
| `#4338ca` | systems |

16 entities, 10 relationships. Generated from the model; edit the model, not this file.
