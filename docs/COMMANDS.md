# Commands

Everything Terrane does from a terminal, generated from the command line
itself; `terrane --help` and `terrane <command> --help` say the same. Each
command works on the estate in the current folder, or the one `--root`
names (in a clone of this repository, the sample estate). `terrane app`
opens the same estate in the browser.

| Option | What it is |
|---|---|
| `--root ROOT` | the estate to work on (default: the current folder; in a clone of the repository, the sample estate) |
| `--version` | print the version and stop |

## terrane validate

Run the model quality gates.

| Argument | What it is |
|---|---|
| `--strict` | treat warnings as failures |
| `--errors-only` | suppress warnings |

## terrane render

Generate diagrams from the views.

| Argument | What it is |
|---|---|
| `--view VIEW` | render only this view id |
| `--format FORMAT` | all writes everything under 70_ARTIFACTS; one format writes that format alone, the docs, the library pages and the index untouched; one of: all, mermaid, structurizr, svg |
| `--png` | also rasterize each SVG into png/, through a Chrome or Edge on the machine or resvg-py where it is installed |
| `--out OUT` | output directory (default 70_ARTIFACTS) |

## terrane export

Export the model to another format.

| Argument | What it is |
|---|---|
| `target` | one of: csv, backstage, json, archimate, drawio, plantuml, excel, csdm |
| `--out OUT` | output directory |
| `--docs` | with backstage: also write a TechDocs site, a page per product and system with its diagram and connections, which the exported entities point at |

## terrane cmdb

ServiceNow CMDB reconciliation.

### terrane cmdb drift

Compare the model to a CI export.

| Argument | What it is |
|---|---|
| `--export EXPORT` | path to a CI CSV export, one per table; repeatable |
| `--field-sot FIELD_SOT` | path to field_sot.yaml |
| `--out OUT` | output directory |

## terrane backstage

Backstage catalog reconciliation.

### terrane backstage drift

Compare a Backstage catalog with the model, read-only.

| Argument | What it is |
|---|---|
| `--catalog FILE` | a saved catalog: one JSON or YAML document holding a list of entities, or an object with items (a catalog-info.yaml of several documents is not one) |
| `--url BASE` | the Backstage backend's address to read the catalog from; a token, if needed, goes in the environment variable BACKSTAGE_TOKEN |
| `--field-sot PATH` | path to field_sot.yaml (default 60_SOURCES/backstage/field_sot.yaml) |
| `--out DIR` | output directory (default 70_ARTIFACTS/backstage; required for any catalog but the estate's own sample, whose report lives there) |

### terrane backstage pull

Bring Backstage's software components, and the teams that own them, into the model.

| Argument | What it is |
|---|---|
| `--catalog FILE` | a saved catalog: one JSON or YAML document holding a list of entities, or an object with items |
| `--url BASE` | the Backstage backend's address to read the catalog from; a token, if needed, goes in the environment variable BACKSTAGE_TOKEN |
| `--field-sot PATH` | path to field_sot.yaml (default 60_SOURCES/backstage/field_sot.yaml) |
| `--dry-run` | say what the pull would write, and write nothing |
| `--picture PATH` | draw the change against the estate to PATH (an SVG) before anything is written |
| `--confirm-retire` | retire more than a fifth of the software components the model holds: the catalog read is whole, not a slice of it |

### terrane backstage check

Hold a service's own catalog-info.yaml against the model, in that service's pipeline.

| Argument | What it is |
|---|---|
| `FILE` | a catalog-info.yaml; repeatable |

## terrane connect

Clone an estate's repository and fetch the governance it pins; in a clone, the governance alone.

| Argument | What it is |
|---|---|
| `[url]` | the estate's repository, as git clones it (default: the clone you are in) |
| `--into FOLDER` | where to clone it (default: a folder named as git names it) |

## terrane init

Start an estate in a repository of its own, read with the installed terrane.

| Argument | What it is |
|---|---|
| `[folder]` | where to start it (default: the current folder) |
| `--name NAME` | the estate's name (default: the folder's) |
| `--governance URL` | the organization's governance repository |
| `--governance-ref REF` | the revision of it the estate is checked against |
| `--requires RANGE` | the terrane versions the estate is checked with (default: this minor release) |
| `--sample` | copy the sample estate, a card issuer, out of the package into the folder, to open in the app and change |

## terrane app

