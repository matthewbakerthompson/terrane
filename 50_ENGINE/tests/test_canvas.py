"""Tests for the canvas's endpoints: New diagram, drawn by placing things.

What is checked: the picker is offered the library's parts for the boxes a
diagram draws, the views that box what they draw, Network Topology's
accounts and zones and the systems; a part is found by what each cloud
calls it, and one dropped into an account of a cloud is that cloud's
product, the person's choice of its products kept; a part placed is a record with the
part's defaults and the fields of every boundary it was dropped into, its
id made from the name it was given, a name already taken numbered rather
than reused, and what the kind of record needs and the drop did not say
listed rather than guessed; a diagram is written the first time something
is on it, with an id from its title that no view has, and rewritten by
value after, a line someone added by hand kept; one placing a view that is
not here is refused with nothing written; a drawing of placed views draws
through the preview the canvas uses; and the overview says which diagrams
open on the canvas.

A kit (V17): the picker offers every kit beside the parts, each with the
systems it makes and what it asks; dropped into an account it lands there,
offered the owner every system there names and the domain its records
agree on, and says what each system runs on there, the services a zone's
systems share said once; with nowhere to land it waits and says for what;
what the shapes' vocabulary asks goes to the product; and Place is
Assemble's own create, one product that loads, its id numbered when taken.

Add on shelves (V18): the kinds come shelf by shelf, each under its group,
the groups in the library's order; a kind says the kits that make one and
as what; a maker's list of products is three products, not two; and every
kind the library ships has an icon of its own that the icons file draws.

The rest of the estate (V19): the estate's data, actors and teams come with
what a line would join each to, most sensitive data first; a building block
dropped into an account lands there, owned as most of its services are,
its services in the order its lines run, each the cloud's usual product;
placed, they are written with the account's fields and their lines, and the
same name again is refused rather than written twice.
"""

from __future__ import annotations

import json
import re
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from terrane.blocks import offered  # noqa: E402
from terrane.loader import read_data_file  # noqa: E402

from _fixture import REPO, Sandbox  # noqa: E402

INTO = [
    {"field": "cloud_provider", "value": "AWS"},
    {"field": "cloud_account", "value": "prod-lending"},
    {"field": "region", "value": "eu-west-2"},
    {"field": "availability_zone", "value": "eu-west-2a"},
]


def _server(root: Path):
    sys.path.insert(0, str(REPO / "80_APP" / "app"))
    import importlib

    import server as server_module

    importlib.reload(server_module)
    server_module.REPO_ROOT = root
    return server_module


KIT_INTO = INTO[:3]


class TestAKitOnTheCanvas(unittest.TestCase):
    """A sandbox of its own: the tests above add a system with no owner to
    prod-lending, and what a kit offers is read off what is there."""

    @classmethod
    def setUpClass(cls) -> None:
        cls.sandbox = Sandbox(seed=True)
        cls.root = cls.sandbox.__enter__()
        cls.server = _server(cls.root)

    @classmethod
    def tearDownClass(cls) -> None:
        cls.sandbox.__exit__(None, None, None)

    def _assistant(self, **body):
        ask = {"kit": "ai-assistant-baseline", "into": KIT_INTO, "name": "Lending assistant",
               "with": {"sources": ["SYS-LENDING-API", "SYS-CORE-LEDGER"]}}
        ask.update(body)
        return self.server.api_canvas_kit({}, ask)

    def test_the_picker_offers_the_kits_beside_the_parts(self) -> None:
        got = self.server.api_canvas_parts({}, {})
        kits = {k["id"]: k for k in got["kits"]}
        self.assertEqual(got["counts"]["kits"], len(kits))
        self.assertGreaterEqual(len(kits), 11)
        assistant = kits["ai-assistant-baseline"]
        self.assertEqual([s["name"] for s in assistant["systems"]],
                         ["Service", "Chat", "Inference service", "Document ingestion", "Retrieval index",
                          "Conversation history"])
        # A line made for each source is the product's line to it, not a part.
        self.assertEqual([(a["ask"], a["names"], a["list"]) for a in assistant["asks"]],
                         [("Answers from", "systems", True)])
        # A token in a name is said by what it is asked as.
        self.assertIn("Partner adapter", [s["name"] for s in kits["adapter-baseline"]["systems"]])

    def test_a_kit_dropped_in_an_account_lands_there(self) -> None:
        got = self._assistant()
        self.assertEqual((got["id"], got["lands"], got["dropped"], got["missing"]),
                         ("PRD-LENDING-ASSISTANT", "AWS|prod-lending|eu-west-2", True, []))
        self.assertEqual((got["owner"], got["ownerWhy"], got["domain"]),
                         ("ORG-PRODUCT", "As every system already in prod-lending.", "Lending"))
        app, data = got["makes"]
        self.assertEqual((app["words"], app["placed"], app["shared"]),
                         ("app", True, ["Amazon EKS", "Amazon CloudWatch"]))
        said = {s["part"]: [("its own " if u["own"] else "") + u["name"] for u in s["adds"]]
                for g in got["makes"] for s in g["systems"]}
        self.assertEqual(said["Inference service"], ["Amazon Bedrock", "Amazon Bedrock Guardrails"])
        self.assertEqual(said["Service"], ["its own Amazon ElastiCache"])
        self.assertEqual(said["Chat"], ["Microsoft Entra ID"])
        self.assertEqual((data["words"], [s["part"] for s in data["systems"]]),
                         ("data", ["Retrieval index", "Conversation history"]))
        self.assertIn("Amazon RDS for PostgreSQL", said["Conversation history"])
        # The account is still the one it was dropped in once it is sent back.
        again = self._assistant(lands=got["lands"], name="Lending helper")
        self.assertTrue(again["dropped"])
        made = got["assembly"]
        self.assertEqual(made["compose"], {"provider": "AWS", "modules": [
            {"module": "ai-assistant-baseline", "with": {"sources": ["SYS-LENDING-API", "SYS-CORE-LEDGER"]}}]})
        self.assertEqual({k: made["parameters"][k] for k in ("slug", "account", "region", "owner_org", "domain")},
                         {"slug": "lending-assistant", "account": "prod-lending", "region": "eu-west-2",
                          "owner_org": "ORG-PRODUCT", "domain": "Lending"})
        self.assertEqual(made["buildType"], "ai-assistant")

    def test_a_kit_with_nowhere_to_land_waits_and_says_for_what(self) -> None:
        got = self._assistant(into=[])
        self.assertEqual((got["lands"], got["missing"], got["assembly"], got["makes"]),
                         ("", ["where it lands", "who owns it"], None, []))
        # Where a product can land is where its systems land: an account's
        # subnets, region by region; not a "global" its records say.
        subnets = {(r["cloud_account"], r["region"]) for r in self.server._load_all()[0].all_of("tech_services")
                   if r.get("component_type") == "subnet"}
        self.assertTrue(got["landsOptions"])
        self.assertTrue(all((o["account"], o["region"]) in subnets for o in got["landsOptions"]))

    def test_what_the_shapes_ask_goes_to_the_product(self) -> None:
        got = self.server.api_canvas_kit({}, {"kit": "vendor-baseline", "into": KIT_INTO, "name": "Bureau feed",
                                              "with": {"vendor": "Experian", "caller_system": "SYS-LENDING-API"}})
        self.assertEqual(got["missing"], [])
        made = got["assembly"]
        self.assertEqual(made["compose"]["modules"], [{"module": "vendor-baseline"}])
        self.assertEqual({k: made["parameters"].get(k) for k in ("vendor", "vendor_region", "caller_system")},
                         {"vendor": "Experian", "vendor_region": "eu-west-1", "caller_system": "SYS-LENDING-API"})
        waiting = self.server.api_canvas_kit({}, {"kit": "vendor-baseline", "into": KIT_INTO, "name": "Bureau feed"})
        self.assertEqual(waiting["missing"], ["Vendor", "Called in line by"])
        with self.assertRaises(self.server.ApiError):
            self._assistant(**{"with": {"sources": ["SYS-NO-SUCH"]}})
        with self.assertRaises(self.server.ApiError):
            self._assistant(owner="ORG-NO-SUCH")
        with self.assertRaises(self.server.ApiError):
            self.server.api_canvas_kit({}, {"kit": "api-service"})

    def _block(self, **body):
        ask = {"block": "public-web-tier", "into": KIT_INTO, "name": "Lending portal"}
        ask.update(body)
        return self.server.api_canvas_block({}, ask)

    def test_a_block_dropped_lands_where_it_was_dropped(self) -> None:
        got = self._block()
        self.assertEqual((got["lands"], got["dropped"], got["missing"], got["clashes"]),
                         ("AWS|prod-lending|eu-west-2", True, [], []))
        # Owned as most of the account's services are, and said how many.
        self.assertEqual(got["owner"], "ORG-TECH")
        self.assertRegex(got["ownerWhy"], r"^As \d+ of the \d+ services already in prod-lending are\.$")
        # In the order its lines run: what a request meets first, first.
        self.assertEqual([(m["kind"], m["product"]) for m in got["makes"]], [
            ("DNS", "Amazon Route 53"), ("Content delivery network", "Amazon CloudFront"),
            ("Web application firewall", "AWS WAF"), ("Load balancer", "Application Load Balancer")])
        self.assertEqual([m["name"] for m in got["makes"]][0], "Lending portal DNS")
        self.assertTrue(got["chain"])
        self.assertEqual(len(got["lines"]), 3)
        # A provider's answer of a choice is its first product, not the
        # whole answer.
        tier = self._block(block="event-tier")
        self.assertIn(("Event stream", "Amazon Kinesis"), [(m["kind"], m["product"]) for m in tier["makes"]])
        # Clicked rather than dropped, it waits for an account and an owner,
        # and says what it would make without a cloud's products.
        loose = self._block(into=[])
        self.assertEqual((loose["lands"], loose["missing"]), ("", ["where it lands", "who owns it"]))
        self.assertEqual([m["product"] for m in loose["makes"]], ["", "", "", ""])
        with self.assertRaises(self.server.ApiError):
            self._block(block="no-such-block")

    def test_a_block_placed_is_written_with_its_account_and_lines(self) -> None:
        got = self._block(name="Onboarding edge", place=True)
        self.assertEqual(got["placed"], ["TS-ONBOARDING-EDGE-DNS", "TS-ONBOARDING-EDGE-CDN", "TS-ONBOARDING-EDGE-WAF",
                                         "TS-ONBOARDING-EDGE-LOAD-BALANCER"])
        cdn = read_data_file(self.root / [p for p in got["paths"] if p.endswith("TS-ONBOARDING-EDGE-CDN.yaml")][0])
        self.assertEqual({k: cdn.get(k) for k in ("cloud_provider", "cloud_account", "region", "owner_org_id", "product")},
                         {"cloud_provider": "AWS", "cloud_account": "prod-lending", "region": "eu-west-2",
                          "owner_org_id": "ORG-TECH", "product": "Amazon CloudFront"})
        model = self.server._load_all()[0]
        joined = {(r["from_tech_service_id"], r["to_tech_service_id"]) for r in model.relation_rows("tech_service_connects_to")}
        self.assertTrue({("TS-ONBOARDING-EDGE-DNS", "TS-ONBOARDING-EDGE-CDN"),
                         ("TS-ONBOARDING-EDGE-WAF", "TS-ONBOARDING-EDGE-LOAD-BALANCER")} <= joined)
        # The same name again is in the estate already: said, and not written.
        again = self._block(name="Onboarding edge")
        self.assertEqual(len(again["clashes"]), 4)
        with self.assertRaises(self.server.ApiError):
            self._block(name="Onboarding edge", place=True)

    def test_place_is_assembles_own_create(self) -> None:
        got = self._assistant(name="Lending desk assistant")
        out = self.server.api_assemble_create({}, got["assembly"])
        self.assertEqual((out["created"], out["errors"]), ("PRD-LENDING-DESK-ASSISTANT", []))
        record = read_data_file(self.root / out["path"])
        self.assertEqual((record["owner_org_id"], record["company_domain"], record["compose"]["provider"]),
                         ("ORG-PRODUCT", "Lending", "AWS"))
        systems = [s["id"] for g in got["makes"] for s in g["systems"]]
        self.assertEqual(len(systems), 6)
        self.assertTrue(set(systems) <= set(out["generated"]))
        # The same name again is numbered, and says what it stands in for.
        again = self._assistant(name="Lending desk assistant")
        self.assertEqual((again["id"], again["taken"]), ("PRD-LENDING-DESK-ASSISTANT-2", "PRD-LENDING-DESK-ASSISTANT"))
        self.assertEqual(again["assembly"]["parameters"]["slug"], "lending-desk-assistant-2")


