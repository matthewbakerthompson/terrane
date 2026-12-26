# Card Servicing Service — Software Components

One system and the software components it is made of, each in a box for the team that owns it. A software component is a unit of code with a repository and an owner, usually brought in from a Backstage catalog. Lines between them say what each depends on, here or in another system, and the interfaces it provides and consumes.

```mermaid
%%{init: {'flowchart': {'curve': 'basis'}} }%%
flowchart LR
  %% Card Servicing Service — Software Components
  %% Generated from the model by `terrane render`. Do not edit by hand.

  subgraph grp_Customer_Servicing["Customer Servicing"]
    direction LR
    SYS_STATEMENTS["Statement Generation"]
    SWC_STATEMENT_RENDERER["Statement Renderer"]
  end

  subgraph grp_Digital_Servicing["Digital Servicing"]
    direction LR
    OI_CARDSVC_API("Card Servicing API<br/>[HTTPS]")
    SWC_CARD_SERVICING_CLIENT["Card Servicing API Client"]
    SWC_CARD_SERVICING_SERVICE["Card Servicing Backend"]
    SWC_CARD_SERVICING_EVENTS["Card Servicing Event<br/>Publisher"]
    SYS_CARDSVC_EVENTS["Card Servicing Event<br/>Publisher<br/>[Service Bus]"]
    SYS_CARDSVC_API["Card Servicing Service<br/>[AKS · Card Servicing Cache]"]
    SYS_CARDSVC_WEB["Card Servicing Web<br/>[AKS]"]
    SWC_CARD_SERVICING_WEB["Card Servicing Web App"]
  end

  SWC_CARD_SERVICING_CLIENT -->|"part of"| SYS_CARDSVC_API
  SWC_CARD_SERVICING_EVENTS -->|"part of"| SYS_CARDSVC_EVENTS
  SWC_CARD_SERVICING_SERVICE -->|"part of"| SYS_CARDSVC_API
  SWC_CARD_SERVICING_WEB -->|"part of"| SYS_CARDSVC_WEB
  SWC_STATEMENT_RENDERER -->|"part of"| SYS_STATEMENTS
  SWC_CARD_SERVICING_SERVICE -->|"depends on"| SWC_CARD_SERVICING_EVENTS
  SWC_CARD_SERVICING_WEB -->|"depends on"| SWC_CARD_SERVICING_SERVICE
  SWC_STATEMENT_RENDERER -->|"depends on"| SWC_CARD_SERVICING_SERVICE
  SWC_CARD_SERVICING_CLIENT -->|"Consumes"| OI_CARDSVC_API
  SWC_CARD_SERVICING_SERVICE -->|"Provides"| OI_CARDSVC_API
  SWC_CARD_SERVICING_WEB -->|"Consumes"| OI_CARDSVC_API
  SWC_STATEMENT_RENDERER -->|"Consumes"| OI_CARDSVC_API
  OI_CARDSVC_API --- SYS_CARDSVC_API

  classDef s_offered_interfaces__offered_interfaces fill:#e6ecff,stroke:#6366f1,color:#0f172a,stroke-width:1.4px;
  classDef s_software_components__software_components fill:#dbeafe,stroke:#1d4ed8,color:#0f172a,stroke-width:1.4px;
  classDef s_systems__systems fill:#c7d6ff,stroke:#4338ca,color:#0f172a,stroke-width:1.4px;
  class OI_CARDSVC_API s_offered_interfaces__offered_interfaces;
  class SWC_CARD_SERVICING_CLIENT,SWC_CARD_SERVICING_EVENTS,SWC_CARD_SERVICING_SERVICE,SWC_CARD_SERVICING_WEB,SWC_STATEMENT_RENDERER s_software_components__software_components;
  class SYS_CARDSVC_API,SYS_CARDSVC_EVENTS,SYS_CARDSVC_WEB,SYS_STATEMENTS s_systems__systems;
  classDef boundary1 fill:#f3f5fb,stroke:#8f9bb5,color:#3b4a6b;
  class grp_Customer_Servicing,grp_Digital_Servicing boundary1;
```

The same view as the app draws it, written beside the Mermaid by `terrane render`:

![Card Servicing Service — Software Components](../svg/system-software-components--sys-cardsvc-api.svg)

**Hue is the entity type.**

| | Entity type |
|---|---|
| `#6366f1` | offered interfaces |
| `#1d4ed8` | software components |
| `#4338ca` | systems |

10 entities, 13 relationships. Generated from the model; edit the model, not this file.
