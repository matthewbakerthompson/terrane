# Security

Terrane runs in four ways, and each has its own boundary:

| | Who can reach it | What it can write |
|---|---|---|
| `terrane app` | Your own machine only; it has no sign-in | The model's folder |
| `terrane serve`, for a team | People your sign-in proxy lets through | One working branch of the model's repository |
| `terrane mcp`, for an assistant | Your own machine; on a public address, people with a Microsoft Entra ID token | Drafts, and a pull request when it was started with `--submit` |
| The read-only site | Anyone who can open its address | Nothing |

Terrane itself sends the model only to the git repository you give it. With
`terrane mcp`, what the assistant reads goes to that assistant and to whatever
language model it uses.

The things most worth reporting are ways past those sign-ins, and ways a model
file, an import or a request could read or write outside the model's folder, run
code, or put markup into someone else's page.

Report a vulnerability privately through
[GitHub's private vulnerability reporting](https://github.com/matthewbakerthompson/terrane/security/advisories/new),
not in a public issue.
