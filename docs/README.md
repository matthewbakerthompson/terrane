# The guides

Start with what you want to do.

| I want to | Read |
|---|---|
| Try it on my machine | [Try it](../README.md#try-it) |
| Start my organization's own model | [Adopting it](../00_METHOD/AAC-15_ADOPTING.md): the first day, week and month |
| Understand how the model is built | [How the model is built, and why](../00_METHOD/AAC-18_HOW_THE_MODEL_IS_BUILT.md) |
| Draw a diagram: cloud, data model, UML, sequence, process or flow chart | [Drawing a diagram](DIAGRAMS.md) |
| Write a view, so a diagram draws itself from the model | [Views](../00_METHOD/AAC-04_VIEWS.md) |
| Find my way around the app | [The app](../80_APP/README.md) |
| Bring in a spreadsheet, a CMDB or LeanIX | [The first week: the inventory](../00_METHOD/AAC-15_ADOPTING.md#the-first-week-the-inventory) |
| Bring in a Visio, draw.io, ArchiMate or Mermaid drawing | [What a team already has, read in](../00_METHOD/AAC-17_DRAWING_FROM_PYTHON.md#what-a-team-already-has-read-in) |
| Connect Backstage | [Terrane and Backstage](BACKSTAGE.md) |
| Compare with ServiceNow, or write CSDM tables | [ServiceNow](../00_METHOD/AAC-06_CMDB_RECONCILIATION.md) |
| Ask Claude, Cursor or GitHub Copilot in VS Code | [Terrane for an assistant](../plugins/terrane/README.md) |
| Ask Microsoft 365 Copilot | [Terrane in your own Azure](../deploy/azure/README.md) |
| Share one model with my team in a browser | [Running a team server](TEAM-SERVER.md) |
| Look up a command | [The command reference](COMMANDS.md) |
| See what changed in a release | [The changelog](../CHANGELOG.md) |

The method, chapter by chapter, starts at [AAC-01](../00_METHOD/AAC-01_OVERVIEW.md).

## Three ways to run it

All three read the same model from the same repository, and you can use more
than one.

| | On your own machine | For a team | For Microsoft 365 Copilot |
|---|---|---|---|
| Command | `terrane app` | `terrane serve` | `terrane mcp --public-url` |
| Who it is for | One person with a copy of the repository | A few people who edit together and install nothing | Anyone in the organization who asks questions |
| How people sign in | They do not; only this machine can reach it | Your own sign-in proxy | Microsoft Entra ID |
| Can it change the model | Yes, in your copy; you commit it | Yes; each save is a commit on a working branch, and a pull request takes it to main | No; a new record is sent as a pull request |
| Where a diagram goes | The model's repository | The model's repository | A draft on the server, open to anyone who signs in and has its link |
| Where it runs | Your machine | One container, anywhere | One container in your Azure |
| Guide | [Try it](../README.md#try-it) | [TEAM-SERVER.md](TEAM-SERVER.md) | [deploy/azure](../deploy/azure/README.md) |

An assistant in an editor (Claude Code, Cursor, VS Code) needs none of the
servers: it starts `terrane mcp --stdio` itself, on your machine
([how](../plugins/terrane/README.md)).

Some of this needs Terrane 1.6 or later: `terrane serve`, the Copilot server, an
assistant drawing from a description, and `terrane backstage check` and `export
backstage --docs`. `terrane --version` says what you have, and `pip install
--upgrade terrane` brings the latest.
