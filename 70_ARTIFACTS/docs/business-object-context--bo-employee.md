# Employee — What Manages, Keeps and Uses It

One business object in full: the capabilities that manage it, the stores that hold it and the system that masters each, the systems that read or write those stores or use it directly, and the broader object it is a kind of. Where the business's word meets the data.

```mermaid
%%{init: {'flowchart': {'curve': 'basis'}} }%%
flowchart LR
  %% Employee — What Manages, Keeps and Uses It
  %% Generated from the model by `terrane render`. Do not edit by hand.

  subgraph grp_Business_Object["Business Object"]
    direction LR
    BO_EMPLOYEE["Employee"]
    BO_PARTY["Party"]
  end

  subgraph grp_Capability["Capability"]
    direction LR
    CAP_CORP{{"Workforce Management"}}
  end

  subgraph grp_Data_Asset["Data Asset"]
    direction LR
    DA_EMPLOYEE_MASTER[("Employee master record")]
    DA_TRAINING_RECORD[("Training and certification<br/>record")]
  end

  subgraph grp_System["System"]
    direction LR
    SYS_COMMS["Corporate communications<br/>publishing"]
    SYS_HRIS["Human resources<br/>information system"]
    SYS_IAM["Identity and access<br/>management"]
    SYS_IWMS["Integrated workplace<br/>management system"]
    SYS_LMS["Learning management system"]
    SYS_PACS["Physical access control<br/>system"]
    SYS_AWARENESS["Security awareness and<br/>phishing simulation"]
  end

  BO_EMPLOYEE -->|"a kind of"| BO_PARTY
  CAP_CORP -->|"manages"| BO_EMPLOYEE
  DA_EMPLOYEE_MASTER -->|"holds"| BO_EMPLOYEE
  DA_TRAINING_RECORD -->|"holds"| BO_EMPLOYEE
  SYS_HRIS -.->|"masters"| DA_EMPLOYEE_MASTER
  SYS_LMS -.->|"masters"| DA_TRAINING_RECORD
  SYS_AWARENESS -->|"Read"| DA_EMPLOYEE_MASTER
  SYS_COMMS -->|"Read"| DA_EMPLOYEE_MASTER
  SYS_HRIS -->|"ReadWrite"| DA_EMPLOYEE_MASTER
  SYS_IAM -->|"Read"| DA_EMPLOYEE_MASTER
  SYS_IWMS -->|"Read"| DA_EMPLOYEE_MASTER
  SYS_LMS -->|"Read"| DA_EMPLOYEE_MASTER
  SYS_PACS -->|"Read"| DA_EMPLOYEE_MASTER
  SYS_AWARENESS -->|"Write"| DA_TRAINING_RECORD
  SYS_LMS -->|"ReadWrite"| DA_TRAINING_RECORD

  classDef s_business_objects__restricted fill:#8cd8bb,stroke:#059669,color:#0f172a,stroke-width:2.6px;
  classDef s_capabilities__default fill:#ddd6fe,stroke:#6d28d9,color:#0f172a,stroke-width:1.1px;
  classDef s_data_assets__confidential fill:#95e5c2,stroke:#047857,color:#0f172a,stroke-width:1.9px;
  classDef s_data_assets__restricted fill:#70c9a7,stroke:#047857,color:#0f172a,stroke-width:2.6px;
  classDef s_systems__default fill:#c7d6ff,stroke:#4338ca,color:#0f172a,stroke-width:1.1px;
  class BO_EMPLOYEE,BO_PARTY s_business_objects__restricted;
  class CAP_CORP s_capabilities__default;
  class DA_TRAINING_RECORD s_data_assets__confidential;
  class DA_EMPLOYEE_MASTER s_data_assets__restricted;
  class SYS_AWARENESS,SYS_COMMS,SYS_HRIS,SYS_IAM,SYS_IWMS,SYS_LMS,SYS_PACS s_systems__default;
  classDef boundary1 fill:#f3f5fb,stroke:#8f9bb5,color:#3b4a6b;
  class grp_Business_Object,grp_Capability,grp_Data_Asset,grp_System boundary1;
```

The same view as the app draws it, written beside the Mermaid by `terrane render`:

![Employee — What Manages, Keeps and Uses It](../svg/business-object-context--bo-employee.svg)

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

12 entities, 15 relationships. Generated from the model; edit the model, not this file.
