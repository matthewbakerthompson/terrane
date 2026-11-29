# Legal Matter — What Manages, Keeps and Uses It

One business object in full: the capabilities that manage it, the stores that hold it and the system that masters each, the systems that read or write those stores or use it directly, and the broader object it is a kind of. Where the business's word meets the data.

```mermaid
%%{init: {'flowchart': {'curve': 'basis'}} }%%
flowchart LR
  %% Legal Matter — What Manages, Keeps and Uses It
  %% Generated from the model by `terrane render`. Do not edit by hand.

  subgraph grp_Business_Object["Business Object"]
    direction LR
    BO_CASE["Case"]
    BO_LEGAL_MATTER["Legal Matter"]
  end

  subgraph grp_Capability["Capability"]
    direction LR
    CAP_LEGAL{{"Legal Matter Management"}}
  end

  subgraph grp_Data_Asset["Data Asset"]
    direction LR
    DA_LEGAL_MATTER[("Legal matter file")]
  end

  subgraph grp_System["System"]
    direction LR
    SYS_LEGAL_MATTER["Legal matter management<br/>[SaaS]"]
  end

  BO_LEGAL_MATTER -->|"a kind of"| BO_CASE
  CAP_LEGAL -->|"manages"| BO_LEGAL_MATTER
  DA_LEGAL_MATTER -->|"holds"| BO_LEGAL_MATTER
  SYS_LEGAL_MATTER -.->|"masters"| DA_LEGAL_MATTER
  SYS_LEGAL_MATTER -->|"ReadWrite"| DA_LEGAL_MATTER

  classDef s_business_objects__confidential fill:#ace8cf,stroke:#059669,color:#0f172a,stroke-width:1.9px;
  classDef s_business_objects__restricted fill:#8cd8bb,stroke:#059669,color:#0f172a,stroke-width:2.6px;
  classDef s_capabilities__default fill:#ddd6fe,stroke:#6d28d9,color:#0f172a,stroke-width:1.1px;
  classDef s_data_assets__restricted fill:#70c9a7,stroke:#047857,color:#0f172a,stroke-width:2.6px;
  classDef s_systems__default fill:#c7d6ff,stroke:#4338ca,color:#0f172a,stroke-width:1.1px;
  class BO_CASE s_business_objects__confidential;
  class BO_LEGAL_MATTER s_business_objects__restricted;
  class CAP_LEGAL s_capabilities__default;
  class DA_LEGAL_MATTER s_data_assets__restricted;
  class SYS_LEGAL_MATTER s_systems__default;
  classDef boundary1 fill:#f3f5fb,stroke:#8f9bb5,color:#3b4a6b;
  class grp_Business_Object,grp_Capability,grp_Data_Asset,grp_System boundary1;
```

The same view as the app draws it, written beside the Mermaid by `terrane render`:

![Legal Matter — What Manages, Keeps and Uses It](../svg/business-object-context--bo-legal-matter.svg)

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
| 1.9px | Confidential |
| 1.1px | default |

5 entities, 5 relationships. Generated from the model; edit the model, not this file.
