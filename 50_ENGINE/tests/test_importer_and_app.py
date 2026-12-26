"""Tests for the CSV importer and the app's write paths.

The delete tests are here because of a real bug: an earlier guard decided
whether a file held several records by checking whether its text started with
`-`. A leading comment defeated that, so deleting one org unit deleted the file
holding all eight of them. Anything that removes files gets a regression test.
"""

from __future__ import annotations

import csv
import os
import re
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from terrane import importer, model as model_module, validate  # noqa: E402
from terrane.query import load_views  # noqa: E402
from terrane.schema import ENTITY_TYPES  # noqa: E402

from _fixture import EXAMPLE_CSV, REPO, Sandbox as _Sandbox  # noqa: E402


class TestImporter(unittest.TestCase):
    def test_example_csvs_exist(self) -> None:
        self.assertTrue((EXAMPLE_CSV / "systems.csv").exists())

    def test_import_populates_an_empty_model(self) -> None:
        with _Sandbox() as root:
            empty = model_module.load(root)
            self.assertEqual(sum(len(v) for v in empty.entities.values()), 0)

            outcome = importer.import_csv(root, EXAMPLE_CSV, empty)
            self.assertGreater(len(outcome.written), 20)

            loaded = model_module.load(root)
            self.assertGreater(len(loaded.all_of("systems")), 10)
            self.assertGreater(len(loaded.all_of("interfaces")), 10)

    def test_an_id_that_cannot_name_a_file_is_refused_before_anything_is_written(self) -> None:
        """A record's id is its file's name, and the id is the export's text:
        `../../x` was written beside the estate, and `/etc/x` at the root of
        the disk, a path joined with an absolute name being that name."""
        hostile = ["../x", "..\\x", "/etc/x", "a/b", "x.", "x\x00y", "x..y"]
        if os.sep == "\\":
            # On POSIX these are one name each, a file in the folder.
            hostile += ["C:\\x", "\\\\host\\share\\x", "a\\b"]
        with _Sandbox() as root:
            source = root / "hostile-csv"
            source.mkdir()
            model_folder = root / "10_MODEL"
            for value in hostile:
                with self.subTest(value=value):
                    # A plain row first, so a half-written import would show.
                    (source / "systems.csv").write_text(
                        "system_id,name,status,criticality,owner_org_id\n"
                        "SYS-PLAIN-FIRST,Plain,Active,Low,ORG-X\n%s,Hostile,Active,Low,ORG-X\n" % value,
                        encoding="utf-8", newline="")
                    before = sorted(str(p) for p in model_folder.rglob("*"))
                    with self.assertRaises(importer.ImportError_) as caught:
                        importer.import_csv(root, source, model_module.load(root))
                    self.assertIn("nothing was written", str(caught.exception))
                    self.assertEqual(sorted(str(p) for p in model_folder.rglob("*")), before)
                    self.assertEqual(os.listdir(root.parent), [root.name])

    def test_imported_model_validates_clean(self) -> None:
        with _Sandbox() as root:
            importer.import_csv(root, EXAMPLE_CSV, model_module.load(root))
            loaded = model_module.load(root)
            report = validate.run(loaded, load_views(root / "30_VIEWS"))
            self.assertEqual([f.format() for f in report.errors], [])

    def test_import_is_a_faithful_round_trip(self) -> None:
        """Export then import must not lose or invent entities."""
        with _Sandbox() as root:
            importer.import_csv(root, EXAMPLE_CSV, model_module.load(root))
            loaded = model_module.load(root)
            for type_name in ("systems", "interfaces", "data_assets", "capabilities"):
                csv_path = EXAMPLE_CSV / ("%s.csv" % type_name)
                if not csv_path.exists():
                    continue
                # Counted with the csv module, not by lines: descriptions
                # contain embedded newlines inside quoted fields.
                with csv_path.open("r", encoding="utf-8-sig", newline="") as handle:
                    rows = sum(1 for _ in csv.DictReader(handle))
                self.assertEqual(
                    len(loaded.all_of(type_name)), rows,
                    "%s: model holds a different count than the CSV" % type_name,
                )

    def test_derived_archetype_fields_are_not_imported(self) -> None:
        """A flattened export cannot round-trip archetype linkage.

        Importing `archetype` back onto a system would make the loader treat it
        as an instance and expand it a second time.
        """
        with _Sandbox() as root:
            importer.import_csv(root, EXAMPLE_CSV, model_module.load(root))
            loaded = model_module.load(root)
            for type_name in ENTITY_TYPES:
                for record in loaded.all_of(type_name):
                    self.assertIsNone(record.get("archetype_instance"))

    def test_existing_records_are_reported_not_overwritten(self) -> None:
        with _Sandbox() as root:
            importer.import_csv(root, EXAMPLE_CSV, model_module.load(root))
            first = model_module.load(root)
            path = first.get("systems", "SYS-CORE-LEDGER")["_source_file"]
            marker = Path(path).read_text(encoding="utf-8") + "\n# hand edit\n"
            Path(path).write_text(marker, encoding="utf-8")

            outcome = importer.import_csv(root, EXAMPLE_CSV, model_module.load(root))
            self.assertGreater(len(outcome.conflicts), 0)
            self.assertIn("# hand edit", Path(path).read_text(encoding="utf-8"))

    def test_overwrite_replaces_when_asked(self) -> None:
        with _Sandbox() as root:
            importer.import_csv(root, EXAMPLE_CSV, model_module.load(root))
            path = Path(model_module.load(root).get("systems", "SYS-CORE-LEDGER")["_source_file"])
            path.write_text(path.read_text(encoding="utf-8") + "\n# hand edit\n", encoding="utf-8")
            importer.import_csv(root, EXAMPLE_CSV, model_module.load(root), overwrite=True)
            self.assertNotIn("# hand edit", path.read_text(encoding="utf-8"))

    def test_only_limits_what_is_imported(self) -> None:
        with _Sandbox() as root:
            importer.import_csv(root, EXAMPLE_CSV, model_module.load(root), only=["org_units"])
            loaded = model_module.load(root)
            self.assertGreater(len(loaded.all_of("org_units")), 0)
            self.assertEqual(len(loaded.all_of("systems")), 0)

    def test_blank_columns_are_dropped_not_written_empty(self) -> None:
        with _Sandbox() as root:
            importer.import_csv(root, EXAMPLE_CSV, model_module.load(root))
            path = Path(model_module.load(root).get("systems", "SYS-STATEMENTS")["_source_file"])
            text = path.read_text(encoding="utf-8")
            self.assertNotIn(': ""', text)
            self.assertNotIn(":\n", text.replace("\n\n", "\n"))


def _server_for(root: Path):
    """The app server module, pointed at a sandbox, without an HTTP server."""
    sys.path.insert(0, str(root / "50_ENGINE"))
    sys.path.insert(0, str(REPO / "80_APP" / "app"))
    import importlib

    import server as server_module

    importlib.reload(server_module)
    server_module.REPO_ROOT = root
    return server_module