Open the app on an estate: its diagrams, its records and the library, in the browser, edited in place.

| Argument | What it is |
|---|---|
| `--port PORT` | the port it listens on (default: 8020) |
| `--host HOST` | the address it listens on (default: this machine only; the app has no sign-in) |
| `--allow-host NAME` | another host name the app answers on (repeatable); any other Host is refused |
| `--pinned` | serve only this estate: no opening, starting or joining another, no folder read by name, no save into the shared library, and no git, so no history, log or changes between revisions |
| `--user-header NAME` | the header a sign-in proxy puts the person's name in; /api requests without it are refused. Needs --pinned |
| `--no-browser` | start it without opening a browser |

## terrane serve

Run the app for a team behind a sign-in proxy, on a clone of its repository: each save is a commit in the person's name, pushed to one working branch for review.

| Argument | What it is |
|---|---|
| `--repository URL` | the estate's repository, as git clones it; an address with a password or token in it is refused, and git's own credential helper signs in (TERRANE_REPOSITORY; required) |
| `--base BRANCH` | the branch the team's work is reviewed into (TERRANE_BASE; default: main) |
| `--working BRANCH` | the branch the saves are pushed to (TERRANE_WORKING; default: terrane/working) |
| `--user-header NAME` | the header the sign-in proxy puts the person's name in (TERRANE_USER_HEADER; required) |
| `--allow-host NAME` | a host name the app is reached by (repeatable; TERRANE_ALLOW_HOST, comma-separated) |
| `--host HOST` | the address it listens on (TERRANE_HOST; default: 0.0.0.0, every address) |
| `--port PORT` | the port it listens on (TERRANE_PORT; default: 8020) |
| `--into FOLDER` | where to clone the repository, a folder that is empty or not there yet (TERRANE_INTO; default: a new temporary folder) |

## terrane new

Scaffold a new model entry.

| Argument | What it is |
|---|---|
| `entity_type` | one of: actors, architecture_change_requests, business_objects, capabilities, controls, data_assets, flows, frameworks, interfaces, offered_interfaces, org_units, policies, processes, products, roadmaps, software_components, systems, tech_services, value_stream_stages, value_streams, work_packages |
| `id` | the identifier, e.g. SYS-CARDS-WEB |
| `--archetype ARCHETYPE` | build this instance from an archetype |
| `--set SET` | field=value, repeatable |
| `--force` | overwrite an existing file |

## terrane import

Import an existing inventory.

### terrane import csv

Import metamodel v2 CSVs, or an inventory through --map.

| Argument | What it is |
|---|---|
| `--from SOURCE` | directory of CSVs |
| `--overwrite` | replace records already in the model |
| `--only ONLY` | import only this entity type, repeatable |
| `--map MAP` | a mapping from the inventory's columns, values and codes to the model's (AAC-15) |

## terrane diff

What changed in the architecture between two revisions.

| Argument | What it is |
|---|---|
| `since` | a git revision, e.g. HEAD~5 or a tag |
| `[until]` | a later revision (default: the working tree) |
| `--out OUT` | write the Markdown here instead of printing it |
| `--picture PATH` | draw the change: what was added in full, what was removed dashed in red, what changed with a heavy border or a heavy line, what was retired in red and marked so, and what is there unchanged one hop away, faded; an SVG, or a PNG by its suffix; the page is printed only with --out |
| `--view VIEW_ID` | with --picture: put the marks on this view of the whole estate (application-landscape, system-context) instead of the change-scoped drawing |
| `--date DATE` | with --picture: the date on the sheet; none by default |
| `--excel PATH` | write the change as a workbook: what was added, removed and changed field by field, the relation rows, the views, the shapes and the parts, a sheet each |

## terrane needs

What each diagram needs from the records, and how many lack it.

| Argument | What it is |
|---|---|
| `[view]` | one view; every view when left out |
| `--subject SUBJECT` | the system, product or other subject a subject view is drawn for |
| `--types` | what each record with no component_type probably is, by the library's words; writes nothing |

## terrane search

The records a query finds, best first, and by which words.

| Argument | What it is |
|---|---|
| `query` | words of a name, an id, a description or a tag |
| `--type TYPE` | only records of this type; one of: actors, architecture_change_requests, business_objects, capabilities, controls, data_assets, flows, frameworks, interfaces, offered_interfaces, org_units, policies, processes, products, roadmaps, software_components, systems, tech_services, value_stream_stages, value_streams, work_packages |
| `--limit LIMIT` | how many to list (default 10; 0 for all) |

