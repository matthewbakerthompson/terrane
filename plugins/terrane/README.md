# Terrane for an assistant

Ask the assistant in your editor for an architecture diagram and get
one drawn from your organization's own catalog: the systems,
connections, data and owners people have recorded, laid out by Terrane.
Ask it to add something and it makes a proposal, with a picture of the
change, for the catalog's owner to approve.

A diagram it makes for you stays open: the reply carries a link that
opens it on the Terrane canvas in your browser, where you can move
things, draw on it and keep it in the estate, and the assistant can go
on changing the same diagram as you ask. Something nobody has recorded
can be sketched on a diagram, marked as only drawing, and proposed for
the catalog later.

In a client that shows MCP apps, the diagram also appears in the chat
itself, as a panel holding the Terrane canvas with all of its drawing
tools. Where the client does not allow that, the panel is a simpler
view: drag it about, press a box to see what it is, take a record off,
add a sketch box, or open the full canvas.

It does not pass off what is not recorded as recorded, and it has no
way to write to the catalog. The assistant brings its own model; Terrane holds none and
no key.

## What you need

An estate: a folder with `10_MODEL` in it. `terrane init path/to/estate --sample`
makes one to try, a card issuer.

Terrane with its MCP extra, on the PATH the assistant's client starts
commands with:

    pip install "terrane[mcp]"

Each client below starts `terrane mcp --stdio` itself. The server reads
the estate, and puts its pictures and proposals in a folder for that
estate under the machine's temporary folder, never in the estate.

## Claude Code

Add this repository as a marketplace and install the plugin, in a
session:

    /plugin marketplace add matthewbakerthompson/terrane
    /plugin install terrane@terrane

It asks for the estate's folder. To try it from a checkout without
installing: `claude --plugin-dir plugins/terrane`, then
`/plugin configure terrane` to name the estate.

The plugin brings the server and one skill, which tells the model to
draw only what is recorded and to put a proposal's questions to you.

## Cursor

Copy `cursor/mcp.json` to `.cursor/mcp.json` in the estate's
repository, opened as the workspace. To read an estate somewhere else,
put its path in place of `${workspaceFolder}`.

## VS Code with GitHub Copilot

Copy `vscode/mcp.json` to `.vscode/mcp.json` in the estate's
repository, and use agent mode. To read an estate somewhere else, put
its path in place of `${workspaceFolder}`.

## A host that is a web page

The clients above start the server themselves. A host that is a page in
a browser connects to it over HTTP instead, and the browser lets the
page through only if the server names the page's origin:

    terrane --root path/to/estate mcp --allow-origin http://localhost:8080

Name each origin whole, and only pages you trust: the server has no
sign-in, so a page let in can read the catalog.

## Sending a proposal

Out of the box a proposal stops as a file and a picture. To let the
assistant send one for approval, add `--submit` to the server's
arguments: a branch is pushed to the estate's remote, from a clone, and
with `--submit github` a pull request is opened through `gh`. Nothing is
merged; that is the catalog owner's, in the repository's own review.

## What has been tried

The server has answered the MCP SDK's own client over stdio and over
HTTP, and three Claude models have run a set of twelve requests against
its tools (`50_ENGINE/tools/agent_eval`). Claude Code 2.1.330 validates
the plugin and the marketplace file, and started with the plugin it
loads it, registers the skill as `terrane:architecture-diagrams`,
connects to the server and lists its five tools. No conversation has
been had through it yet. With `--submit github` the server has opened
real pull requests on a private GitHub repository. The panel, with
the canvas in it, has been shown by the MCP project's reference host
for MCP apps; no assistant's own client has had it yet. The Cursor and VS Code files follow each
product's documented shape and have not been run in either. If one does not start, the client's MCP
log says why; the usual cause is `terrane` not being on the PATH the
client uses.
