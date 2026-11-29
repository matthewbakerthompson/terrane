# Framework outlines

A framework's own structure, one file per framework and release: BIAN's
business areas, business domains and service domains, the CRI Profile's
functions, categories and subcategories, ITIL's practices. A capability is
placed in a framework by a path in the framework's own terms
(`relations/capability_references.yaml`); the outline is what that path is
read against.

A framework in `10_MODEL/frameworks/` names its outline in `outline`. Then:

- **`terrane validate` checks every placement** in a framework whose outline
  says `checked: true`, and warns of one the outline lacks
  (`framework.ref_unknown`), saying where a statement placed under the wrong
  function actually sits.
- **Coverage is counted against it**: how many of the outline's nodes at its
  `counted` level have a capability placed at or below them. The frameworks
  grid shows it under each column.
- **The framework's landscape is drawn from it**: every box in the
  framework's order, the empty ones dashed as gaps.
- **Map to a framework offers it**, the places the model uses first.

Two keys say how an outline is read. `numbered: true` says its identifiers
are a hierarchy of numbers, as APQC's are, so a placement below where the
outline stops is read as under the node its number falls in. `written` says
how a node at each level is written, `"{name} ({id})"` or `"{id} {name}"`.

An organization adds an outline of its own in its own `22_FRAMEWORKS/`, and
a newer release of one shipped here is a file with a new `outline_id`, so an
estate moves to it by changing one field, when it is ready.

## What is here, and why only this much

What may be shipped follows the business architecture repository's rule
(its method document BA-07, section 4): what is openly published is
reproduced as far as its terms allow, and what is proprietary is named and
nothing more.

| Outline | What it holds | Checked |
|---|---|---|
| `bian.yaml`, BIAN 14.0.0 | 5 business areas, 38 business domains and 341 service domains; for the 258 with a published API, what their API files give: a one-line description for 257, a control record for 239, behavior qualifiers and service operations for 242 | yes |
| `cri.yaml`, CRI Profile 2.0 | 7 functions, 26 categories, 110 subcategories and 291 diagnostic statements, by identifier, with NIST CSF 2.0's public-domain names; no CRI statement text | yes |
| `itil.yaml`, ITIL 4 | the 34 practices under their 3 groups, names only | no |
| `dmbok.yaml`, DAMA-DMBOK 2 | the 11 knowledge areas, names only | no |
| `apqc.yaml`, APQC PCF 7.4 | the 13 level-1 categories, names only | no |
| `cobit.yaml`, COBIT 2019 | the 40 objectives under their 5 domains, names only | no |

Checked means the list is the publisher's own, fetched whole, so a
placement it lacks is wrong. The names-only lists are typed from the
publishers' tables of contents, and a placement they lack is counted as
placed nowhere rather than called wrong.

**No outline, on purpose:**

- **ISO/IEC 27001** and **PCI DSS**: the requirement text is the standard
  itself, sold or licensed by its publisher. A capability follows them
  (`capability_aligns_to_framework`) and is not placed in them.
- **BIZBOK**: a body of practice for building a map, not a map. Its rules
  are checks (`capability.*` in AAC-02), not an outline.
- **TOGAF**: a method. This repository's entity types are drawn from its
  content metamodel; nothing is placed in it.
- **NIST CSF 2.0**: the CRI Profile carries its functions, categories and
  subcategories, and the card issuer places its security capabilities in
  the Profile, which is what a bank is examined against.

`THIRD_PARTY_NOTICES.md` credits each publisher.
