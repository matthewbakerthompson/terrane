# APQC Process Classification Framework — Landscape

The capabilities placed in one framework, laid out in the framework's own terms: BIAN's business areas and domains, ITIL's groups of practices, the CRI Profile's functions, with what nothing is placed in shown as a gap. It is drawn for every framework something is placed in, an organization's own included; a capability placed twice is drawn at its first placement.

```mermaid
%%{init: {'flowchart': {'curve': 'basis'}} }%%
flowchart LR
  %% APQC Process Classification Framework — Landscape
  %% Generated from the model by `terrane render`. Do not edit by hand.

  subgraph grp_1_0_Develop_Vision_and_Strategy["1.0 Develop Vision and Strategy"]
    direction TB
    CAP_STRAT_03{{"Business Performance<br/>Management"}}
    CAP_STRAT_05{{"Portfolio Transaction<br/>Management"}}
  end

  subgraph grp_2_0_Develop_and_Manage_Products_and_Services["2.0 Develop and Manage Products and Services"]
    direction TB
  end

  subgraph grp_3_0_Market_and_Sell_Products_and_Services["3.0 Market and Sell Products and Services"]
    direction TB
  end

  subgraph grp_4_0_Manage_Supply_Chain_for_Physical_Products["4.0 Manage Supply Chain for Physical Products"]
    direction TB
  end

  subgraph grp_5_0_Deliver_Services["5.0 Deliver Services"]
    direction TB
  end

  subgraph grp_6_0_Manage_Customer_Service["6.0 Manage Customer Service"]
    direction TB
  end

  subgraph grp_7_0_Develop_and_Manage_Human_Capital["7.0 Develop and Manage Human Capital"]
    direction TB
    CAP_CORP_07{{"Compensation Management"}}
    CAP_CORP_02{{"Competency Management"}}
    CAP_CORP_01{{"Employee Lifecycle<br/>Management"}}
    CAP_CORP_06{{"Workforce Planning"}}
  end

  subgraph grp_8_0_Manage_Information_Technology__IT_["8.0 Manage Information Technology (IT)"]
    direction TB
  end

  subgraph grp_9_0_Manage_Financial_Resources["9.0 Manage Financial Resources"]
    direction TB
    CAP_FIN_05{{"Accounts Payable<br/>Management"}}
    CAP_PART_05_02{{"Partner Revenue Share<br/>Settlement"}}
  end

  subgraph grp_10_0_Acquire__Construct__and_Manage_Assets["10.0 Acquire, Construct, and Manage Assets"]
    direction TB
    CAP_CORP_04{{"Facility Operations"}}
    CAP_FACILITY_02{{"Real Estate Management"}}
  end

  subgraph grp_11_0_Manage_Enterprise_Risk__Compliance__Remediation__and_Resiliency["11.0 Manage Enterprise Risk, Compliance, Remediation, and R…"]
    direction TB
  end

  subgraph grp_12_0_Manage_External_Relationships["12.0 Manage External Relationships"]
    direction TB
    CAP_PART_04{{"Client Service Level<br/>Management"}}
    CAP_PART_05{{"Co-Brand Partner<br/>Management"}}
    CAP_CORP_05{{"Corporate Communications"}}
    CAP_CORP_03{{"Legal Counsel"}}
    CAP_LEGAL_01{{"Litigation Management"}}
    CAP_PART_03{{"Servicing Client<br/>Contracting"}}
  end

  subgraph grp_13_0_Develop_and_Manage_Business_Capabilities["13.0 Develop and Manage Business Capabilities"]
    direction TB
    CAP_STRAT_04{{"Enterprise Architecture<br/>Management"}}
  end


  classDef s_capabilities__commodity fill:#ddd6fe,stroke:#6d28d9,color:#0f172a,stroke-width:1.0px;
  classDef s_capabilities__differentiating fill:#b79bf1,stroke:#6d28d9,color:#0f172a,stroke-width:2.6px;
  classDef s_capabilities__essential fill:#c9b7f7,stroke:#6d28d9,color:#0f172a,stroke-width:1.9px;
  class CAP_CORP_01,CAP_CORP_04,CAP_CORP_05,CAP_FIN_05 s_capabilities__commodity;
  class CAP_PART_03,CAP_PART_04,CAP_STRAT_05 s_capabilities__differentiating;
  class CAP_CORP_02,CAP_CORP_03,CAP_CORP_06,CAP_CORP_07,CAP_FACILITY_02,CAP_LEGAL_01,CAP_PART_05,CAP_PART_05_02,CAP_STRAT_03,CAP_STRAT_04 s_capabilities__essential;
  classDef boundary1 fill:#f3f5fb,stroke:#8f9bb5,color:#3b4a6b;
  class grp_1_0_Develop_Vision_and_Strategy,grp_2_0_Develop_and_Manage_Products_and_Services,grp_3_0_Market_and_Sell_Products_and_Services,grp_4_0_Manage_Supply_Chain_for_Physical_Products,grp_5_0_Deliver_Services,grp_6_0_Manage_Customer_Service,grp_7_0_Develop_and_Manage_Human_Capital,grp_8_0_Manage_Information_Technology__IT_,grp_9_0_Manage_Financial_Resources,grp_10_0_Acquire__Construct__and_Manage_Assets,grp_11_0_Manage_Enterprise_Risk__Compliance__Remediation__and_Resiliency,grp_12_0_Manage_External_Relationships,grp_13_0_Develop_and_Manage_Business_Capabilities boundary1;
```

The same view as the app draws it, written beside the Mermaid by `terrane render`:

![APQC Process Classification Framework — Landscape](../svg/framework-landscape--fw-apqc.svg)

**strategic importance** is drawn as border weight and tint, strongest first.

| Border | Value |
|---|---|
| 2.6px | Differentiating |
| 1.9px | Essential |
| 1.0px | Commodity |

17 entities, 0 relationships. Generated from the model; edit the model, not this file.

> No edges connected the selected entities.