## terrane impact

What is affected if this changes.

| Argument | What it is |
|---|---|
| `id` | entity id, e.g. SYS-CORE-LEDGER |
| `--depth DEPTH` | how many hops out (default 3) |
| `--only ONLY` | report only this entity type, repeatable |

## terrane schema

Regenerate the JSON Schemas.

| Argument | What it is |
|---|---|
| `--out OUT` | output directory (default 40_SCHEMAS) |

## terrane stats

What the model currently holds.

## terrane clear

Take the sample estate out, keeping the library and the views.

| Argument | What it is |
|---|---|
| `--yes` | do it; without this it only says what it would do |
| `--keep TYPE` | entity types to leave in place, or `relations` |

## terrane draw

Draw one file: a sketch, or a diagram a reader reads, no repository.

| Argument | What it is |
|---|---|
| `[file]` | the sketch, a YAML file (see --example), or an ArchiMate, Structurizr, C4-PlantUML, draw.io, Visio, spreadsheet, Mermaid or Markdown file, read by its suffix |
| `--out OUT` | where the pictures go; beside the file by default |
| `--png` | a PNG beside each SVG, through a Chrome or Edge on the machine or resvg-py where installed |
| `--mermaid` | the Mermaid beside each SVG as well |
| `--pack DECK` | the pictures as a deck too, a slide each with a cover before them: at DECK, or <file>.pptx beside the pictures |
| `--date DATE` | a date for the title block and the timeline's current quarter |
| `--example NAME` | print an example sketch to start from: payments (the default), on-a-shape, from-parts |
| `--views` | list the shipped views a sketch may name |
| `--library` | list the shipped shapes, kits and parts a sketch may put a product on |
| `--drawio` | write a draw.io file beside the pictures as well, a page per diagram, each box where the engine put it, the styles the reader takes back to their types |
| `--excel` | write what the file said as an Excel workbook beside the pictures, a sheet per type of record and the relations, nothing filled in to draw it: a Visio drawing in, an inventory out |
| `--plantuml` | write a C4-PlantUML file beside each diagram as well, the macros the reader takes back |
| `--editable` | with --pack: every diagram goes on its slide as shapes a reviewer can move, glued by its connectors, rather than as a picture; no browser needed for those |
| `--from-mermaid` | the file is a Mermaid flowchart, C4 diagram or sequence diagram, or a Markdown file holding them: read it as a sketch, write the sketch beside it, draw that |
| `--from-structurizr` | the file is a Structurizr DSL workspace: read it as a sketch, write the sketch beside it, draw that |
| `--from-archimate` | the file is an ArchiMate model, as Archi saves it (.archimate) or in the Open Group's exchange format (.xml): read it as a sketch, its views as views, write the sketch beside it, draw that |
| `--from-plantuml` | the file is a C4-PlantUML diagram: read it as a sketch the way a Mermaid C4 diagram is read, write the sketch beside it, draw that |
| `--from-drawio` | the file is a draw.io diagram (.drawio, compressed or not): a box per thing by its shape, an arrow per connection, a container per domain, a page per view; read it as a sketch, write the sketch beside it, draw that |
| `--from-inventory` | the file is a spreadsheet of systems (.csv, .tsv or an Excel .xlsx, its inventory sheet found by its headers): a row per thing, read by its headers, the type and the connections off the columns; read it as a sketch, write the sketch beside it, draw that |
| `--from-visio` | the file is a Visio drawing (.vsdx): a shape per thing by the master it was dragged from, a connector per connection, a container per domain, a page per view; read it as a sketch, write the sketch beside it, draw that |
| `--sketch SKETCH` | with --from-mermaid, --from-structurizr, --from-archimate, --from-plantuml, --from-drawio, --from-inventory or --from-visio, where the sketch is written |

## terrane mcp

Serve the catalog's tools to an MCP client: read, draw and propose, never write.

