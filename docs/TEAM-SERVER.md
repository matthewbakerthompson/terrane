# Running a team server

This page is for whoever deploys Terrane for a team and keeps it running.

`terrane serve` runs the Terrane app for a few people on one estate. People
open a web address, sign in with the account they already have, and edit
diagrams and records in the browser. They install nothing and need no git.
Each save becomes a commit under the person's name, pushed to one working
branch of your repository. **Propose** in the app takes that branch to a pull
request, and your main branch changes only when someone merges it.

The server has no sign-in of its own. Do not run it where anyone can reach it
without going through yours; [the section on that](#behind-your-sign-in) says
why.

## What it stores, and what it talks to

**It stores nothing you need to back up.** At start it clones the repository
into a temporary folder. Stopped and started again, it clones afresh. The
repository is the record.

**It listens on one port**, 8020 unless told otherwise, over plain HTTP. TLS
ends at the proxy in front of it.

**It talks to two things:**

- the proxy in front of it, which passes on people's requests;
- your git repository, to clone, fetch and push.

It calls no other service, and sends nothing anywhere else. The page it serves
loads everything from the server itself.

**It commits only what changes in four folders** at the top of the
repository: `10_MODEL/`, `30_VIEWS/`, `60_SOURCES/` and `library/`. It
pushes only the working branch, and never forces a push.

Off on a team server: rendering the generated pictures, importing from a folder
on the server, opening, starting or joining another estate, changing the
repository's ignore file from the app, and drafts kept outside the estate. The
app's history, log and changes between revisions are off too: look at those in
the repository.

## Before you start

The estate has to meet these, or the server stops with a sentence saying which
one it does not:

- `10_MODEL/model.yaml` is at the top of the repository, not in a folder
  inside it.
- The model loads. Run `terrane validate` first: errors that do not stop it
  loading let the server start, but Propose is refused until they are fixed.
- The estate's own library, if it has one, is in `library/`. An estate made by
  `terrane init` is already set up this way.
- The base branch exists.
- Each file is committed with the line endings the repository's
  `.gitattributes` asks for. Where one is not, git calls it changed in a new
  clone too, and the server stops with `the clone has changes that were never
  committed`. `git add --renormalize .` and a commit put that right.
- The repository clones within ten minutes, with its whole history. The limit is
  600 seconds and has no setting. Past it the server stops, and your platform
  will probably start it again and again.

Check too that the release you build satisfies `requires_terrane` in
`10_MODEL/model.yaml`. A release outside it is a validation error, so Propose
would be refused.

## The image

The [`Dockerfile`](../Dockerfile) at the top of this repository installs git
and one named release of the `terrane` package from PyPI, on
`python:3.12-slim`. It copies nothing from the folder it is built in. No
image is published; you build your own.

```bash
docker build --build-arg TERRANE_VERSION=<release> -t terrane-serve .
```

- `TERRANE_VERSION` has no default, so that you always know what you run.
  `terrane serve` came after 1.5.0; the build fails on a release that does not
  have it.
- `PYTHON_IMAGE` replaces the base image, for a registry of your own or a base
  that carries your certificates and pip settings.
- It runs as user 10001, not root, and holds no browser and no ssh client: give
  the repository's `https://` address.
- It needs to write to `/tmp` and nowhere else. It was run here with a
  read-only root file system and `/tmp` in memory. `/tmp` holds the clone with
  its whole history, uploads waiting to be brought in, and, while a Propose is
  worked out, two more copies of the four folders. A container that is restarted
  rather than replaced keeps its old clone and makes another beside it, so
  replace it.
- The sample estate (about 1,300 records) used about 60 MB of memory after a
  save and a Propose. Allow more for uploads: one request can be 64 MB.

To upgrade, build with the new release and replace the container.

## Settings

Each is an environment variable, or an option of the same meaning.

| Variable | Option | What it is |
|---|---|---|
| `TERRANE_REPOSITORY` | `--repository` | The repository's address, as git clones it. Required. |
| `TERRANE_USER_HEADER` | `--user-header` | The request header your sign-in puts the person's name in. Required. |
| `TERRANE_ALLOW_HOST` | `--allow-host` | The host name people type to reach the app, or several with commas. Needed in practice: a request for any other name is refused. |
| `TERRANE_BASE` | `--base` | The branch work is reviewed into. Default `main`. |
| `TERRANE_WORKING` | `--working` | The branch saves are pushed to. Default `terrane/working`. It cannot be the base branch. |
| `TERRANE_HOST` | `--host` | The address it listens on. Default `0.0.0.0`, every address. The image's own health check asks `127.0.0.1`, so leave it there too. |
| `TERRANE_PORT` | `--port` | The port. Default 8020. The image's own health check asks 8020, so leave it there. |
| `TERRANE_INTO` | `--into` | The folder to clone into, which must be empty or not there yet. Default: a new temporary folder. Best left unset: a second start in the same folder is refused, because the first clone is in it. |

A variable that is set but blank stops the server rather than falling back to
the default. Leave out what you do not use.

Without `TERRANE_ALLOW_HOST` the server starts and its health check passes, but
it answers only to `127.0.0.1`, `localhost` and `::1`, so everyone who opens it by
its real name gets a 403. A line at start says which names it answers on.

`PYTHONUNBUFFERED=1` is set in the image so that the lines printed at start
reach the log at once. Set it yourself if you run `terrane serve` without the
image.

## Exactly one copy

Run one instance: no autoscaling, no second replica.

Two copies would each clone the working branch and push to it. Nothing would be
overwritten, because neither forces a push, but after one saves the other's
saves are refused until someone presses Get latest there.

A rolling deployment runs the old and the new copy together for a moment. If
someone saves on the old one in that time, the new one refuses the next save
and asks for Get latest. Pressing it once puts that right. To avoid it, stop
the old copy before starting the new one.

## Behind your sign-in

The server believes the name in `TERRANE_USER_HEADER`. Anyone who can reach
its port directly can put any name in that header, and their changes would be
committed under it. So:

- Put it behind a proxy that signs people in, and let nothing else reach the
  port.
- The proxy must set the header itself and remove any copy that came with the
  request. A request that carries it twice is refused.
- Keep it inside your network.
- Decide at the proxy who may use it. Everyone the proxy lets in can read and
  edit the whole estate; the app has no roles.

Two more things the proxy has to get right:

- **The host name.** The server compares the request's `Host` with
  `TERRANE_ALLOW_HOST`, and a change's `Origin` with its `Host`. A proxy that
  rewrites `Host` to an inner name breaks saving. Pass on the name the person
  typed.
- **The person's name.** Send it in plain ASCII, or send an email address.
  Accented and non-Latin letters may arrive garbled in the commit.

The header's value is the commit's author. An email address is used as both
name and email, so a commit reads `ada@example.org <ada@example.org>`. For any
other name the email is made up, ending in `@users.invalid`. The committer is
always `Terrane <terrane@localhost.invalid>`.

## How git signs in

Terrane never asks for a credential, reads one or stores one. Git signs in, with
a credential helper you give it.

**Do not put a token in the repository's address.** An address with a password
in it (`https://name:token@host/...`) is refused. A token given as the user name
alone (`https://token@host/...`) is not noticed, and it would be written into
the clone's configuration. A plain user name, as in the
`https://org@dev.azure.com/...` that Azure DevOps shows, is fine.

A helper that reads the token from a mounted file, set through git's own
environment variables:

```text
GIT_CONFIG_COUNT=1
GIT_CONFIG_KEY_0=credential.https://dev.azure.com.helper
GIT_CONFIG_VALUE_0=!f() { test "$1" = get && echo username=terrane && echo "password=$(cat /mnt/secrets/git-token)"; }; f
```

The host in the key limits the token to that host. Git reads the file again each
time it signs in, so a token replaced in the file is used from the next save,
with no restart. This was tried here with the image, against a git server that
asks for a password.

Git also reads its usual variables, such as `HTTPS_PROXY` and `GIT_SSL_CAINFO`.

### What the identity may do

Give the server an identity of its own, which can:

- read the repository;
- push to the working branch, and to no other branch.

It needs no right to the base branch, no right to bypass its policy, no right to
force a push and no right to open pull requests. Leave the base branch's policy
as it is.

If the working branch is not there, the server creates it from the base branch
and pushes it, which needs the right to create a branch. **Better to create the
branch yourself first.** In Azure DevOps the person or service that creates a
branch is given extra rights on it, Force push among them. With the branch made,
allow the identity **Read** on the repository and **Contribute** on that branch.

The working branch must take a direct push, so do not require a pull request on
it. A rule that checks commit authors' email addresses, or requires signed
commits, also refuses the server's pushes: its commits are not signed, and its
merge commits are by `terrane@localhost.invalid`.

## Example: Azure Container Apps

**This example has not been run.** It was written from Microsoft's
documentation in December 2026. The image was run on Docker only, with a
stand-in for the sign-in header. Neither a real Azure DevOps project nor a real
sign-in proxy was tried. Test it before you rely on it, and check the points at
the end of this section.

**The network.** Two settings decide who can reach the app, and the names
mislead. Create the *environment* as internal, so it has no public address, and
set the *app's* ingress to external, which then means "from the virtual network".
An app with internal ingress is reachable only from other apps in the same
environment, so your people would get a 404.

```bash
az containerapp env create --name <environment> --resource-group <group> \
  --infrastructure-subnet-resource-id <subnet-id> --internal-only true
```

**The app.** `terrane.yaml`:

```yaml
identity:
  type: UserAssigned
  userAssignedIdentities:
    "<managed-identity-id>": {}
properties:
  environmentId: "<environment-id>"
  configuration:
    activeRevisionsMode: Single
    ingress:
      external: true          # from the virtual network: the environment is internal
      targetPort: 8020
      allowInsecure: false
    secrets:
      - name: git-token
        keyVaultUrl: "https://<vault>.vault.azure.net/secrets/<secret>"
        identity: "<managed-identity-id>"
  template:
    containers:
      - name: terrane
        image: "<registry>/terrane-serve:<release>"
        resources:
          cpu: 0.5
          memory: 1Gi
        env:
          - name: TERRANE_REPOSITORY
            value: "https://dev.azure.com/<organization>/<project>/_git/<repository>"
          - name: TERRANE_USER_HEADER
            value: X-MS-CLIENT-PRINCIPAL-NAME
          - name: TERRANE_ALLOW_HOST
            value: "<the app's host name>"
          - name: GIT_CONFIG_COUNT
            value: "1"
          - name: GIT_CONFIG_KEY_0
            value: credential.https://dev.azure.com.helper
          - name: GIT_CONFIG_VALUE_0
            value: '!f() { test "$1" = get && echo username=terrane && echo "password=$(cat /mnt/secrets/git-token)"; }; f'
        volumeMounts:
          - volumeName: secrets
            mountPath: /mnt/secrets
        probes:
          - type: Startup       # the tenth question is at 10 + 9 x 75 = 685 seconds: the clone's 600, and the model's load
            httpGet: { path: /healthz, port: 8020 }
            initialDelaySeconds: 10
            periodSeconds: 75
            failureThreshold: 10
            timeoutSeconds: 5
          - type: Liveness
            httpGet: { path: /healthz, port: 8020 }
            periodSeconds: 30
            timeoutSeconds: 5
          - type: Readiness
            httpGet: { path: /healthz, port: 8020 }
            periodSeconds: 10
            timeoutSeconds: 5
    scale:
      minReplicas: 1
      maxReplicas: 1
    volumes:
      - name: secrets
        storageType: Secret
        secrets:
          - secretRef: git-token
            path: git-token
```

```bash
az containerapp create --name <app> --resource-group <group> --yaml terrane.yaml
```

A private registry also needs a `registries` entry under `configuration`.

The startup probe asks only every 75 seconds because Microsoft's reference allows
at most 10 failures. A small repository is up before the first question, at 10
seconds; one that is not waits for the next.

**The sign-in.** Register an application in Microsoft Entra ID as
[Microsoft's page](https://learn.microsoft.com/en-us/azure/container-apps/authentication)
describes, then turn on the built-in sign-in and require it:

```bash
az containerapp auth microsoft update --name <app> --resource-group <group> \
  --client-id <id> --client-secret <secret> --tenant-id <tenant> --yes
az containerapp auth update --name <app> --resource-group <group> \
  --enabled true --unauthenticated-client-action RedirectToLoginPage
```

By default anyone in your tenant can then sign in. Require assignment on the
Entra application and assign the people who should have it. Turn the sign-in on
before you tell anyone the address: until then the server refuses everyone who
sends no name, but would believe a name that somebody made up.

**Things to check on your platform:**

- **The app's name has to resolve.** By Microsoft's documentation an internal
  environment's default domain is not in public DNS: it needs a private DNS zone
  for that domain, linked to the virtual network, with a record that points at the
  environment's static address. Without one, people's browsers do not find the
  app.
- While the repository is being cloned nothing answers on the port. See what the
  platform shows a new revision as in that time; we expect provisioning or
  activating.
- Send a request with a made-up `X-MS-CLIENT-PRINCIPAL-NAME` header and see
  that the name is not taken. Microsoft documents that outside requests cannot
  set it.
- See that user 10001 can read the mounted token.
- Make one save and look at the commit's author.
- See that `/healthz` turns the probes green with the sign-in on.
- A changed secret reaches a running app only when its revision is restarted, by
  Microsoft's documentation. A restart loses no saved work.

## Health and logs

`GET /healthz` answers `ok` with no sign-in and for any host name, and says
nothing about the estate. It means the server is up. It does not check that the
repository can be reached.

Until the clone is done and the model is loaded, nothing answers on the port.
Nothing is logged until the clone is done; then comes the first of the lines
below, and the others once the model is loaded. Meanwhile Docker shows the
container as `health: starting`, and a probe fails to connect. For a repository
that takes minutes to clone, that is not a fault.

Logs go to standard output and standard error. The server is ready once these
lines appear:

```text
Team server on port 8020: saves go to the branch terrane/working, to be reviewed into main
Architecture model app
  estate  /tmp/terrane-serve-js6_iaoh
  model   1296 entities, 61 views

  http://0.0.0.0:8020
  answers on 127.0.0.1, localhost, ::1, terrane.example.org; a request for any other name is refused (403)
```

After that there is a line for each request, with its path and status. These
lines can name records, by id. They carry no time and no person's name: take the
time from your platform, and who changed what from the repository's history.

A repository's user name, password or token is cut from anything git says before
it is logged. The repository's host name can still appear. When the repository
refuses a push, its own words are logged with any web address taken out.

| Log line | What it means |
|---|---|
| `error: git clone failed: ...` and the server stops | The address, the network or the credential is wrong. `could not read Username` means git was given no credential. |
| `error: git clone took longer than 600 seconds` and the server stops | The repository is too large or the network too slow for the ten minutes a clone is given. Try the same `git clone` from the same network. |
| `The team server did not start: ...` and the server stops | The sentence says why. `the clone has changes that were never committed` right after a clone is about [line endings](#before-you-start). |
| `not saved: ...`, `not taken in: ...` or `not proposed: ...` | A save, Get latest or Propose failed, with the reason the person was given. [The table below](#when-something-is-not-saved) says what to do. The next line with a 503 is the request. |
| `the counts are of the last fetch: ...` | The repository could not be reached to count new commits. If it repeats, saves will fail too. |
| `a change that was not saved could not be put back yet: ...` | Git failed while undoing a save. The server tries again before the next save. If it repeats, restart it. |
| `changes in the clone that no save made were discarded: ...` | Something other than the app changed files in the clone, and they were put back as committed. The line names up to twenty of them. |
| `no picture of the changes proposed: ...` | Propose went ahead without its picture, most likely for want of space in `/tmp`. |

While the app is open in someone's browser, the server asks the repository for
new commits at most once a minute.

## Working day to day

**Saves.** "Saved" means pushed: the commit is in the repository before the page
says so. A save takes a second or two, and people's saves are taken one at a
time. Drawing on the canvas saves by itself as you go, so a session makes many
small commits.

**Pages wait for a save.** Until a save is pushed, or undone, everyone else's
pages wait for it, so that nobody sees or builds on a change that turns out not
to be saved. That is about as long as the save takes, and Get latest holds pages
in the same way while it takes changes in. A save in its turn waits for the pages
being answered when it comes.

**Get latest** takes in what was merged into the base branch, and anything
pushed to the working branch by hand. The button shows how many commits are
waiting. It takes in both or neither: when the base branch conflicts, what was
pushed to the working branch by hand is not taken in either, and saves go on
answering "press Get latest" until the conflict is
[settled in git](#settling-a-conflict).

**Propose** checks the estate, lists the files that changed and opens your
repository's page for a new pull request with both branches filled in. The
person creates it there under their own account. For a host other than Azure
DevOps or GitHub it names the two branches instead. A pull request that is
already open follows the working branch, so later saves join it.

**One working branch is shared.** Everyone's unfinished work travels in the same
pull request.

**Two people on one diagram.** The second person's save is refused, and the page
offers **Reload**, which takes the other person's version, or **Keep mine**,
which saves over it. This covers diagrams. For a record, the last save stands,
and nobody is asked.

### Merging the pull request

**Complete it with an ordinary merge commit.** Azure DevOps calls this Merge (no
fast forward), and GitHub Create a merge commit. It keeps the working branch's
own commits in the base branch's history, so git knows that work is merged. Get
latest then takes the merge in without a conflict, even if someone went on
drawing in the meantime, and the number on Propose goes back to zero and counts
only what comes after: new saves, and a commit of Get latest's own when it had
two sides to join.

The base branch's history then holds every small save. To read it a pull request
at a time, use `git log --first-parent`.

Do not let the pull request delete the working branch: the next save would have
to create it again, and an identity that may not create branches cannot.

**If your policy requires another merge type.** Squash commit, Rebase and
fast-forward, and Semi-linear merge put new commits on the base branch in place of
the working branch's own, so git cannot tell that the work is merged. That has
two costs:

- If anyone changes the same lines after the merge and before Get latest is
  pressed, Get latest finds a conflict, and nobody can take in anything until it
  is [settled in git](#settling-a-conflict). The canvas saves by itself, so one
  person drawing through the merge is enough. Ask everyone to stop, merge, press
  Get latest, and then go on.
- The number on Propose never goes back to zero. The list Propose shows is right
  again once Get latest has been pressed.

A rebase must also leave the working branch itself alone. If it rewrites that
branch, saves are refused until the server is restarted.

## When something is not saved

The page says **Not saved**, with the reason. The change is not in the
repository, and the server has undone its own copy. What the person typed or drew
is still on their page.

Tell people to keep the page open. Once the cause is fixed, a diagram's changes
are sent again with the next edit or with Get latest; a form is saved with its
own button. Closing or reloading the page loses them.

| What the page says | What to do |
|---|---|
| `Git push failed: ...` | Where the repository refused the push by a rule of its own, its words follow: change what they name. Otherwise check that the repository can be reached, that the token has not expired, and that the identity may still push to the working branch. |
| `Git push took longer than 30 seconds` | The repository is slow or hanging. A push has 30 seconds, and the question whether it arrived after all has 30 more, so one failed save can hold everyone's saves and pages for about a minute. |
| `The working branch has changes that are not here yet; press Get latest` | Someone pushed to the working branch by hand, or a second copy of the server is running. Press Get latest. Propose is refused for the same reason. |
| `The clone has work on terrane/working that was never sent; clone it afresh` | The working branch was rewound or rewritten on the repository. All saves are refused once the server has seen it, within a minute or so; a save before that can push the removed commits back. Restart the server: it clones the branch as it is now. |
| `The repository ignores the name ...` | The record's file name matches a line in the repository's `.gitignore`. Use another id, or change the ignore file through a pull request. |
| `Not taken in: git fetch failed: ...`, `git fetch took longer than 60 seconds` or `git push failed: ...` | Nothing was taken in. Check the repository, the token and the right to push, as for a save, then press it again. |
| `Not taken in: the working branch changed again meanwhile; press Get latest again` | Someone pushed by hand while it ran. Press it again. |
| `Nothing was taken in. These files were changed in two places` | A conflict: see [below](#settling-a-conflict). |
| `Someone else changed this diagram` | Two people were on it. Choose Reload or Keep mine, or load it as it is now from the panel. |
| `10_MODEL/model.yaml: ... Keep the estate's library in library/`, or `10_MODEL/model.yaml could not be read: ...` | Get latest did take in what was merged, and with it a change that moved the estate's library out of the folders the server commits, or a `model.yaml` that does not read. Every save is refused until that is put right. Fix `model.yaml` in the repository, then press Get latest. |
| `sign in` | The request came without the person's name. Their session ended, or the proxy is not setting the header. |
| `the server's answer could not be read`, or the browser's own words for a failed request | Something in front of the server answered instead: a gateway's error page, or a sign-in whose session has ended. The change may or may not have been saved. Open the app in a second tab, sign in there, then save again in the first. |
| `this address is not one the app answers on` | The host name is missing from `TERRANE_ALLOW_HOST`. |
| `a change comes from the app's own page` | The proxy changed `Host`, so it no longer matches the page's address. |

Three limits to know about:

- A file that `.gitignore` already covers and that is already in the server's
  clone can be changed without anything saying that the change was not committed.
  Do not ignore files inside the four folders.
- An uploaded file waiting to be brought in, or the Undo of a change made to many
  records at once, can be lost when the push that carried it fails. Upload the
  file again, or make the change by hand.
- A pushed commit whose answer was lost on the network can be reported as not
  saved, if the repository then cannot be asked. Get latest shows what is there.

### Settling a conflict

When Get latest finds the same lines changed on both sides, it takes in nothing
and names the files. Someone who knows git settles it:

```bash
git clone <repository> && cd <repository>
git checkout terrane/working
git merge origin/main
# edit the files named, then:
git add <the files> && git commit
git push origin terrane/working
```

Then press Get latest in the app. Never force a push to the working branch.

If the push is refused because someone saved meanwhile, take their save in and
push again: `git pull --no-rebase origin terrane/working`, then the same
`git push`.
