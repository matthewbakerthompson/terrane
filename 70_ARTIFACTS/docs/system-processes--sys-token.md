# Tokenization and credential management — Processes and Capabilities

One system, every process that uses it and in what role, and the capabilities those processes support. This shows the business impact of changing the system. A long list against a low criticality rating is worth a second look.

```mermaid
%%{init: {'flowchart': {'curve': 'basis'}} }%%
flowchart LR
  %% Tokenization and credential management — Processes and Capabilities
  %% Generated from the model by `terrane render`. Do not edit by hand.

  subgraph grp_Capability["Capability"]
    direction LR
    CAP_PAY_07{{"Card Token Management"}}
    CAP_SEC_04_03{{"Cryptographic Key<br/>Management"}}
    CAP_ORIG_08{{"Digital Wallet<br/>Provisioning"}}
  end

  subgraph grp_Process["Process"]
    direction LR
    P_PAYMENTS_004[\"Manage token and<br/>credential lifecycle"/]
    P_ORIG_008[\"Provision credential to<br/>digital wallet"/]
    P_INFOSEC_012[\"Rotate and retire<br/>cardholder data encryption<br/>keys"/]
  end

  subgraph grp_System["System"]
    direction LR
    SYS_TOKEN["Tokenization and<br/>credential management"]
  end

  P_ORIG_008 -->|"Primary"| SYS_TOKEN
  P_PAYMENTS_004 -->|"Primary"| SYS_TOKEN
  P_INFOSEC_012 -->|"Supporting"| SYS_TOKEN
  P_ORIG_008 -->|"supports"| CAP_ORIG_08
  P_ORIG_008 -->|"supports"| CAP_PAY_07
  P_PAYMENTS_004 -->|"supports"| CAP_PAY_07
  P_INFOSEC_012 -->|"supports"| CAP_SEC_04_03

  classDef s_capabilities__capabilities fill:#ddd6fe,stroke:#6d28d9,color:#0f172a,stroke-width:1.4px;
  classDef s_processes__processes fill:#bae6fd,stroke:#0369a1,color:#0f172a,stroke-width:1.4px;
  classDef s_systems__systems fill:#c7d6ff,stroke:#4338ca,color:#0f172a,stroke-width:1.4px;
  class CAP_ORIG_08,CAP_PAY_07,CAP_SEC_04_03 s_capabilities__capabilities;
  class P_INFOSEC_012,P_ORIG_008,P_PAYMENTS_004 s_processes__processes;
  class SYS_TOKEN s_systems__systems;
  classDef boundary1 fill:#f3f5fb,stroke:#8f9bb5,color:#3b4a6b;
  class grp_Capability,grp_Process,grp_System boundary1;
```

The same view as the app draws it, written beside the Mermaid by `terrane render`:

![Tokenization and credential management — Processes and Capabilities](../svg/system-processes--sys-token.svg)

**Hue is the entity type.**

| | Entity type |
|---|---|
| `#6d28d9` | capabilities |
| `#0369a1` | processes |
| `#4338ca` | systems |

7 entities, 7 relationships. Generated from the model; edit the model, not this file.
