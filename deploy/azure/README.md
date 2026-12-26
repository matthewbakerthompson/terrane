# Terrane in your own Azure, and in Microsoft 365 Copilot

One container in your subscription, at one https address. Copilot asks it
about your architecture; a diagram it draws opens in the browser on the
canvas. Everyone signs in with your Entra ID, the catalog stays in your git
repository, and nothing leaves your tenant. The language model is your
Copilot's: the server holds none, and no key for one.

| Address | Who comes | How they are let in |
|---|---|---|
| `/mcp` | Copilot, or any assistant that speaks MCP | The person's Entra token, checked by the server on every call |
| everything else | A browser, from a diagram's link | Your sign-in page, by Container Apps |

Nobody can change the catalog there. A diagram is saved as a draft, and a new
record becomes a pull request that a person approves in your repository.

**What has been tried.** The image, built and run with the sample estate: the
token check with tokens signed for the test, the pictures, and the canvas
behind the sign-in header. The package, against Microsoft's published schemas.
The template compiles. The deployment itself and Copilot calling it have not been
run by us in a tenant: they follow Microsoft's documentation, and the steps
say where to check.

This is for asking questions and drawing. For a few people who edit the model
together, run [a team server](../../docs/TEAM-SERVER.md) instead;
[the three ways to run Terrane](../../docs/README.md#three-ways-to-run-it) are
compared side by side.

## What you need

* An Azure subscription, with leave to make a resource group and assign a role in it.
* Leave to register an app in Entra ID, and an administrator to consent to it.
* The estate in a git repository, on Azure DevOps or GitHub.
* A token for that repository that can read it, push a branch and open a pull
  request. On Azure DevOps, a personal access token with **Code: Read & write**
  and **Pull Request Threads**. Protect the main branch so that nothing merges
  without a review: that is what makes a proposal a proposal.
* Copilot licenses, and custom app upload allowed for whoever tries it first.

## 1. The image

In a clone of this repository, from the `deploy/azure` folder, with a registry
of your own:

```bash
az group create --name terrane --location eastus
az acr create --resource-group terrane --name YOURREGISTRY --sku Basic
az acr build --registry YOURREGISTRY --image terrane:1 .
```

The image installs Terrane 1.6 or later from PyPI. To use a build of your own,
put its `.whl` file in `wheels/` here first (from the repository's root,
`pip wheel . --no-deps --wheel-dir deploy/azure/wheels`).

## 2. The app registration

```bash
APP_ID=$(az ad app create --display-name "Terrane" --sign-in-audience AzureADMyOrg --query appId -o tsv)
az ad app update --id $APP_ID --identifier-uris "api://$APP_ID"
az ad sp create --id $APP_ID
az ad app credential reset --id $APP_ID --display-name browser --query password -o tsv
```

The last line prints the client secret once; keep it for step 3. Then, in the
Entra admin center under **App registrations**, **Terrane**:

* **Expose an API**, **Add a scope**: `access_as_user`, for admins and users.
* **Expose an API**, **Add a client application**:
  `ab3be6b7-f5df-413d-ac2d-abf1e3fd9c0b`, which is the store Copilot signs in
  through, with the scope ticked.
* **Enterprise applications**, **Terrane**, **Permissions**: grant admin
  consent. Under **Properties**, set **Assignment required** to Yes and assign
  the people or groups who may use it, or everyone in the tenant can.

## 3. The server

```bash
az deployment group create --resource-group terrane --template-file main.bicep \
  --parameters image=YOURREGISTRY.azurecr.io/terrane:1 registry=YOURREGISTRY clientId=$APP_ID \
               estateRepository=https://dev.azure.com/ORG/PROJECT/_git/REPOSITORY \
  --query properties.outputs
```

It asks for the git token and the client secret, so neither is in your shell's
history. For an estate on GitHub add `submit=github`; for one in a folder of
its repository, `estateFolder=that/folder`.

It prints three addresses. In the app registration under **Authentication**,
add a **Web** platform with two redirect addresses, `signInRedirect` as
printed and
`https://teams.microsoft.com/api/platform/v1.0/oAuthConsentRedirect`, and tick
**ID tokens**.

Check it:

* `https://YOUR-ADDRESS/healthz` says `ok`.
* `https://YOUR-ADDRESS/` asks you to sign in, and then says `not here`: the
  canvas is still off, and step 4 turns it on. The server takes the name the
  sign-in page puts on a request, so it must not run before that page does.
* `curl -i -X POST https://YOUR-ADDRESS/mcp` answers 401.

## 4. The sign-in for Copilot

In the [Teams developer portal](https://dev.teams.microsoft.com/tools), under
**Tools**, **Microsoft Entra SSO client ID registration**, register a client:

* Base URL: the `assistants` address
* Client ID: the app registration's
* Scope: `access_as_user`
* Restrict usage by org: your organization only

It gives back a registration id, for step 5, and an **Application ID URI**.
That URI is what Copilot's tokens are issued for, so it goes in two places:

```bash
az ad app update --id $APP_ID --identifier-uris "api://$APP_ID" "THE-URI-IT-GAVE"
```

and the deployment of step 3 again, with
`audiences="api://$APP_ID THE-URI-IT-GAVE" canvas=true` added. The address now
shows the estate once you have signed in. Give both on every deployment after
this one.

## 5. The agent

```bash
pip install "terrane>=1.6"
terrane copilot --url https://YOUR-ADDRESS --auth THE-REGISTRATION-ID --publisher "Your organization"
```

To try it yourself, open Teams, **Apps**, **Manage your apps**, **Upload an
app**, and choose `terrane-copilot.zip`. For everyone, an administrator
uploads it in the Microsoft 365 admin center under **Agents**. When you upload
it again, give a higher `--package-version`.

Then ask it in Copilot: *What breaks if* one of your systems *goes down?*

## Keeping it

* **The estate** is brought up to date every five minutes (`PULL_MINUTES`), so
  a merged proposal is in the next answers.
* **A new Terrane**: build the image under a new tag and deploy with it. The
  agent package stays, since Copilot reads the tools from the server.
* **Another assistant** that signs in with Entra ID uses the same `/mcp`.
* **The git token expires.** Deploy again with a new one.
* **Drafts are shared.** A diagram's link opens for anyone who can sign in, to
  change as well as to see. Nothing clears old ones.
* **A name of your own**: bind it with `az containerapp hostname add` and
  `az containerapp hostname bind`, then deploy with `customHost` and
  `customCertificate` (its id, from `az containerapp env certificate list`),
  and change the redirect address, the Teams registration's base URL and the
  agent package to it.
* **Cost**: one container of one CPU and 2 GB that is always up, a registry, a
  small file share and its logs.

## When something does not work

| What you see | Where to look |
|---|---|
| Copilot says it cannot sign in | The Application ID URI from step 4 is missing from the registration or from `audiences` |
| 401 from `/mcp` with a token | The token's `aud`, `tid` or `scp` is not what the server was given; decode it at jwt.ms |
| "this address is not one the app answers on" | The name people use is not `PUBLIC_URL`; give a name of your own as `customHost`, as above |
| "not here" after signing in | `canvas=true` was not given on the last deployment |
| Answers are out of date | The log says "the estate was not brought up to date", and why |
| The container does not start | `az containerapp logs show --name terrane --resource-group terrane`: usually the clone was refused |
