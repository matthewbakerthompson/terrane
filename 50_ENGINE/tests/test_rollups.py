"""The company's own roll-up of its capabilities (AAC-10, terrane/rollup.py).

On 2026-11-29 the owner asked for the CIO's way of seeing the company
(engagement, decisioning, fulfillment) over the BIZBOK map, while auditors
and other technology groups keep seeing it through BIAN and the frameworks.
Kept simple, as asked: `company_domain` on a capability is its roll-up, and
one that says none takes its parent's, so a domain is assigned once and a
capability that sits elsewhere says so. `company_domains` in model.yaml
lists them in the company's order. These tests hold the inheritance where a
view reads it, the order, the checks, the importer that writes a value only
where it differs, the workbook's list and the app server's answers.
"""

from __future__ import annotations

import copy
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from terrane import rollup, validate  # noqa: E402
from terrane.query import load_views, matches, parse_view, resolve  # noqa: E402
from terrane.render_excel import _choices, estate_offers, estate_sheets, workbook_bytes  # noqa: E402

from _fixture import REPO, Sandbox, seeded_model, seeded_root, seeded_views, setup_shared, teardown_shared  # noqa: E402

sys.path.insert(0, str(REPO / "50_ENGINE" / "tools"))
import import_business_layer  # noqa: E402


def setUpModule() -> None:
    setup_shared()


def tearDownModule() -> None:
    teardown_shared()


class TestInheritance(unittest.TestCase):

    @classmethod
    def setUpClass(cls) -> None:
        cls.model = seeded_model()

    def test_a_capability_without_one_takes_its_parents(self) -> None:
        record = self.model.get("capabilities", "CAP-ACQ-01")
        self.assertIn(record.get("company_domain"), (None, ""))
        self.assertEqual(rollup.inherited(self.model, "capabilities", record, "company_domain"),
                         ("MarTech", "CAP-ACQ"))

    def test_its_own_value_wins(self) -> None:
        # Account Maintenance is in Servicing, though its domain is in Card
        # Operations: the roll-up cuts across the map's domains.
        record = self.model.get("capabilities", "CAP-SERV-02")
        self.assertEqual(rollup.value_of(self.model, record, "company_domain"), "Servicing")

    def test_a_loop_in_the_parents_ends(self) -> None:
        model = seeded_model()
        a = model.get("capabilities", "CAP-ACQ-01")
        parent = model.get("capabilities", "CAP-ACQ")
        a = dict(a, company_domain="")
        parent["company_domain"] = ""
        parent["parent_capability_id"] = "CAP-ACQ-01"
        a["parent_capability_id"] = "CAP-ACQ"
        self.assertEqual(rollup.inherited(model, "capabilities", a, "company_domain"), ("", ""))

    def test_another_type_reads_its_own_field(self) -> None:
        system = self.model.all_of("systems")[0]
        self.assertEqual(rollup.value_of(self.model, system, "company_domain"), system.get("company_domain"))

    def test_a_filter_reads_the_inherited_value(self) -> None:
        record = self.model.get("capabilities", "CAP-ACQ-01")
        self.assertTrue(matches(self.model, record, {"company_domain": ["MarTech"]}))
        self.assertTrue(matches(self.model, record, {"company_domain": {"exists": True}}))


