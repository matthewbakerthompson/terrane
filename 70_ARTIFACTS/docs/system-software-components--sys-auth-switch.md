# Authorization Switch — Software Components

One system and the software components it is made of, each in a box for the team that owns it. A software component is a unit of code with a repository and an owner, usually brought in from a Backstage catalog. Lines between them say what each depends on, here or in another system, and the interfaces it provides and consumes.

```mermaid
%%{init: {'flowchart': {'curve': 'basis'}} }%%
flowchart LR
  %% Authorization Switch — Software Components
  %% Generated from the model by `terrane render`. Do not edit by hand.

  subgraph grp_Authorization_Operations["Authorization Operations"]
    direction LR
    SWC_STAND_IN_AUTHORIZER["Stand-in Authorizer"]
  end

  subgraph grp_Payments_Operations["Payments Operations"]
    direction LR
    SYS_AUTH_SWITCH["Authorization Switch"]
  end

  subgraph grp_Scheme_Connectivity["Scheme Connectivity"]
    direction LR
    SWC_SCHEME_GATEWAY["Scheme Gateway"]
  end

  SWC_SCHEME_GATEWAY -->|"part of"| SYS_AUTH_SWITCH
  SWC_STAND_IN_AUTHORIZER -->|"part of"| SYS_AUTH_SWITCH
  SWC_STAND_IN_AUTHORIZER -->|"depends on"| SWC_SCHEME_GATEWAY

  classDef s_software_components__software_components fill:#dbeafe,stroke:#1d4ed8,color:#0f172a,stroke-width:1.4px;
  classDef s_systems__systems fill:#c7d6ff,stroke:#4338ca,color:#0f172a,stroke-width:1.4px;
  class SWC_SCHEME_GATEWAY,SWC_STAND_IN_AUTHORIZER s_software_components__software_components;
  class SYS_AUTH_SWITCH s_systems__systems;
  classDef boundary1 fill:#f3f5fb,stroke:#8f9bb5,color:#3b4a6b;
  class grp_Authorization_Operations,grp_Payments_Operations,grp_Scheme_Connectivity boundary1;
```

The same view as the app draws it, written beside the Mermaid by `terrane render`:

![Authorization Switch — Software Components](../svg/system-software-components--sys-auth-switch.svg)

**Hue is the entity type.**

| | Entity type |
|---|---|
| `#1d4ed8` | software components |
| `#4338ca` | systems |

3 entities, 3 relationships. Generated from the model; edit the model, not this file.
