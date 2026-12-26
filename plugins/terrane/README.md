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

## What to ask

**About what is recorded.** It searches the model and answers from it:

- "What does the card ledger talk to?"
- "What breaks if the card ledger goes down?"
- "Draw the systems behind card servicing."
- "Put fraud scoring on that diagram and take the data warehouse off."

**For a drawing of something nobody has recorded.** Name the kind you want and
go on asking for changes. The reply always says it is a drawing and not the
catalog:

- Cloud architecture: "Draw an AWS architecture for a three-tier web app."
- Entity relationship: "Model the data for orders, customers and products."
- UML class: "Draw the classes for a library that lends books."
- Sequence: "Show the sequence when a card payment is declined."
- Process: "Show the refund process, with who does each step."
- Flow chart: "Draw a flow chart for deciding whether to retry a failed job."

**To add something for real.** "Propose a new system called Loyalty Hub, owned by
Digital, that reads from the card ledger." It asks about anything that may
already be there, shows the change, and waits for you. What happens next is
under [Sending a proposal](#sending-a-proposal).

Drawing from a description needs Chrome or Edge on the machine the server runs
on. Without one, the diagram is drawn when you open its link.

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

In a session, add this repository as a marketplace and install the plugin:

    /plugin marketplace add matthewbakerthompson/terrane
    /plugin install terrane@terrane

Then name your model's folder. The plugin reads nothing until you do:

    /plugin configure terrane@terrane

The same three from a terminal:

    claude plugin marketplace add matthewbakerthompson/terrane
    claude plugin install terrane@terrane
    claude plugin configure terrane@terrane

To try it from a checkout without installing, start Claude Code with
`claude --plugin-dir plugins/terrane`, then run `/plugin configure terrane`.

The plugin brings the server and one skill, which tells the model never to pass
off what is not recorded as recorded, and to put a proposal's questions to you.

## Cursor

Save this as `.cursor/mcp.json` in the estate's repository (it is
[`cursor/mcp.json`](cursor/mcp.json) here), and open that repository as the
workspace. To read an estate somewhere else, put its path in place of
`${workspaceFolder}`.

```json
{
  "mcpServers": {
    "terrane": {
      "type": "stdio",
      "command": "terrane",
      "args": ["--root", "${workspaceFolder}", "mcp", "--stdio"]
    }
  }
}
```

To check it, ask what one of your systems talks to. The reply should show that
a terrane tool was used.

## VS Code with GitHub Copilot

Save the same text as `.vscode/mcp.json` in the estate's repository, with
`"servers"` in place of `"mcpServers"` (it is [`vscode/mcp.json`](vscode/mcp.json)
here), and use agent mode. Check it the same way.

## A host that is a web page

The clients above start the server themselves. A host that is a page in
a browser connects to it over HTTP instead, and the browser lets the
page through only if the server names the page's origin:

    terrane --root path/to/estate mcp --allow-origin http://localhost:8080

Name each origin whole, and only pages you trust: the server has no
sign-in, so a page let in can read the catalog.

## Microsoft 365 Copilot

Copilot calls a server at an https address, signed in as the person asking.
[Terrane in your own Azure](../../deploy/azure/README.md) has the steps. Any
other assistant that signs in with Entra ID can use the same address.

## Sending a proposal

Out of the box a proposal stops as a file and a picture. To let the assistant
send one for approval once you have said so, add `--submit` to the server's
arguments:

| Argument | What happens |
|---|---|
| `--submit none` | A branch is pushed to the model's repository, and no more |
| `--submit github` | A pull request is opened as well, through `gh` |
| `--submit azure` | A pull request is opened on Azure DevOps, with the credential git already has for the repository |

Nothing is merged: that is for the catalog's owner, in the repository's own
review.

## What has been tried

The server has answered the MCP SDK's own client over stdio and over
HTTP, and three Claude models have run a set of twelve requests against
its tools (`50_ENGINE/tools/agent_eval`). Claude Code 2.1.330 validates
the plugin and the marketplace file, and started with the plugin it
loads it, registers the skill as `terrane:architecture-diagrams`,
connects to the server and listed the five tools it then had. A
conversation has been had through it: a search, an editable diagram and a
proposal. The diagrams drawn from text have been drawn through the server,
all six kinds, two of them changed, with the canvas open on one following;
they have not been asked for by a person in a client yet. With `--submit github` the server has opened
real pull requests on a private GitHub repository. The panel, with
the canvas in it, has been shown by the MCP project's reference host
for MCP apps; no assistant's own client has had it yet. The Cursor and VS Code files follow each
product's documented shape and have not been run in either. If one does not start, the client's MCP
log says why; the usual cause is `terrane` not being on the PATH the
client uses.
