# Card Servicing Service — Software Components

One system and the software components it is made of, each in a box for the team that owns it. A software component is a unit of code with a repository and an owner, usually brought in from a Backstage catalog. The system's box offers this diagram beside its architecture diagram.

```mermaid
%%{init: {'flowchart': {'curve': 'basis'}} }%%
flowchart LR
  %% Card Servicing Service — Software Components
  %% Generated from the model by `terrane render`. Do not edit by hand.

  subgraph grp_Digital_Servicing["Digital Servicing"]
    direction LR
    SWC_CARD_SERVICING_CLIENT["Card Servicing API Client"]
    SWC_CARD_SERVICING_SERVICE["Card Servicing Backend"]
    SYS_CARDSVC_API["Card Servicing Service<br/>[AKS · Card Servicing Cache]"]
  end

  SWC_CARD_SERVICING_CLIENT -->|"part of"| SYS_CARDSVC_API
  SWC_CARD_SERVICING_SERVICE -->|"part of"| SYS_CARDSVC_API

  classDef s_software_components__software_components fill:#dbeafe,stroke:#1d4ed8,color:#0f172a,stroke-width:1.4px;
  classDef s_systems__systems fill:#c7d6ff,stroke:#4338ca,color:#0f172a,stroke-width:1.4px;
  class SWC_CARD_SERVICING_CLIENT,SWC_CARD_SERVICING_SERVICE s_software_components__software_components;
  class SYS_CARDSVC_API s_systems__systems;
  classDef boundary1 fill:#f3f5fb,stroke:#8f9bb5,color:#3b4a6b;
  class grp_Digital_Servicing boundary1;
```

The same view as the app draws it, written beside the Mermaid by `terrane render`:

![Card Servicing Service — Software Components](../svg/system-software-components--sys-cardsvc-api.svg)

**Hue is the entity type.**

| | Entity type |
|---|---|
| `#1d4ed8` | software components |
| `#4338ca` | systems |

3 entities, 2 relationships. Generated from the model; edit the model, not this file.
