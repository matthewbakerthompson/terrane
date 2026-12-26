# Terrane

Enterprise architecture diagrams from a model. Every diagram is a query over
the model rather than a drawing of it: add a system, and it appears on every
view whose filter it matches. Terrane draws the diagrams in Python, opens the
model in an app in your browser, and carries the preset views (context,
landscape, product, deployment, network, governance, lifecycle, roadmap,
flows, capability maps and heat maps), a library of building blocks and parts
a product is composed from, the outlines of the frameworks a capability map
is read through, and the provider marks the pictures use. It runs on a bare
interpreter, with nothing else required.

## Install

```bash
pip install terrane
```

Python 3.10 or later. Three extras are optional: `terrane[mcp]` lets an
assistant use it, `terrane[png]` writes PNGs where no Chrome or Edge is on the
machine, and `terrane[yaml]` reads the model with PyYAML instead of the bundled
reader.

## A first drawing

```bash
terrane draw --example > sketch.yaml
terrane draw sketch.yaml
```

A sketch holds a small model and the views it wants; one SVG per view lands
beside it. `--png` adds PNGs and `--mermaid` the Mermaid source.
`terrane draw --views` lists the views a sketch may name, and
`terrane draw --library` the shapes, kits and parts a product can be built
from.

A diagram you already have reads as a sketch by its suffix: Mermaid
(flowcharts, C4 and sequence diagrams), Structurizr DSL, C4-PlantUML,
ArchiMate, draw.io, Visio, and a CSV or Excel inventory of systems.

```bash
terrane draw architecture.drawio
terrane draw inventory.xlsx --pack
```

## An estate of your own, and the app

An estate is a folder, usually a repository of its own, holding your model
and any views of your own. The shipped library and views are read from the
installed package, so nothing of Terrane's is copied into it.

```bash
terrane init my-estate
cd my-estate
terrane app
```

`terrane app` opens the estate at http://127.0.0.1:8020: every diagram, the
records as tables, the library, and the checks. Edits made there are written
back as YAML files that read as if a person wrote them. An empty estate's
first page says how to bring in an inventory, and `terrane init` names a
sample spreadsheet inside the package to try it with.

The sample estate, a card issuer, shows what a full estate draws.
`terrane init --sample` copies it out of the package into a folder of your
own, to open in the app and change; a first visit offers a two-minute tour.

```bash
terrane init --sample sample
cd sample
terrane app
```

