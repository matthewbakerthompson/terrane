# ITIL 4 — Landscape

The capabilities placed in one framework, laid out in the framework's own terms: BIAN's business areas and domains, ITIL's groups of practices, the CRI Profile's functions, with what nothing is placed in shown as a gap. It is drawn for every framework something is placed in, an organization's own included; a capability placed twice is drawn at its first placement.

```mermaid
%%{init: {'flowchart': {'curve': 'basis'}} }%%
flowchart LR
  %% ITIL 4 — Landscape
  %% Generated from the model by `terrane render`. Do not edit by hand.

  subgraph grp_General_management["General management"]
    direction TB
    subgraph grp_General_management__Architecture_Management["Architecture Management"]
      direction TB
      CAP_STRAT_04{{"Enterprise Architecture<br/>Management"}}
    end
    subgraph grp_General_management__Continual_Improvement["Continual Improvement"]
      direction TB
    end
    subgraph grp_General_management__Information_Security_Management["Information Security Management"]
      direction TB
    end
    subgraph grp_General_management__Knowledge_Management["Knowledge Management"]
      direction TB
    end
    subgraph grp_General_management__Measurement_and_Reporting["Measurement and Reporting"]
      direction TB
    end
    subgraph grp_General_management__Organizational_Change_Management["Organizational Change Management"]
      direction TB
    end
    subgraph grp_General_management__Portfolio_Management["Portfolio Management"]
      direction TB
    end
    subgraph grp_General_management__Project_Management["Project Management"]
      direction TB
    end
    subgraph grp_General_management__Relationship_Management["Relationship Management"]
      direction TB
    end
    subgraph grp_General_management__Risk_Management["Risk Management"]
      direction TB
    end
    subgraph grp_General_management__Service_Financial_Management["Service Financial Management"]
      direction TB
      CAP_TECH_14{{"Technology Financial<br/>Management"}}
    end
    subgraph grp_General_management__Strategy_Management["Strategy Management"]
      direction TB
    end
    subgraph grp_General_management__Supplier_Management["Supplier Management"]
      direction TB
    end
    subgraph grp_General_management__Workforce_and_Talent_Management["Workforce and Talent Management"]
      direction TB
    end
  end

  subgraph grp_Service_management["Service management"]
    direction TB
    subgraph grp_Service_management__Availability_Management["Availability Management"]
      direction TB
      CAP_TECH_11{{"Availability Management"}}
    end
    subgraph grp_Service_management__Business_Analysis["Business Analysis"]
      direction TB
    end
    subgraph grp_Service_management__Capacity_and_Performance_Management["Capacity and Performance Management"]
      direction TB
      CAP_TECH_02_02{{"Capacity Management"}}
      CAP_TECH_02{{"Infrastructure Management"}}
    end
    subgraph grp_Service_management__Change_Enablement["Change Enablement"]
      direction TB
      CAP_TECH_04_01{{"Change Enablement"}}
      CAP_TPS_06{{"Client-Directed Change<br/>Management"}}
      CAP_TECH_04{{"Technology Change<br/>Management"}}
    end
    subgraph grp_Service_management__Incident_Management["Incident Management"]
      direction TB
      CAP_TECH_03_02{{"Incident Management"}}
      CAP_TECH_03{{"Technology Service Support"}}
    end
    subgraph grp_Service_management__IT_Asset_Management["IT Asset Management"]
      direction TB
      CAP_TECH_07_01{{"IT Asset Management"}}
      CAP_TECH_07{{"Workplace Technology<br/>Management"}}
    end
    subgraph grp_Service_management__Monitoring_and_Event_Management["Monitoring and Event Management"]
      direction TB
      CAP_TECH_10{{"Technology Event<br/>Management"}}
    end
    subgraph grp_Service_management__Problem_Management["Problem Management"]
      direction TB
      CAP_TECH_03_03{{"Problem Management"}}
    end
    subgraph grp_Service_management__Release_Management["Release Management"]
      direction TB
      CAP_TECH_04_02{{"Release Management"}}
    end
    subgraph grp_Service_management__Service_Catalog_Management["Service Catalog Management"]
      direction TB
      CAP_TECH_13{{"Service Catalog Management"}}
    end
    subgraph grp_Service_management__Service_Configuration_Management["Service Configuration Management"]
      direction TB
      CAP_TECH_09{{"Service Configuration<br/>Management"}}
    end
    subgraph grp_Service_management__Service_Continuity_Management["Service Continuity Management"]
      direction TB
      CAP_TECH_05{{"Service Continuity<br/>Management"}}
    end
    subgraph grp_Service_management__Service_Design["Service Design"]
      direction TB
    end
    subgraph grp_Service_management__Service_Desk["Service Desk"]
      direction TB
      CAP_TECH_03_01{{"Service Desk"}}
    end
    subgraph grp_Service_management__Service_Level_Management["Service Level Management"]
      direction TB
      CAP_TECH_12{{"Technology Service Level<br/>Management"}}
    end
    subgraph grp_Service_management__Service_Request_Management["Service Request Management"]
      direction TB
      CAP_TECH_07_02{{"Service Request Management"}}
    end
    subgraph grp_Service_management__Service_Validation_and_Testing["Service Validation and Testing"]
      direction TB
      CAP_TECH_08{{"Quality Engineering"}}
    end
  end

  subgraph grp_Technical_management["Technical management"]
    direction TB
    subgraph grp_Technical_management__Deployment_Management["Deployment Management"]
      direction TB
      CAP_TECH_04_03{{"Deployment Management"}}
    end
    subgraph grp_Technical_management__Infrastructure_and_Platform_Management["Infrastructure and Platform Management"]
      direction TB
      CAP_TECH_06{{"Enterprise Integration<br/>Management"}}
      CAP_TECH_02_01{{"Platform Management"}}
    end
    subgraph grp_Technical_management__Software_Development_and_Management["Software Development and Management"]
      direction TB
      CAP_TECH_01_01{{"Software Development"}}
      CAP_TECH_01{{"Solution Delivery"}}
    end
  end


  classDef s_capabilities__commodity fill:#ddd6fe,stroke:#6d28d9,color:#0f172a,stroke-width:1.0px;
  classDef s_capabilities__differentiating fill:#b79bf1,stroke:#6d28d9,color:#0f172a,stroke-width:2.6px;
  classDef s_capabilities__essential fill:#c9b7f7,stroke:#6d28d9,color:#0f172a,stroke-width:1.9px;
  class CAP_TECH_07,CAP_TECH_07_01,CAP_TECH_07_02,CAP_TECH_09,CAP_TECH_10,CAP_TECH_11,CAP_TECH_12,CAP_TECH_13,CAP_TECH_14 s_capabilities__commodity;
  class CAP_TPS_06 s_capabilities__differentiating;
  class CAP_STRAT_04,CAP_TECH_01,CAP_TECH_01_01,CAP_TECH_02,CAP_TECH_02_01,CAP_TECH_02_02,CAP_TECH_03,CAP_TECH_03_01,CAP_TECH_03_02,CAP_TECH_03_03,CAP_TECH_04,CAP_TECH_04_01,CAP_TECH_04_02,CAP_TECH_04_03,CAP_TECH_05,CAP_TECH_06,CAP_TECH_08 s_capabilities__essential;
  classDef boundary1 fill:#e7ebf6,stroke:#8f9bb5,color:#3b4a6b;
  class grp_General_management__Architecture_Management,grp_General_management__Continual_Improvement,grp_General_management__Information_Security_Management,grp_General_management__Knowledge_Management,grp_General_management__Measurement_and_Reporting,grp_General_management__Organizational_Change_Management,grp_General_management__Portfolio_Management,grp_General_management__Project_Management,grp_General_management__Relationship_Management,grp_General_management__Risk_Management,grp_General_management__Service_Financial_Management,grp_General_management__Strategy_Management,grp_General_management__Supplier_Management,grp_General_management__Workforce_and_Talent_Management,grp_Service_management__Availability_Management,grp_Service_management__Business_Analysis,grp_Service_management__Capacity_and_Performance_Management,grp_Service_management__Change_Enablement,grp_Service_management__Incident_Management,grp_Service_management__IT_Asset_Management,grp_Service_management__Monitoring_and_Event_Management,grp_Service_management__Problem_Management,grp_Service_management__Release_Management,grp_Service_management__Service_Catalog_Management,grp_Service_management__Service_Configuration_Management,grp_Service_management__Service_Continuity_Management,grp_Service_management__Service_Design,grp_Service_management__Service_Desk,grp_Service_management__Service_Level_Management,grp_Service_management__Service_Request_Management,grp_Service_management__Service_Validation_and_Testing,grp_Technical_management__Deployment_Management,grp_Technical_management__Infrastructure_and_Platform_Management,grp_Technical_management__Software_Development_and_Management boundary1;
  classDef boundary2 fill:#f3f5fb,stroke:#8f9bb5,color:#3b4a6b;
  class grp_General_management,grp_Service_management,grp_Technical_management boundary2;
```

The same view as the app draws it, written beside the Mermaid by `terrane render`:

![ITIL 4 — Landscape](../svg/framework-landscape--fw-itil.svg)

**strategic importance** is drawn as border weight and tint, strongest first.

| Border | Value |
|---|---|
| 2.6px | Differentiating |
| 1.9px | Essential |
| 1.0px | Commodity |

27 entities, 0 relationships. Generated from the model; edit the model, not this file.

> No edges connected the selected entities.