class TestAppWritePaths(unittest.TestCase):
    """The app server's guards, exercised without starting an HTTP server."""

    def _server(self, root: Path):
        return _server_for(root)

    def test_shared_reference_file_is_never_deleted(self) -> None:
        """Regression: this once removed all eight org units at once."""
        with _Sandbox() as root:
            importer.import_csv(root, EXAMPLE_CSV, model_module.load(root))
            server = self._server(root)

            shared_file = root / "10_MODEL" / "org_units" / "org_units.yaml"
            self.assertTrue(shared_file.exists())
            units = model_module.load(root).all_of("org_units")
            before = len(units)
            self.assertGreater(before, 1)
            shared_id = str(units[0]["org_unit_id"])

            with self.assertRaises(server.ApiError) as caught:
                server.api_delete(None, {"id": shared_id})
            self.assertEqual(caught.exception.status, 409)

            self.assertTrue(shared_file.exists())
            self.assertEqual(len(model_module.load(root).all_of("org_units")), before)

    def test_leading_comment_does_not_defeat_the_shared_file_guard(self) -> None:
        """The exact shape of the original bug."""
        with _Sandbox() as root:
            importer.import_csv(root, EXAMPLE_CSV, model_module.load(root))
            shared_file = root / "10_MODEL" / "org_units" / "org_units.yaml"
            text = shared_file.read_text(encoding="utf-8")
            self.assertTrue(text.lstrip().startswith("#"), "fixture should lead with a comment")

            server = self._server(root)
            shared_id = str(model_module.load(root).all_of("org_units")[0]["org_unit_id"])
            with self.assertRaises(server.ApiError):
                server.api_delete(None, {"id": shared_id})
            self.assertTrue(shared_file.exists())

    def test_single_record_file_deletes_cleanly(self) -> None:
        with _Sandbox() as root:
            importer.import_csv(root, EXAMPLE_CSV, model_module.load(root))
            server = self._server(root)
            path = Path(model_module.load(root).get("systems", "SYS-STATEMENTS")["_source_file"])
            self.assertTrue(path.exists())
            server.api_delete(None, {"id": "SYS-STATEMENTS"})
            self.assertFalse(path.exists())

    def test_delete_refuses_outside_the_model_folder(self) -> None:
        with _Sandbox() as root:
            importer.import_csv(root, EXAMPLE_CSV, model_module.load(root))
            server = self._server(root)
            with self.assertRaises(server.ApiError):
                server.api_delete(None, {"id": "../../etc/passwd"})

    def test_save_refuses_an_unknown_field(self) -> None:
        with _Sandbox() as root:
            server = self._server(root)
            with self.assertRaises(server.ApiError):
                server.api_save(None, {
                    "type": "systems", "id": "SYS-NEW", "values": {"nonsense": "x"},
                })

    def test_save_writes_a_readable_file(self) -> None:
        with _Sandbox() as root:
            server = self._server(root)
            server.api_save(None, {
                "type": "systems",
                "id": "SYS-NEW",
                "values": {
                    "name": "New System", "status": "Active",
                    "owner_org_id": "ORG-X", "criticality": "Low",
                    "tags": "one, two",
                },
            })
            text = (root / "10_MODEL" / "systems" / "SYS-NEW.yaml").read_text(encoding="utf-8")
            self.assertIn("system_id: SYS-NEW", text)
            self.assertIn("tags: [one, two]", text)
            self.assertNotIn(': ""', text)


if __name__ == "__main__":
    unittest.main()


class TestLibraryPanel(unittest.TestCase):
    """The Library panel's fourth shelf: the landing zones, read off the model
    the way the catalog page reads them."""

    def test_the_landing_zones_are_on_the_shelf(self) -> None:
        with _Sandbox() as root:
            importer.import_csv(root, EXAMPLE_CSV, model_module.load(root))
            server = _server_for(root)
            zones = {z["provider"]: z for z in server.api_library(None, None)["landingZones"]}
            self.assertEqual(sorted(zones), ["AWS", "Azure", "GCP"])
            self.assertIn("gcp-digital-product", zones["GCP"]["shapes"])
            self.assertEqual(zones["GCP"]["gaps"], 0)
            self.assertIn("aws-product-onboarding", zones["AWS"]["shapes"])
            azure = {k["kind"]: k for k in zones["Azure"]["kinds"]}
            # Event Hubs answers for the stream the rewards worker asked for,
            # with who asks; and Key Vault answering for a kind that is not
            # its own, saying which it is.
            self.assertFalse(azure["event-stream"]["gap"])
            self.assertEqual(azure["event-stream"]["services"][0]["id"], "TS-AZURE-EVENTHUBS")
            self.assertEqual(azure["event-stream"]["askedBy"], ["async-worker (stream)"])
            self.assertEqual(zones["Azure"]["gaps"], 0)
            self.assertFalse(azure["kms"]["gap"])
            # Untag Event Hubs and the shelf shows the gap, the row to read.
            model = model_module.load(root)
            record = next(s for s in model.all_of("tech_services") if s["tech_service_id"] == "TS-AZURE-EVENTHUBS")
            record["tags"] = [t for t in model.list_of(record, "tags") if t != "landing-zone"]
            gapped = {z["provider"]: z for z in server._library_landing_zones(model)}
            self.assertTrue({k["kind"]: k for k in gapped["Azure"]["kinds"]}["event-stream"]["gap"])
            self.assertEqual(gapped["Azure"]["gaps"], 1)
            self.assertEqual(azure["kms"]["services"][0]["alsoKind"], "secrets-manager")
            self.assertIsNone(azure["secrets-manager"]["services"][0]["alsoKind"])
            aws = {k["kind"]: k for k in zones["AWS"]["kinds"]}
            self.assertTrue(aws["hybrid-link"]["ambiguous"])
            self.assertEqual(zones["AWS"]["gaps"], 0)


class TestLibraryAdoption(unittest.TestCase):
    """The Library panel's shapes-and-the-estate shelf, off the seed."""

    def test_the_estate_is_measured_against_the_shapes(self) -> None:
        with _Sandbox() as root:
            importer.import_csv(root, EXAMPLE_CSV, model_module.load(root))
            server = _server_for(root)
            adoption = server.api_library(None, None)["adoption"]
            # The seed is an export: its products carry no archetype, so none
            # is on a shape there, and the ones that are in the repository
            # come out as candidates for the shape they sit on.
            self.assertEqual(adoption["onShapes"], [])
            fits = {(c["product"], c["shape"]) for c in adoption["candidates"]}
            self.assertIn(("PRD-CARD-SERVICING", "azure-digital-product"), fits)
            self.assertIn(("PRD-REWARDS", "azure-digital-product"), fits)


