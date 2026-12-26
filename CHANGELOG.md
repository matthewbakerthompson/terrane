# Changelog

## 1.6.0 (2026-12-26)

- **Security: what an estate says can no longer become markup in a picture.**
  A color under `palette:` in `model.yaml` was written into every picture and
  into the app's legends as it came. One made for the purpose could carry a
  script, or an image fetched from another site, into a picture file people
  open on its own, and, when the app is served to several people, could put
  markup into another person's page, where the app's own policy let no script
  run. If you draw estates you did not write, update.
  On the canvas, the words at a line's start and end were put into the page as
  HTML: a link typed there could be laid over the whole page of whoever opened
  the diagram, to another site. They are shown as typed now, `<5 ms` included.
  A color is `#` and 3, 4, 6 or 8 hex digits, in quotes, or a CSS color name.
  Anything else is an error `terrane validate` names, and is drawn in the
  default until it is put right. Every value is escaped where it is
  written as well, in SVG, PowerPoint, Excel, ArchiMate and draw.io files,
  the notebook's page and the hosted demo's title; and a picture the app
  serves can run and fetch nothing when it is opened on its own.
- **A quote or a control character in a name no longer spoils a file.** The
  picture, the deck or the workbook would not open. In draw.io a name with
  `<` or `&` in it is shown as typed. And a palette color of three digits,
  `#fff`, or by its name, `navy`, draws in every view: it stopped any with a
  shaded scale, one colored by criticality say. The files for PowerPoint and
  draw.io, which take no names, have its digits.
- **A team can share one Terrane.** `terrane serve` runs the app for a few
  people behind your own sign-in, on a clone of your repository. People open
  an address in the browser and install nothing. Each save is a commit in
  the person's name, pushed to one working branch before the page says it is
  saved; one that cannot be pushed is undone on the server, and the page
  says why, in the repository's own words where it has a rule against it,
  and keeps what was typed. Nobody is shown a change until it is pushed:
  pages wait the second or so a save takes. A bar over every page has Get latest,
  which takes in what review has merged and what was pushed by hand, and
  names the files of a conflict, and Propose, which checks the estate, lists
  and draws what changed, and opens the pull request page of Azure DevOps or
  GitHub with both branches filled in. Two people on one diagram are asked,
  Reload or Keep mine, and neither writes over the other unawares. The
  server never forces a push, needs no right to the main branch, and holds
  no password: git signs in, and an address with a password in it is refused.
- **An image and a page for whoever runs it.** The `Dockerfile` installs the
  release you name, as a user that is not root, and
  [docs/TEAM-SERVER.md](docs/TEAM-SERVER.md) says what the server stores and
  talks to, how to put it behind a sign-in, every setting, how to merge the
  pull request, and what to do when something is not saved. Its example for Azure Container Apps has not
  been run.
- **Terrane's diagrams on Backstage's own pages.** `terrane export backstage
  --docs` writes a TechDocs site beside the catalog: a page for each product
  and system with its architecture diagram, what it calls and what calls it,
  its data and its software components. Each System and Domain in Backstage
  opens on its own page, with no plugin to install.
- **The Backstage export is one a Backstage takes.** Tried on a stock one, it
  refused every Group, for want of a field the export left out. Names and
  tags are held to Backstage's rules; `publish` and `app_url` in
  `source.yaml` are read now, where they did nothing; a team's parent goes
  with it; and a record linked to an entity Backstage has under another name
  is not written out as a second one, with whatever points at it pointing at
  the entity there is.
- **What the teams' software depends on.** A pull keeps each Component's
  `dependsOn`, `providesApis` and `consumesApis`, as two new relations of the
  software components; the software components diagram draws them and impact
  analysis follows them. The drift report names each pair of systems whose
  software says they talk where the model has no connection.
- **`terrane backstage check`**, for a service's own pipeline, holds its
  `catalog-info.yaml` against the model: a system the model does not have
  (with the one probably meant), no owner, a lifecycle word nobody reads or a
  dependency Backstage would refuse fails it, and an unrecorded connection is
  a warning.
- **Terrane in Microsoft 365 Copilot.** `deploy/azure` puts `terrane mcp` in
  an organization's own Azure at one https address, a container that people
  sign in to with Entra ID: Copilot asks it about the architecture and shows
  the picture, and the diagram's link opens on the canvas behind the same
  sign-in. `terrane copilot` makes the agent package an administrator
  uploads. The catalog is read only there: a diagram is saved as a draft, and
  a new record is a pull request in the name of whoever signed in.
- **`terrane mcp` beyond its own machine**, and only with a sign-in:
  `--public-url`, `--tenant` and `--audience` go together, and every call's
  token is checked. `--pull MINUTES` keeps the estate's clone up to date.
- **`terrane mcp --submit azure`** opens the pull request on Azure DevOps,
  with the credential git already has for the repository.
- **Pictures asked of one server at once** no longer fail, or come out at each
  other's size: they take turns at the browser that lays them out. A browser
  that died is opened again.
- **A proposal's pull request says who sent it**, when that is not who asked,
  and a record's name cannot write a line of its own into it.
- **A dependency between two software components comes back from an ArchiMate
  file the way it went out.** It came back reversed.
- **The assistant draws a diagram of a named kind from a description.** Ask
  for an AWS architecture, a data model, the classes of a system, a
  sequence, a process or a flow chart, and `draw_diagram` draws it from text
  the assistant writes, laid out by the canvas itself, with the products'
  marks, and gives a picture and a link that opens it on the canvas. Ask for
  a change and the same diagram changes: `change_diagram` takes the whole
  new text, and shapes a person drew stay. Where a person has moved what the
  text drew, new text is refused until they have been asked. Nothing on such
  a diagram is in the catalog, and every reply and the foot of the picture
  says so. Drawing needs Chrome or Edge on the server's machine; without
  one the text is kept and drawn when the link is opened.
- **A drawing whose page came up without its canvas**, on a busy machine, is
  tried once more before the assistant is told it did not open.
- **An open canvas follows the assistant.** A diagram open in the browser
  draws what the assistant changed within a few seconds, whole if the whole
  of it was in view. Where there is work not saved it asks: Reload, or Keep
  mine. While the assistant draws, a person's changes wait and one line says
  so, and the draft is not kept in the estate until the drawing is there.
- **From text draws better**, for a person as for the assistant. Lines run
  where the layout put them, and their words have room: they were joined up
  again from middle to middle, along each other and over each other's words.
  A process's lines go round its events' and gateways' names; a sequence's
  loops and alternatives stand apart, its messages evenly spaced and an
  activation starts at the message that caused it; a decision is as wide as
  its words; a step of a flow chart has no logo it did not ask for; and text
  drawn again starts where the last did.
- **From text knows products by the names people use.** S3, Postgres,
  Kafka, Kubernetes and Pub/Sub find their marks. A load balancer, a
  database, a cache or a queue named plainly has the mark of the one cloud
  the diagram is of and a plain icon otherwise, where an AWS diagram's load
  balancer, and Users, had Azure's. Frames in frames may be written on one
  line: `AWS { VPC { EC2, RDS }, S3 }`.
- **A line's words can sit anywhere along it**, `label_at` in the file, kept
  by the picture, PowerPoint and draw.io. A terrane before this one refuses
  a view file that has it, and every diagram drawn from text with words on
  its lines may: move everyone who reads the estate to this version before
  keeping such a diagram in it.
- **Three faults of lines on the canvas.** At any zoom but full size a line
  hopped where nothing crossed it. A line drawn from beside a diamond's or
  an ellipse's middle ended in the air in the picture. A square line kept to
  its turns ran on to where a moved box had been, and back.
- **Five marks are not shipped:** 4chan, 9GAG, OnlyFans, Tinder and Rumble.
  No organization draws its estate with them, and they sat in the list
  beside AWS and Postgres. 5,362 marks ship; the page PyPI shows said 5,055,
  a count from before the last sets were added. A saved diagram that uses one
  of the five is refused until its icon is changed.
