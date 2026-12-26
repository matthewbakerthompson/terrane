# The app

The app shows the model in your browser: its diagrams, its records, its
library and its checks. You can edit all of them there. It runs on your own
machine, needs nothing but Python, and calls nothing on the internet.

```bash
terrane app
```

Run that in the model's folder and open http://127.0.0.1:8020. From a clone of
this repository without installing, `python 80_APP/app/server.py` does the
same, and on Windows you can double-click `80_APP/run.cmd`. `--port` and
`--host` change where it listens.

To let several people use one copy, behind your own sign-in, see
[Running a team server](../docs/TEAM-SERVER.md).

Everything the app does is a change to the same YAML files you would edit by
hand, and `terrane validate` checks both. Most of it is also on the
[command line](../docs/COMMANDS.md).

## Finding your way

| In the sidebar | What it is |
|---|---|
| **The name at the top** | The model that is open. Its menu starts another, joins one or opens one |
| **Search** (Ctrl+K or /) | Every diagram, record and action, in one box |
| **Home** | The diagrams you opened last, and each layer with its count. An empty model shows its first three steps instead |
| **Diagrams** | Every diagram as a small picture, by layer |
| **Model** | The records as tables: sort, filter, and download as CSV, JSON or Excel |
| **Library** | The patterns, parts, blocks, component types, landing zones and shapes products are built from |
| **Checks** | What is wrong, what is missing, how the CMDB differs and what changed |
| **Diagrams by layer** | The same diagrams as a list. Rest on one to see its miniature |
| **New** | Make a diagram, a system, a connection, an API or topic, a flow, a product, or import |
| **Settings** | Bring in data, choose the project, and pick the colors |
| **Help** | How to read a diagram, the keys, and the two-minute tour |

## Reading a diagram

* **Click a box** to see the record: its fields, everything it connects to, and
  the file it is in. With nothing selected, the panel describes the diagram
  and its key; each entry in the key is a filter.
* **Color and shape** say what kind of record a box is, the same on every
  diagram. **Line style** says what kind of relationship a line is.
* **Boxes around boxes** are the values of one field, such as a business domain
  or a network zone.
* **The corner icon** is the cloud provider's or vendor's own mark.
* **Impact** lights up what breaks if the selected record changes, and what it
  needs. **Focus** draws that record and its neighbors, up to four hops out.
* **Labels** shows the words on the lines. Past thirty-six labeled lines they
  are off until you point at a box.
* **Flows**, under the layers, draws each recorded transaction as a sequence.
  Where a diagram holds a flow's connections, the panel lists the flow, and
  clicking it walks the steps.
* **Export** saves the diagram as a PNG with its title and key, or shows its
  Mermaid and Structurizr source.

A map with no connections, such as the capability map, is drawn as tiles. A
report is a table, and a roadmap or lifecycle view is a grid of quarters.
On a capability map, choose a framework (BIAN, ITIL, APQC and others) to show
where each capability sits in it. **Frameworks by Domain** has all of them in
one grid.

The address in the browser holds the diagram and the selection, so a link
opens the same thing for someone else.

## Changing the model

**Edit a record.** Select it and press **Edit**. The change is written to the
file the record lives in, and every other line is left as it was. A record an
import rewrites, or that a product's shape makes, says where to change it
instead.

**Connect two things.** Drop one box on the other, or right-click and choose
**Connect to**. You are offered only the connections the model allows between
those two kinds of record.

**Move a box into another boundary.** This changes the field that boundary
stands for, so the record moves on every diagram grouped by it. You are shown
the change before it is saved.

**Set a field on many records.** **Checks**, **What the diagrams need** lists
the fields each diagram reads and how many records lack them. **Set on many**
fills one in for all the records you tick.

**Build a product.** **New**, **Product** offers two ways:

* **From parts.** Say what kind of thing it is, tick its parts, answer their
  questions, and watch its diagram form. Saving writes one product file.
* **On a shape.** A shape is a whole product already worked out. Answer its few
  questions.

**Bring in data.** In **Settings**, **Sources**, drop a CSV or Excel export. Match
its columns to the model's fields, match its words to the model's, and review
every record it would add. Nothing is written until you press **Bring in**.

**Bring in a drawing.** Drop a Visio, draw.io or ArchiMate file there, or on a new
diagram. You see what it adds, drawn against what you have, before you press
**Adopt**. Each of its pages becomes a diagram.

## Changing a diagram