class TestDriftPanel(unittest.TestCase):
    """The same reconciliation the command runs, for the app, read-only."""

    def test_the_model_is_reconciled_against_the_sample_export(self) -> None:
        import shutil

        with _Sandbox() as root:
            importer.import_csv(root, EXAMPLE_CSV, model_module.load(root))
            source = REPO / "60_SOURCES" / "servicenow"
            (root / "60_SOURCES" / "servicenow").mkdir(parents=True)
            names = [p.name for p in source.glob("sample_*_export.csv")]
            self.assertEqual(len(names), 4)
            for name in names + ["field_sot.yaml"]:
                shutil.copy(source / name, root / "60_SOURCES" / "servicenow" / name)
            server = _server_for(root)
            payload = server.api_cmdb_drift({}, None)
            self.assertEqual(payload["export"], ", ".join("60_SOURCES/servicenow/%s" % n for n in sorted(names)))
            self.assertEqual(payload["ciRecords"], 38)
            # A kind per table the samples hold, in the report's order.
            self.assertEqual([k["type"] for k in payload["coverage"]],
                             ["systems", "capabilities", "business_objects", "tech_services"])
            systems = payload["coverage"][0]
            self.assertEqual(systems["records"], len(model_module.load(root).all_of("systems")))
            # Two worked-out rows (a category's service, an application service)
            # and a business service's offering, which no kind of record is.
            self.assertEqual(payload["setAside"], 3)
            self.assertTrue(all(r["record_type"] for r in payload["rows"]))
            # Opened from its Sources card, a source is its folder: every
            # export the card counts, not the first by name, which was the
            # capabilities' once they had one.
            from terrane import sources as sources_module

            listed = {s["id"]: s for s in sources_module.list_sources(root)}["servicenow"]
            self.assertEqual(listed["export"], "60_SOURCES/servicenow")
            opened = server.api_cmdb_drift({"export": [listed["export"]]}, None)
            counted = sources_module.compare_counts(model_module.load(root), root, listed)
            self.assertEqual((opened["ciRecords"], opened["counts"]), (counted["records"], counted["counts"]))
            self.assertEqual(opened["setAsideNote"], payload["setAsideNote"])
            self.assertIn("compared with no record", payload["setAsideNote"])
            self.assertIn("ATTR_MISMATCH", payload["counts"])
            self.assertTrue(any(r["category"] == "ATTR_MISMATCH" and r["field"] for r in payload["rows"]))
            self.assertIn("MODEL_ONLY", payload["actions"])

    def test_an_export_outside_the_repository_is_refused(self) -> None:
        with _Sandbox() as root:
            server = _server_for(root)
            with self.assertRaises(server.ApiError) as caught:
                server.api_cmdb_drift({"export": ["../../etc/passwd"]}, None)
            # Refused by `_held`, the one check every path a request names
            # passes, which answers 403.
            self.assertEqual(caught.exception.status, 403)
            with self.assertRaises(server.ApiError) as missing:
                server.api_cmdb_drift({}, None)
            self.assertEqual(missing.exception.status, 404)


