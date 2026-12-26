# Terrane and Backstage

Backstage knows the software each team ships. Terrane knows the systems that
software belongs to, and how they connect. This guide joins the two:

* Backstage's components, their owning teams and what they depend on come
  into Terrane, so they show on its diagrams and in impact analysis.
* Terrane's diagrams go onto Backstage's own pages.
* Each service's pipeline checks that its Backstage file and the model agree.

Terrane never writes to Backstage. You need read access to its catalog, and a
repository Backstage can read for the pages.

The pages and the pipeline check (steps 4 and 5) need Terrane 1.6 or later.

Run these commands in your model's folder. Every setting they use is described
in [`60_SOURCES/backstage`](../60_SOURCES/backstage/README.md); the reasoning
is in [AAC-06](../00_METHOD/AAC-06_CMDB_RECONCILIATION.md#backstage-a-second-reconciled-source).

## 1. Settings, if you need them

Everything below works with no settings. Write
`60_SOURCES/backstage/source.yaml` when your teams use lifecycle words of
their own, or keep their teams and APIs in Backstage already:

```yaml
tool: backstage
namespace: default
# Only if your teams use words other than experimental, production and
# deprecated. This replaces the usual list, so name every word you use.
lifecycles:
  production: Active
  beta: Proposed
  sunset: Deprecated
# Your teams already live in Backstage, so Terrane publishes only these.
publish: [Domain, System]
```

## 2. Compare, writing nothing

Save the catalog to a file outside the repository, or read it from the
backend's address. The access token goes in the environment variable
`BACKSTAGE_TOKEN` and nowhere else;
[how to set it safely](../60_SOURCES/backstage/README.md#getting-a-catalog).

```bash
terrane backstage drift --url https://backstage.example.com --out ../backstage-drift
```

Open `drift_report.md` in that folder. The rows to deal with first are the
Systems, because a component comes in only when its System is linked to one in
the model:

| The report says | What to do |
|---|---|
| A System has exactly the same name as one of yours | Nothing. The pull links them |
| `CANDIDATE_MATCH`: the names are close | If they are the same thing, add the entity the row names to your system's file: `backstage_ref: system:default/card-servicing` |
| `HELD_BACK` | The row says what the component lacks: a system, an owner or a lifecycle word |
| `CONNECTION_MISSING`: two systems whose software says they talk, with no connection in the model | Record the connection, or ask the team |

## 3. Bring the components in

See it first, then do it:

```bash
terrane backstage pull --url https://backstage.example.com --dry-run --picture ../pull.svg
terrane backstage pull --url https://backstage.example.com
terrane validate
```

Commit what changed. Run it again whenever you like: a pull of the same
catalog writes nothing. A component that has gone from Backstage is marked
Retired, not deleted, and a pull that would retire more than a fifth of them
stops and asks for `--confirm-retire`.

To see a system's software, click the system on any diagram and open its
**Software Components** diagram from the details panel, and
`terrane impact` follows the software's own dependencies.

## 4. Put the diagrams on Backstage's pages

```bash
terrane export backstage --docs --out ../architecture-portal
```

This writes `catalog-info.yaml` and a TechDocs site under
`../architecture-portal/backstage/`: a page for each product and system with
its architecture diagram, what it calls and what calls it, its data and its
software. No plugin is needed.

1. Commit that folder to a repository Backstage can read.
2. In Backstage's `app-config.yaml`, allow the kinds it holds. A stock
   Backstage refuses `Domain` and `Group`:

   ```yaml
   catalog:
     rules:
       - allow: [Component, System, API, Resource, Location, Domain, Group]
   ```

3. Register the `catalog-info.yaml`.

Each System's **Docs** tab then opens on its own diagram. The pictures are as
fresh as the last export, so run it wherever the model's own checks run.

A system Backstage already has under another name is not written out twice.
The site's page "Pages to turn on" lists the two lines its team adds to have
the diagram on their own entry.

## 5. Check each service in its own pipeline

With the model's repository checked out beside the service's:

```bash
pip install "terrane>=1.6"
terrane --root ../architecture backstage check catalog-info.yaml
```

It fails when the file names no system, a system the model does not have (it
suggests the one probably meant), no owner, a lifecycle word nobody reads, or
a dependency Backstage would refuse. A team the model has not met, or a
connection it does not record, is a warning and does not fail.

## What has been tried

The export was registered in a stock Backstage in December 2026: every entity
was accepted, every reference resolved, and each System's page opened on its
own diagram. The backend's address was read by the drift report from that same
Backstage. It has not been run against a large organization's catalog yet.
