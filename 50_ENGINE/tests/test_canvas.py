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
            + text[text.index("  function readDiagramText("):text.index("  // The mark a name carries")]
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
            "constructor > toString\nvalueOf {\n  hasOwnProperty\n  __proto__\n}"])
        got = json.loads(subprocess.run([node, "-e", script], input=said, capture_output=True, text=True,
                                        check=True, encoding="utf-8").stdout)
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
        self.assertLess(drawing.index("cv.holdUndo = true;"), drawing.index("return drawLaid(read, eng, marks, laid, size);"))
        self.assertIn("finally { cv.holdUndo = false; }", drawing)
        self.assertRegex(text, r'setCanvasTool\("line", cv\.lineRoute \|\| "straight"\);\s+openToolMenu\("cvLine"\);')
        # A general icon is a name a box may carry too.
        self.assertIn("return (window.TerraneOwnIcons || {})[general] ? general : \"\";", text)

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
            + text[text.index("  function readDiagramText("):text.index("  // The mark a name carries")] \
            + text[text.index("  function textKind("):text.index("  // Drawn as one step of Undo")] \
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
            + text[text.index("  function readDiagramText("):text.index("  // The mark a name carries")] \
            + text[text.index("  //: A color by its number"):text.index("  //: Products asked for by their names in full")] \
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
        # A letter is no product, a sequence's columns are said in a message
        # and put in the order asked, and the layout runs the way said.
        self.assertIn('if (!asked && plain(said).length < 3) return "";', text)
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


if __name__ == "__main__":
    unittest.main()