class TestCanvas(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.sandbox = Sandbox(seed=True)
        cls.root = cls.sandbox.__enter__()
        cls.server = _server(cls.root)

    @classmethod
    def tearDownClass(cls) -> None:
        cls.sandbox.__exit__(None, None, None)

    def test_the_picker_offers_parts_views_accounts_zones_and_systems(self) -> None:
        got = self.server.api_canvas_parts({}, {})
        self.assertEqual({p["type"] for p in got["parts"]}, {"systems", "tech_services"})
        self.assertEqual(got["parts"][0]["type"], "systems")
        self.assertEqual(got["network"], "network-topology")
        network = [v for v in got["views"] if v["id"] == "network-topology"][0]
        self.assertEqual(network["fold"]["field"], "cloud_account")
        labels = [v["label"] for v in network["fold"]["values"]]
        self.assertIn("AWS · prod-lending", labels)
        # The on-prem parts have no account, and are left out by their cloud.
        self.assertEqual(labels[-1], "On-prem")
        self.assertIn("prod-lending", [a["value"] for a in got["accounts"]])
        self.assertIn("Private-App", [z["value"] for z in got["zones"]])
        self.assertEqual(got["counts"]["systems"], len(got["systems"]))
        # A view that tables what it shows, or is about one subject, is not
        # a boundary to place.
        self.assertTrue(all(not v["id"].startswith("product-") or v["nodes"] for v in got["views"]))

    def test_a_boundary_offered_holds_systems_or_what_they_run_on(self) -> None:
        # Every boxed view was on the shelf: Value Streams, sixty stages,
        # and the capability maps among them, as things to drop on a
        # system diagram.
        got = self.server.api_canvas_parts({}, {})
        offered = {v["id"] for v in got["views"] if v["offered"]}
        for view_id in ("network-topology", "application-landscape", "technology-stack"):
            self.assertIn(view_id, offered)
        for view_id in ("value-streams", "capability-map", "process-landscape", "data-landscape", "change-roadmap"):
            self.assertNotIn(view_id, offered)
        for view in got["views"]:
            if view["offered"]:
                self.assertTrue({"systems", "tech_services"} & set(view["types"]), view["id"])
        # Not offered, and still known: a diagram that places one keeps its
        # title and what it folds.
        self.assertIn("value-streams", {v["id"] for v in got["views"]})
        self.assertEqual(got["counts"]["views"], len(offered))

    def test_the_canvas_takes_a_record_off_by_delete_and_draws_before_it_saves(self) -> None:
        text = (Path(__file__).resolve().parents[2] / "80_APP" / "web" / "canvas" / "canvas.js").read_text(encoding="utf-8")
        # Delete on a placed box did nothing, and a box a view drew had no
        # button either.
        self.assertIn('(k === "Delete" || k === "Backspace") && pickedRecords().length', text)
        self.assertIn("function takeOff(ids)", text)
        self.assertIn("hides.push(id)", text)
        self.assertNotIn("function unplace(", text)
        # A box placed waited on the save, which checks the whole estate.
        place = text[text.index("function canvasPlace("):]
        record = place[place.index("pinsOf().push(item.id);"):place.index("var places = placesOf();")]
        self.assertNotIn("canvasSave()", record)
        self.assertLess(record.index("savedBehind();"), record.index("canvasDraw().then("))
        self.assertIn("v.offered !== false", text)

    def test_a_product_to_sketch_with_has_a_shipped_mark_and_its_kind(self) -> None:
        # Placing a cloud service asked for a name and wrote a record for
        # every box tried; a product is drawn as the diagram's own instead.
        got = self.server.api_canvas_parts({}, {})
        products = {p["id"]: p for p in got["products"]}
        self.assertEqual(len(products), len(got["products"]))
        web = Path(__file__).resolve().parents[2] / "80_APP" / "web" / "icons"
        kinds = {p["id"] for p in got["parts"]}
        for product in got["products"]:
            self.assertTrue((web / (product["icon"] + ".svg")).is_file(), product["id"])
            # A mark no product names has no kind, and is only sketched with.
            self.assertIn(product["kind"], kinds | {""}, product["id"])
            self.assertEqual(product["kind"] == "", product["category"] in ("More marks", "Tech logos"), product["id"])
            self.assertLessEqual(len(product["name"]), 34, product["id"])
        ec2 = products["AWS/Amazon EC2"]
        self.assertEqual((ec2["icon"], ec2["short"], ec2["set"], ec2["kind"]), ("aws/ec2", "EC2", "AWS", "vm"))
        self.assertEqual(products["AWS/AWS Lambda"]["short"], "Lambda")
        # Every mark shipped is on the shelf, but a boundary's or a category's.
        shipped = {m["icon"] for m in self.server._icon_map().listing()
                   if not m["icon"].split("/", 1)[1].startswith(("group-", "cat-"))}
        offered = {p["icon"] for p in got["products"]}
        self.assertLessEqual(shipped, offered)
        # Beyond them, only a category's mark a product of the library is drawn with.
        self.assertTrue(all(i.split("/", 1)[1].startswith("cat-") for i in offered - shipped), offered - shipped)
        self.assertEqual(products["mark/aws/iam"]["name"], "IAM")
        # The providers' whole sets, each mark by what it is called.
        self.assertGreater(len(got["products"]), 4000)
        self.assertEqual(products["mark/brands/apachekafka"]["name"], "Apache Kafka")
        self.assertEqual(products["mark/brands/apachekafka"]["category"], "Tech logos")
        self.assertEqual({p["set"] for p in got["products"]} - {"AWS", "Azure", "Google Cloud", "Other vendors"}, set())
        text = (Path(__file__).resolve().parents[2] / "80_APP" / "web" / "canvas" / "canvas.js").read_text(encoding="utf-8")
        sketch = text[text.index("function placeSketch("):text.index("/* A sketch made a record")]
        # Drawn by the engine as a shape of its own: no record, no prompt.
        self.assertIn('eng.add({ role: "shape"', sketch)
        self.assertNotIn("api(", sketch)
        self.assertNotIn("askPartName", sketch)
        # With Shift it is joined to the shape picked, the line drawn with it.
        self.assertIn('eng.add({ role: "line", from: from, to: key });', sketch)
        # Made a record only when someone says so: the shape stands for it then.
        made = text[text.index("function makeRecord("):text.index("function modelSection(")]
        self.assertIn('api("/api/canvas/record"', made)
        self.assertIn("eng.update(key, { stands_for: res.id });", made)

    def test_a_view_keeps_the_text_it_was_drawn_from(self) -> None:
        from terrane.query import parse_view
        base = {"view_id": "draft-x-abc123", "title": "X", "kind": "diagram", "drawing": "er"}
        view = parse_view(dict(base, from_text={"text": "users { id string pk }", "kind": "er", "keys": ["t-1"],
                                                "drawn": {"t-1": "ab12"}, "pending": True,
                                                "waiting": True}, rev=3),
                          Path("draft-x-abc123.view.yaml"))
        self.assertEqual(view.from_text["keys"], ["t-1"])
        self.assertEqual(view.from_text["drawn"], {"t-1": "ab12"})
        self.assertIs(view.from_text["pending"], True)
        self.assertIs(view.from_text["waiting"], True)
        self.assertEqual(view.rev, 3)
        plain = parse_view(dict(base))
        self.assertEqual((plain.from_text, plain.rev), ({}, 0))
        self.assertEqual(parse_view(dict(base, from_text={"text": "a", "kind": ""})).from_text["kind"], "")

    def test_from_text_that_is_not_a_mapping_of_the_right_things_is_refused(self) -> None:
        from terrane.query import ViewError, parse_view
        base = {"view_id": "draft-x-abc123", "title": "X", "kind": "diagram"}
        for bad in ("text", {"text": 5}, {"text": "a", "keys": "t-1"}, {"text": "a", "kind": "estate"},
                    {"text": "a", "kind": "poster"}, {"text": "a", "pending": "yes"}, {"text": "a", "waiting": "yes"},
                    {"text": "a", "drawn": ["t-1"]}, {"text": "a", "drawn": {"t-1": 4}},
                    {"text": "a", "drawn": {"t-1": None}}, {"text": "a", "other": 1}):
            with self.assertRaises(ViewError, msg=repr(bad)):
                parse_view(dict(base, from_text=bad), Path("x"))
        for bad in (-1, "3", True, 1.5):
            with self.assertRaises(ViewError, msg=repr(bad)):
                parse_view(dict(base, rev=bad), Path("x"))

    def test_a_diagram_says_how_far_along_it_is(self) -> None:
        from terrane.query import VIEW_STATUSES, ViewError, parse_view
        base = {"view_id": "a-sketch", "title": "A sketch", "category": "Application", "kind": "diagram"}
        self.assertEqual(parse_view(dict(base)).status, "")
        self.assertEqual(parse_view(dict(base, status="draft")).status, "Draft")
        for status in VIEW_STATUSES:
            self.assertEqual(parse_view(dict(base, status=status)).status, status)
        with self.assertRaises(ViewError):
            parse_view(dict(base, status="Finished"))
        got = self.server.api_canvas_parts({}, {})
        self.assertEqual(got["statuses"], list(VIEW_STATUSES))
        saved = self.server.api_canvas_save({}, {"data": dict(base, title="Status sketch", status="Proposed",
                                                              annotations=[])})
        listed = {v["viewId"]: v for v in self.server.api_overview({}, {})["views"]}
        self.assertEqual(listed[saved["id"]]["status"], "Proposed")
        self.assertIn("status: Proposed", (self.root / saved["path"]).read_text(encoding="utf-8"))

    def test_a_get_walks_the_models_folders_once(self) -> None:
        # The home page's one request walked them 73 times, most of the
        # seconds it took to open; a POST still sees what it wrote.
        server, walked = self.server, []
        watched = server._watched
        server._watched = lambda: walked.append(1) or watched()
        try:
            for _ in range(3):
                server._load_all()
            self.assertEqual(len(walked), 3)
            del walked[:]
            with server._held_still():
                for _ in range(3):
                    server._load_all()
            self.assertEqual(len(walked), 1)
            self.assertIsNone(server._REQUEST.marks)
            del walked[:]
            server._load_all()
            self.assertEqual(len(walked), 1)
        finally:
            server._watched = watched

    def test_a_diagram_is_drawn_from_text(self) -> None:
        # The reader is run as the page runs it: its own source, in Node.
        import json
        import shutil
        import subprocess
        node = shutil.which("node")
        if node is None:
            self.skipTest("node is not installed")
        text = (Path(__file__).resolve().parents[2] / "80_APP" / "web" / "canvas" / "canvas.js").read_text(encoding="utf-8")
        reader = text[text.index("  var CONNECTORS = "):text.index("  function openFromText(")] \
            + text[text.index("  function readDiagramText("):text.index("  /* Read, laid out and drawn;")]
        script = "const cv = {data: {}};\nfunction bag() { return Object.create(null); }\n" + reader + """
const said = require('fs').readFileSync(0, 'utf8');
const out = said.split(/\\r?\\n===\\r?\\n/).map(readDiagramText).map(r => ({
  order: r.order, groups: r.groups, down: r.down, error: r.error, tree: r.tree,
  lines: r.lines.map(l => [l.from, l.to, l.ends, l.dashed, l.label]),
  inside: r.order.filter(n => r.nodes[n].group).map(n => [n, r.nodes[n].group]),
  props: r.order.filter(n => Object.keys(r.nodes[n].props).length).map(n => [n, r.nodes[n].props])}));
console.log(JSON.stringify(out));
"""
        said = "\n===\n".join([
            "// a note\nUsers > CDN > API\nAPI > Store: reads and writes\nAPI --> Queue: events\nA <> B\nC < D, E\nP - Q",
            "Data { Store, Queue }\nVPC {\n  X [icon: aws-ec2, shape: diamond]\n  Y\n}\ndirection down",
            "A >", "G { A", "",
            # Eraser's own sample of a cloud architecture, as its editor opens on it.
            "API gateway [icon: aws-api-gateway]\nLambda [icon: aws-lambda]\nS3 [icon: aws-simple-storage-service]\n\n"
            "VPC Subnet [icon: aws-vpc] {\n  Main Server {\n    Server [icon: aws-ec2]\n    Data [icon: aws-rds]\n  }\n\n"
            "  Queue [icon: aws-auto-scaling]\n\n  Compute Nodes [color: red] {\n    Worker1 [icon: aws-ec2]\n"
            "    Worker2 [icon: aws-ec2]\n    Worker3 [icon: aws-ec2]\n  }\n}\n\nAnalytics [icon: aws-redshift]\n\n"
            "API gateway > Lambda > Server > Data\nServer > Queue\nQueue > Worker1, Worker2, Worker3\nS3 < Data\n"
            "Compute Nodes > Analytics",
            # Words every JavaScript object already has: each was found in
            # the reader's map before it was made, and so was no box.
            "constructor > toString\nvalueOf {\n  hasOwnProperty\n  __proto__\n}",
            # Frames in frames on one line, each closed where it is, and two
            # closed together at the end of a line of its own; and what
            # follows a frame that is no box nor line.
            "AWS [color: gray] { Web, VPC { EC2, Data { RDS\n } }, S3 }, SQS\nEC2 > RDS: SQL",
            "AWS { EC2 } > RDS"])
        got = json.loads(subprocess.run([node, "-e", script], input=said, capture_output=True, text=True,
                                        check=True, encoding="utf-8").stdout)
        self.assertEqual(got.pop()["error"], "A line needs a name at each end: \u201c> RDS\u201d")
        inline = got.pop()
        self.assertEqual((inline["error"], inline["order"], inline["groups"]),
                         ("", ["Web", "EC2", "RDS", "S3", "SQS"], ["AWS", "VPC", "Data"]))
        self.assertEqual({g: inline["tree"][g]["parent"] for g in inline["groups"]},
                         {"AWS": None, "VPC": "AWS", "Data": "VPC"})
        self.assertEqual(dict(inline["inside"]), {"Web": "AWS", "EC2": "VPC", "RDS": "Data", "S3": "AWS"})
        named = got.pop()
        self.assertEqual((named["error"], named["order"], named["groups"]),
                         ("", ["constructor", "toString", "hasOwnProperty", "__proto__"], ["valueOf"]))
        self.assertEqual(named["lines"], [["constructor", "toString", "end", False, ""]])
        self.assertEqual(named["inside"], [["hasOwnProperty", "valueOf"], ["__proto__", "valueOf"]])
        first, second = got[0], got[1]
        self.assertEqual(first["order"], ["Users", "CDN", "API", "Store", "Queue", "A", "B", "C", "D", "E", "P", "Q"])
        self.assertEqual(first["lines"], [
            ["Users", "CDN", "end", False, ""], ["CDN", "API", "end", False, ""],
            ["API", "Store", "end", False, "reads and writes"], ["API", "Queue", "end", True, "events"],
            ["A", "B", "both", False, ""], ["D", "C", "end", False, ""], ["E", "C", "end", False, ""],
            ["P", "Q", "none", False, ""]])
        self.assertEqual(second["groups"], ["Data", "VPC"])
        self.assertEqual(second["inside"], [["Store", "Data"], ["Queue", "Data"], ["X", "VPC"], ["Y", "VPC"]])
        self.assertEqual(second["props"], [["X", {"icon": "aws-ec2", "shape": "diamond"}]])
        self.assertTrue(second["down"])
        # What cannot be drawn is said, and nothing is drawn of it.
        self.assertIn("a name at each end", got[2]["error"])
        self.assertIn("never closed", got[3]["error"])
        self.assertIn("Nothing to draw", got[4]["error"])
        # Eraser's sample, read whole: ten boxes, a frame in a frame, a
        # frame given a color, and a line that runs from a frame.
        theirs = got[5]
        self.assertEqual(theirs["error"], "")
        self.assertEqual(theirs["order"], ["API gateway", "Lambda", "S3", "Server", "Data", "Queue", "Worker1",
                                           "Worker2", "Worker3", "Analytics"])
        self.assertEqual({g: theirs["tree"][g]["parent"] for g in theirs["groups"]},
                         {"VPC Subnet": None, "Main Server": "VPC Subnet", "Compute Nodes": "VPC Subnet"})
        self.assertEqual(theirs["tree"]["Compute Nodes"]["props"], {"color": "red"})
        self.assertEqual(dict(theirs["inside"])["Queue"], "VPC Subnet")
        self.assertEqual(len(theirs["lines"]), 9)
        self.assertIn(["Data", "S3", "end", False, ""], theirs["lines"])
        self.assertIn(["Compute Nodes", "Analytics", "end", False, ""], theirs["lines"])
        # Laid out by ELK, the frames its compound nodes, with the bands
        # behind it; and a sequence's blocks and numbers are there to ask for.
        self.assertIn('"elk.hierarchyHandling": "INCLUDE_CHILDREN"', text)
        self.assertIn("return laidInBands(read, inside, kids, size, tiles);", text)
        self.assertIn('var BLOCKS = [["loop", "Loop"], ["alt", "Alternative"], ["opt", "Optional"], ["par", "In parallel"]',
                      text)
        self.assertIn("function numberMessages()", text)
        # One step for Undo, whatever it draws; and the Line button puts the
        # tool in hand, where it only opened a menu and the drag that
        # followed moved a shape onto another.
        drawing = text[text.index("function drawFromText("):text.index("var COLOR_WORDS")]
        self.assertLess(drawing.index("cv.holdUndo = true;"), drawing.index("return drawLaid(read, eng, marks, laid, size, corner);"))
        self.assertIn("finally { cv.holdUndo = false; }", drawing)
        self.assertRegex(text, r'setCanvasTool\("line", cv\.lineRoute \|\| "straight"\);\s+openToolMenu\("cvLine"\);')

    def test_a_text_says_its_kind_and_a_process_is_laid_in_lanes(self) -> None:
        # Eraser's own samples, one for each kind its text draws, told apart
        # by how they are written; and its process, laid lane under lane.
        import json
        import shutil
        import subprocess
        node = shutil.which("node")
        if node is None:
            self.skipTest("node is not installed")
        text = (Path(__file__).resolve().parents[2] / "80_APP" / "web" / "canvas" / "canvas.js").read_text(encoding="utf-8")
        source = text[text.index("  var CONNECTORS = "):text.index("  function openFromText(")] \
            + text[text.index("  function readDiagramText("):text.index("  /* Read, laid out and drawn;")] \
            + text[text.index("  function textKind("):text.index("  // Drawn as one step of Undo")] \
            + text[text.index("  // The room a line's words take"):text.index("  /* A line drawn the way it was laid")] \
            + text[text.index("  function laidInLanes("):text.index("  // Drawn where it was laid")]
        # textKind asks uml.js whether a text is Mermaid's class diagram; read
        # by node itself, since the whole of it is too long for a command line.
        uml_js = Path(__file__).resolve().parents[2] / "80_APP" / "web" / "canvas" / "uml.js"
        script = "const window = {};\neval(require('fs').readFileSync(%s, 'utf8'));\nconst cv = {data: {}};\nfunction bag() { return Object.create(null); }\n" \
            "let said = '';\nfunction diagramKind() { return said; }\n" % json.dumps(uml_js.as_posix()) + source + """
const texts = require('fs').readFileSync(0, 'utf8').split(/\\r?\\n===\\r?\\n/);
const kinds = texts.map(textKind);
said = 'sequence';
const asked = textKind('A > B: Hello');
const read = readDiagramText(texts[3]);
const inside = {}, kids = {};
read.groups.forEach(g => { inside[g] = []; kids[g] = []; });
read.groups.forEach(g => { const up = read.tree[g].parent; if (up) kids[up].push(g); });
read.order.forEach(n => { for (let g = read.nodes[n].group; g; g = read.tree[g].parent) inside[g].push(n); });
read.sizes = {};
read.order.forEach(n => { read.sizes[n] = {w: 150, h: 64, words: 0, wide: 150}; });
console.log(JSON.stringify({kinds, asked, error: read.error, laid: laidInLanes(read, inside, kids)}));
"""
        cloud = "API [icon: aws-api-gateway]\nVPC {\n  Server [icon: aws-ec2]\n  Data [icon: aws-rds]\n}\nAPI > Server > Data"
        er = ("users [icon: user, color: blue] {\n  id string pk\n  displayName string\n  teams string\n}\n\n"
              "teams [icon: users] {\n  id string pk\n  name string\n}\n\nusers.teams <> teams.id")
        sequence = ("autoNumber on\n\nClient [icon: monitor]\nServer [icon: server]\n\nClient > Server: Data request\n"
                    "activate Server\nloop [label: until success] {\n  Server > Server: Check\n}\n"
                    "Server --> Client: Data response\ndeactivate Server")
        process = ("title Online Order Fulfillment\n\nCustomer {\n  Need product [type: event]\n"
                   "  Place order [type: activity, icon: shopping-cart]\n  Order completed [type: event]\n}\n\n"
                   "Online Store {\n  Sales {\n    Verify payment [type: activity]\n    Payment approved? [type: gateway, icon: x]\n  }\n"
                   "  Warehouse {\n    Pick items [type: activity, icon: box]\n    Ship order [type: activity]\n  }\n}\n\n"
                   "Need product > Place order\nPlace order --> Verify payment : Order\nVerify payment > Payment approved?\n"
                   "Payment approved? > Pick items : Yes\nPayment approved? --> Order completed : Payment declined\n"
                   "Pick items > Ship order\nShip order --> Order completed : Shipment")
        flow = "Start [shape: oval]\nValid? [shape: diamond]\nStart > Valid?\nValid? > End: Yes"
        entities = "customer {\n  id uuid\n  name text\n}\naccount {\n  id uuid\n  customer_id uuid\n}"
        got = json.loads(subprocess.run([node, "-e", script], input="\n===\n".join([cloud, er, sequence, process, flow, entities]),
                                        capture_output=True, text=True, check=True, encoding="utf-8").stdout)
        self.assertEqual(got["kinds"], ["", "er", "sequence", "process", "", "er"])
        # What the text leaves open, the diagram's own kind settles.
        self.assertEqual(got["asked"], "sequence")
        self.assertEqual(got["error"], "")
        at, boxes = got["laid"]["at"], got["laid"]["boxes"]
        # Along the flow, a column a step.
        along = ["Need product", "Place order", "Verify payment", "Payment approved?", "Pick items", "Ship order", "Order completed"]
        self.assertEqual(sorted(along, key=lambda n: at[n]["x"]), along)
        # A lane under a lane, each the pool's whole width, a pool's lanes in it.
        self.assertLess(boxes["Customer"]["y2"], boxes["Online Store"]["y1"])
        self.assertLess(boxes["Sales"]["y2"], boxes["Warehouse"]["y1"])
        self.assertEqual((boxes["Customer"]["x1"], boxes["Customer"]["x2"]), (boxes["Online Store"]["x1"], boxes["Online Store"]["x2"]))
        for lane in ("Sales", "Warehouse"):
            self.assertGreater(boxes[lane]["x1"], boxes["Online Store"]["x1"])
            self.assertLess(boxes[lane]["x2"], boxes["Online Store"]["x2"])
            self.assertGreater(boxes[lane]["y1"], boxes["Online Store"]["y1"])
            self.assertLess(boxes[lane]["y2"], boxes["Online Store"]["y2"])
        for name, lane in (("Place order", "Customer"), ("Verify payment", "Sales"), ("Ship order", "Warehouse")):
            self.assertGreater(at[name]["y"], boxes[lane]["y1"])
            self.assertLess(at[name]["y"] + 64, boxes[lane]["y2"])
            self.assertGreater(at[name]["x"], boxes[lane]["x1"])
            self.assertLess(at[name]["x"] + 150, boxes[lane]["x2"])
        # A process is drawn in its own shapes and carries no vendor's mark:
        # `icon: x` on a gateway came out as a company's logo.
        drawing = text[text.index("function drawFromText("):text.index("function textKind(")]
        self.assertIn('if (kind !== "process") {', drawing)
        self.assertIn('var tiles = kind !== "process" && (', drawing)
        self.assertIn('type === "event" ? (led[n] && !leads[n] ? "end-event" : "start-event") : type === "gateway" ? "gateway"', drawing)
        self.assertIn('if (kind === "er") return drawAsOne(eng, replacing, function () { return drawEntities(text, eng); }, "er");',
                      drawing)

    def _in_node(self, script: str):
        import json
        import shutil
        import subprocess
        node = shutil.which("node")
        if node is None:
            self.skipTest("node is not installed")
        return json.loads(subprocess.run([node, "-e", script], capture_output=True, text=True, check=True,
                                         encoding="utf-8", timeout=200).stdout)

    def test_a_second_start_does_not_turn_the_loop_it_joins(self) -> None:
        # Written first, the timer that comes in at B had the line from A to
        # B taken for the one back, and A stood after C.
        text = (Path(__file__).resolve().parents[2] / "80_APP" / "web" / "canvas" / "canvas.js").read_text(encoding="utf-8")
        got = self._in_node("function bag() { return Object.create(null); }\n"
            + text[text.index("  // The room a line's words take"):text.index("  /* A line drawn the way it was laid")]
            + text[text.index("  function laidInLanes("):text.index("  // Drawn where it was laid")] + """
const out = ['Timer>B Start>A A>B B>C C>A', 'Timer>B Start>Z Z>A C>A A>B B>C'].map(said => {
  const lines = said.split(' ').map(s => s.split('>')), order = [...new Set(lines.flat())];
  const read = {order, nodes: {}, sizes: {}, groups: ['L'], tree: {L: {parent: null}}};
  order.forEach(n => { read.nodes[n] = {name: n, props: {}, group: 'L'}; read.sizes[n] = {w: 150, h: 64, words: 0, wide: 0}; });
  read.lines = lines.map(l => ({from: l[0], to: l[1], label: ''}));
  const at = laidInLanes(read, {L: order}, {L: []}).at;
  return Object.fromEntries(order.map(n => [n, at[n].x]));
});
console.log(JSON.stringify(out));
""")
        # Two starts that lead to as much; and one that leads to more, which
        # is the main one however its lines are written.
        for x in got:
            self.assertTrue(x["Start"] < x["A"] < x["B"] < x["C"], x)
            self.assertLess(x["Timer"], x["B"])

    def test_the_png_says_the_model_only_of_what_is_from_it(self) -> None:
        # The foot of the app's own picture, as the SVG's (test_agent_diagram).
        text = (Path(__file__).resolve().parents[2] / "80_APP" / "web" / "app.js").read_text(encoding="utf-8")
        got = self._in_node(text[text.index("  function fromTheModel("):text.index("  function exportPng(")] + """
const own = {key: 'a', role: 'shape'}, box = {data: {id: 'SYS-GL'}}, line = {data: {source: 'a', target: 'b'}};
console.log(JSON.stringify([
  {elements: [], annotations: [own]}, {elements: [line], annotations: [own]}, {elements: [box], annotations: [own]},
  {elements: [], annotations: [own, {key: 'l', role: 'lane', stands_for: 'ACT-1'}]}, {elements: []}, null].map(fromTheModel)));
""")
        self.assertEqual(got, [False, False, True, True, True, True])

    def test_a_long_process_is_laid_in_time(self) -> None:
        # A chain across three lanes, a gateway every fourth step and its
        # "no" back to where the work began. Every pair of columns was tried
        # for each line: sixteen seconds at sixty steps, forty-eight at eighty.
        import json
        import shutil
        import subprocess
        node = shutil.which("node")
        if node is None:
            self.skipTest("node is not installed")
        text = (Path(__file__).resolve().parents[2] / "80_APP" / "web" / "canvas" / "canvas.js").read_text(encoding="utf-8")
        script = "function bag() { return Object.create(null); }\n" \
            + text[text.index("  // The room a line's words take"):text.index("  /* A line drawn the way it was laid")] \
            + text[text.index("  function laidInLanes("):text.index("  // Drawn where it was laid")] + """
const out = [60, 80].map(n => {
  const read = {order: [], nodes: {}, lines: [], sizes: {}, groups: ['A', 'B', 'C'], tree: {}};
  const inside = {A: [], B: [], C: []}, kids = {A: [], B: [], C: []};
  read.groups.forEach(g => { read.tree[g] = {parent: null, props: {}}; });
  for (let i = 0; i < n; i += 1) {
    const name = 'Step ' + i, lane = read.groups[i % 3], gate = i % 4 === 3;
    read.order.push(name); read.nodes[name] = {name, props: {}, group: lane}; inside[lane].push(name);
    read.sizes[name] = gate ? {w: 52, h: 52, words: 34, wide: 110} : {w: 150, h: 64, words: 0, wide: 0};
    if (i) read.lines.push({from: 'Step ' + (i - 1), to: name, label: i % 4 === 0 ? 'yes' : ''});
    if (gate) read.lines.push({from: name, to: 'Step ' + (i - 2), label: 'no'});
  }
  const from = Date.now(), laid = laidInLanes(read, inside, kids);
  const took = Date.now() - from, all = Object.values(laid.routes).flatMap(r => r.run);
  const foot = laid.boxes.C.y2;
  return {took, routed: Object.keys(laid.routes).length, lines: read.lines.length,
    inside: all.every(p => p.y < foot - 2 && p.x > laid.boxes.C.x1 && p.x < laid.boxes.C.x2),
    along: read.order.every((k, i) => !i || laid.at[k].x > laid.at['Step ' + (i - 1)].x)};
});
console.log(JSON.stringify(out));
"""
        got = json.loads(subprocess.run([node, "-e", script], capture_output=True, text=True, check=True,
                                        encoding="utf-8", timeout=200).stdout)
        for one in got:
            self.assertEqual(one["routed"], one["lines"])
            # Each step a column on from the last: a "no" back is no step on.
            self.assertTrue(one["along"])
            self.assertTrue(one["inside"])
            # Well under two seconds alone; the rest is for a busy machine.
            self.assertLess(one["took"], 8000)

    def test_the_text_is_read_as_erasers_documentation_writes_it(self) -> None:
        # Every construct its pages give, run through the reader in Node: a
        # name in quotes, a link, what a line is given after its colon, the
        # lines that set a whole diagram, a legend.
        import json
        import shutil
        import subprocess
        node = shutil.which("node")
        if node is None:
            self.skipTest("node is not installed")
        text = (Path(__file__).resolve().parents[2] / "80_APP" / "web" / "canvas" / "canvas.js").read_text(encoding="utf-8")
        source = text[text.index("  var CONNECTORS = "):text.index("  function openFromText(")] \
            + text[text.index("  function readDiagramText("):text.index("  /* Read, laid out and drawn;")] \
            + text[text.index("  //: A color by its number"):text.index("  //: A step aside this small")] \
            + text[text.index("  // An entity's columns on one line"):text.index("  function drawEntities(")]
        script = "const cv = {data: {}};\nfunction bag() { return Object.create(null); }\nvar COLOR_WORDS = {red: 'rose', blue: 'accent', green: 'mint'};\n" + source + """
const said = require('fs').readFileSync(0, 'utf8').split(/\\r?\\n===\\r?\\n/);
const out = said.map(readDiagramText).map(r => ({order: r.order, groups: r.groups, error: r.error, direction: r.direction,
  legend: r.legend, lines: r.lines.map(l => [l.from, l.to, l.label, l.route, l.dashed, l.ends]),
  props: r.order.map(n => r.nodes[n].props), tree: r.tree}));
console.log(JSON.stringify({out, fills: ['#ff0000', '#0f766e', '#b7dad3', '#fbefc6', '#7c6bd6', '#fff', '#555555', 'blue', 'nope'].map(fillFor),
  columns: columnsOf('id int pk, price decimal(10,2), format "enum(DVD, Blu-ray)"'),
  comment: [uncomment('A > B // why'), uncomment('// all of it'), uncomment('A [link: "https://x.test/a"]')],
  title: cv.data.title}));
"""
        cases = [
            'User > "https://localhost:8080": GET',
            'web [label: "web-01\\n10.0.12.34", link: "https://example.com/a"]\nweb > db',
            "Storage > Server: Cache Hit [color: green]\nStorage > Cache: [color: green, connectorStyle: straight]",
            "colorMode bold\nstyleMode plain\ntypeface clean\ntextSize large\nwrap off\nconnectorStyle arc\ndirection left\n"
            "title Checkout service\nOrder service > Wrap station\nA <-- B\nC <--> D",
            "A > B\nlegend [position: bottom-left] {\n  [connection: -->, label: Async]\n  [color: red, label: \"Error, or worse\"]\n}",
            'VPC [icon: aws-vpc, color: blue, label: "Network: one"] {\n  S [icon: aws-ec2], T\n}\n"Layout Service" > S',
        ]
        got = json.loads(subprocess.run([node, "-e", script], input="\n===\n".join(cases), capture_output=True, text=True,
                                        check=True, encoding="utf-8").stdout)
        out = got["out"]
        self.assertEqual([o["error"] for o in out], [""] * len(cases))
        # A name in quotes is whole, its colon and slashes its own.
        self.assertEqual(out[0]["order"], ["User", "https://localhost:8080"])
        self.assertEqual(out[0]["lines"], [["User", "https://localhost:8080", "GET", "", False, "end"]])
        # A label's \n is a new line, and a link's // no comment.
        self.assertEqual(out[1]["props"][0], {"label": "web-01\n10.0.12.34", "link": "https://example.com/a"})
        self.assertEqual(out[1]["order"], ["web", "db"])
        # What a line is given goes to the line, not into its words.
        self.assertEqual(out[2]["lines"], [["Storage", "Server", "Cache Hit", "", False, "end"],
                                           ["Storage", "Cache", "", "straight", False, "end"]])
        # The lines that set a whole diagram are read past or kept; a box
        # whose name begins with one of their words is still a box.
        self.assertEqual(out[3]["order"], ["Order service", "Wrap station", "A", "B", "C", "D"])
        self.assertEqual(out[3]["direction"], "left")
        self.assertEqual(out[3]["lines"][0], ["Order service", "Wrap station", "", "arc", False, "end"])
        self.assertEqual(out[3]["lines"][1:], [["B", "A", "", "arc", True, "end"], ["C", "D", "", "arc", True, "both"]])
        self.assertEqual(got["title"], "Checkout service")
        # A legend is its entries, and no frame nor box.
        self.assertEqual(out[4]["groups"], [])
        self.assertEqual(out[4]["order"], ["A", "B"])
        self.assertEqual(out[4]["legend"], [{"connection": "-->", "label": "Async"}, {"color": "red", "label": "Error, or worse"}])
        # A frame's own properties, a comma in its quoted label kept.
        self.assertEqual(out[5]["tree"]["VPC"]["props"], {"icon": "aws-vpc", "color": "blue", "label": "Network: one"})
        self.assertEqual(out[5]["order"], ["S", "T", "Layout Service"])
        # A color by its number goes to the nearest of the canvas's fills.
        self.assertEqual(got["fills"], ["rose", "accent", "mint", "yellow", "lavender", "white", "stone", "accent", ""])
        self.assertEqual(got["columns"], ["id int pk", " price decimal(10,2)", ' format "enum(DVD, Blu-ray)"'])
        self.assertEqual(got["comment"], ["A > B", "", 'A [link: "https://x.test/a"]'])
        # A sequence's columns are said in a message and put in the order
        # asked, and the layout runs the way said.
        self.assertIn("var a = declare(line.slice(0, hit.index)), b = declare(", text)
        self.assertIn("if (first.length) who = first.filter(", text)
        self.assertIn('"elk.direction": { down: "DOWN", up: "UP", left: "LEFT" }[read.direction]', text)
        self.assertIn('var way = { straight: "", arc: "curved" }[l.route];', text)
        self.assertIn('if (/^(https?:\\/\\/|mailto:)\\S+$/.test(String(p.link || ""))) spec0.link = p.link;', text)

    def test_a_new_diagram_asks_its_kind_and_add_leads_with_what_it_is_drawn_with(self) -> None:
        # The owner, on the components Add offered: "not logical to me -
        # those should be cloud components", and "classifying what TYPE of
        # diagram first would make that selection easier".
        root = Path(__file__).resolve().parents[2] / "80_APP" / "web"
        text = (root / "canvas" / "canvas.js").read_text(encoding="utf-8")
        page = (root / "index.html").read_text(encoding="utf-8")
        self.assertIn("<h2>What are you drawing?</h2>", page)
        self.assertIn('id="cvKinds"', page)
        kinds = text[text.index("var DIAGRAM_KINDS = ["):text.index("var KIND_KEY")]
        for kind in ("cloud", "er", "uml", "sequence", "process", "flow", "estate"):
            self.assertIn('{ id: "%s", name: ' % kind, kinds)
        # Each kind but the estate's has what it is drawn with, and the
        # shelf of them is the first Add lists and the one it opens on.
        starters = text[text.index("var STARTERS = {"):text.index("function starterItems(")]
        for kind in ("cloud", "er", "uml", "sequence", "process", "flow"):
            self.assertRegex(starters, r"\n    %s: \[" % kind)
        self.assertLess(text.index('{ id: "starter", side: "library"'), text.index('{ id: "products", side: "library"'))
        self.assertIn('if (tab === "library" && ids.indexOf("starter") !== -1) kept = "starter";', text)
        # A cloud diagram's boundaries, and the services it begins with.
        for boundary in ("Cloud account", "Region", "VPC or virtual network", "Availability zone", "Public subnet",
                         "Private subnet", "Security group"):
            self.assertIn('["Boundaries", "%s"' % boundary, starters)
        marks = {p["icon"] for p in self.server.api_canvas_parts({}, {})["products"]}
        first = re.findall(r'"((?:aws|azure|gcp)/[a-z0-9-]+)"', text[text.index("var CLOUD_FIRST = ["):text.index("var STARTERS")])
        self.assertGreater(len(first), 20)
        self.assertLessEqual(set(first), marks)
        # The kind is the diagram's, kept in its file for whoever opens it next.
        from terrane.query import VIEW_DRAWINGS, ViewError, parse_view
        base = {"view_id": "a-sketch", "title": "A sketch", "category": "Application", "kind": "diagram"}
        self.assertEqual(parse_view(dict(base)).drawing, "")
        self.assertEqual(parse_view(dict(base, drawing="Cloud")).drawing, "cloud")
        with self.assertRaises(ViewError):
            parse_view(dict(base, drawing="poster"))
        self.assertEqual(set(VIEW_DRAWINGS), {"cloud", "er", "uml", "sequence", "process", "flow",
                                            "estate"})
        saved = self.server.api_canvas_save({}, {"data": dict(base, title="Kind sketch", drawing="sequence", annotations=[])})
        self.assertIn("drawing: sequence", (self.root / saved["path"]).read_text(encoding="utf-8"))
        self.assertIn("if (cv.data.drawing) return (cv.kindOf = String(cv.data.drawing));", text)
        # What is placed goes inside the boundary being worked in, and
        # never across a boundary's edge.
        self.assertIn("var home = from || (at && at.mx != null) ? null : roomIn(eng, SKETCH_SIZE);", text)
        self.assertIn('var walls = taken.concat((cv.data.annotations || []).filter(function (a) { return a.role === "frame"; })',
                      text)
        # A boundary is outlined as tiles, whatever its edge.
        engine = (root / "canvas" / "engine.js").read_text(encoding="utf-8")
        # A band is drawn in the drawing's own units: scaled again by the
        # zoom, a swimlane's and an entity's rule ran through its name.
        for scaled in ("Math.min(POOL_TITLE * k", "Math.min(LANE_BAND * k", "Math.min(LANE_COLUMN * k",
                       "Math.min(ENTITY_HEAD * k", "Math.min(LIFE_HEAD * k"):
            self.assertNotIn(scaled, engine)
        self.assertIn('strokeColor: look.line === "none" ? "none" : dashed ? TILE_FRAME_INK : TILE_LINE', engine)

    def test_a_part_is_found_by_what_each_cloud_calls_it(self) -> None:
        parts = {p["id"]: p for p in self.server.api_canvas_parts({}, {})["parts"]}
        self.assertEqual({c: parts["vm"]["products"][c] for c in ("AWS", "Azure", "GCP")},
                         {"AWS": ["Amazon EC2"], "Azure": ["Azure Virtual Machines"], "GCP": ["Compute Engine"]})
        # A choice is split at "or"; a pair joined by "and" is one answer;
        # an aside is no part of a name, though the whole answer is sent too.
        self.assertEqual(parts["container-platform"]["products"]["AWS"], ["Amazon EKS", "ECS"])
        self.assertEqual(offered("AWS Cost Explorer and Budgets"), ["AWS Cost Explorer and Budgets"])
        self.assertEqual(offered("Gemini Enterprise (formerly Agentspace)"), ["Gemini Enterprise"])
        self.assertEqual(offered("MinIO or a NAS"), ["MinIO", "NAS"])
        self.assertIn("formerly", " ".join(parts["ai-assistant"]["providers"].values()))
        # A list of choices is split at its commas too: split at "or" alone,
        # "ADP, Workday Payroll" was one product. A comma in an answer of no
        # choice, or inside brackets, is the answer's own.
        self.assertEqual(parts["payroll"]["products"]["SaaS"], ["ADP", "Workday Payroll", "UKG Pro"])
        self.assertEqual(offered("Amazon EC2 P and G instances, AWS Trainium and Inferentia"),
                         ["Amazon EC2 P and G instances, AWS Trainium and Inferentia"])
        self.assertEqual(offered("Gemini (Pro, Flash), Gemma, Imagen or Veo"), ["Gemini (Pro, Flash), Gemma, Imagen", "Veo"])

    def test_the_kinds_come_shelf_by_shelf_under_their_headings(self) -> None:
        """Add (V18) lists what the server sends in the order it sends it."""
        parts = self.server.api_canvas_parts({}, {})["parts"]
        shelves, headings = [], {}
        for p in parts:
            if p["shelf"] not in shelves:
                shelves.append(p["shelf"])
            said = headings.setdefault(p["shelf"], [])
            if p["group"] not in said:
                said.append(p["group"])
            # A heading comes once: a shelf's kinds under one are together.
            self.assertEqual(said[-1], p["group"], p["id"])
        self.assertEqual(shelves, ["parts", "business", "cloud"])
        self.assertEqual(headings["parts"], ["Front ends", "Services and workers", "AI", "Platforms"])
        # The assistant, written with the AI kinds whose file is read first,
        # does not put Work and collaboration ahead of Finance.
        self.assertEqual(headings["business"], ["Finance", "People", "Customers and sales", "Customer service",
                                                "Operations and supply chain", "Risk and legal",
                                                "Work and collaboration", "Industry"])
        by = {p["id"]: p for p in parts}
        self.assertEqual((by["ai-assistant"]["shelf"], by["ai-assistant"]["group"]), ("business", "Work and collaboration"))
        # A kind of no group is listed under its category.
        self.assertEqual((by["relational-db"]["shelf"], by["relational-db"]["group"]), ("cloud", "Data"))
        self.assertTrue(all(p["shelf"] == ("cloud" if p["type"] == "tech_services" else
                                           "parts" if p["category"] == "Application" else "business") for p in parts))
        self.assertIn("RDBMS", by["relational-db"]["aliases"])

    def test_a_kind_says_the_kits_that_make_one(self) -> None:
        by = {p["id"]: p for p in self.server.api_canvas_parts({}, {})["parts"]}
        self.assertEqual(by["background-worker"]["kits"],
                         [{"id": "event-service-baseline", "name": "Event-driven service", "as": "Async worker"}])
        # One kit making two of a kind says both.
        self.assertEqual([k["as"] for k in by["event-processor"]["kits"]], ["Event consumer", "Event publisher"])
        self.assertEqual(by["payroll"]["kits"], [])

    def test_the_estates_data_actors_and_teams_say_what_they_join(self) -> None:
        """Add (V19) lists them in the order sent, each with what a line on the
        diagram would join it to."""
        got = self.server.api_canvas_parts({}, {})
        data = {d["id"]: d for d in got["data"]}
        self.assertEqual((got["counts"]["data"], got["counts"]["actors"], got["counts"]["teams"]),
                         (len(got["data"]), len(got["actors"]), len(got["teams"])))
        # Most sensitive first, as the schema lists them least sensitive first.
        order = ["Restricted", "Confidential", "Internal", "Public"]
        ranks = [order.index(d["classification"]) for d in got["data"] if d["classification"] in order]
        self.assertEqual(ranks, sorted(ranks))
        card = data["DA-CARD-ACCOUNT"]
        self.assertEqual((card["master"], card["writers"], card["readers"]), ("Core Card Ledger", ["Core Card Ledger"], 10))
        # Outside the company first, and what each uses.
        self.assertEqual([a["internal"] for a in got["actors"]], sorted(a["internal"] for a in got["actors"]))
        cardholder = [a for a in got["actors"] if a["id"] == "ACT-CARDHOLDER"][0]
        self.assertTrue(cardholder["uses"])
        # The units at the top first, and what each owns, most first.
        self.assertEqual(got["teams"][0]["parent"], "")
        tech = [t for t in got["teams"] if t["id"] == "ORG-TECH"][0]
        self.assertEqual([n for _kind, n in tech["owns"]], sorted((n for _kind, n in tech["owns"]), reverse=True))
        blocks = {b["id"]: b for b in got["blocks"]}
        self.assertEqual(got["counts"]["blocks"], len(blocks))
        self.assertEqual([s["name"] for s in blocks["public-web-tier"]["services"]],
                         ["DNS", "Content delivery network", "Web application firewall", "Load balancer"])

    def test_every_kind_has_an_icon_of_its_own(self) -> None:
        from terrane.blocks import load_components

        text = (REPO / "80_APP" / "web" / "canvas" / "kind-icons.js").read_text(encoding="utf-8")
        table = json.loads(text[text.index("= {") + 2:text.rindex(";")])
        kinds = {k: c for k, c in load_components(REPO).items() if not c.replaced}
        self.assertEqual(set(table["kinds"]), set(kinds))
        named = list(table["kinds"].values())
        self.assertEqual(len(named), len(set(named)), "two kinds share an icon")
        # A kind an organization adds is drawn with its category's.
        self.assertTrue({c.category for c in kinds.values()} <= set(table["categories"]))
        self.assertTrue(set(named) | set(table["categories"].values()) <= set(table["icons"]))
        self.assertTrue(all(v.startswith("<") and "script" not in v for v in table["icons"].values()))

    def test_a_part_dropped_into_an_account_is_that_clouds_product(self) -> None:
        made = self.server.api_canvas_record({}, {"part": "vm", "into": INTO})
        self.assertEqual((made["name"], made["product"]), ("Amazon EC2", "Amazon EC2"))
        record = read_data_file(self.root / made["path"])
        self.assertEqual((record.get("product"), record.get("cloud_provider")), ("Amazon EC2", "AWS"))
        # The person's choice of the cloud's products is kept, and a name of
        # their own with it; one that is not this cloud's is the usual one.
        chosen = self.server.api_canvas_record({}, {"part": "container-platform", "into": INTO, "product": "ECS",
                                                    "name": "Lending batch cluster"})
        self.assertEqual((chosen["name"], chosen["product"]), ("Lending batch cluster", "ECS"))
        wrong = self.server.api_canvas_record({}, {"part": "container-platform", "into": INTO, "product": "Cloud Run"})
        self.assertEqual(wrong["product"], "Amazon EKS")
        # In no cloud's account it is the part, and no product is claimed.
        loose = self.server.api_canvas_record({}, {"part": "vm", "into": []})
        self.assertEqual((loose["name"], loose["product"]), ("Virtual machine", ""))
        self.assertIsNone(read_data_file(self.root / loose["path"]).get("product"))

    def test_a_part_is_a_record_named_and_placed_where_it_was_dropped(self) -> None:
        made = self.server.api_canvas_record({}, {"part": "web-app", "into": INTO, "name": "Lending portal"})
        self.assertEqual((made["id"], made["type"], made["name"]), ("SYS-LENDING-PORTAL", "systems", "Lending portal"))
        self.assertEqual(made["missing"], ["owner_org_id", "criticality"])
        record = read_data_file(self.root / made["path"])
        self.assertEqual({k: record.get(k) for k in ("status", "component_type", "network_zone", "cloud_account",
                                                       "region", "availability_zone", "owner_org_id")},
                         {"status": "Planned", "component_type": "web-app", "network_zone": "Private-App",
                          "cloud_account": "prod-lending", "region": "eu-west-2",
                          "availability_zone": "eu-west-2a", "owner_org_id": None})
        again = self.server.api_canvas_record({}, {"part": "web-app", "into": [], "name": "Lending portal"})
        self.assertEqual((again["id"], again["name"]), ("SYS-LENDING-PORTAL-2", "Lending portal 2"))
        with self.assertRaises(self.server.ApiError):
            self.server.api_canvas_record({}, {"part": "no-such-part"})

    def test_a_diagram_is_written_as_it_is_drawn(self) -> None:
        data = {"title": "Lending onboarding", "category": "Application", "kind": "diagram",
                "places": [{"view": "network-topology", "leave_out": {"cloud_account": ["prod-riskops"]}}],
                "scope": {"pin": ["SYS-LENDING-API"]}, "edges": [{"via": "interfaces"}]}
        first = self.server.api_canvas_save({}, {"id": None, "data": dict(data)})
        self.assertEqual((first["id"], first["created"]), ("lending-onboarding", True))
        path = self.root / first["path"]
        text = path.read_text(encoding="utf-8")
        self.assertTrue(text.startswith("view_id: lending-onboarding\ntitle: Lending onboarding\n"))
        self.assertIn("places:\n  - view: network-topology\n", text)
        # A second new diagram of the same title is given an id of its own.
        other = self.server.api_canvas_save({}, {"id": None, "data": dict(data)})
        self.assertEqual(other["id"], "lending-onboarding-2")
        # A line added by hand survives the next save.
        path.write_text(text.replace("kind: diagram\n", "kind: diagram\n# drawn for the lending review\n"),
                        encoding="utf-8")
        later = dict(data, title="Lending onboarding, AWS")
        self.server.api_canvas_save({}, {"id": "lending-onboarding", "data": later})
        text = path.read_text(encoding="utf-8")
        self.assertIn("# drawn for the lending review", text)
        self.assertIn('title: "Lending onboarding, AWS"', text)
        # Drawn through the preview the canvas uses: the placed view's
        # boundaries, its parts and the pin, the account left out gone.
        payload = self.server.api_view_preview({}, {"id": "lending-onboarding", "data": dict(later, view_id="lending-onboarding")})
        groups = [e["data"]["value"] for e in payload["elements"] if e["data"].get("isGroup")]
        self.assertIn("prod-lending", groups)
        self.assertNotIn("prod-riskops", groups)
        drawn = [e["data"]["id"] for e in payload["elements"] if not e["data"].get("isGroup") and not e["data"].get("source")]
        self.assertIn("SYS-LENDING-API", drawn)
        # The overview says it opens on the canvas, and Network Topology does not.
        listed = {v["viewId"]: v for v in self.server.api_overview({}, {})["views"]}
        self.assertTrue(listed["lending-onboarding"]["canvas"])
        self.assertFalse(listed["network-topology"]["canvas"])

    def test_a_diagram_placing_a_view_not_here_is_refused(self) -> None:
        data = {"title": "Nowhere", "kind": "diagram", "places": [{"view": "no-such-view"}]}
        with self.assertRaises(self.server.ApiError) as caught:
            self.server.api_canvas_save({}, {"id": None, "data": data})
        self.assertIn("places no-such-view, which is not a view here", str(caught.exception))
        self.assertFalse((self.root / "30_VIEWS" / "nowhere.view.yaml").exists())


def _browser_available() -> bool:
    from terrane.draw.browser import browser_path

    return bool(browser_path())


@unittest.skipUnless(_browser_available(), "no browser on this machine")
class TestTheCanvasKeepsItsText(unittest.TestCase):
    """The canvas in a headless browser, on the shipped app started on a free
    port over a scratch copy of the estate with drafts: the text a diagram
    was drawn from is read from its file and written back, and a page driven
    from outside can draw a text and save it. Its own port, its own scratch
    folders and its own browser, so it runs beside the other test files."""

    @classmethod
    def setUpClass(cls) -> None:
        import tempfile
        import threading

        from terrane.draw.browser import Chrome
        from _fixture import remove_scratch

        cls.sandbox = Sandbox(seed=True)
        cls.root = cls.sandbox.__enter__()
        cls.addClassCleanup(cls.sandbox.__exit__, None, None, None)
        cls.out = Path(tempfile.mkdtemp(prefix="aac-canvas-text-"))
        cls.addClassCleanup(remove_scratch, cls.out, "aac-canvas-text-")
        cls.server = _server(cls.root)
        cls.server.DRAFTS = cls.out / "diagrams"
        class Quiet(cls.server.Handler):
            def log_message(self, *args) -> None:
                pass

        served = cls.server.Server(("127.0.0.1", 0), Quiet)
        threading.Thread(target=served.serve_forever, name="canvas-text-app", daemon=True).start()
        cls.addClassCleanup(served.server_close)
        cls.addClassCleanup(served.shutdown)
        cls.base = "http://127.0.0.1:%d/" % served.server_address[1]
        cls.chrome = Chrome().__enter__()
        cls.addClassCleanup(cls.chrome.__exit__, None, None, None)

    def _draft(self, title: str, **from_text) -> str:
        """A draft with nothing of the estate on it, as a diagram from text
        is: a sheet to draw on, its kind decided by the first text drawn.
        With `from_text`, it holds that text and a revision of 3."""
        import re

        from terrane.sketch import yaml_text

        diagram = "draft-%s-%06d" % (re.sub(r"[^a-z0-9]+", "-", title.lower()).strip("-"), len(list(self.out.glob("**/*.yaml"))))
        data = {"view_id": diagram, "title": title, "category": "Application", "kind": "diagram",
                "edges": [{"via": "interfaces"}]}
        if from_text:
            data["from_text"] = from_text
            data["rev"] = 3
        (self.out / "diagrams").mkdir(exist_ok=True)
        self._path(diagram).write_text(yaml_text(data), encoding="utf-8")
        return diagram

    def _path(self, diagram: str) -> Path:
        return self.out / "diagrams" / ("%s.view.yaml" % diagram)

    #: Run in the page before its own scripts, so that what went wrong while
    #: it loaded is there to say when it does not come up: an asset that was
    #: not fetched says nothing anywhere else.
    WATCH = """window.__seen = [];
      window.addEventListener('error', function (e) { var t = e.target;
        window.__seen.push(t && (t.src || t.href) ? 'not loaded: ' + (t.src || t.href) : 'error: ' + e.message); }, true);
      window.addEventListener('unhandledrejection', function (e) { window.__seen.push('rejected: ' + e.reason); });
      ['warn', 'error'].forEach(function (k) { var was = console[k];
        console[k] = function () { window.__seen.push(k + ': ' + [].join.call(arguments, ' '));
          return was.apply(console, arguments); }; });"""

    #: What the page is like now, for a wait that gave up.
    STATE = """JSON.stringify({at: location.href, ready: document.readyState, seen: window.__seen,
      app: typeof window.TerraneApp, maxgraph: typeof window.maxgraph, scripts: document.scripts.length,
      fetched: performance.getEntriesByType('resource').map(function (r) { return r.name.replace(location.origin, ''); }),
      canvas: !!(window.TerraneApp && window.TerraneApp.Canvas.cv),
      live: !!(window.TerraneApp && window.TerraneApp.Canvas.engine && window.TerraneApp.Canvas.engine.live())})"""

    def _open(self, diagram: str):
        page = self.chrome.page(self.base + "#draw=" + diagram, init_script=self.WATCH)
        self.addCleanup(self.chrome.close_page, page)
        # Sixteen test files share the machine's cores: the canvas can take
        # a minute to open under that load.
        try:
            page.wait_for("!!window.TerraneCanvasReady", timeout=120)
            ready = page.await_js("window.TerraneCanvasReady", 120)
        except TimeoutError as exc:
            raise TimeoutError("canvas not up (%s): %s" % (exc, page.evaluate(self.STATE))) from None
        self.assertTrue(ready, page.evaluate(self.STATE))
        return page

    CANVAS = "window.TerraneApp.Canvas"

    def test_the_text_a_diagram_was_drawn_from_is_read_from_its_file(self) -> None:
        diagram = self._draft("Text from file", text="Client > Server: request", kind="sequence",
                              keys=["a-1", "a-2"])
        page = self._open(diagram)
        self.assertEqual(page.evaluate(self.CANVAS + ".cv.textDrawn.text"), "Client > Server: request")
        self.assertEqual(page.evaluate(self.CANVAS + ".cv.textDrawn.keys"), ["a-1", "a-2"])

    def test_moving_a_box_leaves_the_files_text_as_it_was(self) -> None:
        # The body's text wins over the file's, so a page that merely loaded
        # one must not post it: the file's keys and drawn hashes stand, and
        # the body names neither the text nor the revision.
        diagram = self._draft("Moved only", text="Client > Server: request", kind="sequence",
                              keys=["a-1"], drawn={"a-1": "ab12"})
        from terrane.sketch import yaml_text

        data = read_data_file(self._path(diagram))
        data["annotations"] = [{"key": "note-1", "role": "note", "label": "Ask", "at": [40, 50], "size": [160, 60]}]
        self._path(diagram).write_text(yaml_text(data), encoding="utf-8")
        before = read_data_file(self._path(diagram))
        page = self._open(diagram)
        sent = page.await_js(
            "(function () { var C = %s, seen = [], was = window.fetch;"
            " window.fetch = function (url, init) { if (/canvas.save/.test(url)) seen.push(JSON.parse(init.body));"
            " return was.apply(this, arguments); };"
            # A box moved, and the autosave the canvas makes of it.
            " C.cv.data.annotations[0].at = [90, 100];"
            " C.setKind('flow', true);"
            " return new Promise(function (r) { setTimeout(r, 400); })"
            ".then(function () { return C.cv.saving; }).then(function () { return seen; }); })()" % self.CANVAS, 30)
        self.assertTrue(sent)
        for body in sent:
            self.assertNotIn("from_text", body["data"])
            self.assertNotIn("rev", body["data"])
        after = read_data_file(self._path(diagram))
        self.assertEqual([n["at"] for n in after["annotations"]], [[90, 100]])
        self.assertEqual(after["from_text"], before["from_text"])
        self.assertEqual(after["rev"], 3)

    #: Run in the page: every save's body kept in `__sent`, and `__fail` or
    #: `__hold` set to make the next save fail, or wait to be let go.
    SAVES = """window.__sent = []; (function () { var was = window.fetch;
      window.fetch = function (url, init) { var self = this, args = arguments;
        if (!/canvas.save/.test(url)) return was.apply(self, args);
        window.__sent.push(JSON.parse(init.body).data);
        if (window.__fail) { window.__fail = false; return Promise.reject(new Error('no network')); }
        if (window.__hold) { window.__hold = false; return new Promise(function (go) { window.__release = go; })
          .then(function () { return was.apply(self, args); }); }
        return was.apply(self, args); }; })()"""

    def _watching_saves(self, title: str):
        diagram = self._draft(title)
        page = self._open(diagram)
        page.evaluate(self.SAVES)
        return diagram, page

    def test_a_text_rides_one_save_and_no_more(self) -> None:
        # Sent with every save after, a box moved on a page left open wrote
        # its old text over one an assistant had drawn since.
        diagram, page = self._watching_saves("Once")
        got = page.await_js(self.CANVAS + ".drawTextAndSave('A > B')", 60)
        self.assertIn("from_text", page.evaluate("window.__sent[window.__sent.length - 1]"))
        before = read_data_file(self._path(diagram))
        sent = page.await_js(
            "(function () { var C = %s; window.__sent = []; C.engine.nudge([%s], 40, 0);"
            " return C.save().then(function () { return window.__sent; }); })()"
            % (self.CANVAS, json.dumps(got["keys"][0])), 30)
        self.assertTrue(sent)
        for body in sent:
            self.assertNotIn("from_text", body)
        after = read_data_file(self._path(diagram))
        self.assertNotEqual(after["annotations"], before["annotations"])
        self.assertEqual(after["from_text"], before["from_text"])

    def test_a_save_that_fails_leaves_the_text_to_the_next_one(self) -> None:
        diagram, page = self._watching_saves("Failed save")
        page.evaluate("window.__fail = true")
        got = page.await_js(self.CANVAS + ".drawTextAndSave('A > B')", 60)
        self.assertIn("no network", got["error"])
        self.assertNotIn("from_text", read_data_file(self._path(diagram)))
        page.await_js(self.CANVAS + ".save().then(function () { return true; })", 30)
        self.assertEqual(read_data_file(self._path(diagram))["from_text"]["text"], "A > B")

    def test_a_text_drawn_while_a_save_is_out_goes_with_the_next(self) -> None:
        diagram, page = self._watching_saves("Drawn twice")
        sent = page.await_js(
            "(function () { var C = %s; window.__hold = true;"
            " var first = C.drawTextAndSave('A > B'), second;"
            " return new Promise(function (done) { (function held() {"
            "   if (!window.__release) return setTimeout(held, 20);"
            "   second = C.drawTextAndSave('A > B > C');"
            "   (function drawn() {"
            "     if (C.cv.textDrawn.text !== 'A > B > C') return setTimeout(drawn, 20);"
            "     window.__release(); done(Promise.all([first, second]));"
            "   })(); })(); }).then(function () { return window.__sent; }); })()" % self.CANVAS, 60)
        self.assertEqual([body.get("from_text", {}).get("text") for body in sent][:2], ["A > B", "A > B > C"])
        self.assertEqual(read_data_file(self._path(diagram))["from_text"]["text"], "A > B > C")

    def test_driven_from_outside_the_text_is_drawn_and_saved(self) -> None:
        diagram = self._draft("Driven")
        page = self._open(diagram)
        got = page.await_js(self.CANVAS + ".drawTextAndSave('users { id string pk, name string }\\n"
                            "orders { id string pk }\\norders.id > users.id')", 60)
        self.assertEqual(got["kind"], "er")
        self.assertEqual(len(got["keys"]), 3)
        saved = read_data_file(self._path(diagram))
        self.assertEqual(saved["from_text"]["keys"], got["keys"])
        self.assertEqual(saved["from_text"]["kind"], "er")
        self.assertIn("users", saved["from_text"]["text"])
        self.assertEqual({a["shape"] for a in saved["annotations"] if a.get("shape")}, {"entity"})

    def test_a_text_that_is_refused_saves_nothing(self) -> None:
        diagram = self._draft("Refused")
        page = self._open(diagram)
        before = self._path(diagram).read_text(encoding="utf-8")
        got = page.await_js(self.CANVAS + ".drawTextAndSave('classDiagram\\nclass {')", 60)
        self.assertIn("error", got)
        self.assertEqual(self._path(diagram).read_text(encoding="utf-8"), before)

    def test_an_open_diagram_follows_what_the_assistant_writes(self) -> None:
        import os

        from terrane.sketch import yaml_text

        diagram = self._draft("Followed")
        note = {"key": "note-1", "role": "note", "label": "Ask", "at": [40, 50], "size": [160, 60]}
        data = read_data_file(self._path(diagram))
        data["annotations"] = [note]
        self._path(diagram).write_text(yaml_text(data), encoding="utf-8")
        page = self._open(diagram)
        # As a tool writes it: the shapes and the raised revision together.
        data = dict(data, annotations=[note, dict(note, key="note-2", at=[300, 50])], rev=1)
        half = self._path(diagram).with_suffix(".new")
        half.write_text(yaml_text(data), encoding="utf-8")
        os.replace(half, self._path(diagram))
        page.wait_for("!!(window.TerraneApp.Canvas.cv && window.TerraneApp.Canvas.engine.item('note-2'))", timeout=60)
        self.assertEqual(page.evaluate(self.CANVAS + ".cv.rev"), 1)
        self.assertEqual(page.evaluate(self.CANVAS + ".cv.undo.length"), 0)

    #: The whole drawing on the sheet as it stands.
    IN_SIGHT = """(function () { var C = window.TerraneApp.Canvas, cy = document.getElementById('cy')._cyreg.cy;
      var seen = cy.extent(), all = C.engine.around(cy.elements().boundingBox());
      return all.x1 >= seen.x1 && all.y1 >= seen.y1 && all.x2 <= seen.x2 && all.y2 <= seen.y2; })()"""

    def test_who_was_looking_at_the_whole_of_it_goes_on_doing_so(self) -> None:
        from terrane.sketch import yaml_text

        diagram = self._draft("Grown")
        note = {"key": "note-1", "role": "note", "label": "Ask", "at": [40, 50], "size": [160, 60]}
        data = dict(read_data_file(self._path(diagram)), annotations=[note])
        self._path(diagram).write_text(yaml_text(data), encoding="utf-8")
        page = self._open(diagram)
        page.wait_for(self.IN_SIGHT, timeout=60)
        data = dict(data, annotations=[note, dict(note, key="note-2", at=[2600, 1500])], rev=1)
        self._path(diagram).write_text(yaml_text(data), encoding="utf-8")
        page.wait_for("!!(window.TerraneApp.Canvas.cv && window.TerraneApp.Canvas.engine.item('note-2'))", timeout=60)
        page.wait_for(self.IN_SIGHT, timeout=30)

    def test_a_line_hops_only_what_it_crosses_at_any_zoom(self) -> None:
        # Held against the others on the screen and not on the drawing, a
        # line at any zoom but full size hopped where nothing crossed it.
        from terrane.sketch import yaml_text

        diagram = self._draft("Hops")
        lines = [([0, 100], [600, 100]), ([300, 0], [300, 300]), ([0, 400], [600, 400]), ([450, 340], [450, 380])]
        data = dict(read_data_file(self._path(diagram)), annotations=[
            {"key": "line-%d" % (i + 1), "role": "line", "from": a, "to": b} for i, (a, b) in enumerate(lines)])
        self._path(diagram).write_text(yaml_text(data), encoding="utf-8")
        page = self._open(diagram)
        for zoom in (1, 0.55, 0.8):
            page.evaluate("(function () { var cy = document.getElementById('cy')._cyreg.cy;"
                          " cy.viewport({zoom: %s, pan: {x: 60, y: 60}}); var e = window.TerraneApp.Canvas.engine;"
                          " e.jumps(false); e.jumps(true); return 0; })()" % zoom)
            with self.subTest(zoom=zoom):
                self.assertEqual(page.evaluate("window.TerraneApp.Canvas.engine.hops()"),
                                 {"a:line-1": 0, "a:line-2": 1, "a:line-3": 0, "a:line-4": 0})

    def test_a_line_kept_to_its_turns_runs_as_the_picture_draws_it(self) -> None:
        # Its box moved past the turn: no run on to where the box had been.
        from terrane.draw import annotations
        from terrane.sketch import yaml_text

        diagram = self._draft("Moved past")
        items = [{"key": "a", "role": "shape", "shape": "rounded", "at": [0, 0], "size": [50, 40]},
                 {"key": "b", "role": "shape", "shape": "rounded", "at": [400, 80], "size": [100, 40]},
                 {"key": "l", "role": "line", "from": "a", "to": "b", "route": "square", "via": [[200, 20], [200, 300]]}]
        data = dict(read_data_file(self._path(diagram)), annotations=items)
        self._path(diagram).write_text(yaml_text(data), encoding="utf-8")
        page = self._open(diagram)
        page.wait_for("!!window.TerraneApp.Canvas.engine.route('l')", timeout=60)
        ran = page.evaluate("window.TerraneApp.Canvas.engine.route('l')")
        theirs = [o for o in annotations.scene(items, (0.0, 0.0), {}) if o.key == "l"][0].points
        dx, dy = ran[0][0] - theirs[0][0], ran[0][1] - theirs[0][1]
        self.assertEqual([[round(x - dx), round(y - dy)] for x, y in ran], [[round(x), round(y)] for x, y in theirs])
        self.assertEqual(len(ran), 4)

    def test_where_a_line_s_words_sit_is_kept(self) -> None:
        from terrane.sketch import yaml_text

        diagram = self._draft("Words placed")
        boxes = [{"key": k, "role": "shape", "shape": "rounded", "label": k, "at": [x, 0], "size": [120, 60]}
                 for k, x in (("a", 0), ("b", 500))]
        line = {"key": "l", "role": "line", "from": "a", "to": "b", "label": "asks", "route": "square",
                "label_at": 0.2, "via": [[310, 30]]}
        data = dict(read_data_file(self._path(diagram)), annotations=boxes + [line])
        self._path(diagram).write_text(yaml_text(data), encoding="utf-8")
        page = self._open(diagram)
        read = "window.TerraneApp.Canvas.engine.item('l').label_at"
        self.assertEqual(page.evaluate(read), 0.2)
        # Its turns let go, it is where it was before anything placed it.
        page.evaluate("window.TerraneApp.Canvas.engine.update('l', {via: null}); 0")
        self.assertIsNone(page.evaluate(read + " || null"))

    def test_the_last_bend_taken_out_by_its_handle_lets_the_words_go_too(self) -> None:
        # The panel's Remove the bend did; the handle left them where they
        # were placed for the way the line had run.
        from terrane.sketch import yaml_text

        diagram = self._draft("Unbent")
        line = {"key": "l", "role": "line", "from": [0, 0], "to": [600, 0], "label": "asks", "label_at": 0.2,
                "via": [[300, 200]]}
        data = dict(read_data_file(self._path(diagram)), annotations=[line])
        self._path(diagram).write_text(yaml_text(data), encoding="utf-8")
        page = self._open(diagram)

        def press(share: str, shift: int) -> None:
            # A point on its second piece, or the bend itself, on the screen.
            x, y = page.evaluate("(function () { var r = window.TerraneApp.Canvas.engine.route('l'), s = %s,"
                                 " cy = document.getElementById('cy')._cyreg.cy, z = cy.zoom(), p = cy.pan(),"
                                 " b = document.getElementById('cy').getBoundingClientRect();"
                                 " return [b.left + p.x + z * (r[1][0] + (r[2][0] - r[1][0]) * s),"
                                 " b.top + p.y + z * (r[1][1] + (r[2][1] - r[1][1]) * s)]; })()" % share)
            for kind in ("mouseMoved", "mousePressed", "mouseReleased"):
                page.send("Input.dispatchMouseEvent", type=kind, x=x, y=y, modifiers=shift,
                          button="none" if kind == "mouseMoved" else "left", clickCount=0 if kind == "mouseMoved" else 1)

        press("0.3", 0)
        page.wait_for("window.TerraneApp.Canvas.engine.selected().length === 1", timeout=30)
        press("0", 8)
        page.wait_for("!window.TerraneApp.Canvas.engine.item('l').via", timeout=30)
        self.assertIsNone(page.evaluate("window.TerraneApp.Canvas.engine.item('l').label_at || null"))

    def test_a_text_waiting_for_a_person_is_drawn_when_opened(self) -> None:
        diagram = self._draft("Pending", text="A > B", kind="flow", keys=[], pending=True)
        page = self._open(diagram)
        page.wait_for("(function () { var c = window.TerraneApp.Canvas.cv; return !!(c && c.status === 'saved'"
                      " && (c.data.annotations || []).length === 3 && !c.textChanged); })()", timeout=60)
        saved = read_data_file(self._path(diagram))
        self.assertEqual(len(saved["annotations"]), 3)
        self.assertNotIn("pending", saved["from_text"])
        self.assertEqual(saved["from_text"]["keys"], [a["key"] for a in saved["annotations"]])

    def _ready_is_false(self, page) -> None:
        page.wait_for("!!window.TerraneCanvasReady", timeout=120)
        self.assertIs(page.await_js("window.TerraneCanvasReady", 120), False)
        got = page.await_js(self.CANVAS + ".drawTextAndSave('A > B')", 30)
        self.assertIn("not ready", got["error"])

    def test_a_diagram_that_is_not_there_answers_not_ready(self) -> None:
        page = self.chrome.page(self.base + "#draw=draft-nowhere-000000")
        self.addCleanup(self.chrome.close_page, page)
        self._ready_is_false(page)

    def test_a_map_drawn_as_tiles_answers_not_ready(self) -> None:
        # No lines on a map: tiles, and no sheet for the engine to draw on.
        from terrane.sketch import yaml_text

        diagram = self._draft("Tiles")
        data = read_data_file(self._path(diagram))
        data["kind"] = "map"
        data["scope"] = {"pin": ["SYS-GL"]}
        self._path(diagram).write_text(yaml_text(data), encoding="utf-8")
        page = self.chrome.page(self.base + "#draw=" + diagram)
        self.addCleanup(self.chrome.close_page, page)
        self._ready_is_false(page)
        self.assertFalse(page.evaluate("document.getElementById('tiles').hidden"))

    def test_an_engine_that_does_not_load_answers_not_ready(self) -> None:
        diagram = self._draft("No engine")
        page = self.chrome.page("about:blank")
        self.addCleanup(self.chrome.close_page, page)
        page.send("Network.enable")
        page.send("Network.setBlockedURLs", urls=["*maxgraph.min.js"])
        page.navigate(self.base + "#draw=" + diagram)
        self._ready_is_false(page)

    def test_await_js_raises_on_a_rejection_and_on_a_timeout(self) -> None:
        page = self.chrome.page("about:blank")
        self.addCleanup(self.chrome.close_page, page)
        self.assertEqual(page.await_js("Promise.resolve({a: [1, 2]})", 5), {"a": [1, 2]})
        with self.assertRaises(RuntimeError) as caught:
            page.await_js("Promise.reject(new Error('no thanks'))", 5)
        self.assertIn("no thanks", str(caught.exception))
        with self.assertRaises(TimeoutError):
            page.await_js("new Promise(function () {})", 0.5)


if __name__ == "__main__":
    unittest.main()
