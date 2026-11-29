# Customer privacy choice record — Where It Lives and Who Uses It

One data asset in full: the system that masters it, the systems that read or write it, the processes that use it, the controls that govern it and the policies it is subject to. The page a privacy or audit question starts from.

```mermaid
%%{init: {'flowchart': {'curve': 'basis'}} }%%
flowchart LR
  %% Customer privacy choice record — Where It Lives and Who Uses It
  %% Generated from the model by `terrane render`. Do not edit by hand.

  subgraph grp_Data_Asset["Data Asset"]
    direction LR
    DA_CUSTOMER_CONSENT[("Customer privacy choice<br/>record")]
  end

  subgraph grp_System["System"]
    direction LR
    SYS_MARKETING["Campaign management"]
    SYS_CRM["Dynamics 365 Customer<br/>Service<br/>[Microsoft]"]
  end

  SYS_CRM -.->|"masters"| DA_CUSTOMER_CONSENT
  SYS_CRM -->|"ReadWrite"| DA_CUSTOMER_CONSENT
  SYS_MARKETING -->|"Read"| DA_CUSTOMER_CONSENT

  classDef s_data_assets__restricted fill:#70c9a7,stroke:#047857,color:#0f172a,stroke-width:2.6px;
  classDef s_systems__default fill:#c7d6ff,stroke:#4338ca,color:#0f172a,stroke-width:1.1px;
  class DA_CUSTOMER_CONSENT s_data_assets__restricted;
  class SYS_CRM,SYS_MARKETING s_systems__default;
  classDef boundary1 fill:#f3f5fb,stroke:#8f9bb5,color:#3b4a6b;
  class grp_Data_Asset,grp_System boundary1;
```

The same view as the app draws it, written beside the Mermaid by `terrane render`:

![Customer privacy choice record — Where It Lives and Who Uses It](../svg/data-asset-context--da-customer-consent.svg)

**Hue is the entity type.**

| | Entity type |
|---|---|
| `#047857` | data assets |
| `#4338ca` | systems |

**classification** is drawn as border weight and tint, strongest first.

| Border | Value |
|---|---|
| 2.6px | Restricted |
| 1.1px | default |

3 entities, 3 relationships. Generated from the model; edit the model, not this file.