class TestStaticSiteExport(unittest.TestCase):
    """The hosted demo must answer every GET the UI actually makes."""

    def _export(self, root):
        import importlib
        sys.path.insert(0, str(REPO / "80_APP" / "tools"))
        sys.path.insert(0, str(REPO / "80_APP" / "app"))
        import server as server_module
        importlib.reload(server_module)
        server_module.REPO_ROOT = root
        import export_site
        importlib.reload(export_site)
        export_site.server = server_module
        export_site.REPO_ROOT = root
        return export_site

    def test_every_view_and_entity_is_baked(self) -> None:
        """One file per view and per entity, whatever the model holds.

        Deliberately seeded with two entity types rather than the whole model.
        The exporter is O(entities) and bakes six reports for each, so running
        it over 433 of them made this one test 139 of the suite's 280 seconds
        while exercising exactly the same code paths. What is under test is
        that the loop covers everything it is given.
        """
        import json
        with _Sandbox() as root:
            importer.import_csv(
                root, EXAMPLE_CSV, model_module.load(root),
                only=["systems", "org_units"],
            )
            export_site = self._export(root)
            out = root / "site"
            export_site.copy_assets(out)
            export_site.bake_api(out)

            overview = json.loads((out / "api" / "overview.json").read_text(encoding="utf-8"))
            # The estate as files, which the Model page's Export links to on
            # the hosted copy: the workbook and the CSVs zipped.
            import zipfile
            book, pack = out / "api" / "export" / "estate.xlsx", out / "api" / "export" / "estate-csv.zip"
            self.assertIn("xl/workbook.xml", zipfile.ZipFile(book).namelist())
            self.assertIn("%s-csv/systems.csv" % overview["estateSlug"], zipfile.ZipFile(pack).namelist())
            # Names that read alike, which Checks asks for beside the rules.
            self.assertIn("groups", json.loads((out / "api" / "checks" / "alike.json").read_text(encoding="utf-8")))
            for view in overview["views"]:
                self.assertTrue(
                    (out / "api" / "graph" / ("%s.json" % view["viewId"])).exists(),
                    "view %s was not baked" % view["viewId"],
                )
            self._each_thing_once(export_site, out, overview)
            # A view that takes a subject is baked once per subject the
            # picker offers, so the hosted demo can change the diagram.
            systems = json.loads((out / "api" / "list" / "systems.json").read_text(encoding="utf-8"))["items"]
            self.assertTrue(systems)
            for view in overview["views"]:
                if "system" not in (view.get("parameters") or []):
                    continue
                for item in systems:
                    self.assertTrue(
                        (out / "api" / "graph" / view["viewId"] / ("system--%s.json" % item["id"])).exists(),
                        "%s was not baked for %s" % (view["viewId"], item["id"]),
                    )
            # A subject that is a word has no list of records: a domain's
            # landscape is baked once per domain its picker offers.
            domain = json.loads((out / "api" / "graph" / "domain-landscape.json").read_text(encoding="utf-8"))
            choices = domain["parameters"][0]["choices"]
            self.assertTrue(choices)
            for value in choices:
                self.assertTrue((out / "api" / "graph" / "domain-landscape" / ("domain--%s.json" % value)).exists(),
                                "the landscape of %s was not baked" % value)
            listing = json.loads((out / "api" / "list.json").read_text(encoding="utf-8"))
            self.assertGreater(len(listing["items"]), 10)
            self.assertLess(len(listing["items"]), 200, "seed the subset, not the model")
            for item in listing["items"]:
                self.assertTrue(
                    (out / "api" / "entity" / ("%s.json" % item["id"])).exists(),
                    "entity %s was not baked" % item["id"],
                )

    def _each_thing_once(self, export_site, out: Path, overview: dict) -> None:
        """The site holds each thing once, and the shim gives back what the
        server answers: a drawing in another tone from the first tone's file
        and that tone's colors, a neighborhood from the table of boxes, a
        record's source from the file it is in. Baked whole it was 920 MB,
        most of it copies."""
        import json
        import shutil
        import subprocess

        server = export_site.server
        api = out / "api"

        def kept(rel: str) -> str:
            return (api / rel).read_text(encoding="utf-8")

        def ask(handler, **query):
            return handler({k: [v] for k, v in query.items()}, {})

        nodes_text = kept("focus/nodes.json")
        nodes = json.loads(nodes_text)
        items = json.loads(kept("list.json"))["items"]
        first = server.TONES[0]
        cases = []
        for tone in server.TONES:
            said = json.loads(kept("tones/%s.json" % tone)) if tone != first else {"colors": {}, "whole": []}
            if tone != first:
                self.assertTrue(said["colors"], "%s has no colors of its own" % tone)
                # A color is put for another, never for itself, and the keys
                # are as the shim looks them up.
                for was, now in said["colors"].items():
                    self.assertEqual(was, was.lower())
                    self.assertNotEqual(was, now.lower())
                # Whole only what is listed, and that is the exception.
                listed = sorted(p.relative_to(api / tone).as_posix() for p in (api / tone).rglob("*.json")) \
                    if (api / tone).exists() else []
                self.assertEqual(listed, said["whole"])
                self.assertLess(len(listed), 5, listed)
            # A view the seeded systems draw, which the others here do not.
            wanted = [("overview.json", ask(server.api_overview, tone=tone)),
                      ("graph/application-landscape.json", ask(server.api_graph, view="application-landscape", tone=tone))]
            for item in items[:6]:
                for depth in ("1", "2"):
                    wanted.append(("focus/%s-%s.json" % (item["id"], depth),
                                   ask(server.api_focus, id=item["id"], depth=depth, tone=tone)))
            for rel, answer in wanted:
                if rel in said["whole"]:
                    self.assertEqual(json.loads(kept("%s/%s" % (tone, rel))), answer)
                    continue
                text = kept(rel)
                # As the exporter rebuilds it, which is what it checked.
                made = json.loads(export_site.recolor(text, said["colors"]))
                if made.get("slim"):
                    made = export_site.expand_focus(made, json.loads(export_site.recolor(nodes_text, said["colors"])))
                self.assertEqual(made, answer, "%s in %s" % (rel, tone))
                cases.append({"text": text, "colors": said["colors"], "want": answer})
        # A neighborhood is slim, and its boxes are in the table once.
        slim = json.loads(kept("focus/%s-2.json" % items[0]["id"]))
        self.assertIs(slim.get("slim"), True)
        self.assertTrue(any(isinstance(e, int) for e in slim["elements"]))
        self.assertEqual(len(nodes), len({json.dumps(n, sort_keys=True) for n in nodes}))
        # A record's source: the file it is in, once.
        seen = 0
        for item in items:
            path = api / "entity-source" / ("%s.json" % item["id"])
            if not path.exists():
                continue
            pointer = json.loads(path.read_text(encoding="utf-8"))
            self.assertNotIn("text", pointer)
            file = json.loads(kept("files/%s.json" % pointer["file"]))
            answer = ask(server.api_entity_source, id=item["id"])
            self.assertEqual(dict({k: v for k, v in pointer.items() if k != "file"}, **file), answer)
            seen += 1
        self.assertTrue(seen)
        self.assertLess(len(list((api / "files").glob("*.json"))), seen, "a file each record, not a file each file")
        # What a record is linked to is kept; what it could be linked to is not.
        linked = json.loads(kept("relations/%s.json" % items[0]["id"]))
        self.assertEqual(linked["existing"], ask(server.api_relations, id=items[0]["id"])["existing"])
        self.assertEqual(linked["options"], [])
        # No file is indented.
        self.assertNotIn("\n", kept("overview.json"))

        # And the shim itself, run: the same answers from the same files.
        node = shutil.which("node")
        if node is None:
            self.skipTest("node is not installed")
        shim = (REPO / "80_APP" / "web" / "static-shim.js").read_text(encoding="utf-8")
        script = """
const window = {fetch: function () {}}, document = {baseURI: "http://x/", addEventListener: function () {}};
%s
const S = window.TerraneStatic, said = JSON.parse(require("fs").readFileSync(0, "utf8"));
const nodes = {};
console.log(JSON.stringify(said.cases.map(function (c) {
  const key = JSON.stringify(c.colors);
  nodes[key] = nodes[key] || JSON.parse(S.recolor(said.nodes, c.colors));
  return S.expand(JSON.parse(S.recolor(c.text, c.colors)), nodes[key]);
})));
""" % shim
        got = json.loads(subprocess.run([node, "-e", script], input=json.dumps({"cases": cases, "nodes": nodes_text}),
                                        capture_output=True, text=True, check=True, encoding="utf-8").stdout)
        self.assertEqual(len(got), len(cases))
        for case, made in zip(cases, got):
            self.assertEqual(made, case["want"])

    def test_a_folder_that_holds_anything_is_refused_and_left_alone(self) -> None:
        """The bake once cleared `--out` with `shutil.rmtree`, whatever it
        named, and `--out .` named the repository. A folder that holds
        anything is refused now, before a byte is written, and kept as it
        was."""
        import io
        from contextlib import redirect_stderr

        with _Sandbox() as root:
            export_site = self._export(root)
            mine = root / "site" / "mine.txt"
            mine.parent.mkdir()
            mine.write_text("kept", encoding="utf-8")
            before = sorted(p.name for p in root.iterdir())
            for out in (".", str(mine.parent)):
                with self.subTest(out=out):
                    said = io.StringIO()
                    with redirect_stderr(said):
                        self.assertEqual(export_site.main(["--out", out]), 2)
                    self.assertIn("nothing was written", said.getvalue())
            self.assertEqual(sorted(p.name for p in root.iterdir()), before)
            self.assertEqual([p.name for p in mine.parent.iterdir()], ["mine.txt"])
            self.assertEqual(mine.read_text(encoding="utf-8"), "kept")

    def test_a_published_file_names_no_folder_of_the_machine_that_built_it(self) -> None:
        """The overview and the project carried the estate's whole path and a
        second estate's validation the checkout's, so the hosted demo told
        every reader where its builder keeps their work."""
        import json
        with _Sandbox() as root:
            export_site = self._export(root)
            estate = root / "90_EXAMPLE" / "other"
            export_site.hide_places(estate)
            said = json.loads(export_site._text({
                "estate": {"path": str(estate), "folder": estate.name},
                "where": str(root / "20_ARCHETYPES" / "a.yaml"),
                "posix": (estate / "10_MODEL" / "x.yaml").as_posix(),
                "checkout": str(root),
            }))
            self.assertEqual(said["estate"], {"path": "other", "folder": "other"})
            self.assertEqual(said["where"].replace("\\", "/"), "20_ARCHETYPES/a.yaml")
            self.assertEqual(said["posix"], "10_MODEL/x.yaml")
            self.assertEqual(said["checkout"], root.name)

    def test_shim_is_installed_before_the_app(self) -> None:
        with _Sandbox(seed=True) as root:
            export_site = self._export(root)
            out = root / "site"
            export_site.copy_assets(out)
            html = (out / "index.html").read_text(encoding="utf-8")
            self.assertIn("static-shim.js", html)
            self.assertLess(
                html.index("static-shim.js"), html.index('src="app.js"'),
                "the shim has to replace fetch before app.js makes a request",
            )

    def test_each_published_estate_links_the_others(self) -> None:
        """Every site gets the list, its own entry marked, and a link that
        resolves from where that page is: a folder's own `api/` beside it,
        not the top site's."""
        import json
        import tempfile
        export_site = self._export(REPO)
        sites = [("", "The sample estate", "A card issuer"), ("thurman-health", "Thurman Health", "A health system")]
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp)
            export_site.link_estates(out, sites)
            top = json.loads((out / "estates.json").read_text(encoding="utf-8"))["estates"]
            inner = json.loads((out / "thurman-health" / "estates.json").read_text(encoding="utf-8"))["estates"]
        self.assertEqual([(e["name"], e["href"], e["here"]) for e in top],
                         [("The sample estate", "./", True), ("Thurman Health", "thurman-health/", False)])
        self.assertEqual([(e["href"], e["here"]) for e in inner], [("../", False), ("./", True)])
        self.assertEqual(top[1]["line"], "A health system")

    def test_every_published_estate_is_a_model_of_its_own(self) -> None:
        """An estate the site publishes is a root with a model in it, not the
        sample, and its folder cannot land on top of the site's own files."""
        from terrane.cli import is_sample_estate
        export_site = self._export(REPO)
        taken = set(export_site.ASSETS) | {"api", "index.html", "static-shim.js", export_site.ESTATES_FILE}
        self.assertTrue(export_site.ESTATES)
        for folder, root, line in export_site.ESTATES:
            with self.subTest(estate=folder):
                self.assertRegex(folder, r"^[a-z0-9][a-z0-9-]*$")
                self.assertNotIn(folder, taken)
                self.assertTrue((REPO / root / "10_MODEL" / "model.yaml").is_file())
                self.assertFalse(is_sample_estate(REPO / root))
                self.assertTrue(line)

    def test_the_tab_names_the_model(self) -> None:
        """Two estates side by side were two tabs called "Terrane", and the
        old replacement looked for a title the page no longer had."""
        import json
        import tempfile
        export_site = self._export(REPO)
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp)
            export_site.copy_assets(out)
            (out / "api").mkdir()
            (out / "api" / "overview.json").write_text(json.dumps({"modelName": "Thurman Health"}), encoding="utf-8")
            export_site.name_the_page(out)
            html = (out / "index.html").read_text(encoding="utf-8")
        self.assertIn("<title>Thurman Health · Terrane, read-only</title>", html)

    def test_app_js_is_copied_unmodified(self) -> None:
        """The hosted demo must not be able to drift from the local tool."""
        with _Sandbox(seed=True) as root:
            export_site = self._export(root)
            out = root / "site"
            export_site.copy_assets(out)
            for name in ("app.js", "canvas/canvas.js"):
                with self.subTest(name=name):
                    self.assertEqual((out / name).read_bytes(), (REPO / "80_APP" / "web" / name).read_bytes())

    def test_every_entity_type_has_a_hue_and_a_shape(self) -> None:
        """Hue and shape carry the entity type, so a type the palette or the
        shape table has never heard of draws as an anonymous gray box. That
        happened to the change entities, and it is the kind of omission that
        only shows up by looking at the running app."""
        from terrane.palette import TYPE_SWATCHES

        shapes = self._app_shapes()
        for name in ENTITY_TYPES:
            with self.subTest(entity=name):
                self.assertIn(name, TYPE_SWATCHES)
                self.assertIn(name, shapes)

    def test_every_shape_has_a_legend_swatch(self) -> None:
        """A shape with no swatch falls back to a rounded rectangle, so the
        legend quietly says something the diagram does not."""
        app_js = (REPO / "80_APP" / "web" / "app.js").read_text(encoding="utf-8")
        drawn = set(re.findall(r"^\s+\"([a-z-]+)\": '<", app_js, re.M))
        self.assertTrue(drawn)
        self.assertEqual(set(self._app_shapes().values()) - drawn, set())

    @staticmethod
    def _app_shapes() -> dict:
        """The `SHAPES` table out of `app.js`, read as text.

        Parsing the app's JavaScript from a Python test is not elegant. The
        alternative is a browser in the suite, and the thing being checked --
        that a new entity type was given a hue and a shape -- is worth a
        regular expression.
        """
        app_js = (REPO / "80_APP" / "web" / "app.js").read_text(encoding="utf-8")
        block = app_js.split("var SHAPES = {", 1)[1].split("};", 1)[0]
        return dict(re.findall(r"(\w+):\s*\"([a-z-]+)\"", block))

    def test_site_makes_no_third_party_requests(self) -> None:
        with _Sandbox(seed=True) as root:
            export_site = self._export(root)
            out = root / "site"
            export_site.copy_assets(out)
            for name in ("index.html", "styles.css", "app.js", "canvas/canvas.js", "static-shim.js"):
                text = (out / name).read_text(encoding="utf-8")
                for scheme in ("http://", "https://"):
                    for line in text.splitlines():
                        if scheme in line and ("src=" in line or "url(" in line or "href=" in line):
                            self.fail("%s loads something off-origin: %s" % (name, line.strip()))