class TestTheRollupMap(unittest.TestCase):

    @classmethod
    def setUpClass(cls) -> None:
        cls.model = seeded_model()
        cls.view = {v.view_id: v for v in seeded_views()}["capability-rollup"]
        cls.graph = resolve(cls.model, cls.view)

    def test_every_level_one_capability_is_in_a_band(self) -> None:
        self.assertEqual(len(self.graph.nodes), 169)
        self.assertTrue(all(n.groups and n.groups[0] != "Unassigned" for n in self.graph.nodes))

    def test_bands_follow_the_capabilities_not_the_domains(self) -> None:
        bands = {n.key: n.groups[0] for n in self.graph.nodes}
        self.assertEqual(bands["CAP-ACQ-01"], "MarTech")
        self.assertEqual(bands["CAP-SERV-02"], "Servicing")
        self.assertEqual(bands["CAP-ORIG-06"], "Originations")
        # One domain of the map in two bands.
        homes = {n.groups for n in self.graph.nodes if n.groups[-1] == "Card Account Management"}
        self.assertGreater(len({h[0] for h in homes}), 1)

    def test_the_bands_read_in_the_companys_order(self) -> None:
        listed = rollup.order(self.model)
        self.assertEqual(self.graph.view.lanes["company_domain"], listed)
        drawn = list(dict.fromkeys(path[0] for path in self.graph.groups))
        self.assertEqual(drawn, [name for name in listed if name in drawn])

    def test_a_view_of_other_things_keeps_its_own_order(self) -> None:
        view = {v.view_id: v for v in seeded_views()}["data-landscape"]
        self.assertNotIn("company_domain", rollup.lanes(self.model, view))

    def test_a_view_that_orders_its_own_keeps_it(self) -> None:
        view = self.view._replace(lanes={"company_domain": ["Servicing"]})
        self.assertEqual(rollup.lanes(self.model, view)["company_domain"], ["Servicing"])

    def test_the_shipped_view_is_in_every_estate(self) -> None:
        mine = (REPO / "30_VIEWS" / "capability-rollup.view.yaml").read_bytes()
        for estate in ("thurman-health", "halbrook-flow"):
            self.assertEqual((REPO / "90_EXAMPLE" / estate / "30_VIEWS" / "capability-rollup.view.yaml").read_bytes(),
                             mine, estate)