It is also on [the demo](https://matthewbakerthompson.github.io/terrane/),
read-only and with nothing to install.

`terrane init` pins the Terrane releases the estate is checked with, so
everyone on it draws the same thing, and can name the organization's
governance repository. A colleague joins with `terrane connect <url>`, which
clones the estate and fetches the governance it pins; git signs in, and
Terrane holds no password or token.

## Capabilities, frameworks and the rest of the model

The model is more than boxes and lines, and the sample estate shows each of
these filled in:

- **A capability map on BIZBOK's rules.** A capability is named for the thing
  it manages and what is done to it ("Agreement Management"), never two things
  joined; `terrane validate` says where a map breaks the rules, and each
  top-level domain manages a business object of its own.
- **Frameworks as lenses on the map.** A capability is placed in BIAN, the CRI
  Profile, ITIL 4, DAMA-DMBOK, APQC or COBIT, whose outlines ship in the
  package (BIAN 14 and the CRI Profile 2.0 whole, so `terrane validate` flags
  a placement they lack). A framework's landscape shows what the map reaches
  and the gaps, and the capability map opens on BIAN, each capability saying
  its service domains under its name.
- **The company's own business domains.** `company_domain` on a capability is
  how the company itself groups it, the parent's when it names none, listed
  once in `model.yaml`; one map draws the company's view, with the map's
  domains inside it and BIAN still under each name.
- **Capability assessment.** Maturity rated by its owner on evidence, and heat
  maps of what the model can tell for itself: system coverage, process risk,
  duplication and investment.
- **ServiceNow and LeanIX.** `terrane export csdm` writes the estate as CSDM 5
  tables, the record's id as each row's correlation id; the drift report
  compares a CMDB export with the model for systems, capabilities, business
  objects and services; a LeanIX inventory comes in through a mapping.
- **Backstage, both ways.** `terrane backstage pull` brings its components,
  their teams and what they depend on into the model, showing the change
  first. `terrane export backstage --docs` puts each system's diagram on its
  page in Backstage, with no plugin. `terrane backstage check` keeps a
  service's own file and the model in agreement, in that service's pipeline.
  [The guide](https://github.com/matthewbakerthompson/terrane/blob/main/docs/BACKSTAGE.md).
- **The portfolio.** Lifecycles, fit, the TIME decision, and a clean-core
  check for an ERP estate moving to S/4HANA.

## Diagrams drawn by hand, from text, or by an assistant

Not every diagram starts from the model. In the app, New diagram asks what
you are drawing:

- **Cloud architecture.** Services with their logos, in accounts, networks
  and subnets. 5,362 AWS, Azure, Google Cloud and vendor marks ship, each a
  click to place.
- **Entity relationship, sequence, process (BPMN) and flow chart.** Tables
  with columns and keys; lifelines and numbered messages; events, tasks and
  gateways in lanes; steps and decisions.
- **UML class diagram.** Classes, interfaces, abstract classes and
  enumerations, each with its attributes and operations filled in as rows of
  a form (name, type, visibility, static, abstract) and a box that grows with
  them. A line is one of the six UML relationships (association,
  aggregation, composition, inheritance, realization, dependency) with its
  roles and multiplicities, and Mermaid's `classDiagram` text is read as it
  is.
- **From text.** A few typed lines (names, `>` between them, groups in
  braces, `[icon: aws-lambda]`) become any of those, laid out for you.
- **From this estate.** The systems, data and teams the model holds, with
  anything sketched beside them, and a sketch made a record when it is real.

A diagram has a status (Draft, Proposed, Approved, Retired) and goes out as
a picture, an editable slide or a draw.io page with the same shapes.

[Drawing a diagram](https://github.com/matthewbakerthompson/terrane/blob/main/docs/DIAGRAMS.md)
has each kind, with the text to write.

## Ask an assistant

`pip install "terrane[mcp]"` adds `terrane mcp`, which lets an assistant read
the model, answer what depends on what, and draw. It returns a diagram you can
go on editing, and it cannot change the model: a new record is a proposal for
its owner to approve.

- **Claude Code, Cursor and VS Code** start it on your machine:
  [how to connect one](https://github.com/matthewbakerthompson/terrane/blob/main/plugins/terrane/README.md).
- **Microsoft 365 Copilot** calls one in your own Azure, behind your Entra ID
  sign-in: [how to deploy it](https://github.com/matthewbakerthompson/terrane/blob/main/deploy/azure/README.md).

## Share it with a team

`terrane serve` runs one copy of the app for a few people, behind your own
sign-in. They install nothing. Each save is a commit in the person's name, and
a pull request takes the work to your main branch:
[how to run it](https://github.com/matthewbakerthompson/terrane/blob/main/docs/TEAM-SERVER.md).

## The commands

| Command | What it does |
|---|---|
| `terrane app` | open the estate in the browser |
| `terrane init` | start an estate |
| `terrane connect` | join an estate your team keeps |
| `terrane import` | bring in a CSV or Excel inventory |
| `terrane draw` | draw one file: a sketch, or a diagram a reader reads |
| `terrane adopt` | write a sketch, or what a reader read, into the estate as its own records |
| `terrane validate` | run the model's quality gates |
| `terrane render` | draw every view into `70_ARTIFACTS/` |
| `terrane pack` | the review pack: a PowerPoint slide per view |
| `terrane export` | the estate as ArchiMate, draw.io, C4-PlantUML, Excel, CSV, JSON, Backstage or ServiceNow's CSDM |
| `terrane backstage` | bring Backstage's components and owning teams into the model, or compare the two |
| `terrane mcp` | let an assistant read, draw and propose |
| `terrane copilot` | make the agent package Microsoft 365 Copilot installs |
| `terrane serve` | run the app for a team, behind a sign-in |
| `terrane cmdb` | compare the model with a ServiceNow export |
| `terrane diff` | what changed between two revisions, drawn |
| `terrane impact` | what breaks if a record changes, and what it needs |
| `terrane needs` | what each diagram needs from the records, and how many lack it |
| `terrane search` | the records a query finds, best first, and by which words |

[The command reference](https://github.com/matthewbakerthompson/terrane/blob/main/docs/COMMANDS.md) lists
every command and argument.

## From Python

The same door, for a notebook or a script:

```python
import terrane

pictures = terrane.diagrams({
    "systems": ["SYS-WEB", "SYS-API", "SYS-LEDGER"],
    "interfaces": [
        {"interface_id": "INT-1", "source_system_id": "SYS-WEB", "target_system_id": "SYS-API", "protocol": "HTTPS"},
        {"interface_id": "INT-2", "source_system_id": "SYS-API", "target_system_id": "SYS-LEDGER", "protocol": "MQ"},
    ],
    "views": ["application-landscape"],
})
pictures["application-landscape"]                  # shows itself in a notebook
pictures["application-landscape"].save("landscape.svg")   # or .png
pictures.notes                                     # what was filled in, what was not drawn
pictures.pack("deck.pptx", title="Payments")       # a slide per picture, a cover before them
pictures.pack("deck.pptx", editable=True)          # every diagram as shapes a reviewer can move, lines glued
pictures.drawio("sketch.drawio")                   # a draw.io file, a page per diagram, boxes where the engine put them
pictures.excel("sketch.xlsx")                      # what the sketch, the file read or the estate's pictures show, as a workbook
pictures                                           # a notebook shows every picture, by name
terrane.views()                                        # the shipped views, as records
terrane.presets()                                      # the shapes, kits, parts, landing zones and connection kinds, as data
terrane.presets("path/to/estate")                      # an estate's own library after the shipped one; terrane.views(root) its views
terrane.example("on-a-shape")                          # a sketch to start from; terrane.examples() names them
terrane.diagrams(terrane.on_shape("azure-digital-product", "Rewards Redemption",
                          answers={"account": "azure-cards-prod"}, modules=["async-worker"]))
terrane.diagrams(terrane.from_parts("AWS", "Merchant portal", parts=["web-app-baseline", "async-worker"]))
terrane.diagrams(terrane.part("mobile-channel"))           # one part with what it requires, the parts page's own picture
terrane.connect("SYS-A", "SYS-B", "API call")          # an interface as the connection kind proposes it, for a sketch or terrane.adopt
terrane.made_by(terrane.from_parts("AWS", "Portal", parts=["web-app-baseline"]))  # what the parts make, by id, before drawing
terrane.change("model.archimate", "path/to/repo")      # what it would add, drawn among the estate, faded
terrane.since("path/to/repo", "HEAD~5")                 # what changed since a commit, drawn: added, removed, changed, the rest faded
terrane.since("path/to/repo", "v1", view="application-landscape")   # the same marks on a view of the whole estate
terrane.adopt("model.archimate", "path/to/repo")       # what a reader read, into the estate
terrane.adopt("deck.xlsx", "path/to/repo", correct=True)  # the reviewer's workbook back in: differing cells, in place
terrane.export_archimate("path/to/repo", "estate.xml") # the estate for Archi
terrane.export_drawio("path/to/repo", "estate.drawio")  # every picture view as a draw.io page
terrane.export_plantuml("path/to/repo", "puml/")         # every picture view as C4-PlantUML, the reader takes it back
terrane.export_excel("path/to/repo", "estate.xlsx")      # the estate as one workbook, a sheet per type
pictures["application-landscape"].plantuml         # one picture as C4-PlantUML
```

`terrane.diagrams` takes a sketch as a dict, as YAML text or as a path; the
file of any reader above; or the folder of an estate and the views to draw.
The pictures carry their own faces, so they look the same wherever they are
opened.

## How the diagrams are drawn

A small diagram is laid out by ELK, the same build the app uses, run in a
Chrome or Edge found on the machine, so the picture matches the app's. With
no browser, it is laid out by dagre, and the sheet says so. A whole estate
renders with `terrane render`, and the review pack with `terrane pack`
(`--editable` puts each diagram on as shapes a reviewer can move, and needs
no browser).

## License

Free to use, change and share, at work or at home, for any purpose but one:
offering it, or something built from it, as a product or hosted service that
competes with Terrane, whether for a charge or not. The terms are the
PolyForm Shield License 1.0.0. The package also bundles Cytoscape, dagre and
elkjs, the Geist and Libre Franklin faces, and provider icons, each under
its own license; the texts travel inside the package, listed in
THIRD_PARTY_NOTICES.md.

## Links

- [The repository](https://github.com/matthewbakerthompson/terrane)
- [The demo](https://matthewbakerthompson.github.io/terrane/), the sample estate in the app, read-only
- [The guides](https://github.com/matthewbakerthompson/terrane/blob/main/docs/README.md): what to read for what you want to do
- [The method](https://github.com/matthewbakerthompson/terrane/tree/main/00_METHOD), chapter by chapter
- [The changelog](https://github.com/matthewbakerthompson/terrane/blob/main/CHANGELOG.md)
- [Issues](https://github.com/matthewbakerthompson/terrane/issues)
