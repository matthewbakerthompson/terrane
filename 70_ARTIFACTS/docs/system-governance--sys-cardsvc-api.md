# Card Servicing Service — Governance

One system and everything that governs it: the controls it enforces, the policies it is subject to, and the controls that apply through the capabilities it realizes. A control reached only through a capability means either the system enforces it and nobody recorded that, or it is enforced somewhere else.

```mermaid
%%{init: {'flowchart': {'curve': 'basis'}} }%%
flowchart LR
  %% Card Servicing Service — Governance
  %% Generated from the model by `terrane render`. Do not edit by hand.

  subgraph grp_Capability["Capability"]
    direction LR
    CAP_SERV_10{{"Account Product Change"}}
  end

  subgraph grp_Control["Control"]
    direction LR
    CTL_NOTICE_CONTENT[["Notice content and<br/>delivery evidence"]]
  end

  subgraph grp_Policy["Policy"]
    direction LR
    POL_ERROR_RES[/"Error Resolution & Billing<br/>Dispute Policy"\]
  end

  subgraph grp_System["System"]
    direction LR
    SYS_CARDSVC_API["Card Servicing Service<br/>[AKS · Card Servicing Cache]"]
  end

  SYS_CARDSVC_API -->|"realizes"| CAP_SERV_10
  CAP_SERV_10 -->|"governed by"| CTL_NOTICE_CONTENT
  CTL_NOTICE_CONTENT -->|"gives effect to"| POL_ERROR_RES

  classDef s_capabilities__capabilities fill:#ddd6fe,stroke:#6d28d9,color:#0f172a,stroke-width:1.4px;
  classDef s_controls__controls fill:#fca5a5,stroke:#b91c1c,color:#0f172a,stroke-width:1.4px;
  classDef s_policies__policies fill:#fecaca,stroke:#dc2626,color:#0f172a,stroke-width:1.4px;
  classDef s_systems__systems fill:#c7d6ff,stroke:#4338ca,color:#0f172a,stroke-width:1.4px;
  class CAP_SERV_10 s_capabilities__capabilities;
  class CTL_NOTICE_CONTENT s_controls__controls;
  class POL_ERROR_RES s_policies__policies;
  class SYS_CARDSVC_API s_systems__systems;
  classDef boundary1 fill:#f3f5fb,stroke:#8f9bb5,color:#3b4a6b;
  class grp_Capability,grp_Control,grp_Policy,grp_System boundary1;
```

The same view as the app draws it, written beside the Mermaid by `terrane render`:

![Card Servicing Service — Governance](../svg/system-governance--sys-cardsvc-api.svg)

**Hue is the entity type.**

| | Entity type |
|---|---|
| `#6d28d9` | capabilities |
| `#b91c1c` | controls |
| `#dc2626` | policies |
| `#4338ca` | systems |

4 entities, 3 relationships. Generated from the model; edit the model, not this file.