- **A picture of a change says what each line is.** A new or corrected
  connection carries its protocol and its style, "HTTPS · Event", and the
  lines already there their protocol, as the estate's own views do; a line
  to a technology service says "runs on" and one to data its operation.
  The picture of a proposal was arrows with no words.
- **The assistant is told the catalog in half the words.** `describe_catalog`
  said every field under each of the twenty-one record types, fifteen of
  them the same on all; it says those once, under `every_type`, and a type
  says its own, as the names that must be given, the names that may be and
  the values a field is limited to. On the sample the reply is 22,800
  characters where it was 44,100. Its views are told as before.
- **`terrane mcp` says which terrane it is.** A client was told version
  "". The plugin's README gives the command that names the estate with the
  plugin's full name, which the installer asks for, and the same steps from
  a terminal.
- **The app can run behind a sign-in proxy.** `terrane app` takes three
  options for a copy an organization runs for its people, one estate to a
  process, for example beside an agent it brings itself. `--pinned` serves
  only the estate it opened: opening, starting
  and joining another, reading a folder a request names, saving into the
  shared library and running git are turned off, an unexpected error's text
  stays in the log, and no answer carries the estate's whole path or the
  temporary folder's. `--allow-host NAME` names another host name the app
  answers on; a request with any other Host is refused, which also closes
  DNS rebinding for the app on a person's own machine. `--user-header NAME`
  takes the signed-in person's name from the proxy's header and refuses
  /api requests without it, or with it twice; it needs `--pinned`, and a
  blank one is refused. Pinned, the page may be framed only by its own
  origin.
