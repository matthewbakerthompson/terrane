# Employee master record — Where It Lives and Who Uses It

One data asset in full: the system that masters it, the systems that read or write it, the processes that use it, the controls that govern it and the policies it is subject to. The page a privacy or audit question starts from.

```mermaid
%%{init: {'flowchart': {'curve': 'basis'}} }%%
flowchart LR
  %% Employee master record — Where It Lives and Who Uses It
  %% Generated from the model by `terrane render`. Do not edit by hand.

  subgraph grp_Data_Asset["Data Asset"]
    direction LR
    DA_EMPLOYEE_MASTER[("Employee master record")]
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

  SYS_HRIS -.->|"masters"| DA_EMPLOYEE_MASTER
  SYS_AWARENESS -->|"Read"| DA_EMPLOYEE_MASTER
  SYS_COMMS -->|"Read"| DA_EMPLOYEE_MASTER
  SYS_HRIS -->|"ReadWrite"| DA_EMPLOYEE_MASTER
  SYS_IAM -->|"Read"| DA_EMPLOYEE_MASTER
  SYS_IWMS -->|"Read"| DA_EMPLOYEE_MASTER
  SYS_LMS -->|"Read"| DA_EMPLOYEE_MASTER
  SYS_PACS -->|"Read"| DA_EMPLOYEE_MASTER

  classDef s_data_assets__restricted fill:#70c9a7,stroke:#047857,color:#0f172a,stroke-width:2.6px;
  classDef s_systems__default fill:#c7d6ff,stroke:#4338ca,color:#0f172a,stroke-width:1.1px;
  class DA_EMPLOYEE_MASTER s_data_assets__restricted;
  class SYS_AWARENESS,SYS_COMMS,SYS_HRIS,SYS_IAM,SYS_IWMS,SYS_LMS,SYS_PACS s_systems__default;
  classDef boundary1 fill:#f3f5fb,stroke:#8f9bb5,color:#3b4a6b;
  class grp_Data_Asset,grp_System boundary1;
```

The same view as the app draws it, written beside the Mermaid by `terrane render`:

![Employee master record — Where It Lives and Who Uses It](../svg/data-asset-context--da-employee-master.svg)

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

8 entities, 8 relationships. Generated from the model; edit the model, not this file.