class TestRecentChanges(unittest.TestCase):
    """The home page's recent changes come from git, where there is one."""

    def test_the_log_is_honest_where_there_is_no_history(self) -> None:
        with _Sandbox() as root:
            server = _server_for(root)
            payload = server.api_log({}, None)
            self.assertEqual(payload["commits"], [])
            self.assertTrue(payload.get("why"), "an empty log says why it is empty")

    def test_the_log_lists_the_repository_commits(self) -> None:
        server = _server_for(REPO)
        payload = server.api_log({"n": ["3"]}, None)
        # CI checks the repository out one commit deep, so the log there is
        # one line long; asking for three is a ceiling, not a promise.
        self.assertTrue(1 <= len(payload["commits"]) <= 3, payload)
        for commit in payload["commits"]:
            self.assertEqual(sorted(commit), ["date", "sha", "subject"])
            self.assertRegex(commit["date"], r"^\d{4}-\d{2}-\d{2}$")
            self.assertTrue(commit["subject"])


class TestTheCanvasScript(unittest.TestCase):
    """The canvas is a script of its own beside app.js (2026-10-24), joined to
    it by two lists nothing checks as the page loads: what the canvas takes
    from `window.TerraneApp`, and what app.js calls on `Canvas`. A name on one
    side alone is a page that breaks at the first click on the canvas, so both
    are read off the files here, as the shapes are above."""

    WEB = REPO / "80_APP" / "web"

    def _files(self) -> tuple:
        return ((self.WEB / "app.js").read_text(encoding="utf-8"),
                (self.WEB / "canvas" / "canvas.js").read_text(encoding="utf-8"),
                (self.WEB / "canvas" / "engine.js").read_text(encoding="utf-8"))

    def test_the_page_loads_the_canvas_after_the_app(self) -> None:
        html = (self.WEB / "index.html").read_text(encoding="utf-8")
        for script in ("canvas/marks.js", "canvas/uml.js", "canvas/uml-panel.js", "canvas/canvas.js", "canvas/engine.js"):
            with self.subTest(script=script):
                self.assertLess(html.index('src="app.js"'), html.index('src="%s"' % script),
                                "the canvas reads window.TerraneApp as it loads, and app.js sets it")
        # The canvas's UML rules are there before anything of the canvas asks.
        self.assertLess(html.index('src="canvas/uml.js"'), html.index('src="canvas/canvas.js"'))
        self.assertLess(html.index('src="canvas/marks.js"'), html.index('src="canvas/canvas.js"'))
        # And the class's panel, which canvas.js hands its helpers to as it loads.
        self.assertLess(html.index('src="canvas/uml-panel.js"'), html.index('src="canvas/canvas.js"'))
        # The bundle is the canvas's to load when it first draws, not the page's.
        self.assertNotIn("maxgraph", html)

    def test_what_the_canvas_takes_is_what_the_app_hands_over(self) -> None:
        app_js, canvas_js, engine_js = self._files()
        table = app_js.split("window.TerraneApp = {", 1)[1].split("};", 1)[0]
        handed = re.findall(r"^\s+([\w$]+): ([\w$]+),$", table, re.M)
        self.assertTrue(handed)
        self.assertFalse([pair for pair in handed if pair[0] != pair[1]], "a name handed over as another")
        head = canvas_js.split('"use strict";', 1)[1].split(";", 1)[0]
        taken = re.findall(r"([\w$]+) = app\.([\w$]+)", head)
        self.assertFalse([pair for pair in taken if pair[0] != pair[1]], "a name taken as another")
        by_engine = set(re.findall(r"\bapp\.([\w$]+)", engine_js))
        self.assertEqual({name for name, _ in taken} | by_engine | {"Canvas"}, {name for name, _ in handed})

    def test_a_label_of_the_canvas_is_words(self) -> None:
        """maxGraph takes every label as HTML here, so what `getLabel` gives
        for a cell is live markup unless it was escaped. A line's end words
        were not, and a link in one could cover the page of whoever opened
        the diagram. `label_probe.mjs` proves it in a browser."""
        _, _, engine_js = self._files()
        self.assertIn("graph.setHtmlLabels(true);", engine_js)
        body = engine_js.split("graph.getLabel = function (cell) {", 1)[1].split("\n    };", 1)[0]
        escaped = 'if (cell && cell.terraneLabel) return escapeText(String(cell.value || ""));'
        last = 'return typeof cell.value === "string" ? cell.value : "";'
        self.assertIn(escaped, body)
        self.assertLess(body.index(escaped), body.index(last))
        # And what a cell is given to say, so a new kind of cell is looked at:
        # the parts of the estate (HTML textPart made, or nothing), the
        # diagram's own (`terraneOwn`, a label function each) and end words.
        said = re.findall(r"insert(?:Vertex|Edge)\(.*?\bvalue: ([^,]+)", engine_js)
        self.assertEqual(set(said), {"p.value", '""', 'a.label || ""', "String(words)", '"Lane " + (all.length + 1)',
                                     '"Lane " + (i + 1)'})
        self.assertEqual(len(said), len(re.findall(r"\.insert(?:Vertex|Edge)\(", engine_js)))

    def test_the_canvas_can_be_driven_and_says_when_it_is_ready(self) -> None:
        # What the assistant's headless page calls: a draw that saves, and a
        # promise that the diagram is open. Neither is read by app.js, so
        # nothing else would notice one renamed.
        _, canvas_js, _ = self._files()
        self.assertIn("Canvas.drawTextAndSave = drawTextAndSave;", canvas_js)
        self.assertIn("window.TerraneCanvasReady", canvas_js)

    def test_every_call_into_the_canvas_is_one_it_makes(self) -> None:
        app_js, canvas_js, engine_js = self._files()
        called = set(re.findall(r"\bCanvas\.(\w+)", app_js))
        made = set(re.findall(r"^\s+Canvas\.(\w+) = ", canvas_js, re.M))
        made |= set(re.findall(r'defineProperty\(Canvas, "(\w+)"', canvas_js))
        # The engine is the one name engine.js puts there itself.
        made |= set(re.findall(r"^\s+Canvas\.(\w+) = ", engine_js, re.M))
        self.assertIn("open", called)
        self.assertEqual(called - made, set())
        # And what the canvas and the app ask of the engine -- the app draws
        # a diagram's own shapes on a drawing the canvas is not open on, and
        # fits the sheet to them -- is what the engine gives.
        asked = set(re.findall(r"\bCanvas\.engine\.(\w+)", canvas_js + app_js))
        given = set(re.findall(r"(\w+): \w+", engine_js.split("Canvas.engine = {", 1)[1].split("};", 1)[0]))
        self.assertIn("attach", asked)
        self.assertEqual(asked - given, set())


