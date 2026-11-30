# Party — What Manages, Keeps and Uses It

One business object in full: the capabilities that manage it, the stores that hold it and the system that masters each, the systems that read or write those stores or use it directly, and the broader object it is a kind of. Where the business's word meets the data.

```mermaid
%%{init: {'flowchart': {'curve': 'basis'}} }%%
flowchart LR
  %% Party — What Manages, Keeps and Uses It
  %% Generated from the model by `terrane render`. Do not edit by hand.

  subgraph grp_Business_Object["Business Object"]
    direction LR
    BO_CUSTOMER["Customer"]
    BO_DEALER["Dealer"]
    BO_EMPLOYEE["Employee"]
    BO_MERCHANT["Merchant"]
    BO_PARTY["Party"]
    BO_PARTNER["Program Partner"]
    BO_PROSPECT["Prospect"]
    BO_SERVICING_CLIENT["Servicing Client"]
    BO_VENDOR["Vendor"]
  end

  subgraph grp_Capability["Capability"]
    direction LR
    CAP_DATA_10{{"Master Data Management"}}
  end

  subgraph grp_Data_Asset["Data Asset"]
    direction LR
    DA_PARTY_MASTER[("Party master record")]
  end

  subgraph grp_System["System"]
    direction LR
    SYS_MDM["Master data management hub"]
  end

  BO_CUSTOMER -->|"a kind of"| BO_PARTY
  BO_PROSPECT -->|"a kind of"| BO_PARTY
  BO_MERCHANT -->|"a kind of"| BO_PARTY
  BO_DEALER -->|"a kind of"| BO_PARTY
  BO_PARTNER -->|"a kind of"| BO_PARTY
  BO_SERVICING_CLIENT -->|"a kind of"| BO_PARTY
  BO_VENDOR -->|"a kind of"| BO_PARTY
  BO_EMPLOYEE -->|"a kind of"| BO_PARTY
  CAP_DATA_10 -->|"manages"| BO_PARTY
  DA_PARTY_MASTER -->|"holds"| BO_PARTY
  SYS_MDM -.->|"masters"| DA_PARTY_MASTER
  SYS_MDM -->|"ReadWrite"| DA_PARTY_MASTER

  classDef s_business_objects__confidential fill:#baefd7,stroke:#059669,color:#0f172a,stroke-width:1.9px;
  classDef s_business_objects__internal fill:#dafbea,stroke:#059669,color:#0f172a,stroke-width:1.1px;
  classDef s_business_objects__restricted fill:#8cd8bb,stroke:#059669,color:#0f172a,stroke-width:2.6px;
  classDef s_capabilities__default fill:#ddd6fe,stroke:#6d28d9,color:#0f172a,stroke-width:1.1px;
  classDef s_data_assets__restricted fill:#70c9a7,stroke:#047857,color:#0f172a,stroke-width:2.6px;
  classDef s_systems__default fill:#c7d6ff,stroke:#4338ca,color:#0f172a,stroke-width:1.1px;
  class BO_DEALER,BO_MERCHANT,BO_PARTNER,BO_PROSPECT,BO_SERVICING_CLIENT s_business_objects__confidential;
  class BO_VENDOR s_business_objects__internal;
  class BO_CUSTOMER,BO_EMPLOYEE,BO_PARTY s_business_objects__restricted;
  class CAP_DATA_10 s_capabilities__default;
  class DA_PARTY_MASTER s_data_assets__restricted;
  class SYS_MDM s_systems__default;
  classDef boundary1 fill:#f3f5fb,stroke:#8f9bb5,color:#3b4a6b;
  class grp_Business_Object,grp_Capability,grp_Data_Asset,grp_System boundary1;
```

The same view as the app draws it, written beside the Mermaid by `terrane render`:

![Party — What Manages, Keeps and Uses It](../svg/business-object-context--bo-party.svg)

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
| 1.1px | Internal |
| 1.1px | default |

12 entities, 12 relationships. Generated from the model; edit the model, not this file.