- **What changes for the app on your own machine**, with none of the three
  options given. A name other than 127.0.0.1, localhost, ::1 or the
  `--host` value needs `--allow-host` (a LAN address with `--host 0.0.0.0`,
  a hosts-file alias, an editor's port forward). A change must be JSON of
  at most 64 MB from the app's own page. The readers' caps below apply. With
  PyYAML, a model file with a YAML anchor or alias is not read. Ids are stricter (no
  trailing dot, no `..`, no separator), and one bad id in an import refuses
  the whole import. A staged upload is let go when the next is staged after
  an hour, or past twenty.
- **Every request is checked before it is answered.** A change comes from
  the app's own page (its Origin), as JSON, with its length, at most 64 MB;
  a refused request's small body is read and thrown away before the answer,
  so the answer is not lost to a reset, and a connection that sends nothing
  is closed after a minute. Every write is held inside the estate,
  symbolic links included, or, when the estate has no library of its own
  and the app is not pinned, inside the library the app resolved; a draft
  diagram is read and saved inside the folder of drafts; an id is a name a
  file can have.
- **The readers refuse a file that asks for too much.** The Visio, Excel,
  draw.io and ArchiMate readers unpack at most 64 MB a member and 128 MB an
  archive, counted as read, and 10,000 members; an XML document type
  declaration is refused, in any encoding; draw.io's compressed pages are
  inflated within the same limit. With PyYAML, a model file with a YAML
  anchor or alias (a merge key `<<: *x` among them) is refused ("anchors
  and aliases are not read"), where PyYAML expanded a few lines into
  gigabytes; the bundled reader reads them as plain text, as it did.
- **A mapping does not reach outside its folder.** A source's mapping
  (`60_SOURCES/<source>/mapping.yaml`) names the file each kind of record is
  read from, and the engine opened whatever that came to: `file: ../../x.csv`,
  a whole path or a drive read a file that was never part of the source. Such
  a mapping is now refused when it is read, by `terrane import csv --map` and
  by Sources in the app, naming the mapping and the value ("a source's file
  sits in the source's own folder"); a folder inside the source's own is
  still read. The CSDM mapping is held the same way for what it writes: a
  table named `../../x` in `60_SOURCES/servicenow/csdm.yaml` wrote a CSV two
  folders above the export's, and is refused with nothing written.
- **A first diagram and a first shape are saved.** On an estate just
  started, keeping the first diagram on the canvas answered an error where
  `30_VIEWS` was not there yet, and so did keeping the first product as a
  shape where the estate's own library (`library_paths: [library]`) had no
  `20_ARCHETYPES`. Each folder is made when its first file is written.
- **`terrane validate` on a folder with no model** is an error. A path typed
  wrong passed with nothing checked.
- **`terrane clear` says when the records it would remove are not the
  sample's.**
- **Guides for what you want to do.** [docs](docs/README.md) says what to read
  for each task and compares the three ways to run Terrane.
  [Drawing a diagram](docs/DIAGRAMS.md) covers every kind, by hand or from text,
  with the text to write; [Terrane and Backstage](docs/BACKSTAGE.md) is the walk
  through it. The app's own page is in sections instead of one table, its Help
  covers drawing, and a test holds every link and command in the documents to
  what there is.

## 1.5.0 (2026-12-19)

- **A UML class diagram on the canvas.** A new diagram can be a UML class
  diagram. The Class button puts down a class, an interface, an abstract
  class or an enumeration, and its attributes and operations are edited as
  rows in the panel: visibility, name and type, an operation's parameters on
  a second line, a default, static or abstract when the row is opened, rows
  moved up and down, Enter to add one and Backspace on an empty one to
  remove it. A class may be linked to a business object. The Relationship
  button draws association, aggregation, composition, inheritance,
  realization or dependency between classes by dragging, with roles and
  multiplicity beside the line, navigability and a swap of direction; a
  relationship UML does not have is refused with the reason, and a class
  joined to itself loops. The file holds `shape: class` and a line's
  `relation`, under `drawing: uml`, and the class's height follows its rows.
  The picture (SVG and PNG), the PowerPoint shapes and the draw.io page
  draw the same class and the same relationship. Entity-relationship
  diagrams and every other diagram are drawn as they were.
- **A table's columns are edited as rows** on an entity-relationship
  diagram, the way a class's are, and the file is unchanged until a column
  is edited.
- **From text reads Mermaid's class diagram** on a UML diagram: classes,
  members, and the relationships the right way round, replacing what an
  earlier read drew and leaving a class drawn by hand.
- **A value is written so it reads back as itself.** A name with ` #` in
  it ("Ledger #2") was saved cut short at the `#`, a value ending in a
  colon ("API:") left its file unreadable, values such as `1_000`, `+1`,
  `0x1F` and `12:30` came back as numbers, and the items of a list were
  not quoted at all. Every writer of the engine and the app now decides
  plain or quoted by one rule, held by a test that reads a table of
  awkward strings back through both YAML readers, and the bundled reader
  decodes a quoted string's escapes as PyYAML does. Values that were
  written correctly before are written exactly as before.
- **The bundled YAML reader refuses an escape YAML does not define** inside
  double quotes, such as `"\d+"` or `"C:\Users"`, where it used to read the
  backslash literally; the file now fails to load with the escape named, as
  it does under PyYAML. Write such a value in single quotes (`'C:\Users'`),
  or double the backslash inside double quotes (`"C:\\Users"`).
- **The Backstage drift report and the pull agree.** The report compares
  text as a record's file holds it, so a description Backstage wraps over
  lines no longer shows as a mismatch after a pull, and it compares a
  software component on every field the pull keeps: a Component moved to
  another system is a mismatch on `system_id`, and one the pull would hold
  back says why in the pull's words, in a new category, `HELD_BACK`, unless
  it names a System or Group the model links nothing to (`UNRESOLVED_REF`)
  or a lifecycle word with no entry (`UNMAPPED_VALUE`). A Group a pull
  would bring in as an org unit says so on its own row. After a pull, the report lists nothing
  the next pull would change by itself. An entity a catalog lists twice is
  read once, and both commands say how many repeats they left out. A pull
  stopped for want of `--confirm-retire` prints its whole plan, not only
  the retirements; a `cannot link` line says the record is matched for that
  pull all the same; a record whose file no longer reads is refused rather
  than written from the model's copy; and `field_sot.yaml` giving a
  system's product to Backstage gets a note that a pull leaves it. The
  Sources page says how many records a pull brought in, where it said
  "Never written".
- **A change picture shows what a software component is part of.** A
  software component or an offered interface that was added, removed or
  changed is drawn with its system and the line between them, and an org
  unit, which has no box, is counted apart from the things that are drawn.
- **The read-only site names no folder of the machine that built it.** The
  overview and the project carried the estate's whole path, and a second
  estate's validation the checkout's; a baked file now names the estate by
  its folder and a file by its path from there. The package's README says
  what 1.5 adds: UML class diagrams and the Backstage pull.
- **The read-only site holds each thing once.** `export_site.py` baked the
  sample estate into 920 MB, near the gigabyte GitHub Pages serves; it is 162
  now, with the two other estates in it. A second tone is the first one
  recolored in the browser from a short list of colors, where every drawing
  was baked again for it; a record's neighborhood names its boxes in one
  table; a record's source is the file it is in, kept once; and what a record
  could be linked to, which only the form that links reads, is left out. Each
  answer is checked as it is written against what the app would say, and one
  the short form does not give back is written whole.
- **Small things before 1.5.** From text takes `classDiagram-v2` as its first
  line, and refuses a stereotype with a name, or a direction, inside a class
  block, where it read each as an attribute. A box, a table, a participant or
  a class may be named `constructor`, `toString` or any other word: such a
  name was dropped, or stopped the drawing. A table's column that is marked
  wrong keeps what was typed when another shape is picked or the table is
  renamed. `--picture` on a path that cannot be written says so in a line, in
  `terrane diff`, `terrane adopt` and `terrane backstage pull`. A pull holds
  back a Component whose owning Group has the name of an org unit another
  Group is linked to, where it brought the Group in as a second org unit of
  that name.
- **From text is on the canvas's toolbar.** It was the last item of the Shapes
  menu, which ran off the foot of a short window and did not scroll. It has a
  button with its name now, and is in the command palette; the menu scrolls.
  The Style tab's fills wrap onto a second row, where they pushed the opacity
  off the panel's edge.
- **A change picture tells a retirement from an edit.** A thing whose status
  moved to Retired is drawn with a heavy red border and "(retired)" after its
  name, a retired connection with a heavy red line, and the count says how many
  of the changed were retired. With `--view`, a system retired since the
  revision is drawn on a view that keeps to live ones, where it was left out.
- **A software component a pull brought in is not deleted in the app**,
  since the next pull would add it back: the panel says so and how to
  remove it, and a retired one can be deleted.
- **A view is offered where it draws something.** A view that says
  `render_for.picker: true` is left out of a box's panel, its menu and the
  tabs for the subjects it is not drawn for, not only out of the picker;
  and `has_any`, `has_all` and `has_none` take one kind's reference field,
  such as `software_components.system_id`.
- **Software components, and `terrane backstage pull`.** A new kind of
  record, the software component: a unit of code with a repository and an
  owner, as Backstage's Component is, part of one system and owned by one
  team. A system's box offers a diagram of its software components, each in
  a box for the team that owns it. `terrane backstage pull --catalog FILE`
  (or `--url BASE`) brings a catalog's Components in as software
  components, brings in an owning Group as an org unit only when it owns
  one, writes `backstage_ref` on every record it links, updates the fields
  `field_sot.yaml` gives to Backstage, and retires a software component
  whose Component is gone. `--dry-run` lists it all and `--picture` draws
  it before anything is written; a Component it cannot place is held back
  with the reason; it never creates a system or deletes a file; a pull that
  would retire more than a fifth of the software components stops unless
  given `--confirm-retire`; and a second pull of the same catalog writes
  nothing. When several entities claim one record, one claiming it by the
  annotation or the record's `backstage_ref` wins over claims by name. The
  drift report reconciles Components too, and says whether a pull would add
  one or hold it back. The sample estate's seven software components came
  from a pull of its sample catalog.
- **The Backstage drift report, tidied.** The Sources card counts
  everything the report holds, so a report of only unlinked or unresolved
  rows no longer reads "Nothing differs". `terrane backstage drift` says
  when interfaces were not compared, stops with one line when `--out`
  cannot be written, and asks for `--out` for any catalog but the estate's
  own sample, whose report the default folder holds.

## 1.4.0 (2026-12-07)

- **A new diagram asks what it is.** New diagram offers six kinds: cloud
  architecture, entity relationship, sequence, process (BPMN), flow chart,
  or one drawn from the estate. The kind is kept in the diagram's file,
  and Add leads with what that kind is drawn with: cloud products for a
  cloud diagram, entities for an entity-relationship one, lifelines for a
  sequence, events, tasks and gateways for a process. Boundaries (an
  account, a network, a subnet) are drawn as outlines, and what is placed
  inside one moves with it.
- **A diagram from text.** From text draws a diagram from a few typed
  lines: names, `>` and `<` between them, groups in braces, an icon, a
  color or a shape in square brackets. The text says its own kind: tables
  with their columns are an entity-relationship diagram, messages between
  columns a sequence, pools and lanes a process. Names in quotes, links,
  line labels and colors, a legend, a direction, text size, and the plain,
  outline and bold looks are read. A drawing opens at a size its words can
  be read at.
- **Entities, lifelines, events and gateways.** An entity is a table with
  a name band, its columns and their keys. A lifeline has a head and a
  dashed line; messages run between lifelines, in order and numbered, a
  message to itself as a loop, with blocks (loop, alt, opt) framed. A
  process has start and end events, tasks and the gateways, told apart,
  laid in lanes.
- **Cloud products in one click, and 5,055 marks.** Add places a cloud
  product as a shape of the diagram's own carrying its mark: no name
  asked, no record written, and Add stays open for the next. The
  providers' whole sets ship: 727 AWS, 632 Azure and 238 Google Cloud
  marks and 3,458 vendors', each findable by the name its provider gives
  it, with their terms in `CREDITS.md`. A shape can carry a plain icon
  over its name. A sketched product can be made a record of the estate
  later.
- **Lines in color, and deep fills.** A line takes a color from its panel
  or from the text. Five deep fills, with white words on them, sit beside
  the pastels: what a diagram drawn bold is filled with.
- **The same shapes in every export.** The picture, the editable slide and
  the draw.io page draw icons, entities with their band and rows,
  lifelines, events and gateways as the canvas does; draw.io reads its own
  export back without taking an entity's rows for records.
- **A diagram's status.** Draft, Proposed, Approved or Retired, set on the
  canvas and shown beside the diagram's name in the list until it is
  Approved. A diagram begun on the canvas starts as Draft.
- **Quicker and plainer to draw with.** A box appears as it is added,
  before it is saved; boxes stay where they are when another is added;
  Delete takes a record off the diagram and leaves it in the estate.
- **Systems by the company's own domain and subdomain.** A domain in
  `company_domains` lists its subdomains, and a system carries both, set
  from lists on the canvas and in the form; a subdomain its domain does
  not list is flagged by `terrane validate`. Systems by Company Domain
  (`system-crosswalk`) draws every system in its domain and subdomain.
- **An assistant over the catalog.** `terrane mcp` (the `mcp` extra) serves
  the estate to any MCP client on this machine: it describes and searches
  the catalog, draws a view of records by their ids, says what depends on
  a record, and proposes a change, which is checked, pictured and saved
  beside the estate, never written into it. Started with `--submit`, an
  approved proposal becomes a pull request on the estate's repository. A
  diagram it makes stays open: a link opens it on the canvas, the
  assistant can go on changing it, and something nobody has recorded can
  be sketched on it, marked as only drawing, and proposed later. In a
  client that shows MCP apps the canvas is a panel in the chat. Every
  call is logged, and `--allow-origin` names a browser-hosted client that
  may connect. `plugins/terrane` is the plugin for Claude Code, with the
  settings for Cursor and VS Code beside it.
- **Backstage as a second reconciled source.** `terrane backstage drift
  --catalog FILE` (or `--url BASE`, the token from `BACKSTAGE_TOKEN` and
  nowhere else) compares a Backstage catalog with the model and writes
  `drift_report.md` and `drift.csv`, read-only: nothing is written to
  Backstage or to the model. Systems, Groups, Domains and APIs are matched
  to systems, org units, products and interfaces in four passes, the
  `architecture-as-code/id` annotation first and a scored name last and
  never applied; a link is kept in `backstage_ref`. `BACKSTAGE_ONLY` is
  what the catalog has and the model does not, `UNMAPPED_VALUE` a
  lifecycle word `source.yaml` gives no status, and `UNRESOLVED_REF` an
  owner or Domain that names no linked Group or Domain, so nothing is
  compared rather than everything differing. The interfaces are compared
  only once an API links one of the model's connections, since only
  Terrane's own export writes an API per connection. The settings and per-field
  owners live in `60_SOURCES/backstage/`, beside a sample catalog that
  `terrane render` reports on with everything else, linked from the
  index. Settings > Sources lists the folder as a comparing source beside
  the CMDB's, with its file and its counts. Software components and
  `terrane backstage pull` come next.

## 1.3.1 (2026-11-30)

- **The capability diagrams, audited and mended.** A reviewer per group of
  the capability and framework views looked at each; the high findings
  are fixed. A framework lens no longer fades the tiles it has no place
  for, which hid the importance shading. The business-domain map draws a
  listed domain nothing sits in, saying why (`style.empty_lanes`). A heat map
  that reads one value everywhere says why on the picture, and its legend
  shows the whole scale. Capability Realization counts every system but a
  retired one, as Duplication does, and points there for what no system
  realizes. System
  Processes groups a system's processes by their role in place of forty
  labeled lines, is drawn for every system a process uses, and is no
  longer cut at 80 boxes. The framework landscape's picker offers the
  frameworks something is placed in and opens on BIAN
  (`render_for.picker`, `render_for.prefer`). A note a reader needs, a cut
  or a uniform heat map, is printed on the committed drawing.
- **The capability diagrams' medium findings.** Importance against maturity
  is a grid, importance as the rows and maturity's low and high as the
  cells (`importance_row`, `maturity_band`), every cell drawn and saying
  its guidance; Advantage reads as Differentiating and Parity as
  Essential, an unrated capability sits below the cells of its row, and
  one with no importance in a band that says so. The estate workbook
  carries the two as read-only columns. Every ordered dimension's steps,
  a heat map's and the rest, run from darker than the plain fill to
  paler, so neighbors part, an odd scale's middle off the fill a value not
  set draws; its legend shows whenever it has a scale. Tile heads say what they
  count ("169 capabilities · 29 domains"). A report whose every row
  runs from one type to one other names its columns for them (System,
  Capability), gives a capability's level, says a system once per run,
  and drops a Detail that repeats the relationship. The frameworks
  matrix wraps long names, says what its totals count, draws Informed by
  as a dashed ring and says what its marks mean. Capability Alignment
  draws no processes, which buried the large domains, and a framework's
  line says "stance: Governed by" (`{label}` in an edge's text). The
  framework landscape marks each capability's place in the framework
  drawn (`lens: "{framework}"`). Descriptions say what each view draws
  and where its data comes from.
- **The capability diagrams' low findings.** The capability map and its
  heat maps put their domains in the company's order of business domains.
  A tile map's legend keys are tiles, and every sheet's legend captions are
  plain sentence case. The frameworks grid, now Frameworks by Domain, says
  Capabilities placed, Framework covered and Not counted, and counts
  domains and frameworks in its head. `{place}` in an edge's text says a
  framework placement as a tile does. CRI's Extend boxes say why they go by
  code. An investment tile names its open work packages on hover. A new
  warning, `capability.realized_at_domain`, finds a system that realizes a
  whole domain and nothing in it, which the capability maps count nowhere;
  the card issuer's five such rows are re-pointed.
- **The capability export says the map's roll-ups.** The estate workbook
  and the Model page's table give every capability its business domain,
  its own or its parent's, with `company_domain_from` naming whence, and
  the levels of its places in the framework the map opens on
  (`bian.business_area`, `bian.business_domain`, `bian.service_domain`).
  Each framework with an outline gets a sheet in its own levels and order,
  every service domain or category listed and the empty ones said so. Read
  back, an inherited business domain is no change, so a domain remapped in
  Excel carries its capabilities.
- **A workbook set to be read.** Dark headers frozen with each record's id
  and name, a filter on every sheet, read-only columns shaded, a
  framework's groups banded, and a contents sheet that links to each sheet.
- **The Model page's relation tables name their columns.** `_left`,
  `_right` and `_file` are `capability_name`, `framework_name` (each named
  for the end it reads) and `source_file`, in the table and its CSV; and
  the record tables no longer show the loader's `_type`.
- **A data dictionary.** Every column an export writes is defined in
  `terrane/dictionary.py`: each field of each type, each relation's
  qualifier, the derived columns and the workbook's own. The estate
  workbook carries it as a Columns sheet (what each column holds, its
  values, whether it is read-only), and the Model page shows it on each
  column heading. A field added without a definition fails a test.

## 1.3.0 (2026-11-29)

- **The company's own business domains over the map.** `company_domain`
  on a capability is the company's roll-up of it, and a capability that
  names none takes its parent's, so a domain is assigned once and a
  capability that sits elsewhere says so. `company_domains` in model.yaml
  lists them in the company's order; with it, the new Capability Map by
  Business Domain reads in that order (a band for each, the map's domains
  inside, BIAN under each name), the app's form and the workbook offer the
  names, and `company_domain.unknown` and `capability.no_company_domain`
  warn. The business layer's import writes a capability's domain only
  where it differs from its parent's.
- **A framework's places on the tiles.** A map that carries a relation on
  its tiles (`style.marks`) says, under one of its pills, where each tile
  sits at the other end: the capability map under BIAN gives each
  capability its service domains (a qualifier of BIAN's reads as its
  service domain), under ITIL its practices, under the CRI Profile its
  categories. `style.lens` names the pill a map opens on, and the shipped
  capability map opens on BIAN; a lens nothing is placed in opens on all
  of them, and `view.lens` warns where an estate places things and the
  lens names none of them. The SVG drawing and the app's PNG export draw
  the map as it opens, the lens named in the legend and the unplaced tiles
  faded; the editable exports (draw.io, the review pack's shapes,
  ArchiMate) carry the map without the lens, having no legend to name it
  in.
- **No capability tiers.** `capability_tier` (Strategic, Core and
  Supporting, the source's Direct, Core and Enable) is gone from the schema,
  the shipped estates and the business layer's import: no framework defines
  it, and what it set out to show is `strategic_importance`, said of each
  capability. The capability map and its heat maps draw the domains
  directly; the frameworks report sections its rows by
  `architecture_domain`; views that colored by the tier color by
  importance. An estate's own records that still carry the field are
  reported as `field.unknown`.
- **Capability assessment, as the business repository's method has it.** A
  capability's `maturity_level` is a whole number from 0 None to 5
  Optimized, said with its word (`3 Defined`) in every legend, workbook and
  form, and `maturity_basis` records the evidence it rests on. Maturity is
  rated by owners and left unrated here; a rating off the scale is an error
  (`capability.maturity_scale`), one without its basis a warning
  (`capability.maturity_no_basis`), and the needs panel no longer offers to
  set a rating on many capabilities at once. Every writer now writes a
  rating as an integer; it wrote the string `"3"`. Five things the model
  already holds about a capability are worked out each time a view asks,
  never stored: `system_coverage`, `process_risk`, `duplication`,
  `investment` and `assessment` (importance read against maturity), each
  usable in `style.color_by` and `group_by`. Six views draw the heat maps
  and the grid; a heat map's dimension gets a fill for every step. The
  workbooks offer the rating as a list of its six levels and carry the
  worked-out values read-only.
- **Each capability's frameworks, beside its name.** A capability's
  placements are relations, so the Model page's capabilities table and the
  workbook's capabilities sheet showed no framework for any capability. Both
  now carry a `frameworks` column, every placement written as the
  framework's name and the place's (`ITIL 4: Incident Management`) and the
  domain's alignment after (`Aligned to BIAN`). Read-only; the workbook
  reader passes it by.
- **A capability's architecture domain from its source.** The business
  layer's import wrote Business on every capability; it now reads the
  source's word, Technology, Data or Business, and refuses one the
  metamodel does not list.

- **The estate as ServiceNow's CSDM.** `terrane export csdm` writes a CSV
  per CSDM 5 table, business capabilities, business applications,
  application services, information objects, technology management
  services and their offerings, and groups, and one of CI relationships,
  for an import set and a transform map. Every row carries the record's
  Terrane id as `correlation_id`. Which table, column and relationship type
  each thing becomes is `60_SOURCES/servicenow/csdm.yaml`, which an estate
  may copy and change. Files out: nothing is written to ServiceNow.
  `terrane refresh` runs it as the eighth export.
- **The drift report beyond systems.** `terrane cmdb drift` reconciles a
  CI against the kind of record its class says it is: capabilities,
  business objects and technology services as well as systems, matching
  first on the Terrane id a CI carries as its `correlation_id`. `--export`
  is repeatable, a file per table. Coverage counts each linked record once;
  it had added mismatch rows to agreeing ones. Technology services,
  capabilities and business objects gain `cmdb_ci_sys_id`, and technology
  services `cmdb_ci_class`. The drift CSV's `system_id` column is now
  `record_type` and `record_id`.
- **Each tool's id kept as its own.** An import kept any tool's id in
  `cmdb_ci_sys_id`, so a LeanIX fact sheet's id read as a link to a CI. A
  mapping that names a `code` now says once which tool it is from
  (`source: LeanIX`): a ServiceNow sys_id is kept in `cmdb_ci_sys_id`, any
  other tool's id in the new `source_key`, as `leanix:<id>`. A mapping with
  a code and no source is refused with the line to add. An estate imported
  before 1.3.0 keeps each tool's id in `cmdb_ci_sys_id` until it is imported
  again with `--overwrite`; a later import from the same tool still finds
  those records by it, and a source the Sources page kept before opens as
  the tool its name implies.

- **The whole estate downloaded from the app.** The Model page's Export
  saves the estate as an Excel workbook, a sheet per type and the relations
  on one more, or as its CSVs zipped, a file per type and per relation in
  the layout `terrane import csv` reads back. The same files the command
  line's `terrane export excel` and `terrane export csv` write, the same
  bytes for the same estate; on the hosted copy, the files its build baked.

- **Framework outlines.** `22_FRAMEWORKS/` holds each framework's own
  structure: BIAN 14.0.0 and the CRI Profile 2.0 whole, as their publishers
  put them out, and ITIL 4, DAMA-DMBOK 2, APQC PCF 7.4 and COBIT 2019 by name.
  A framework names its outline in `outline`; `terrane validate` warns of a
  placement a checked outline lacks (`framework.ref_unknown`), and the
  frameworks grid's last row says how much of each framework the map
  reaches, "76 of 341 service domains". An organization adds its own
  outline in its own `22_FRAMEWORKS/`. A relation qualifier with a closed
  list, a framework alignment, is held to it (`relation.enum`). A
  framework's landscape is drawn from its outline: every box in the
  framework's order, what nothing is placed in shown dashed as a gap, each
  box saying how much of it the map reaches; and Map to a framework offers
  the whole outline.

- **BIZBOK's rules for a capability map.** `terrane validate` warns of a
  capability name that joins two things, one that names an activity rather
  than a business object, a domain at the top of the map that manages no
  business object, and a business object managed in two branches of the
  map. A capability's level is read off its parents, so a map brought in
  from LeanIX is asked the same. The card issuer's
  map is restructured to the rules: 266 capabilities in 29 domains, each
  managing a business object of its own, with Technology, Security and Data
  filled out from ITIL 4, CSF 2.0 and DMBOK.

- **Business objects.** A twentieth type for what the business keeps
  records about (a customer, an agreement, a claim), apart from the data
  assets that store it: each data asset says which business objects it
  holds, a capability which it manages, a system or an interface which it
  uses or carries. ArchiMate's Business Object is written and read as one,
  where a reader folded it into a data asset, and a LeanIX Data Object
  comes in as one. A new diagram, `business-object-context`, draws one with
  what manages, keeps and uses it. The sample, Thurman Health and Halbrook
  have forty, eighteen and nine.

- **A third estate: a manufacturer moving from ECC to S/4HANA.**
  `90_EXAMPLE/halbrook-flow` is Halbrook Flow Controls, made up: a maker of
  industrial pumps, valves and actuators, 29 systems and 64 interfaces,
  today's through PI/PO into ECC and the target's through Integration Suite
  and Advanced Event Mesh into a clean S/4HANA, in one model told apart by
  status. Its lifecycle quarters draw the migration on the timeline, every
  system is assessed and every one leaving names its successor, ten work
  packages deliver it under five decisions, and the clean-core checks name
  the three things the migration has left in its core. A library of its
  own adds SAP's released APIs, IDocs, remote function calls and partner
  EDI as connection kinds; nineteen of its twenty views are the shipped
  ones unchanged, and the twentieth, the clean core of one system, is its
  own. `terrane --root 90_EXAMPLE/halbrook-flow app` opens it, and the
  read-only demo carries it beside the health system.

- **The clean core.** A pattern, `clean-core-extension`, and its block,
  `side-by-side-extension`, for keeping a bought core -- an ERP above all --
  as its vendor ships it: extensions beside it on an extension platform,
  calls through the integration platform or its business events, never
  through its tables. Neither names a vendor. A connection kind may say
  how it reaches a core (`core_access`: Published, Classic, Internal or
  Modification, SAP's clean-core levels A to D in other words), and
  `terrane validate` reads it for a system tagged `clean-core`: an
  interface into it by internals or modification, one that bypasses the
  integration platform, and an extension (`extends_system_id`) that
  reaches its core by no interface and so is built inside it. Three new
  kinds -- extension platform, supply chain planning, process intelligence
  -- and SAP's products named among the providers of the kinds they are:
  S/4HANA and ECC, BTP, Integration Suite, Advanced Event Mesh,
  Datasphere, IBP, Signavio, Build, after the choices already there.

- **A LeanIX inventory comes in through a mapping.** `60_SOURCES/leanix/`
  is an illustrative LeanIX export, a workbook per fact sheet type laid out
  as LeanIX documents its Excel export, for a made-up manufacturer, and the
  mapping that brings it in: applications as systems with their
  criticality, fit and the host an extension is deployed in, IT components
  as technology services, business capabilities with their parents, data
  objects, and each LeanIX interface as an offered interface with an
  interface through it per consumer. Only keys LeanIX's documentation shows
  are read; the lifecycle columns, the owning organization and the
  provider are commented lines for a workspace's own export to confirm.
  What reading it took is the mapping's now, for any inventory:
  `relations` reads a column of names as relation rows (a portfolio tool's
  list of what an application realizes, the item AAC-15 left open);
  `each` makes a record per name; `skip_rows` passes over LeanIX's
  translation row; `path_separator` finds a child by its own name in a
  display name that carries its parents'; and a date in a quarter field is
  read as its quarter. Systems gain `extends_system_id`.

- **The portfolio: lifecycles, fit and the TIME decision.** A system
  carries its lifecycle as quarters, in LeanIX's five phases (planned,
  phase-in, live, phase-out, end of life), its functional and technical
  fit on LeanIX's four-point scales, a TIME disposition (Invest, Tolerate,
  Migrate, Eliminate) and the system that succeeds it. The disposition is
  recorded, not computed from the fits, so a decision that differs from
  what they suggest stands as made. Three views: Rationalization (TIME),
  the assessed systems in their four boxes; What Is Leaving, and What
  Takes Over, the report of every Migrate and Eliminate with its
  successor and its work; and System Lifecycles, a timeline of each
  system's phase-in to its end of life, or the departure or arrival alone
  where only one end is recorded. `terrane validate` names a Migrate or
  Eliminate with no successor and no work package touching it
  (`rationalization.no_exit`), a successor that is the system itself or
  retired, a phase that is not a quarter and phases out of order. The card
  issuer's mainframe ledger is the worked example: marked Migrate, with
  nothing yet to migrate to.

- **The rest of the estate on Add.** Four shelves more: the library's
  Building blocks, and the estate's Data (by classification), Actors and
  Teams. A data asset, an actor or a team placed is drawn with the lines
  that join it to what is on the diagram: the systems that read and write
  the data and the one that keeps its master, the systems the actor uses,
  what the team owns. A building block dropped into an account asks its
  name and who owns it (the owner most of the account's services have),
  and writes its services there, each the cloud's usual product, with
  their lines. A block's product is the provider's first choice, not the
  whole answer ("Amazon Kinesis", not "Amazon Kinesis or MSK").

- **Add on shelves.** The canvas's Add keeps what can be placed on
  shelves, each counted: Whole applications (the kits), Parts of an
  application, Business systems and Cloud services from the library,
  Systems and Boundaries from the estate. A shelf lists everything it
  holds under its headings (a kind's group, or its category), two to a
  row, each kind with an icon of its own; the one pointed at is described
  under the list with the kits that make one. Typing searches every
  shelf at once, listed by shelf and heading, the arrow keys moving
  through it and Enter placing it. It opens on the shelf picked last.
- **A list of products is split at its commas.** A provider's answer of
  "ADP, Workday Payroll or UKG Pro" offered two products; it is three.

- **Fifty more kinds in the library, each under a group.** The parts a
  system we build is made of (an admin console, a desktop application, a
  chat interface, a device application, a background worker, an event
  processor, a workflow, decision, notification, reporting and inference
  service, an integration adapter, an AI agent) and the business systems
  an organization runs (billing, payments, payroll, recruiting, marketing,
  e-commerce, the website's content, a support desk, order management, a
  warehouse, contract management, privacy and consent, fraud detection,
  identity verification, a health record and thirty more). A component
  type may say the heading it is listed under, `group`. The library's parts
  say these kinds of the systems they make, and two kits more: a customer
  portal and an API offered to partners.

- **A kit placed whole on the canvas.** The canvas's Add offers the
  library's kits beside its parts, so an AI assistant dropped on a diagram
  is six systems with their lines rather than one box. Dropped into an
  account, a kit asks its name, who owns it and what its parameters ask,
  says what each system runs on in that account's landing zone, and is
  written as one product assembled from it. A kit's parameter may say how
  it is asked (`ask`) and what kind of record its value names (`names`).

- **What organizations build again and again.** An AI agent kit that acts
  through the APIs it is given, every action logged; customer sign-in on
  each cloud's customer identity service; a feed of a product's data to
  analytics by change data capture; a partner API through the gateway; and
  document intake read by each cloud's document processing. A kind a part
  uses by default is now checked against every landing zone too.

- **An AI assistant kit.** A chat behind workforce sign-on, the API, the
  inference service calling the landing zone's model through its AI
  gateway, a retrieval index the named systems' documents are embedded
  into, and the conversation history, resolved on AWS, Azure and Google
  Cloud; and an AI assistant application type that requires it.

- **A network made once per account.** A network is made from a shape on
  each cloud, the VPC or virtual network with its subnets, NAT gateways,
  hub attachment and resolver link, three tiers by default; every system
  in the account lands in its subnets by network zone, with nothing
  written, and a kind that sits in no subnet says so (`subnet: false`).

- **A database's ways in and out.** A line drawn into or out of a database
  says what the estate does with that kind of store and offers its ways in
  or out first: its own service reading and writing it, and out of it a
  change data capture feed, a scheduled extract, a replica or a backup,
  four new connection kinds. A system of another product reaching into a
  database another service owns is said to be the shared database the
  library deprecates. A connection kind may say `datastore:`, which end is
  a data store.

- **Names the model does not hold, on Sources.** A column that names
  records, an owner most often, has its names on the Words step: each with
  its rows, the record it already is, or a choice of the kind's records,
  with one offered where it reads like the name, and the words they share.
  Nothing is chosen for you, and a name left holds its rows back.
- **Names that read alike, on Checks.** Beside the rules, the records of
  one type whose names read alike, grouped by why each pair is probably
  two things: a letter or a DR copy, another cloud, an interface's two
  ends, another place on the map. Not a finding, counted in neither box.

- **What is this line?, ranked.** A line drawn between two records, or a
  connection asked for, lists its answers in the order the estate makes
  them, each with why in the estate's numbers: a call the way the two
  systems lean, the likeliest marked and its likeliest kinds offered as
  chips that fill the form at once. Nothing is chosen for you.
- **Probably here already, on the adopt page.** A drawing dropped lists
  what it adds that reads like a record the estate has, with the estate's
  record, the score and the words they share, and a Same record box,
  ticked where one stands alone; the counts and the picture follow the
  boxes, and Adopt joins the drawing's records to the estate's, their lines
  with them, writing no second one. A record joined so is never corrected
  to the drawing's name, from the app or from `terrane adopt --same`.
- **What kind each record probably is.** Checks, under What the
  diagrams need, groups each record with no component type by the kind it
  most likely is, with the words that matched and the next kinds; a sure
  match is ticked, and Set gives the kind to what is ticked, each in its
  own file, with Undo.
- **Parts say the kind of what they make.** The library's parts and
  shapes give each system they make its `component_type` where a kind
  plainly is it, a web channel's front end a web application, a datastore
  a relational database, so a product built from parts comes out typed.
  A part with no such kind says none.

- **Heads from four notations.** A line picked names each end, At
  Customer, with a picker of the heads it may have: plain ones, UML's,
  crow's foot's and ArchiMate's. A UML or ArchiMate head draws its line
  as its notation does, and Assignment puts a dot at the other end. The
  picture, the deck and draw.io draw them all, PowerPoint its own where
  it has one.
- **Bends on a square or curved line.** A square or curved line picked
  has a handle on each stretch; carried across it, the stretch moves and
  the line keeps the bends it then has, still square, as things move.
  Remove the bends lets it find its own way around the boxes again. The
  picture, the deck and draw.io draw it through the same bends.
- **A line's words at three places, dotted, heavy, rounded.** A line
  picked lists its words by where they sit, its start, its middle and its
  end, with + Add a label for the next; its look is solid, dashed or
  dotted and S, M or L heavy; a square line's turns can be rounded. The
  picture, the deck and draw.io draw them all.
- **Styles for every diagram.** A style saved from the Style tab can be
  kept for every diagram, in the estate's model.yaml, rather than in one
  diagram's file; every diagram offers it, marked, and it can be removed
  from any of them. `terrane validate` checks them.
- **A group turned, and a place typed.** A group's panel turns it as one
  about its middle, left or right by the degrees said. The Arrange tab
  says where a shape sits and takes a place typed, from the corner of what
  it sits in or of the sheet.
- **Pages.** A diagram can have more than one page, as tabs at the foot
  of the canvas's sheet: each one more sheet in the diagram's file, with
  its own shapes and its own records placed, under the diagram's name and
  look. A click opens a page and a double-click renames it; + adds one;
  a page's menu opens, renames, duplicates, moves it left or right, or
  deletes it after asking. Each page is drawn as a picture of its own, and
  the review pack has a slide for each.
- **Drawing layers.** The canvas's toolbar opens Drawing layers: the
  diagram's layers top first, with the estate's records among them. A
  layer is shown or hidden, locked or not, renamed with a double-click,
  carried by its grip to another place, or deleted, what was on it going to
  the layer under it; what is drawn goes on the layer marked. A layer under
  the records draws under them, and a hidden one is left out of the
  picture, the export and the review pack. Ctrl+Alt+] and Ctrl+Alt+[ take
  what is picked to the layer above or below, as does Drawing layer in
  Arrange.
- **Swimlanes.** Swimlane, the last of Shapes, draws a pool of three
  lanes, stacked across it or side by side down it, each lane's name in a
  column at its left or a band at its top. What is drawn in a lane moves
  with it, and a box carried into another lane changes lanes. A lane can
  stand for an actor or an org unit: it is named as the record is, and the
  record's page lists the diagram. Lanes are added, reordered by their
  grips in the panel, made deeper by their handles, and deleted keeping what
  they held in the lane above. The picture, the deck and draw.io draw a
  swimlane as the canvas does.
- **Groups.** Several of a diagram's own shapes, picked, are grouped from
  the bar or the panel (Ctrl+Shift+G), and are then picked, moved, copied,
  pasted and painted as one; a double-click goes inside to pick one of
  them, Esc comes back out, and Ctrl+Shift+U ungroups. A group has a name
  and may hold groups. It has no box: its outline and name show while it
  is picked, and the picture, the deck and draw.io draw its shapes as
  before.
- **A double-click opens a shape's words.** maxGraph's own double-click
  stopped the event at the shape, so it opened the words only on an empty
  spot of the sheet, where there were none.
- **Ctrl+D on several keeps the diagram saving.** Every copy took the
  same key, and the diagram's file was refused from then on.
- **A link on a shape.** The words' toolbar's last button links a shape,
  a note, text or a frame to an address on the web or for email. A mark at
  its corner on the canvas opens it in a new tab; the picture, the deck
  and draw.io make the shape itself open it. An address of any other kind
  is refused.
- **Styles, and how the words are set.** The Style tab offers five styles
  to start from, Service, Data, Outside, Risk and Quiet, and a diagram's
  own, saved by name in its file with "Save this as a style": choosing one
  copies its look onto what is picked, and its chip is ticked while the
  look matches. A toolbar over the words sets them bold, italic,
  underlined or struck through, places them left, in the middle or right,
  and makes a note's or text's lines a bulleted list. The picture, the
  deck and draw.io set the words as the canvas does.

## 1.2.0 (2026-10-27)

- **The export and the overview draw what the canvas draws.** Export's PNG
  and the overview in the corner of the sheet were taken from Cytoscape's
  drawing under the canvas, which holds the estate alone, so a frame, a
  note or a line drawn on the diagram was in neither. Both are drawn from
  the canvas's own model now, marks and words included, on the canvas and
  on a diagram opened read only.
- **The deck and the draw.io export draw the diagram's own.** Frames,
  notes, text, shapes and lines drawn on the canvas are on the editable
  deck's slide and the draw.io page, stacked as the canvas stacks them; a
  draw.io page read back leaves them out, so a note is not read as a
  system. `terrane.diagrams(root).drawio(...)` on a repository's diagrams
  failed on a name `quick.py` never imported; it writes the file now.
- **Names on the canvas sit where the layout set them.** A box's name was
  up to a pixel and a half low, its last line most, and a wrapped name's
  first line about a pixel to the right. Each name is now set from the
  lines the layout broke it into, at the layout's own spacing and
  baseline.
- **A frame takes the records it is drawn round.** Carried, nudged or
  lined up, a frame on the canvas moves the records wholly inside it as
  far as it goes, where the diagram keeps them, and one Undo puts the
  frame and the records back. A frame still sets no field the way a
  boundary does.
- **Equal spacing, measured.** A box carried in its boundary is put
  where its gap to a box in line with it is the next gap along, or the
  same both sides, the gaps measured in red with their size as it is
  carried. A box let go by a guide's line is put on it, which the guide
  had said and never done. A shape, a note or a frame of the diagram's own
  finds the gap the same way, against every box on the sheet.
- **A status bar under the canvas, and Snap to grid.** Under the sheet:
  how the diagram is laid out, with Lay out again, what is on it, and
  Snap to grid, which puts a record let go, and the diagram's own when
  it is drawn, carried or resized, on a ten-unit grid. The setting is
  kept in the browser.
- **A key for every tool, and Boundary in Add.** R, T, N, F and L choose
  Shape, Text, Note, Frame and Line, beside V and H; A opens Add and B
  opens it on Boundaries, which is a tab of Add's now rather than a
  button of its own. "? for keys" in the status bar, or ?, shows every
  key the canvas takes, and Ctrl+K lists the canvas's tools and actions
  first, each with its key.
- **Copy and paste across diagrams.** Ctrl+C keeps what is picked in the
  browser: the diagram's own, with what sits in a frame that is picked
  and the lines among them, and the records. Ctrl+V on any canvas
  diagram places the records it does not draw and draws the rest with
  new keys, a step on from where it was on its own diagram or in the
  middle of the sheet on another; a line keeps its ends where both came
  or are there. One Undo takes the pasted shapes away.
- **Lock it here.** A record or a shape of the diagram's own can be
  locked on a diagram, with Ctrl+Shift+L or Lock it here in its panel:
  it is not carried, nudged, lined up or taken along by a frame until it
  is unlocked. The diagram's file lists what is locked under `locked:`,
  and the record itself is not changed.
- **Turned.** A shape, a note or text on the canvas turns about its
  middle, by the handle off its top right corner when it is picked or by
  Turned in its panel, in whole degrees; a frame does not, since what
  sits in it would turn too, and neither does what is locked. The
  diagram's file keeps `rotate:`, and the SVG, the editable deck and the
  draw.io page draw it turned as the canvas does.
- **Quick connect.** Hover a box on the canvas, a record or a shape,
  note or text of the diagram's own, and four arrows come off its sides.
  Press one and the next box is drawn that way, joined by a line: a copy
  of a shape, open to type in, or, from a record, Add asks which record
  comes next and the line asks whether it is a connection. Carry an
  arrow instead to draw a line to the box it is let go on, or the next
  box there.
- **Line jumps.** Where two lines cross on the canvas, the one drawn
  over the other hops it with a small half circle, round corners kept;
  the PNG export draws the hops too. Line jumps in the status bar turns
  them off and on, and the browser keeps the choice.
- **Bends.** A straight line on the canvas bends where it is dragged:
  pick it and carry the dot halfway along a stretch. Shift and a click
  on a bend take it out, and Remove the bends in its panel takes them
  all. The diagram's file keeps them under `via:`, and the SVG, the
  editable deck and the draw.io page draw the line through them. A
  square or curved line still turns by itself.
- **Around boxes.** A square or curved line of the diagram's own goes
  around the boxes in its way, the estate's and the diagram's own, when
  its plain turns would run through one, and is routed again when
  something moves. The SVG, the editable deck and the draw.io page route
  it the same way.
- **Ends held where they are put.** Carry a line's end over a box and
  the points it can be held at show; let go on one and the end is held
  there, and a square or curved line comes into it square. An end can
  also be carried to another box, or off one to a point of the sheet.
  The file keeps a held end as `from_at` or `to_at`, a share of the box,
  and the SVG, the deck and the draw.io page hold it there too.
- **A name matcher in the engine.** `terrane.match` says which records a
  name from somewhere else most likely means, with the words that made
  it think so: rare words count more, an abbreviation counts most of a
  word, word order does not matter, and two names with different
  numbers are never the same. The CMDB reconciliation's last pass uses
  it, and offers a CI only to a system that has no CMDB record yet.
- **What kind a record probably is.** Every component type in the
  library has `aliases:`, the generic words it is also called, and
  `terrane.match.suggest_types` offers the three kinds a record most
  likely is, with the words that matched. `terrane needs --types` prints
  them for every record with no `component_type`, grouped by the
  likeliest kind, and sets nothing.
- **What a drawing names that is probably already here.** `terrane adopt
  FILE --dry-run` lists, for each thing the drawing calls by an id the
  estate does not use, the estate's records of the same type its name
  reads like, with the score and the words they share, and `--same
  NEW=OLD` (repeatable) renames the drawing's id to the estate's before
  it joins, so a ledger drawn as `SYS-LEDGER` is the estate's
  `SYS-CORE-LEDGER` and not a second one. `terrane.adopt(..., same=...)`
  and `join_estate(..., same=...)` take the same.
- **Search reads more than names.** The search box and the command
  palette score a query against an index of every record's name, id,
  tags, kind, description and domain, each word weighed by how rare it is:
  a half-typed word finds the words it starts, a misspelled one the word
  it is near, and a library alias the kind it names ("rdbms" finds the
  relational databases). The record a query names outright comes first.
  The hosted copy searches the same way from a baked index.
  `terrane search QUERY` lists the same from a terminal, and
  `terrane.search` is the module.
- **A Style tab and an Arrange tab for the diagram's own.** A shape, a
  note, text or a frame picked on the canvas shows two tabs, as V16 draws
  them. Style holds the diagram's look, the words and their size, the
  shape, the fill and how much of it shows, the edge and how heavy it is,
  the corners' radius and the hard shadow; Arrange holds its size, how far
  it is turned, and Bring forward and Send back. Copy the look paints one
  shape's look onto each one clicked next until Esc, and Ctrl+Alt+C and
  Ctrl+Alt+V do it by keys. The picture, the deck and draw.io draw the new
  settings as the canvas does.
- **Icon tiles, and the cloud marks on a shape.** A diagram can draw its
  own shapes as the clouds draw reference architectures (`look: tiles`,
  under Look in the diagram's panel): each shape a tile with an icon, its
  name and caption under it. A tile carries its kind's icon, one of 24
  plain icons, or any of the 168 AWS, Azure, Google Cloud and vendor marks
  the app ships for records, picked by set or found by a word
  ("kubernetes" finds EKS, AKS and GKE). A line held at a point of a tile
  ends on the tile, and a line leaving it downward runs under its name.
- **The diagram's own shapes are drawn Illustrated.** Shapes, notes,
  frames and lines drawn on the canvas take the app's own picture
  language: ink edges, a hard ink shadow under a shape or a note, a
  shape's first line its name in the display face and the rest a caption,
  a frame's name on an ink tab, an `accent` fill for what the drawing is
  about. The canvas, the picture, the deck and draw.io draw it alike.
- **A command's name comes first in Ctrl+K.** Typing the start of an
  action's name puts the action ahead of the records the search finds, so
  "note" and Enter choose the Note tool again.
- **Words on several lines keep their breaks.** A label or a description
  written over lines was saved folded and came back as one line; it is
  written literal now and comes back as it was written.
- **The matcher says a word as the name writes it.** "HL7" shared by two
  names is "hl7" among the reasons, not "7" and "hl".

## 1.1.0 (2026-10-25)

The canvas draws from scratch, and the sample estate comes with a pip
install.

- **The canvas, drawn by maxGraph.** New diagram and Edit draw and handle
  the canvas with maxGraph 0.25 (Apache-2.0), vendored as one script and
  loaded the first time a canvas draws; the views written as queries stay
  on Cytoscape, which still lays the canvas out. `?canvas=cytoscape` in the
  address opens the canvas as it was.
- **Drawing from scratch.** Shapes (ten of them), Text, Note, Frame and
  Line, straight, square or curved, drawn on the sheet as the diagram's
  own: moved and resized with handles and guides, dropped into a frame,
  restyled from the panel, typed into where they are, with Undo, Redo and
  a key for each. They are saved under `annotations:` in the diagram's file,
  which the view schema admits and `terrane.annotations` reads, never in the
  model, and drawn on the diagram wherever it is shown and in its SVG.
  A diagram of its own shapes alone is a diagram too. The deck and the
  draw.io export leave them out for now.
- **Several at once.** A drag across the sheet picks what it goes around,
  records and shapes together, and Shift-click adds or takes one; the bar
  over them lines them up, spaces them evenly or frames them. The Hand, H
  or Space held moves the sheet, and a boundary is picked up by its edge or
  its name.
- **A line between two records asks what it is.** Drawn from one record to
  another, a line offers the connections the metamodel allows between them,
  saved with the records, or just a line on this diagram. The Connect tool
  it replaces is gone; dropping one box on another still connects them.
- **Add finds a part by what each cloud calls it.** EC2, Azure Virtual
  Machines and Compute Engine find the virtual machine, a former name finds
  the product it is now, and a part dropped into an account of a cloud is
  named and recorded as that cloud's product.
- **Down a level, and back up.** A box's panel lists the diagrams about it,
  about what holds it and about its domain, each counted, and a
  double-click goes down to the first; a diagram about one thing names the
  level above it (`up:` in its view), drawn as a crumb over it, each level a
  click. A parameter may take a value of a field rather than a record, so
  `domain-landscape` draws the landscape of every business domain the
  systems name; it replaces `domain-servicing`, which drew one.
- **A drawing dropped on the canvas.** A Visio, draw.io or ArchiMate file
  dropped on New diagram's sheet shows what adopting it would add, drawn
  against the estate, with a box to correct what it says differently; Adopt
  writes what `terrane adopt` writes, and each of its pages is a diagram on
  the canvas.
- **A report past its limit** is listed whole, with a note saying so, and
  `terrane validate` warns `view.past_limit` for it. `integration-architecture`
  and `lifecycle-portfolio` draw up to 80 and 120, so neither drops a
  product, and `terrane needs` says how many more a limit cut.
- **`terrane init --sample`.** Copies the sample estate, a card issuer,
  out of the package into a folder of your own: its records and the
  inventory and CMDB export its Sources and Drift pages read, with
  settings that read the shipped library and views from the installed
  Terrane, as an estate `terrane init` starts does. `terrane app` there
  opens it as the sample, and a first visit offers the tour. Until now the
  sample and the tour were on the demo and in a clone of the repository,
  and the package carried only the sample's landing zones and answers.
  The package's own copy is never opened in place.
- **`terrane --version`.** Prints the version; it printed the usage.

## 1.0.1 (2026-10-23)

What an installed Terrane tells its user now names only what an install
has.

- **An empty estate.** `terrane app` on an estate with no records said to
  import `../90_EXAMPLE/csv`, a folder only a clone of the repository has.
  It now names Import in the app, `terrane adopt` for a spreadsheet and
  `terrane import csv` for a folder of CSVs, and where the sample
  spreadsheet inside the package is. `terrane init` names that
  spreadsheet too.
- **Import in the app.** The folder of CSVs was filled in as
  `90_EXAMPLE/csv`; it starts empty.
- **Taking the sample out.** Settings said `terrane clear` takes the sample
  out on every estate; it says so on the sample alone, and `terrane clear`
  no longer sends a person to a folder of the repository's for the columns.
- **The tour.** The package's page said the sample estate offers a tour
  without saying where the sample is: it is on the demo, with nothing to
  install, and in a clone of the repository. The demo's own notes name
  `pip install terrane` rather than a script in the repository.

## 1.0.0 (2026-10-23)

The first release on PyPI.

- **The model and its views.** A model of systems, interfaces, data,
  technology services, capabilities, processes, controls, policies and
  change, kept as YAML files a person would write; 48 views over it, each a
  query, in six layers: business, application, data, technology, governance
  and change.
- **The library.** Building blocks, parts, kits, patterns and shapes a
  product is composed from, twelve connection kinds, and three landing
  zones, all inside the package.
- **The app.** `terrane app` opens an estate in the browser: every diagram,
  the records as tables, the library, the checks and the canvas, with edits
  written back to the model, and a tour of the sample estate on a first
  visit.
- **The command line.** `terrane init`, `connect`, `draw`, `adopt`,
  `validate`, `render`, `pack`, `export`, `diff`, `needs` and more; see
  docs/COMMANDS.md.
- **Readers and exports.** Mermaid, Structurizr DSL, C4-PlantUML,
  ArchiMate, draw.io, Visio and CSV or Excel inventories read in; ArchiMate,
  draw.io, C4-PlantUML, Excel, CSV, JSON and Backstage out, and editable
  PowerPoint review packs.
- **From Python.** `import terrane`: `terrane.diagrams`, `terrane.adopt`,
  `terrane.since` and the exports, the same as the command line.
- **The license.** PolyForm Shield 1.0.0: free for any use but offering it,
  or something built from it, as a competing product or hosted service.