class TestEveryPageKeepsItsPlace(unittest.TestCase):
    """A reload on the Model, the Library, Checks or a flow landed on Home or
    the capability map: those pages wrote no address. And hiding the
    sidebar on any page but a drawing left no way back, since the button
    sat in the drawing's head, which every page hides. Both read off the
    app's own files, as the shapes are above."""

    WEB = REPO / "80_APP" / "web"
    # Drawn on the sheet, not opened over it: their address is the view's.
    DRAWN = {"report", "timeline"}

    def _app(self) -> str:
        return (self.WEB / "app.js").read_text(encoding="utf-8")

    def test_every_page_writes_an_address(self) -> None:
        app_js = self._app()
        panels = set(re.findall(r'state\.panel = "([a-z]+)"', app_js))
        self.assertIn("library", panels)
        addressed = app_js.split("  function syncUrl() {", 1)[1].split("  function readUrl() {", 1)[0]
        for panel in sorted(panels - self.DRAWN):
            with self.subTest(panel=panel):
                self.assertIn('"%s"' % panel, addressed,
                              "the %s page writes no address, so a reload loses it" % panel)

    def test_every_address_written_is_read_back(self) -> None:
        app_js = self._app()
        written = app_js.split("  function pageHash() {", 1)[1].split("  function isPageHash(", 1)[0]
        read = app_js.split("  function isPageHash(w) {", 1)[1].split("  }", 1)[0]
        pages = set(re.findall(r'return "#([a-z]+)', written))
        self.assertEqual(pages, {"model", "library", "checks", "flows"})
        for page in sorted(pages):
            with self.subTest(page=page):
                self.assertIn("w.%s !== undefined" % page, read)

    def test_the_way_back_to_the_sidebar_is_outside_the_head_pages_hide(self) -> None:
        html = (self.WEB / "index.html").read_text(encoding="utf-8")
        stage = html.index('<main class="stage">')
        head = html.index('<div class="stage-head">')
        button = html.index('id="btnRailOpen"')
        self.assertLess(stage, button)
        self.assertLess(button, head, "the button is back in the head that showPanel hides")
        self.assertIn('.querySelector(".stage-head").hidden = on', self._app(),
                      "if the pages stop hiding the head, this test is guarding the wrong thing")


