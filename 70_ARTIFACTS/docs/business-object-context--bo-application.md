# Application — What Manages, Keeps and Uses It

One business object in full: the capabilities that manage it, the stores that hold it and the system that masters each, the systems that read or write those stores or use it directly, and the broader object it is a kind of. Where the business's word meets the data.

```mermaid
%%{init: {'flowchart': {'curve': 'basis'}} }%%
flowchart LR
  %% Application — What Manages, Keeps and Uses It
  %% Generated from the model by `terrane render`. Do not edit by hand.

  subgraph grp_Business_Object["Business Object"]
    direction LR
    BO_APPLICATION["Application"]
  end

  subgraph grp_Capability["Capability"]
    direction LR
    CAP_ORIG{{"Credit Application<br/>Management"}}
  end

  subgraph grp_Data_Asset["Data Asset"]
    direction LR
    DA_APPLICATION[("Credit application record")]
  end

  subgraph grp_System["System"]
    direction LR
    SYS_APPFRAUD["Application fraud<br/>screening"]
    SYS_CREDIT_DATA["Credit data and<br/>decisioning environment<br/>[Snowflake Data Cloud]"]
    SYS_DEALER_PORTAL["Dealer portal<br/>[SaaS]"]
    SYS_AML["Financial crimes platform"]
    SYS_KYC["Identity verification"]
    SYS_LOS["Indirect loan origination<br/>system"]
    SYS_ORIG_DECISION["Originations decision<br/>engine"]
  end

  CAP_ORIG -->|"manages"| BO_APPLICATION
  DA_APPLICATION -->|"holds"| BO_APPLICATION
  SYS_ORIG_DECISION -.->|"masters"| DA_APPLICATION
  SYS_ORIG_DECISION -->|"ReadWrite"| DA_APPLICATION
  SYS_APPFRAUD -->|"Read"| DA_APPLICATION
  SYS_KYC -->|"Read"| DA_APPLICATION
  SYS_CREDIT_DATA -->|"Read"| DA_APPLICATION
  SYS_AML -->|"Read"| DA_APPLICATION
  SYS_LOS -->|"ReadWrite"| DA_APPLICATION
  SYS_DEALER_PORTAL -->|"Write"| DA_APPLICATION

  classDef s_business_objects__restricted fill:#8cd8bb,stroke:#059669,color:#0f172a,stroke-width:2.6px;
  classDef s_capabilities__default fill:#ddd6fe,stroke:#6d28d9,color:#0f172a,stroke-width:1.1px;
  classDef s_data_assets__restricted fill:#70c9a7,stroke:#047857,color:#0f172a,stroke-width:2.6px;
  classDef s_systems__default fill:#c7d6ff,stroke:#4338ca,color:#0f172a,stroke-width:1.1px;
  class BO_APPLICATION s_business_objects__restricted;
  class CAP_ORIG s_capabilities__default;
  class DA_APPLICATION s_data_assets__restricted;
  class SYS_AML,SYS_APPFRAUD,SYS_CREDIT_DATA,SYS_DEALER_PORTAL,SYS_KYC,SYS_LOS,SYS_ORIG_DECISION s_systems__default;
  classDef boundary1 fill:#f3f5fb,stroke:#8f9bb5,color:#3b4a6b;
  class grp_Business_Object,grp_Capability,grp_Data_Asset,grp_System boundary1;
```

The same view as the app draws it, written beside the Mermaid by `terrane render`:

![Application — What Manages, Keeps and Uses It](../svg/business-object-context--bo-application.svg)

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

10 entities, 10 relationships. Generated from the model; edit the model, not this file.
