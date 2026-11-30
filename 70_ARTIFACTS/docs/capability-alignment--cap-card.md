# Card Management — Frameworks, Controls, Systems

One capability domain and what it answers to and what does it: its level-1 capabilities, the frameworks it follows and is placed in, the controls that govern it, and the systems that realize it. Links to its level-2 capabilities are on their own drawings; a domain with no framework or control shows none. Click any capability to continue from there.

```mermaid
%%{init: {'flowchart': {'curve': 'basis'}} }%%
flowchart LR
  %% Card Management — Frameworks, Controls, Systems
  %% Generated from the model by `terrane render`. Do not edit by hand.

  subgraph grp_Capability["Capability"]
    direction LR
    CAP_CARD{{"Card Management"}}
    CAP_ORIG_07{{"Card Production"}}
    CAP_PAY_07{{"Card Token Management"}}
    CAP_ORIG_08{{"Digital Wallet<br/>Provisioning"}}
  end

  subgraph grp_Framework["Framework"]
    direction LR
    FW_BIAN["BIAN"]
    FW_CRI["CRI Profile"]
    FW_PCI_DSS["PCI DSS"]
  end

  subgraph grp_System["System"]
    direction LR
    SYS_CARD_FULFILL["Card production and<br/>fulfillment<br/>[external]"]
    SYS_TOKEN["Tokenization and<br/>credential management"]
  end

  CAP_ORIG_07 -->|"part of"| CAP_CARD
  CAP_ORIG_08 -->|"part of"| CAP_CARD
  CAP_PAY_07 -->|"part of"| CAP_CARD
  CAP_CARD -->|"stance: Aligned to"| FW_BIAN
  CAP_CARD -->|"stance: Governed by"| FW_PCI_DSS
  CAP_ORIG_07 -->|"Issued Device<br/>Administration"| FW_BIAN
  CAP_ORIG_08 -->|"Issued Device<br/>Administration"| FW_BIAN
  CAP_PAY_07 -->|"Issued Device<br/>Administration"| FW_BIAN
  CAP_PAY_07 -->|"Data Security (PR.DS)"| FW_CRI
  SYS_CARD_FULFILL -->|"realizes"| CAP_ORIG_07
  SYS_TOKEN -->|"realizes"| CAP_ORIG_08
  SYS_TOKEN -->|"realizes"| CAP_PAY_07

  classDef s_capabilities__capabilities fill:#ddd6fe,stroke:#6d28d9,color:#0f172a,stroke-width:1.4px;
  classDef s_frameworks__frameworks fill:#d9f99d,stroke:#4d7c0f,color:#0f172a,stroke-width:1.4px;
  classDef s_systems__systems fill:#c7d6ff,stroke:#4338ca,color:#0f172a,stroke-width:1.4px;
  class CAP_CARD,CAP_ORIG_07,CAP_ORIG_08,CAP_PAY_07 s_capabilities__capabilities;
  class FW_BIAN,FW_CRI,FW_PCI_DSS s_frameworks__frameworks;
  class SYS_CARD_FULFILL,SYS_TOKEN s_systems__systems;
  classDef boundary1 fill:#f3f5fb,stroke:#8f9bb5,color:#3b4a6b;
  class grp_Capability,grp_Framework,grp_System boundary1;
```

The same view as the app draws it, written beside the Mermaid by `terrane render`:

![Card Management — Frameworks, Controls, Systems](../svg/capability-alignment--cap-card.svg)

**Hue is the entity type.**

| | Entity type |
|---|---|
| `#6d28d9` | capabilities |
| `#4d7c0f` | frameworks |
| `#4338ca` | systems |

9 entities, 12 relationships. Generated from the model; edit the model, not this file.
