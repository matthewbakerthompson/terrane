# Customer profile — Where It Lives and Who Uses It

One data asset in full: the system that masters it, the systems that read or write it, the processes that use it, the controls that govern it and the policies it is subject to. The page a privacy or audit question starts from.

```mermaid
%%{init: {'flowchart': {'curve': 'basis'}} }%%
flowchart LR
  %% Customer profile — Where It Lives and Who Uses It
  %% Generated from the model by `terrane render`. Do not edit by hand.

  subgraph grp_Control["Control"]
    direction LR
    CTL_PRIV_REQ[["Consumer privacy request<br/>fulfillment"]]
  end

  subgraph grp_Data_Asset["Data Asset"]
    direction LR
    DA_CUSTOMER_PROFILE[("Customer profile")]
  end

  subgraph grp_Policy["Policy"]
    direction LR
    POL_PRIVACY[/"Consumer Privacy & Data<br/>Handling Policy"\]
  end

  subgraph grp_Process["Process"]
    direction LR
    P_SERVICING_001[\"Assess interest, fees, and<br/>minimum payment"/]
    P_SERVICING_015[\"Close account and settle<br/>final balance"/]
    P_TPS_002[\"Convert client portfolio"/]
    P_STMT_GEN_001[\"Cut cycle and generate<br/>statement"/]
    P_FRAUD_001[\"Detect and action<br/>transaction fraud alert"/]
    P_ORIG_006[\"Establish account and<br/>issue credentials"/]
    P_PRIVACY_001[\"Fulfill consumer privacy<br/>request"/]
    P_PAYMENTS_002[\"Ingest clearing file and<br/>post transactions"/]
    P_DISPUTE_001[\"Process cardholder dispute<br/>claim"/]
    P_SERVICING_013[\"Process product change or<br/>upgrade"/]
    P_SERVICING_016[\"Refund credit balance and<br/>report unclaimed property"/]
    P_SERVICING_014[\"Retain account at closure<br/>request"/]
    P_COMPLIANCE_008[\"Screen transactions and<br/>parties against sanctions<br/>in line"/]
  end

  subgraph grp_System["System"]
    direction LR
    SYS_CONTACT["Contact center platform"]
    SYS_CUST360_PIPELINE["Customer 360 Pipeline<br/>[Snowflake Data Cloud +1]"]
    SYS_CRM["Dynamics 365 Customer<br/>Service<br/>[Microsoft]"]
    SYS_MDM["Master data management hub"]
  end

  SYS_CRM -.->|"masters"| DA_CUSTOMER_PROFILE
  SYS_MDM -->|"Read"| DA_CUSTOMER_PROFILE
  SYS_CONTACT -->|"Read"| DA_CUSTOMER_PROFILE
  SYS_CRM -->|"ReadWrite"| DA_CUSTOMER_PROFILE
  SYS_CUST360_PIPELINE -->|"Read"| DA_CUSTOMER_PROFILE
  P_DISPUTE_001 -->|"Reads"| DA_CUSTOMER_PROFILE
  P_ORIG_006 -->|"Writes"| DA_CUSTOMER_PROFILE
  P_PRIVACY_001 -->|"Both"| DA_CUSTOMER_PROFILE
  P_PAYMENTS_002 -->|"Reads"| DA_CUSTOMER_PROFILE
  P_SERVICING_001 -->|"Reads"| DA_CUSTOMER_PROFILE
  P_STMT_GEN_001 -->|"Reads"| DA_CUSTOMER_PROFILE
  P_FRAUD_001 -->|"Both"| DA_CUSTOMER_PROFILE
  P_TPS_002 -->|"Writes"| DA_CUSTOMER_PROFILE
  P_SERVICING_013 -->|"Read"| DA_CUSTOMER_PROFILE
  P_SERVICING_014 -->|"Read"| DA_CUSTOMER_PROFILE
  P_SERVICING_015 -->|"Write"| DA_CUSTOMER_PROFILE
  P_SERVICING_016 -->|"Read"| DA_CUSTOMER_PROFILE
  P_COMPLIANCE_008 -->|"Read"| DA_CUSTOMER_PROFILE
  DA_CUSTOMER_PROFILE -->|"governed by"| CTL_PRIV_REQ
  DA_CUSTOMER_PROFILE -->|"subject to"| POL_PRIVACY

  classDef s_controls__default fill:#fca5a5,stroke:#b91c1c,color:#0f172a,stroke-width:1.1px;
  classDef s_data_assets__restricted fill:#70c9a7,stroke:#047857,color:#0f172a,stroke-width:2.6px;
  classDef s_policies__default fill:#fecaca,stroke:#dc2626,color:#0f172a,stroke-width:1.1px;
  classDef s_processes__default fill:#bae6fd,stroke:#0369a1,color:#0f172a,stroke-width:1.1px;
  classDef s_systems__default fill:#c7d6ff,stroke:#4338ca,color:#0f172a,stroke-width:1.1px;
  class CTL_PRIV_REQ s_controls__default;
  class DA_CUSTOMER_PROFILE s_data_assets__restricted;
  class POL_PRIVACY s_policies__default;
  class P_COMPLIANCE_008,P_DISPUTE_001,P_FRAUD_001,P_ORIG_006,P_PAYMENTS_002,P_PRIVACY_001,P_SERVICING_001,P_SERVICING_013,P_SERVICING_014,P_SERVICING_015,P_SERVICING_016,P_STMT_GEN_001,P_TPS_002 s_processes__default;
  class SYS_CONTACT,SYS_CRM,SYS_CUST360_PIPELINE,SYS_MDM s_systems__default;
  classDef boundary1 fill:#f3f5fb,stroke:#8f9bb5,color:#3b4a6b;
  class grp_Control,grp_Data_Asset,grp_Policy,grp_Process,grp_System boundary1;
```

The same view as the app draws it, written beside the Mermaid by `terrane render`:

![Customer profile — Where It Lives and Who Uses It](../svg/data-asset-context--da-customer-profile.svg)

**Hue is the entity type.**

| | Entity type |
|---|---|
| `#b91c1c` | controls |
| `#047857` | data assets |
| `#dc2626` | policies |
| `#0369a1` | processes |
| `#4338ca` | systems |

**classification** is drawn as border weight and tint, strongest first.

| Border | Value |
|---|---|
| 2.6px | Restricted |
| 1.1px | default |

20 entities, 20 relationships. Generated from the model; edit the model, not this file.