class TestTheTour(unittest.TestCase):
    """The tour is offered once, on Home, and the offer can be put away for
    good. Put away with no way back, it would be the hidden sidebar again:
    so Help, the jump box and Home's banner each start it, and the steps it
    names are the seven the design file draws (V11)."""

    def _app(self) -> str:
        return (REPO / "80_APP" / "web" / "app.js").read_text(encoding="utf-8")

    @staticmethod
    def _function(app_js: str, name: str) -> str:
        body = app_js.split("  function %s(" % name, 1)[1]
        return body.split("\n  function ", 1)[0]

    def test_the_tour_can_always_be_started_again(self) -> None:
        app_js = self._app()
        self.assertIn('tourStore("off")', app_js, "the offer can be put away for good")
        for where in ("openGuide", "openStart"):
            with self.subTest(where=where):
                self.assertIn("startTour(", self._function(app_js, where))
        # The palette's actions, by the function that makes them: read by the
        # line they were returned on, the test broke when the canvas's own
        # actions went first.
        actions = self._function(app_js, "paletteActions")
        self.assertIn('name: "Take the tour"', actions)
        self.assertIn("startTour(", actions)

    def test_the_seven_steps_the_design_draws(self) -> None:
        steps = self._app().split("var TOUR_STEPS = [", 1)[1].split("\n  ];", 1)[0]
        titles = re.findall(r'\{ title: "([^"]+)"', steps)
        self.assertEqual(titles, ["Every diagram, by layer", "Open one", "Press a box", "What depends on it",
                                  "Move around", "The model underneath", "Draw your own"])
        self.assertNotIn("coach", self._app().replace("COACH", ""), "the strip the tour replaced is gone")


class TestTheTeamServersPage(unittest.TestCase):
    """What the page adds on a team server, read off its own files: who is
    signed in, Get latest, Propose, and a save that was not saved."""

    WEB = REPO / "80_APP" / "web"

    def _app(self) -> str:
        return (self.WEB / "app.js").read_text(encoding="utf-8")

    def _function(self, name: str) -> str:
        return TestTheTour._function(self._app(), name)

    def test_the_page_asks_the_teams_three_routes(self) -> None:
        app_js = self._app()
        self.assertIn('api("/api/team")', app_js)
        self.assertIn('api("/api/team/latest", {})', app_js)
        self.assertIn('api("/api/team/propose", {})', app_js)

    def test_an_ordinary_app_has_no_team_bar(self) -> None:
        self.assertIn("state.overview.team", self._function("isTeam"))
        self.assertTrue(self._function("showTeamBar").lstrip().split("{", 1)[1].lstrip().startswith("if (!isTeam()"))
        # Made by the page and not in its file: hidden is not absent.
        self.assertNotIn("team", (self.WEB / "index.html").read_text(encoding="utf-8").lower())

    def test_a_save_that_was_not_saved_is_told_apart(self) -> None:
        self.assertIn("data.saved === false", self._function("api"))
        self.assertIn("err.saved === false", self._function("fail"))
        app_js = self._app()
        pressed = app_js.split('$("drawerSave").addEventListener("click"', 1)[1].split("});", 1)[0]
        self.assertIn("err.saved === false", pressed, "the panel the save was made in says so itself")

    # What these hold is how the canvas's functions call each other. What the
    # calls come to is `80_APP/tools/dev/team_probe.mjs`, in a browser.

    def _canvas(self, name: str) -> str:
        canvas_js = (self.WEB / "canvas" / "canvas.js").read_text(encoding="utf-8")
        body = canvas_js.split("  function %s(" % name, 1)[1].split("\n  }\n", 1)[0]
        return "\n".join(line for line in body.split("\n") if not line.strip().startswith("//"))

    def assertInOrder(self, text: str, *pieces: str) -> None:
        at = 0
        for piece in pieces:
            found = text.find(piece, at)
            self.assertNotEqual(found, -1, "%r is missing, or before what it follows" % piece)
            at = found + len(piece)

    def test_a_save_that_lands_sends_what_did_not(self) -> None:
        landed, failed = self._canvas("canvasSave").split("}, function (err) {", 1)
        self.assertInOrder(landed, 'sendMarked(mine, "/api/canvas/save"', "mine.sheetUnsent = false",
                           'setCanvasStatus("saved")', "sendUnsent(mine)")
        self.assertInOrder(failed, "mine.sheetUnsent = true", 'setCanvasStatus("failed"')
        again = self._canvas("sendUnsent")
        self.assertInOrder(again, "!ask.refused", "mine.fieldsLatest[key] === ask", "sendField(mine, key, ask)")
        self.assertInOrder(again, "mine.sheetUnsent", "!holding(mine)", "savedBehind()")

    def test_only_the_last_value_typed_in_a_field_counts(self) -> None:
        self.assertInOrder(self._canvas("canvasSetField"), "cv.fieldsLatest[key] = ask", "sendField(mine, key, ask)")
        landed, failed = self._canvas("sendField").split("}, function (err) {", 1)
        self.assertInOrder(landed, "mine.fieldsLatest[key] === ask", "mine.fieldSends[key]", "return ask.held;", "latest() ? api(",
                           "if (!latest()) { passed(); return; }", "delete mine.fieldsUnsent[key]", 'setCanvasStatus("saved")',
                           "sendUnsent(mine)")
        # Kept whatever the reason; the reason only says whether to send it again.
        self.assertInOrder(failed, "if (!latest()) { passed(); return; }", "ask.refused = refusedForGood(err)",
                           "mine.fieldsUnsent[key] = ask;", 'setCanvasStatus("failed", err.message, fieldNotSaved(')
        self.assertNotIn("if (", failed.split("passed(); return; }", 1)[1].split("mine.fieldsUnsent[key] = ask;", 1)[0])

    def test_a_record_saved_elsewhere_drops_what_the_canvas_kept_of_it(self) -> None:
        """Told in `api`, which every save of the page goes through, so that
        a form added later cannot forget to."""
        self.assertInOrder(self._function("api"), "Canvas.writing(route, body)", "fetch(path, opts)", "if (!res.ok)",
                           "wrote(true)", "wrote(false)")
        for name in ("app.js", "canvas/canvas.js"):
            text = (self.WEB / name).read_text(encoding="utf-8")
            for route in ("/api/save", "/api/entity/source/save", "/api/delete"):
                with self.subTest(file=name, route=route):
                    sent = re.findall(r"""(\w*)\(\s*["']%s["']""" % re.escape(route), text)
                    self.assertEqual(set(sent) - {"api"}, set(), "a save that does not go through api")
        writing = self._canvas("writing")
        self.assertInOrder(writing, '"/api/save", "/api/entity/source/save", "/api/delete"', "!body.patch",
                           "ask.id === body.id && ask.values !== body.values", ".held = held", "!landed",
                           "delete mine.fieldsLatest[key]", "delete mine.fieldsUnsent[key]", "release()")

    def test_the_head_does_not_say_saved_over_what_is_not(self) -> None:
        self.assertInOrder(self._canvas("setCanvasStatus"), 'kind === "saved" && unsent(cv)', 'kind = "failed"',
                           "cv.fieldsOut", 'kind = "saving"', "cv.status = kind")

    def test_a_save_says_which_file_it_was_drawn_on(self) -> None:
        """The mark is sent and taken in one place, for the canvas and the
        two panels alike, and the server alone judges it."""
        sent = self._function("sendMarked")
        self.assertInOrder(sent, "if (isTeam()) body.mark = held.mark", "api(route, body)", "held.mark = res.mark")
        # Refused, the file is read: this page's own lost save is not somebody else's.
        self.assertInOrder(sent, "err.said.moved", "throw err", 'api("/api/view?id="', "known(d)", "held.mark = d.mark",
                           "sendMarked(held, route, body, known)", "err.gone = !d", "throw err")
        self.assertInOrder(self._canvas("openCanvas"), 'mark: d ? d.mark : ""')
        for name in ("app.js", "canvas/canvas.js"):
            text = (self.WEB / name).read_text(encoding="utf-8")
            for route in ("/api/canvas/save", "/api/view/save", "/api/view/compose", "/api/view/delete"):
                with self.subTest(file=name, route=route):
                    self.assertNotIn('api("%s"' % route, text, "a diagram saved without its mark")

    def test_a_diagram_that_moved_is_asked_about_before_anything_is_sent(self) -> None:
        # `mine.moved` first: a text being drawn goes past any other hold.
        self.assertInOrder(self._canvas("canvasSave"), "if (holding(mine) && (mine.moved ||", "return null;",
                           'sendMarked(mine, "/api/canvas/save"', "!err.said.moved", "throw err", "mine.moved = true",
                           "mine.movedTo = err.said.mark", "return null;", "if (!res || res.held)", "showChanged(mine)")
        self.assertIn("c.moved", self._canvas("holding"))
        bar = self._canvas("showChanged")
        self.assertInOrder(bar, '"Someone else"', 'mine.gone ? " removed this diagram"', "leaveGone()", "loadAgain(mine, true)",
                           "mine.mark = mine.movedTo", "mine.base = mine.movedBase", "canvasSave()")

    def test_a_panel_refused_keeps_what_was_typed_and_offers_the_diagram_as_it_is(self) -> None:
        for name, route in (("openViewEditor", "/api/view/save"), ("openViewEditor", "/api/view/delete"),
                            ("openViewComposer", "/api/view/compose")):
            with self.subTest(panel=name, route=route):
                self.assertInOrder(self._function(name), 'sendMarked(held, "%s"' % route, "sameHeld(held)")
        # From the one panel to the other, the mark goes with the text it is of.
        self.assertIn("openViewComposer(d.isNew ? null : d.id, payload.data, held)", self._function("openViewEditor"))
        self.assertIn("openViewEditor(viewId, lastText, held)", self._function("openViewComposer"))
        said = self._function("saysMoved")
        self.assertInOrder(said, "drawerSays(", "What you typed is still here", "err.gone ? leaveGone() : again()")

    def test_a_refusal_for_a_panel_that_is_closed_is_not_said_in_another(self) -> None:
        self.assertInOrder(self._function("saysMoved"), "state.drawer !== held.panel", 'toast("err", "Not saved"',
                           "panelInHand()", "again()", "return false", "drawerSays(")
        for name in ("openViewEditor", "openViewComposer"):
            with self.subTest(panel=name):
                self.assertInOrder(self._function(name), "openDrawer(", "held.panel = state.drawer")

    def test_the_page_does_not_offer_what_a_team_server_refuses(self) -> None:
        for name, button in (("checksHead", "Regenerate the diagrams"),
                             ("renderProjectTab", "Add them to the ignore file")):
            with self.subTest(button=button):
                self.assertInOrder(self._function(name), "&& !isTeam())", button)

    def test_get_latest_looks_again_when_its_answer_comes(self) -> None:
        self.assertInOrder(self._function("getLatest"), "Canvas.finish()", 'api("/api/team/latest", {})',
                           "loadEstateAgain()", "openConflict(files)")
        self.assertInOrder(self._function("loadEstateAgain"), "Canvas.takeIn()", "team.owed = !!state.drawer")
        self.assertInOrder(self._function("openConflict"), "if (state.drawer) {", "return;", "openDrawer(")
        self.assertIn("if (team.owed) loadEstateAgain()", self._function("closeDrawer"))
        self.assertInOrder(self._canvas("finish"), "if (mine.timer) savedBehind()", "else sendUnsent(mine)", "idle(mine)")
        self.assertInOrder(self._canvas("takeIn"), "cv.reload = !!cv.id", "sendUnsent(cv)", "bringUp(cv)")
        self.assertInOrder(self._canvas("bringUp"), "unsaved(mine) || holding(mine) || busy(mine) || state.drawer",
                           "setTimeout(", "loadAgain(mine, false,", "mine.reload = true", "bringUp(mine)")

    def test_the_link_is_https_and_the_picture_is_an_image(self) -> None:
        panel = self._function("proposal")
        self.assertIn("/^https:\\/\\//.test(", panel)
        self.assertIn('rel: "noopener noreferrer"', panel)
        self.assertIn('"data:image/svg+xml;charset=utf-8," + encodeURIComponent(', panel)
        self.assertNotIn("innerHTML", panel)