class TestTheList(unittest.TestCase):

    def test_names_and_descriptions(self) -> None:
        got = rollup.declared({"company_domains": ["Engagement", {"name": "Decisioning", "description": "Who gets what"}]})
        self.assertEqual(got, [rollup.Rollup("Engagement"), rollup.Rollup("Decisioning", "Who gets what")])

    def test_none_listed(self) -> None:
        self.assertEqual(rollup.declared({}), [])
        self.assertEqual(rollup.declared(None), [])

    def test_malformed_lists_are_refused(self) -> None:
        for raw in ("Engagement", ["Engagement", "engagement"], [{"name": "A", "color": "red"}], [""]):
            with self.subTest(raw=raw), self.assertRaises(rollup.RollupError):
                rollup.declared({"company_domains": raw})

    def test_a_domain_lists_its_subdomains(self) -> None:
        got = rollup.declared({"company_domains": ["Engagement", {"name": "Servicing", "subdomains": ["Payments", "Disputes"]}]})
        self.assertEqual(got, [rollup.Rollup("Engagement"), rollup.Rollup("Servicing", "", ("Payments", "Disputes"))])
        for raw in ("Payments", ["Payments", "payments"], ["Payments", ""]):
            with self.subTest(raw=raw), self.assertRaises(rollup.RollupError):
                rollup.declared({"company_domains": [{"name": "Servicing", "subdomains": raw}]})

    def test_the_card_issuer_lists_the_subdomains_its_records_say(self) -> None:
        # The crosswalk the company tracks its estate by: every system is in
        # one of its domains or says a word the library gave it, and every
        # subdomain a capability or a system names is one of its domain's.
        from terrane.model import load
        model = load(REPO)
        under = rollup.subdomains(model)
        self.assertEqual(set(under), set(rollup.order(model)))
        for entity_type in ("capabilities", "systems"):
            for record in model.all_of(entity_type):
                mine = str(record.get("company_subdomain") or "")
                if mine:
                    domain = rollup.inherited(model, entity_type, record, "company_domain")[0]
                    self.assertIn(mine, under[domain], record.get("name"))
        own = [s for s in model.all_of("systems") if "products" not in Path(str(s.get("_source_file"))).parts]
        self.assertLessEqual({str(s.get("company_domain")) for s in own}, set(rollup.order(model)))
        self.assertGreater(sum(1 for s in own if s.get("company_subdomain")), len(own) // 2)

    def test_each_estate_lists_what_its_capabilities_say(self) -> None:
        for root in (REPO, REPO / "90_EXAMPLE" / "thurman-health", REPO / "90_EXAMPLE" / "halbrook-flow"):
            from terrane.model import load
            model = load(root)
            listed = set(rollup.order(model))
            said = {str(c.get("company_domain")) for c in model.all_of("capabilities") if c.get("company_domain")}
            with self.subTest(root=root.name):
                self.assertTrue(listed)
                self.assertLessEqual(said, listed)


class TestTheChecks(unittest.TestCase):

    def _codes(self, model) -> list:
        return [(f.code, f.message) for f in validate._check_rollups(model)]

    def test_the_shipped_estate_is_quiet(self) -> None:
        self.assertEqual(self._codes(seeded_model()), [])

    def test_a_name_not_listed(self) -> None:
        model = seeded_model()
        model.get("capabilities", "CAP-SERV-02")["company_domain"] = "Servcing"
        codes = self._codes(model)
        self.assertEqual([c for c, _m in codes], ["company_domain.unknown"])
        self.assertIn("Servcing", codes[0][1])

    def test_a_level_one_capability_in_none(self) -> None:
        model = seeded_model()
        model.get("capabilities", "CAP-ACQ")["company_domain"] = ""
        codes = [c for c, _m in self._codes(model)]
        self.assertEqual(set(codes), {"capability.no_company_domain"})
        self.assertEqual(len(codes), 5)

    def test_a_subdomain_of_another_domain(self) -> None:
        from terrane.model import load
        model = load(REPO)
        self.assertEqual(self._codes(model), [])
        system = next(s for s in model.all_of("systems") if s.get("company_domain") == "Servicing")
        system["company_subdomain"] = "Recovery Lifecycle"
        codes = self._codes(model)
        self.assertEqual([c for c, _m in codes], ["company_subdomain.unknown"])
        self.assertIn("Recovery Lifecycle of Servicing", codes[0][1])
        # A domain that lists none asks nothing of what is under it.
        model.config = dict(model.config, company_domains=[r.name for r in rollup.declared(model.config)])
        self.assertEqual(self._codes(model), [])

    def test_nothing_is_asked_without_a_list(self) -> None:
        model = seeded_model()
        model.config = dict(model.config)
        model.config.pop("company_domains")
        model.get("capabilities", "CAP-ACQ")["company_domain"] = ""
        self.assertEqual(self._codes(model), [])

    def test_a_malformed_list_is_an_error(self) -> None:
        model = seeded_model()
        model.config = dict(model.config, company_domains="Engagement")
        self.assertEqual([c for c, _m in self._codes(model)], ["model.company_domains"])


class TestTheImporter(unittest.TestCase):
    """The source repeats a domain's company domain on every capability; the
    import writes it only where it differs, so a remap of the domain carries
    them."""

    def test_a_repeated_value_is_left_to_the_parent(self) -> None:
        def row(cid, parent, domain):
            return {"capability_id": cid, "name": cid, "description": "", "parent_capability_id": parent,
                    "company_domain": domain,
                    "status": "Proposed"}
        out = {r["capability_id"]: r for r in import_business_layer.capabilities([
            row("CAP-A", "", "Engagement"), row("CAP-A-01", "CAP-A", "Engagement"),
            row("CAP-A-02", "CAP-A", "Fulfillment"), row("CAP-A-02-01", "CAP-A-02", "Fulfillment")])}
        self.assertEqual(out["CAP-A"]["company_domain"], "Engagement")
        self.assertFalse(out["CAP-A-01"].get("company_domain"))
        self.assertEqual(out["CAP-A-02"]["company_domain"], "Fulfillment")
        self.assertFalse(out["CAP-A-02-01"].get("company_domain"))


class TestTheWorkbook(unittest.TestCase):

    def test_the_capabilities_sheet_offers_the_list(self) -> None:
        model = seeded_model()
        offers = estate_offers(model)
        self.assertEqual(offers["capabilities"]["company_domain"], rollup.order(model))
        header = ["capability_id", "name", "company_domain"]
        self.assertEqual(_choices("capabilities", header, offers["capabilities"])[2], rollup.order(model))

    def test_the_list_is_in_the_file(self) -> None:
        import io
        import zipfile
        model = seeded_model()
        data = workbook_bytes(estate_sheets(model), estate_offers(model))
        with zipfile.ZipFile(io.BytesIO(data)) as z:
            sheets = [z.read(n).decode("utf-8") for n in z.namelist() if n.startswith("xl/worksheets/")]
        self.assertTrue(any("Cross-Functional Services" in s and "dataValidation" in s for s in sheets))


class TestTheServer(unittest.TestCase):

    def test_the_answers_carry_the_list_and_the_inherited_value(self) -> None:
        import importlib
        with Sandbox(seed=True) as root:
            sys.path.insert(0, str(REPO / "80_APP" / "app"))
            import server as server_module
            importlib.reload(server_module)
            server_module.REPO_ROOT = root
            # Put back as found: the suite run whole is one process, and a
            # later test that imports the server would read this sandbox,
            # gone by then (test_search's index came back empty on CI).
            self.addCleanup(importlib.reload, server_module)
            schema = server_module.api_schema({}, None)
            self.assertIn("MarTech", schema["companyDomains"])
            entity = server_module.api_entity({"id": ["CAP-ACQ-01"]}, None)
            self.assertEqual(entity["inherited"]["company_domain"],
                             {"value": "MarTech", "from": "CAP-ACQ", "fromName": "Campaign Management"})
            self.assertNotIn("company_domain", entity["record"])
            own = server_module.api_entity({"id": ["CAP-SERV-02"]}, None)
            self.assertEqual(own["inherited"], {})


class TestTheReadersOfAnInheritedValue(unittest.TestCase):
    """The review's findings of 2026-11-29: every reader that took the
    stored value saw blank where the drawings put a capability in a domain."""

    @classmethod
    def setUpClass(cls) -> None:
        cls.model = seeded_model()
        cls.views = seeded_views()
        cls.view = {v.view_id: v for v in cls.views}["capability-rollup"]

    def test_every_band_takes_a_drop(self) -> None:
        from terrane import regroup
        found = regroup.boundaries(resolve(self.model, self.view))
        bands = {path for path in found if len(path) == 1}
        drawn = {path[:1] for path in resolve(self.model, self.view).groups}
        self.assertEqual(bands, drawn)

    def _plan(self, entity_id, into):
        from terrane import regroup
        return regroup.plan(self.model, self.views, entity_id, into)

    def test_a_drop_the_new_parent_already_gives_writes_only_the_parent(self) -> None:
        # Prospect Management into Collections, under Collection Management:
        # its new parent gives Collections, so no copy is written.
        got = self._plan("CAP-ACQ-01", [("company_domain", "Collections"), ("parent_capability_id", "CAP-COLL")])
        self.assertEqual([c.field for c in got.changes], ["parent_capability_id"])

    def test_a_drop_against_the_new_parent_writes_the_domain(self) -> None:
        got = self._plan("CAP-ACQ-01", [("company_domain", "Servicing"), ("parent_capability_id", "CAP-COLL")])
        self.assertIn(("company_domain", None, "Servicing"), [tuple(c) for c in got.changes])

    def test_a_drop_where_the_parent_now_gives_it_clears_the_copy(self) -> None:
        # Account Maintenance names Servicing; under Customer Management,
        # which is in Servicing, it would name it twice.
        got = self._plan("CAP-SERV-02", [("company_domain", "Servicing"), ("parent_capability_id", "CAP-SERV")])
        self.assertIn(("company_domain", "Servicing", ""), [tuple(c) for c in got.changes])

    def test_its_business_domain_is_offered_from_the_parent(self) -> None:
        from terrane.levels import diagrams_of
        heads = [g["head"] for g in diagrams_of(self.model, self.views, "CAP-BILL-01")]
        self.assertIn("Its business domain", heads)

    def test_search_finds_a_capability_by_its_inherited_domain(self) -> None:
        from terrane import search
        hits = search.search(search.build(self.model), "MarTech", limit=0)
        self.assertIn("CAP-ACQ-01", [h.id for h in hits])

    def test_structurizr_groups_by_the_inherited_domain(self) -> None:
        from terrane.render_structurizr import _element_lines
        grouped = _element_lines(self.model, [("capabilities", "CAP-ACQ-01")])
        self.assertEqual(list(grouped), ["MarTech"])

    def test_a_list_excel_cannot_hold_inline_is_not_offered(self) -> None:
        header = ["capability_id", "company_domain"]
        for names in (["Risk, Fraud and Compliance", "Engagement"], ['Say "yes"'], ["x" * 40] * 7):
            with self.subTest(names=names[:1]):
                self.assertNotIn(1, _choices("capabilities", header, {"company_domain": names}))
        self.assertIn(1, _choices("capabilities", header, {"company_domain": ["Engagement", "Decisioning"]}))


if __name__ == "__main__":
    unittest.main()
