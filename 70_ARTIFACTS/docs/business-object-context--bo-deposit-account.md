# Deposit Account — What Manages, Keeps and Uses It

One business object in full: the capabilities that manage it, the stores that hold it and the system that masters each, the systems that read or write those stores or use it directly, and the broader object it is a kind of. Where the business's word meets the data.

```mermaid
%%{init: {'flowchart': {'curve': 'basis'}} }%%
flowchart LR
  %% Deposit Account — What Manages, Keeps and Uses It
  %% Generated from the model by `terrane render`. Do not edit by hand.

  subgraph grp_Business_Object["Business Object"]
    direction LR
    BO_ACCOUNT["Account"]
    BO_DEPOSIT_ACCOUNT["Deposit Account"]
  end

  subgraph grp_Capability["Capability"]
    direction LR
    CAP_DEP{{"Deposit Management"}}
  end

  subgraph grp_Data_Asset["Data Asset"]
    direction LR
    DA_DEPOSIT_ACCOUNT[("Deposit account and CD<br/>record")]
  end

  subgraph grp_System["System"]
    direction LR
    SYS_BROKER_GW["Brokered deposit<br/>settlement gateway"]
    SYS_DEPOSIT["Deposit platform"]
    SYS_AML["Financial crimes platform"]
    SYS_KYC["Identity verification"]
    SYS_TREASURY["Treasury management"]
  end

  BO_DEPOSIT_ACCOUNT -->|"a kind of"| BO_ACCOUNT
  CAP_DEP -->|"manages"| BO_DEPOSIT_ACCOUNT
  DA_DEPOSIT_ACCOUNT -->|"holds"| BO_DEPOSIT_ACCOUNT
  DA_DEPOSIT_ACCOUNT -->|"holds"| BO_ACCOUNT
  SYS_DEPOSIT -.->|"masters"| DA_DEPOSIT_ACCOUNT
  SYS_DEPOSIT -->|"ReadWrite"| DA_DEPOSIT_ACCOUNT
  SYS_BROKER_GW -->|"Write"| DA_DEPOSIT_ACCOUNT
  SYS_TREASURY -->|"Read"| DA_DEPOSIT_ACCOUNT
  SYS_KYC -->|"Read"| DA_DEPOSIT_ACCOUNT
  SYS_AML -->|"Read"| DA_DEPOSIT_ACCOUNT

  classDef s_business_objects__restricted fill:#8cd8bb,stroke:#059669,color:#0f172a,stroke-width:2.6px;
  classDef s_capabilities__default fill:#ddd6fe,stroke:#6d28d9,color:#0f172a,stroke-width:1.1px;
  classDef s_data_assets__restricted fill:#70c9a7,stroke:#047857,color:#0f172a,stroke-width:2.6px;
  classDef s_systems__default fill:#c7d6ff,stroke:#4338ca,color:#0f172a,stroke-width:1.1px;
  class BO_ACCOUNT,BO_DEPOSIT_ACCOUNT s_business_objects__restricted;
  class CAP_DEP s_capabilities__default;
  class DA_DEPOSIT_ACCOUNT s_data_assets__restricted;
  class SYS_AML,SYS_BROKER_GW,SYS_DEPOSIT,SYS_KYC,SYS_TREASURY s_systems__default;
  classDef boundary1 fill:#f3f5fb,stroke:#8f9bb5,color:#3b4a6b;
  class grp_Business_Object,grp_Capability,grp_Data_Asset,grp_System boundary1;
```

The same view as the app draws it, written beside the Mermaid by `terrane render`:

![Deposit Account — What Manages, Keeps and Uses It](../svg/business-object-context--bo-deposit-account.svg)

**Hue is the entity type.**

| | Entity type |
|---|---|
| `#059669` | business objects |
| `#6d28d9` | capabilities |
| `#047857` | data assets |
| `#4338ca` | systems |

**classification** is drawn as border weight and tint, strongest first.

| Border | Value |
|---|---|
| 2.6px | Restricted |
| 1.1px | default |

9 entities, 10 relationships. Generated from the model; edit the model, not this file.
