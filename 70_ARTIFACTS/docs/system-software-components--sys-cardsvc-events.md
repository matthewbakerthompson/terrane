# Card Servicing Event Publisher — Software Components

One system and the software components it is made of, each in a box for the team that owns it. A software component is a unit of code with a repository and an owner, usually brought in from a Backstage catalog. The system's box offers this diagram beside its architecture diagram.

```mermaid
%%{init: {'flowchart': {'curve': 'basis'}} }%%
flowchart LR
  %% Card Servicing Event Publisher — Software Components
  %% Generated from the model by `terrane render`. Do not edit by hand.

  subgraph grp_Digital_Servicing["Digital Servicing"]
    direction LR
    SWC_CARD_SERVICING_EVENTS["Card Servicing Event<br/>Publisher"]
    SYS_CARDSVC_EVENTS["Card Servicing Event<br/>Publisher<br/>[Service Bus]"]
  end

  SWC_CARD_SERVICING_EVENTS -->|"part of"| SYS_CARDSVC_EVENTS

  classDef s_software_components__software_components fill:#dbeafe,stroke:#1d4ed8,color:#0f172a,stroke-width:1.4px;
  classDef s_systems__systems fill:#c7d6ff,stroke:#4338ca,color:#0f172a,stroke-width:1.4px;
  class SWC_CARD_SERVICING_EVENTS s_software_components__software_components;
  class SYS_CARDSVC_EVENTS s_systems__systems;
  classDef boundary1 fill:#f3f5fb,stroke:#8f9bb5,color:#3b4a6b;
  class grp_Digital_Servicing boundary1;
```

The same view as the app draws it, written beside the Mermaid by `terrane render`:

![Card Servicing Event Publisher — Software Components](../svg/system-software-components--sys-cardsvc-events.svg)

**Hue is the entity type.**

| | Entity type |
|---|---|
| `#1d4ed8` | software components |
| `#4338ca` | systems |

2 entities, 1 relationships. Generated from the model; edit the model, not this file.
