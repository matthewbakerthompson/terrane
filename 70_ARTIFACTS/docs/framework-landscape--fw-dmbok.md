# DAMA-DMBOK — Landscape

The capabilities placed in one framework, laid out in the framework's own terms: BIAN's business areas and domains, ITIL's groups of practices, the CRI Profile's functions, with what nothing is placed in shown as a gap. It is drawn for every framework something is placed in, an organization's own included; a capability placed twice is drawn at its first placement.

```mermaid
%%{init: {'flowchart': {'curve': 'basis'}} }%%
flowchart LR
  %% DAMA-DMBOK — Landscape
  %% Generated from the model by `terrane render`. Do not edit by hand.

  subgraph grp_Data_Governance["Data Governance"]
    direction TB
    CAP_DATA_01{{"Data Governance"}}
  end

  subgraph grp_Data_Architecture["Data Architecture"]
    direction TB
    CAP_DATA_08{{"Data Architecture<br/>Management"}}
  end

  subgraph grp_Data_Modeling_and_Design["Data Modeling and Design"]
    direction TB
    CAP_DATA_09{{"Data Model Management"}}
  end

  subgraph grp_Data_Storage_and_Operations["Data Storage and Operations"]
    direction TB
    CAP_DATA_11{{"Database Management"}}
  end

  subgraph grp_Data_Security["Data Security"]
    direction TB
  end

  subgraph grp_Data_Integration_and_Interoperability["Data Integration and Interoperability"]
    direction TB
    CAP_TPS_03{{"Client Reporting"}}
    CAP_DATA_02{{"Data Integration"}}
  end

  subgraph grp_Document_and_Content_Management["Document and Content Management"]
    direction TB
    CAP_DATA_07{{"Records Management"}}
  end

  subgraph grp_Reference_and_Master_Data["Reference and Master Data"]
    direction TB
    CAP_DATA_10{{"Master Data Management"}}
  end

  subgraph grp_Data_Warehousing_and_Business_Intelligence["Data Warehousing and Business Intelligence"]
    direction TB
    CAP_DATA_04{{"Business Intelligence"}}
  end

  subgraph grp_Metadata_Management["Metadata Management"]
    direction TB
    CAP_DATA_05{{"Metadata Management"}}
  end

  subgraph grp_Data_Quality["Data Quality"]
    direction TB
    CAP_DATA_03{{"Data Quality Management"}}
  end


  classDef s_capabilities__commodity fill:#ddd6fe,stroke:#6d28d9,color:#0f172a,stroke-width:1.0px;
  classDef s_capabilities__differentiating fill:#b79bf1,stroke:#6d28d9,color:#0f172a,stroke-width:2.6px;
  classDef s_capabilities__essential fill:#c9b7f7,stroke:#6d28d9,color:#0f172a,stroke-width:1.9px;
  class CAP_DATA_08,CAP_DATA_09,CAP_DATA_10,CAP_DATA_11 s_capabilities__commodity;
  class CAP_DATA_04,CAP_TPS_03 s_capabilities__differentiating;
  class CAP_DATA_01,CAP_DATA_02,CAP_DATA_03,CAP_DATA_05,CAP_DATA_07 s_capabilities__essential;
  classDef boundary1 fill:#f3f5fb,stroke:#8f9bb5,color:#3b4a6b;
  class grp_Data_Governance,grp_Data_Architecture,grp_Data_Modeling_and_Design,grp_Data_Storage_and_Operations,grp_Data_Security,grp_Data_Integration_and_Interoperability,grp_Document_and_Content_Management,grp_Reference_and_Master_Data,grp_Data_Warehousing_and_Business_Intelligence,grp_Metadata_Management,grp_Data_Quality boundary1;
```

The same view as the app draws it, written beside the Mermaid by `terrane render`:

![DAMA-DMBOK — Landscape](../svg/framework-landscape--fw-dmbok.svg)

**strategic importance** is drawn as border weight and tint, strongest first.

| Border | Value |
|---|---|
| 2.6px | Differentiating |
| 1.9px | Essential |
| 1.0px | Commodity |

11 entities, 0 relationships. Generated from the model; edit the model, not this file.

> No edges connected the selected entities.
