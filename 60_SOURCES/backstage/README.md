# Backstage inputs

Read-only. `terrane backstage drift` compares a Backstage software catalog with the
model and writes a report; nothing is written to Backstage, and nothing is written
back into the model.

| File | What it is |
|---|---|
| `source.yaml` | The settings, one per line below |
| `field_sot.yaml` | Per-field source of truth, by kind of record. Everything starts on `model` |
| `sample_catalog.json` | A small catalog kept by hand against the sample estate, with deliberate differences, so the committed report under `70_ARTIFACTS/backstage/` shows every finding but `AMBIGUOUS` and `UNRESOLVED_REF` (every owner and Domain in it names a linked entity). `terrane render` regenerates that report from it |

## Getting a catalog

Two ways in, the same report.

**From Backstage itself.** Pass the address of the Backstage backend (the one that
serves `/api/catalog`), and put the token, if it needs one, in the environment
variable `BACKSTAGE_TOKEN` (a static external-access token, or any token the catalog
accepts). Type it at a prompt that does not echo it, so it stays out of the shell's
history:

```bash
read -rs BACKSTAGE_TOKEN && export BACKSTAGE_TOKEN
cd 50_ENGINE && python -m terrane backstage drift --url https://backstage.example.com
```

In PowerShell 7.1 or later, `$env:BACKSTAGE_TOKEN = Read-Host -MaskInput 'Backstage token'`.
Windows PowerShell 5.1 has no `-MaskInput`; there:

```powershell
$env:BACKSTAGE_TOKEN = [System.Net.NetworkCredential]::new('', (Read-Host -AsSecureString 'Backstage token')).Password
```

The address is the backend's base: a query string on `--url` is ignored, and the
whole catalog is read, of which the namespace below is compared.

The command pages through `GET /api/catalog/entities/by-query`, following each
page's `pageInfo.nextCursor`, and sends the token as `Authorization: Bearer`. The
token is read from that variable and from nowhere else: there is no option for it,
and it is never printed or written down. With a token set, a plain `http://`
address is refused unless it is this machine (`localhost`, `127.0.0.1`, `::1`); use
`https://`. An address carrying a user and password is refused, a redirect to
another address is not followed, and a page that fails fails the whole read, so a
report is never written from part of a catalog.

**From a saved file.** Someone with access saves the catalog as JSON, outside this
repository:

```bash
curl -H "Authorization: Bearer $BACKSTAGE_TOKEN" https://backstage.example.com/api/catalog/entities > ~/backstage-catalog.json
cd 50_ENGINE && python -m terrane backstage drift --catalog ~/backstage-catalog.json
```

The file may be a JSON (or YAML) list of entities, or an object holding them as
`items`, in one document: a `catalog-info.yaml` of several documents is refused
with what is expected.

The report goes to `70_ARTIFACTS/backstage/` (`--out` names another folder). A
catalog that cannot be read, or holds no list of entities, stops the command with
exit 2 and writes nothing: read as an empty catalog, it would report every record as
missing from Backstage.

Do not commit a real catalog. It is an inventory of the estate and it does not belong
in version control.

## The settings in `source.yaml`

* `tool: backstage` marks the folder as a Backstage source.
* `namespace`: the catalog namespace compared, `default` when absent. Entities in
  any other namespace are counted and set aside.
* `lifecycles`: Backstage's `spec.lifecycle` is free text, so a map from each word
  to the model's status. Absent, the usual words are read (`experimental` as
  Proposed, `production` as Active, `deprecated` as Deprecated, and `proposed`,
  `planned`, `active` and `retired` as themselves). A block given here replaces that
  map whole. A word with no entry is an `UNMAPPED_VALUE` row, not a disagreement.
* `publish`: the kinds `terrane export backstage` writes, of Group, Domain, System
  and API. An estate that takes its teams and APIs from Backstage publishes
  `[Domain, System]`.
* `app_url`: the base address of the estate's Terrane app or static site, for links
  in the export. Empty means no links.

## Reading `field_sot.yaml`

One block per kind of record (`systems`, `org_units`, `products`,
`offered_interfaces`, `interfaces`), and in it one line per field compared: `name`,
`description` and `status`, `owner_org_id` for every kind but the org units, which
have no owner, and `product` for the systems (the entity's Domain against the
product that includes the system). `model` means the model wins and a
difference is drift in the catalog; `backstage` means Backstage wins and a difference
is a gap in the model. Each `ATTR_MISMATCH` row in the report names the winner its
field has here. Flipping a field is a governance decision, recorded in this file,
and needs no code change; `--field-sot PATH` reads another file instead.

An owner or a Domain is compared through the Group or Domain entity it names, by
that entity's own link. When there is nothing to compare with (no such entity in
the catalog, an entity that links to no record, or an owner that is a user), the row
is `UNRESOLVED_REF` and says which: link the Group or Domain first, then the
comparison can be made. The pair still counts as linked.

The interfaces are compared only once an API in the catalog links one of the
model's connections. `terrane export backstage` writes an API per connection; a
catalog teams keep has none, and its every connection read as missing from it.
