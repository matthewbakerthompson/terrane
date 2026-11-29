# CRI Profile — Landscape

The capabilities placed in one framework, laid out in the framework's own terms: BIAN's business areas and domains, ITIL's groups of practices, the CRI Profile's functions, with what nothing is placed in shown as a gap. It is drawn for every framework something is placed in, an organization's own included; a capability placed twice is drawn at its first placement.

```mermaid
%%{init: {'flowchart': {'curve': 'basis'}} }%%
flowchart LR
  %% CRI Profile — Landscape
  %% Generated from the model by `terrane render`. Do not edit by hand.

  subgraph grp_Govern["Govern"]
    direction TB
    subgraph grp_Govern__Organizational_Context__GV_OC_["Organizational Context (GV.OC)"]
      direction TB
      CAP_DEP_05{{"Deposit Insurance<br/>Administration"}}
    end
    subgraph grp_Govern__Oversight__GV_OV_["Oversight (GV.OV)"]
      direction TB
    end
    subgraph grp_Govern__Policy__GV_PO_["Policy (GV.PO)"]
      direction TB
      CAP_SEC_05{{"Privacy Management"}}
    end
    subgraph grp_Govern__Risk_Management_Strategy__GV_RM_["Risk Management Strategy (GV.RM)"]
      direction TB
      CAP_SEC_06{{"Cyber Risk Management"}}
    end
    subgraph grp_Govern__Roles__Responsibilities__and_Authorities__GV_RR_["Roles, Responsibilities, and Authorities (GV.RR)"]
      direction TB
    end
    subgraph grp_Govern__Cybersecurity_Supply_Chain_Risk_Management__GV_SC_["Cybersecurity Supply Chain Risk Management (GV.SC)"]
      direction TB
    end
  end

  subgraph grp_Identify["Identify"]
    direction TB
    subgraph grp_Identify__Asset_Management__ID_AM_["Asset Management (ID.AM)"]
      direction TB
    end
    subgraph grp_Identify__Improvement__ID_IM_["Improvement (ID.IM)"]
      direction TB
      CAP_SEC_11{{"Security Assessment"}}
    end
    subgraph grp_Identify__Risk_Assessment__ID_RA_["Risk Assessment (ID.RA)"]
      direction TB
      CAP_SEC_03_01{{"Vulnerability<br/>Identification"}}
      CAP_SEC_03{{"Vulnerability Management"}}
    end
  end

  subgraph grp_Protect["Protect"]
    direction TB
    subgraph grp_Protect__Identity_Management__Authentication__and_Access_Control__PR_AA_["Identity Management, Authentication, and Access Control (PR…"]
      direction TB
      CAP_SEC_01{{"Access Management"}}
      CAP_FACILITY_01{{"Physical Security<br/>Management"}}
    end
    subgraph grp_Protect__Awareness_and_Training__PR_AT_["Awareness and Training (PR.AT)"]
      direction TB
      CAP_SEC_07{{"Security Awareness"}}
    end
    subgraph grp_Protect__Data_Security__PR_DS_["Data Security (PR.DS)"]
      direction TB
      CAP_PAY_07{{"Card Token Management"}}
      CAP_SEC_04_03{{"Cryptographic Key<br/>Management"}}
      CAP_SEC_04{{"Data Protection"}}
      CAP_SEC_04_01{{"Data-at-Rest Protection"}}
      CAP_SEC_04_02{{"Data-in-Transit Protection"}}
    end
    subgraph grp_Protect__Technology_Infrastructure_Resilience__PR_IR_["Technology Infrastructure Resilience (PR.IR)"]
      direction TB
      CAP_SEC_09{{"Network Security"}}
    end
    subgraph grp_Protect__Platform_Security__PR_PS_["Platform Security (PR.PS)"]
      direction TB
      CAP_SEC_03_02{{"Patch Management"}}
      CAP_SEC_08{{"Platform Security"}}
      CAP_TECH_01_02{{"Secure Development"}}
      CAP_TECH_01{{"Solution Delivery"}}
    end
  end

  subgraph grp_Detect["Detect"]
    direction TB
    subgraph grp_Detect__Adverse_Event_Analysis__DE_AE_["Adverse Event Analysis (DE.AE)"]
      direction TB
    end
    subgraph grp_Detect__Continuous_Monitoring__DE_CM_["Continuous Monitoring (DE.CM)"]
      direction TB
      CAP_SEC_02_01{{"Security Monitoring"}}
      CAP_SEC_02{{"Threat Management"}}
    end
  end

  subgraph grp_Respond["Respond"]
    direction TB
    subgraph grp_Respond__Incident_Analysis__RS_AN_["Incident Analysis (RS.AN)"]
      direction TB
    end
    subgraph grp_Respond__Incident_Response_Reporting_and_Communication__RS_CO_["Incident Response Reporting and Communication (RS.CO)"]
      direction TB
    end
    subgraph grp_Respond__Incident_Management__RS_MA_["Incident Management (RS.MA)"]
      direction TB
      CAP_SEC_02_02{{"Security Incident Response"}}
    end
    subgraph grp_Respond__Incident_Mitigation__RS_MI_["Incident Mitigation (RS.MI)"]
      direction TB
    end
  end

  subgraph grp_Recover["Recover"]
    direction TB
    subgraph grp_Recover__Incident_Recovery_Communication__RC_CO_["Incident Recovery Communication (RC.CO)"]
      direction TB
    end
    subgraph grp_Recover__Incident_Recovery_Plan_Execution__RC_RP_["Incident Recovery Plan Execution (RC.RP)"]
      direction TB
      CAP_SEC_10{{"Cyber Incident Recovery"}}
      CAP_TECH_05{{"Service Continuity<br/>Management"}}
    end
  end

  subgraph grp_Extend["Extend"]
    direction TB
    subgraph grp_Extend__EX_CN["EX.CN"]
      direction TB
      CAP_TPRM_02{{"Vendor Contract Management"}}
    end
    subgraph grp_Extend__EX_DD["EX.DD"]
      direction TB
      CAP_TPRM_01{{"Vendor Due Diligence"}}
    end
    subgraph grp_Extend__EX_MM["EX.MM"]
      direction TB
      CAP_TPRM_03_01{{"Ongoing Third-Party<br/>Monitoring"}}
      CAP_TPRM_03{{"Ongoing Vendor Risk<br/>Monitoring"}}
      CAP_TPRM_03_02{{"Third-Party Performance<br/>Review"}}
    end
    subgraph grp_Extend__EX_TR["EX.TR"]
      direction TB
      CAP_TPRM_04{{"Vendor Exit Planning"}}
    end
  end


  classDef s_capabilities__essential fill:#c9b7f7,stroke:#6d28d9,color:#0f172a,stroke-width:1.9px;
  class CAP_DEP_05,CAP_FACILITY_01,CAP_PAY_07,CAP_SEC_01,CAP_SEC_02,CAP_SEC_02_01,CAP_SEC_02_02,CAP_SEC_03,CAP_SEC_03_01,CAP_SEC_03_02,CAP_SEC_04,CAP_SEC_04_01,CAP_SEC_04_02,CAP_SEC_04_03,CAP_SEC_05,CAP_SEC_06,CAP_SEC_07,CAP_SEC_08,CAP_SEC_09,CAP_SEC_10,CAP_SEC_11,CAP_TECH_01,CAP_TECH_01_02,CAP_TECH_05,CAP_TPRM_01,CAP_TPRM_02,CAP_TPRM_03,CAP_TPRM_03_01,CAP_TPRM_03_02,CAP_TPRM_04 s_capabilities__essential;
  classDef boundary1 fill:#e7ebf6,stroke:#8f9bb5,color:#3b4a6b;
  class grp_Govern__Organizational_Context__GV_OC_,grp_Govern__Oversight__GV_OV_,grp_Govern__Policy__GV_PO_,grp_Govern__Risk_Management_Strategy__GV_RM_,grp_Govern__Roles__Responsibilities__and_Authorities__GV_RR_,grp_Govern__Cybersecurity_Supply_Chain_Risk_Management__GV_SC_,grp_Identify__Asset_Management__ID_AM_,grp_Identify__Improvement__ID_IM_,grp_Identify__Risk_Assessment__ID_RA_,grp_Protect__Identity_Management__Authentication__and_Access_Control__PR_AA_,grp_Protect__Awareness_and_Training__PR_AT_,grp_Protect__Data_Security__PR_DS_,grp_Protect__Technology_Infrastructure_Resilience__PR_IR_,grp_Protect__Platform_Security__PR_PS_,grp_Detect__Adverse_Event_Analysis__DE_AE_,grp_Detect__Continuous_Monitoring__DE_CM_,grp_Respond__Incident_Analysis__RS_AN_,grp_Respond__Incident_Response_Reporting_and_Communication__RS_CO_,grp_Respond__Incident_Management__RS_MA_,grp_Respond__Incident_Mitigation__RS_MI_,grp_Recover__Incident_Recovery_Communication__RC_CO_,grp_Recover__Incident_Recovery_Plan_Execution__RC_RP_,grp_Extend__EX_CN,grp_Extend__EX_DD,grp_Extend__EX_MM,grp_Extend__EX_TR boundary1;
  classDef boundary2 fill:#f3f5fb,stroke:#8f9bb5,color:#3b4a6b;
  class grp_Govern,grp_Identify,grp_Protect,grp_Detect,grp_Respond,grp_Recover,grp_Extend boundary2;
```

The same view as the app draws it, written beside the Mermaid by `terrane render`:

![CRI Profile — Landscape](../svg/framework-landscape--fw-cri.svg)

30 entities, 0 relationships. Generated from the model; edit the model, not this file.

> No edges connected the selected entities.