class TestTheSourcesPage(unittest.TestCase):
    """What Settings > Sources says of a comparing source. The Backstage card
    said "Never written", and the side panel "Nothing is written either
    way", of a source whose pull had written eight records."""

    def _app(self) -> str:
        return (REPO / "80_APP" / "web" / "app.js").read_text(encoding="utf-8")

    def test_the_backstage_card_says_what_a_pull_brought_in(self) -> None:
        row = TestTheTour._function(self._app(), "sourceRow")
        backstage = row.split('if (s.tool === "backstage") {', 1)[1].split("} else {", 1)[0]
        # The engine's count, not one worked out in the page.
        self.assertIn("s.compared.pulled", backstage)
        self.assertIn(" brought in by a pull", backstage)
        self.assertIn("A pull has brought nothing in yet", backstage)
        self.assertNotIn("Never written", backstage)
        # The CMDB's card keeps its words.
        self.assertIn('stateText = "Never written";', row.split('if (s.tool === "backstage") {', 1)[1])

    def test_the_side_panel_does_not_say_nothing_is_ever_written(self) -> None:
        side = self._app().split('sideNote(side, "Compares"', 1)[1].split(");", 1)[0]
        # The sentence as the page shows it, its JavaScript pieces joined.
        side = re.sub(r'"\s*\+\s*"', "", side)
        self.assertNotIn("Nothing is written either way", side)
        self.assertIn("terrane backstage pull", side)
        # Checks' Drift tab reads a CMDB's exports alone: the panel once said
        # every comparing source's differences were listed there.
        self.assertNotIn("what differs is listed in Checks", side)
        self.assertIn("A CMDB's differences are listed in Checks", side)
        self.assertIn("terrane backstage drift", side)