| Argument | What it is |
|---|---|
| `--out OUT` | where the pictures and the proposals go (default: a folder for this estate under the machine's temporary folder) |
| `--allow-origin ORIGIN` | let a page at this origin call the server from a browser, as a host that is a web page does (http://localhost:8080); repeat it for more; never `*`, since there is no sign-in |
| `--no-app` | make diagrams without a link to open them on the canvas; with it, the app is started beside the server, on this machine, the first time a diagram is made |
| `--no-panel` | leave out the page that shows a diagram inside the chat, for a client that shows MCP apps; without it the reply is the picture and the link |
| `--no-pictures` | reply with the path of a drawing only, and not the picture itself as a PNG |
| `--port PORT` | the port to serve on (default 8765) |
| `--host HOST` | the address to listen on; this machine only, unless --public-url, --tenant and --audience say who may call |
| `--public-url URL` | the https address people reach this server at; with it every call needs a Microsoft Entra ID sign-in (deploy/azure has the whole of it) |
| `--tenant ID` | the id of the Entra tenant whose people may call |
| `--audience URI` | what a token must have been issued for: the registration's Application ID URI or its client id; repeat it for more |
| `--scope NAME` | the scope a token must carry (default access_as_user) |
| `--user-header NAME` | serve the canvas at the public address too, for the person this header names; trust it only behind the sign-in proxy that sets it |
| `--pull MINUTES` | bring the estate's clone up to date between calls, this often at most; off unless given |
| `--stdio` | serve over standard input and output, for a client that starts the server itself |
| `--log FILE` | append every call and its result to this file, a line each |
| `--submit PROVIDER` | let a proposal be sent for approval: a branch pushed to the estate's remote, and with `github` or `azure` (Azure DevOps) a pull request opened; off unless given; one of: none, github, azure |

## terrane copilot

Make the agent package Microsoft 365 Copilot installs, for a `terrane mcp` people sign in to.

| Argument | What it is |
|---|---|
| `--url URL` | the server's public address, as its --public-url |
| `--auth ID` | the id the Teams developer portal gave the sign-in's registration |
| `--publisher NAME` | who the agent is from: your organization |
| `--name NAME` | what people see the agent called |
| `--package-version N.N.N` | higher each time the package is uploaded again (default 1.0.0) |
| `--privacy-url PRIVACY_URL` | your privacy statement (default: the server's address) |
| `--terms-url TERMS_URL` | your terms of use (default: the server's address) |
| `--out OUT` | the package (default terrane-copilot.zip) |

## terrane adopt

Write a sketch, or a diagram a reader reads, into this repository as its own records; nothing already here is touched unless --correct.

| Argument | What it is |
|---|---|
| `file` | a sketch, or an ArchiMate, Structurizr, C4-PlantUML, draw.io, Visio, spreadsheet, Mermaid or Markdown file, read by its suffix |
| `--owner OWNER` | the org unit of this estate that owns what the sketch left without an owner; else the sketch's placeholder is adopted too, and said |
| `--dry-run` | say what would be written and write nothing |
| `--same NEW=OLD` | the sketch's NEW is the estate's OLD: renamed throughout before it joins, repeatable |
| `--correct` | a record already here takes the file's differing cells, written into its own file with the file otherwise left as it is: a reviewer's workbook back in; a blank cell is left alone, and a correction to what a shape made goes under the product's overrides |
| `--picture PATH` | draw the change first: what the file adds, in full, and with --correct what it corrects, with a heavy border or, for a connection, a heavy line, among what is there one hop away, faded; an SVG, or a PNG by its suffix |

## terrane pack

The review pack: a slide per view, with the model's numbers on the cover.

| Argument | What it is |
|---|---|
| `[VIEW[:SUBJECT]]` | the views to pack, a subject view as VIEW:ID; none means every view of the whole estate, every product on the product architecture, and the flows |
| `--out OUT` | where the deck goes; 70_ARTIFACTS/review-pack.pptx by default, not committed |
| `--date DATE` | the date on the cover and in the title blocks; today by default |
| `--all-rows` | every page of every register, eight rows a slide; by default a register's first page, saying how many rows there are |
| `--editable` | every diagram goes on its slide as shapes a reviewer can move, glued by its connectors, rather than as a picture; maps, registers, timelines and flows keep theirs |
| `--since REV` | open the deck with what changed since this git revision, drawn: the slide a review starts from; nothing changed is said and the slide left out |
| `--excel` | write beside the deck the workbook of what the slides show: the records on the pictures, the connections among them and a page per slide; read back by terrane draw, the same pages |

## terrane refresh

Render, schema, the eight exports and the test seed, in one go.

| Argument | What it is |
|---|---|
| `--no-seed` | leave 90_EXAMPLE/csv as it is |