**One drawn from the model.** **Edit** opens what it shows, as sentences: which
records, which connections, what to group and color by. The drawing follows
each change. To change one diagram without changing its question, right-click
a box to hide it there, or use **Add to this view** to pin something to it.
Both can be undone from the diagram's summary.

**One drawn by hand.** **New**, **Diagram** opens a canvas for a cloud
architecture, an entity relationship diagram, UML classes, a sequence, a
process or a flow chart, drawn with the mouse or from a few lines of text.
[Drawing a diagram](../docs/DIAGRAMS.md) is its guide.

**A sketch from what is on screen.** The diagram's menu has **Sketch**: pick
records from any diagram, draw them together, and save the result as a view or
as a part in the library.

## Checking the model

**Checks** has a tab for each question:

| Tab | What it answers |
|---|---|
| **Validate** | What breaks a rule. Errors stop a merge; warnings are work to do |
| **Coverage** | What is not recorded: capabilities nothing realizes, systems with no owner, and how full each field is |
| **What the diagrams need** | Which diagrams have too little to draw, and which fields would fix them |
| **Drift** | How a ServiceNow export differs from the model. It writes to neither |
| **Changes** | What changed between two revisions, record by record |

## Layout

```
app/server.py       stdlib HTTP server, JSON API over the engine
web/index.html      the page: the sidebar, the strip over the sheet, the sheet, the inspector
web/app.js          map, inspector, pages, forms
web/canvas/         the canvas, a diagram drawn by hand: canvas.js, loaded after app.js,
                    and engine.js, which draws it with maxGraph (vendor/), takes its pointer
                    and holds the diagram's own shapes
web/styles.css      the tokens and every rule; the redesign's rules at the end, which win
web/fonts/          Geist, Libre Franklin and Geist Mono, self-hosted (fonts/README.md)
web/vendor/         Cytoscape, dagre and ELK, committed
design/             the pen.dev design the shell is built from, and a capture of each page as shipped
```

The design comes first and the code follows it: `design/architecture-model.pen` holds
the brand, the type, the node system and every page as drawn, with a capture of the
shipped page beside each, so the two can be compared on one canvas. `design/README.md`
says what is where and how to open it.

## Two things to know

**It writes to your working tree.** Every save, delete and import changes files under
`10_MODEL/`. Run it in a git checkout and treat the diff as the record of what happened.
That is the point: the app produces reviewable commits, not database rows.

**It refuses some edits on purpose.** A generated entity cannot be edited or deleted
directly: its product's shape makes it, and would make it again without the change.
A record sharing a file with others cannot be deleted, because removing the file would
take the rest with it. Both refusals say what to do instead.

## Publishing a read-only copy

This writes the app as a static site, with every answer worked out beforehand
and editing turned off. Any web server can serve the folder.

```bash
python 80_APP/tools/export_site.py --out site
```

**Everyone who can open the site can read the whole model.** Put your own
organization's behind its sign-on.

From this repository that one run also writes the other two sample estates
into folders of `site/`. To publish one model alone, name it:

```bash
python 80_APP/tools/export_site.py --root ../my-estate --out site
```

The site uses the same `app.js` and `canvas.js` as the local app, unchanged, so
the two cannot drift apart. A small script loaded before them answers each
request from a file and refuses anything that would change the model. If a
review pack is beside the home page, the Diagrams page links to it.

## Pictures without the app

`terrane render` draws the same pictures as SVG and `terrane pack` puts them in
a PowerPoint deck. Neither needs the app running. Tests hold every box, line
and tile to the app's own coordinates. Small diagrams are laid out by ELK,
which runs in a Chrome or Edge on the machine; without one a second layout is
used, and the picture says so.
[AAC-17](../00_METHOD/AAC-17_DRAWING_FROM_PYTHON.md) is the manual.

For people working on Terrane itself, `80_APP/tools/screenshots.py` re-takes the
README's pictures and [tools/dev](tools/dev/README.md) holds the probes that
check a page or a drawing.

## Security

`terrane app` has no sign-in, and by default only your own machine can reach it. Do not
put it where anyone else can: it can start, clone or open a model in any folder its user
types. `--host` is for a container's network, not for sharing.

To share it, put it behind a sign-in. [`terrane serve`](../docs/TEAM-SERVER.md) is made
for a team that edits together. For a copy your organization runs itself, `terrane app
--pinned --user-header NAME --allow-host NAME` serves one model only, takes the person's
name from your sign-in proxy, and refuses a request without it.

The page is served with a content security policy that allows nothing off-origin, and
the vendored libraries are committed so the app works with no internet at all.
