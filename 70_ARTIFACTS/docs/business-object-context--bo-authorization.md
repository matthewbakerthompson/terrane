# Authorization — What Manages, Keeps and Uses It

One business object in full: the capabilities that manage it, the stores that hold it and the system that masters each, the systems that read or write those stores or use it directly, and the broader object it is a kind of. Where the business's word meets the data.

```mermaid
%%{init: {'flowchart': {'curve': 'basis'}} }%%
flowchart LR
  %% Authorization — What Manages, Keeps and Uses It
  %% Generated from the model by `terrane render`. Do not edit by hand.

  subgraph grp_Business_Object["Business Object"]
    direction LR
    BO_AUTHORIZATION["Authorization"]
  end

  subgraph grp_Capability["Capability"]
    direction LR
    CAP_PAY_01{{"Authorization Processing"}}
  end

  subgraph grp_Data_Asset["Data Asset"]
    direction LR
    DA_AUTH_LOG[("Authorization log")]
  end

  subgraph grp_System["System"]
    direction LR
    SYS_AUTH_SWITCH["Authorization Switch"]
    SYS_FRAUD_DETECT["Transaction fraud<br/>detection"]
  end

  CAP_PAY_01 -->|"manages"| BO_AUTHORIZATION
  DA_AUTH_LOG -->|"holds"| BO_AUTHORIZATION
  SYS_AUTH_SWITCH -.->|"masters"| DA_AUTH_LOG
  SYS_AUTH_SWITCH -->|"ReadWrite"| DA_AUTH_LOG
  SYS_FRAUD_DETECT -->|"Read"| DA_AUTH_LOG

  classDef s_business_objects__restricted fill:#8cd8bb,stroke:#059669,color:#0f172a,stroke-width:2.6px;
  classDef s_capabilities__default fill:#ddd6fe,stroke:#6d28d9,color:#0f172a,stroke-width:1.1px;
  classDef s_data_assets__restricted fill:#70c9a7,stroke:#047857,color:#0f172a,stroke-width:2.6px;
  classDef s_systems__default fill:#c7d6ff,stroke:#4338ca,color:#0f172a,stroke-width:1.1px;
  class BO_AUTHORIZATION s_business_objects__restricted;
  class CAP_PAY_01 s_capabilities__default;
  class DA_AUTH_LOG s_data_assets__restricted;
  class SYS_AUTH_SWITCH,SYS_FRAUD_DETECT s_systems__default;
  classDef boundary1 fill:#f3f5fb,stroke:#8f9bb5,color:#3b4a6b;
  class grp_Business_Object,grp_Capability,grp_Data_Asset,grp_System boundary1;
```

The same view as the app draws it, written beside the Mermaid by `terrane render`:

![Authorization — What Manages, Keeps and Uses It](../svg/business-object-context--bo-authorization.svg)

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

5 entities, 5 relationships. Generated from the model; edit the model, not this file.
