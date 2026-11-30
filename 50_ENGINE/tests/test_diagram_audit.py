"""The capability diagrams' high findings, held (the audit of 2026-11-30).

The owner asked whether the diagrams of the capability and framework
sections made sense and were clearly defined. A reviewer per group of views
looked at each, and the high findings were: a framework lens that faded 57
capabilities and hid the importance shading; a listed business domain
dropped without a word; heat maps one color with nothing saying why, their
legends listing only the value present; a grid that drew one band of seven;
a report that dropped most realizations by a status rule nobody was told,
and pointed at a view that measured something else; an edge that read
backwards; a system's processes cut at 80 boxes in silence and wound round
the sheet by forty labeled lines; and a framework picker offering six
frameworks that draw nothing, opened on APQC. Each is held here.
"""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from terrane.blocks import load_components  # noqa: E402
from terrane.draw.svg import lens_rows, render_svg  # noqa: E402
from terrane.icons import IconMap, web_dir  # noqa: E402
from terrane.levels import subject_choices  # noqa: E402
from terrane.palette import Palette  # noqa: E402
from terrane.payload import graph_payload  # noqa: E402
from terrane.query import bind, render_targets, resolve  # noqa: E402

from _fixture import REPO, seeded_model, seeded_root, seeded_views, setup_shared, teardown_shared  # noqa: E402


def setUpModule() -> None:
    setup_shared()


def tearDownModule() -> None:
    teardown_shared()


def _views():
    return {v.view_id: v for v in seeded_views()}


def _payload(model, view):
    icons = IconMap(web_dir(seeded_root()) or REPO / "80_APP" / "web")
    return graph_payload(model, view, Palette(), icons, load_components(seeded_root()), graph=resolve(model, view))


class TestTheLensFadesNothing(unittest.TestCase):

    def test_no_tile_is_faded_on_the_sheet(self) -> None:
        payload = _payload(seeded_model(), _views()["capability-map"])
        svg = render_svg(payload)
        self.assertNotIn('opacity="0.25"', svg)

    def test_the_legend_says_no_line_not_faded(self) -> None:
        rows = lens_rows(_payload(seeded_model(), _views()["capability-map"]))
        words = [k["text"] for k in rows[0]["keys"]]
        self.assertTrue(words[1].startswith("no line, not placed in BIAN"))
        self.assertFalse(any("faded" in w for w in words))


class TestEmptyLanes(unittest.TestCase):

    def test_a_listed_business_domain_nothing_sits_in_is_drawn_and_says_why(self) -> None:
        graph = resolve(seeded_model(), _views()["capability-rollup"])
        self.assertIn(("Card Operations",), graph.groups)
        words = graph.covers[("Card Operations",)]
        self.assertIn("4 domains are assigned here", words)

    def test_the_grid_draws_every_cell(self) -> None:
        graph = resolve(seeded_model(), _views()["capability-assessment"])
        tops = list(dict.fromkeys(p[0] for p in graph.groups))
        self.assertEqual(tops, ["Differentiating", "Essential", "Commodity"])
        cells = [p for p in graph.groups if len(p) == 2]
        self.assertEqual(len(cells), 6)
        self.assertEqual(graph.covers[("Commodity", "High maturity (3-5)")], "Rationalize; no capability here yet")
        self.assertTrue(graph.covers[("Essential",)].startswith("115 not rated yet"))

    def test_a_view_without_the_key_draws_only_what_is_there(self) -> None:
        graph = resolve(seeded_model(), _views()["capability-map"])
        self.assertFalse(graph.covers)


class TestUniformHeatMaps(unittest.TestCase):

    def test_an_unrated_map_says_so_and_its_legend_shows_the_scale(self) -> None:
        payload = _payload(seeded_model(), _views()["capability-maturity"])
        keys = [k["value"] for k in payload["legend"]["dimension"]["keys"]]
        self.assertEqual(keys[:6], ["5", "4", "3", "2", "1", "0"])
        self.assertTrue(any(n.startswith("Every one of the 169 reads not rated") for n in payload["notes"]))
        self.assertIn("Every one of the 169 reads not rated", render_svg(payload))

    def test_full_coverage_says_why(self) -> None:
        payload = _payload(seeded_model(), _views()["capability-coverage"])
        self.assertTrue(any("names a system it uses" in n for n in payload["notes"]))
        values = [k["value"] for k in payload["legend"]["dimension"]["keys"]]
        self.assertEqual(values, ["Full", "Partial", "Manual", "None", "Unmodeled"])

    def test_a_varied_map_has_no_such_note(self) -> None:
        payload = _payload(seeded_model(), _views()["capability-risk"])
        self.assertFalse([n for n in payload["notes"] if n.startswith("Every one of the")])

    def test_the_authors_advice_stays_off_the_sheet(self) -> None:
        model = seeded_model()
        view = bind(_views()["system-processes"], {"system": "SYS-ITSM"}, model)
        svg = render_svg(_payload(model, view))
        self.assertNotIn("Past about 40", svg)


class TestTheReportsAndEdges(unittest.TestCase):

    def test_realization_counts_every_system_but_a_retired_one(self) -> None:
        model = seeded_model()
        graph = resolve(model, _views()["capability-realization"])
        live = {s["system_id"] for s in model.all_of("systems") if s.get("status") != "Retired"}
        wanted = [r for r in model.relation_rows("system_realizes_capability") if r["system_id"] in live]
        self.assertEqual(len(graph.edges), len(wanted))
        self.assertNotIn("Coverage", _views()["capability-realization"].description)

    def test_alignment_draws_no_processes_and_says_a_stance_as_one(self) -> None:
        # Processes made the large domains unreadable and were not in its
        # title; a framework's "Governed by" read as a control's.
        view = _views()["capability-alignment"]
        self.assertFalse([e for e in view.edges if e.get("via") == "process_supports_capability"])
        model = seeded_model()
        graph = resolve(model, bind(view, {"capability": "CAP-CARD"}, model))
        self.assertFalse([n for n in graph.nodes if n.entity_type == "processes"])
        self.assertIn("stance: Governed by", {e.label for e in graph.edges})


class TestSystemProcesses(unittest.TestCase):

    def test_processes_are_grouped_by_role_with_no_role_lines(self) -> None:
        model = seeded_model()
        view = bind(_views()["system-processes"], {"system": "SYS-ITSM"}, model)
        graph = resolve(model, view)
        self.assertEqual(graph.cut, 0)
        roles = {n.groups[-1] for n in graph.nodes if n.entity_type == "processes"}
        self.assertEqual(roles, {"Primary", "Supporting"})
        self.assertFalse([e for e in graph.edges if e.kind == "process_uses_system"])

    def test_drawn_for_every_system_a_process_uses(self) -> None:
        model = seeded_model()
        used = {r["system_id"] for r in model.relation_rows("process_uses_system")}
        targets = {value for _p, value in render_targets(model, _views()["system-processes"])}
        self.assertEqual(targets, used)
        self.assertIn("SYS-CORE-LEDGER", targets)


class TestThePicker(unittest.TestCase):

    def test_the_framework_picker_offers_what_draws_bian_first(self) -> None:
        view = _views()["framework-landscape"]
        choices = subject_choices(seeded_model(), view, view.parameters[0])
        self.assertEqual(choices[0], "FW-BIAN")
        self.assertEqual(sorted(choices), ["FW-APQC", "FW-BIAN", "FW-CRI", "FW-DMBOK", "FW-ITIL"])

    def test_a_view_that_does_not_say_picker_offers_every_record(self) -> None:
        view = _views()["system-architecture"]
        self.assertEqual(subject_choices(seeded_model(), view, view.parameters[0]), [])


class TestTheReviewOfTheFixes(unittest.TestCase):
    """The review of these fixes, held."""

    def test_a_process_with_no_role_sits_in_no_box_named_for_the_system(self) -> None:
        model = seeded_model()
        rows = model.relation_rows("process_uses_system")
        rows.append({"process_id": "P-MARKETING-001", "system_id": "SYS-ITSM"})
        try:
            view = bind(_views()["system-processes"], {"system": "SYS-ITSM"}, model)
            graph = resolve(model, view)
            self.assertFalse([p for p in graph.groups if "SYS-ITSM" in p])
        finally:
            rows.pop()

    def test_the_grids_empty_bands_take_no_drop(self) -> None:
        from terrane import regroup
        found = regroup.boundaries(resolve(seeded_model(), _views()["capability-assessment"]))
        self.assertFalse([p for p in found if p[0] in ("Invest", "Protect")])

    def test_the_subject_drawn_is_always_in_its_picker(self) -> None:
        import importlib
        from _fixture import Sandbox
        with Sandbox(seed=True) as root:
            sys.path.insert(0, str(REPO / "80_APP" / "app"))
            import server as server_module
            importlib.reload(server_module)
            server_module.REPO_ROOT = root
            self.addCleanup(importlib.reload, server_module)
            payload = server_module.api_graph({"view": ["system-processes"], "p_system": ["SYS-CREDIT-BUREAU"]}, None)
            choices = payload["parameters"][0]["choices"]
            self.assertEqual(choices[0], "SYS-CREDIT-BUREAU")
            plain = server_module.api_graph({"view": ["system-architecture"]}, None)
            self.assertIsNone(plain["parameters"][0]["choices"])



class TestTheReviewOfTheMediumRound(unittest.TestCase):
    """The review of the medium findings' fixes, held (2026-11-30)."""

    def test_the_grid_reads_advantage_and_parity_as_their_rows(self) -> None:
        from terrane.model import load
        model = load(REPO / "90_EXAMPLE" / "thurman-health")
        graph = resolve(model, _views()["capability-assessment"])
        tops = list(dict.fromkeys(p[0] for p in graph.groups))
        self.assertEqual(tops[:3], ["Differentiating", "Essential", "Commodity"])
        self.assertFalse({"Advantage", "Parity"} & set(tops))
        recorded = {str(c.get("strategic_importance")) for c in model.all_of("capabilities")}
        self.assertTrue({"Advantage", "Parity"} & recorded)

    def test_a_capability_with_no_importance_has_a_band_that_says_so(self) -> None:
        model = seeded_model()
        record = next(c for c in model.all_of("capabilities") if c.get("capability_level") == "L1")
        was = record.get("strategic_importance")
        record["strategic_importance"] = ""
        try:
            graph = resolve(model, _views()["capability-assessment"])
            self.assertIn(("Importance not set",), graph.groups)
            self.assertTrue(graph.covers[("Importance not set",)].startswith("1 with no strategic importance"))
            self.assertFalse([p for p in graph.groups if p[0].endswith("maturity (0-2)")
                              or p[0].endswith("maturity (3-5)")])
        finally:
            record["strategic_importance"] = was
        graph = resolve(model, _views()["capability-assessment"])
        self.assertNotIn(("Importance not set",), graph.groups)

    def test_the_landscape_is_read_through_the_framework_drawn(self) -> None:
        model = seeded_model()
        view = bind(_views()["framework-landscape"], {"framework": "FW-BIAN"}, model)
        payload = _payload(model, view)
        self.assertEqual(payload["marks"]["lens"], "FW-BIAN")
        rows = lens_rows(payload)
        self.assertTrue(rows and rows[0]["keys"][0]["text"].startswith("under each name, where it sits in BIAN"))

    def test_no_place_line_is_only_the_box_the_tile_sits_in(self) -> None:
        model = seeded_model()
        for framework in ("FW-BIAN", "FW-APQC", "FW-CRI", "FW-DMBOK", "FW-ITIL"):
            view = bind(_views()["framework-landscape"], {"framework": framework}, model)
            graph = resolve(model, view)
            inner = {n.key: n.groups[-1] for n in graph.nodes if n.groups}
            payload = _payload(model, view)
            for e in payload["elements"]:
                d = e["data"]
                said = (d.get("places") or {}).get(framework) or []
                self.assertNotEqual(said, [inner.get(d.get("id"))], (framework, d.get("id")))

    def test_a_stance_with_no_name_draws_no_text(self) -> None:
        from terrane.schema import RELATION_TYPES
        model = seeded_model()
        qualifier = RELATION_TYPES["capability_aligns_to_framework"].qualifier
        row = next(r for r in model.relation_rows("capability_aligns_to_framework") if r["capability_id"] == "CAP-CARD")
        was = row.get(qualifier)
        row[qualifier] = ""
        try:
            graph = resolve(model, bind(_views()["capability-alignment"], {"capability": "CAP-CARD"}, model))
            labels = {e.label for e in graph.edges if e.kind == "capability_aligns_to_framework"
                      and e.target == row["framework_id"]}
            self.assertEqual(labels, {""})
        finally:
            row[qualifier] = was

    def test_the_middle_of_an_odd_scale_is_not_the_unset_fill(self) -> None:
        palette = Palette()
        middle = palette.node_style("systems", "criticality", "Medium").fill
        unset = palette.node_style("systems", "criticality", "").fill
        self.assertNotEqual(middle, unset)
        fills = [palette.node_style("systems", "criticality", v).fill for v in ("High", "Medium", "Low")]
        self.assertEqual(len(set(fills)), 3)

    def test_a_detail_is_dropped_only_when_it_is_the_relationships_own_word(self) -> None:
        from terrane.draw.table import table_of
        model = seeded_model()
        graph = resolve(model, _views()["platform-dependencies"])
        said_every = table_of(graph._replace(edges=[e._replace(label="every") for e in graph.edges]))[2]
        self.assertIn("Detail, on every row: every", said_every)
        said_uses = table_of(graph._replace(edges=[e._replace(label="uses") for e in graph.edges]))[2]
        self.assertFalse([s for s in said_uses if s.startswith("Detail")])

    def test_a_page_opens_on_its_first_cell(self) -> None:
        from terrane.draw.table import said_once, table_of
        columns, rows, _said = table_of(resolve(seeded_model(), _views()["capability-realization"]))
        cut = next(i for i in range(1, len(rows)) if rows[i].cells[0] == rows[i - 1].cells[0])
        self.assertTrue(rows[cut].cells[0][0])
        self.assertEqual(said_once(columns, rows[cut:cut + 8])[0].cells[0], rows[cut].cells[0])
        self.assertEqual(said_once(columns, rows[cut - 1:cut + 1])[1].cells[0], ("", ""))

    def test_a_grid_of_other_things_says_plain_totals(self) -> None:
        from terrane.matrix import words_of
        self.assertEqual(words_of("frameworks", "capabilities")["total"], "Placements")
        # A column's foot counts capabilities, each once (the low round).
        self.assertEqual(words_of("frameworks", "capabilities")["foot"], "Capabilities placed")
        self.assertEqual(words_of("frameworks", "capabilities")["reach"], "Framework covered")
        from terrane.draw.table import render_table_svg
        self.assertIn("29 domains · 11 frameworks", render_table_svg(resolve(seeded_model(), _views()["frameworks"])))
        self.assertEqual(words_of("frameworks", "capabilities")["facts"], ("domain", "framework"))
        other = words_of("tech_services", "systems")
        self.assertEqual((other["rows"], other["total"], other["explain"]), ("System", "Total", ""))

    def test_the_app_says_the_lens_and_the_levels_as_the_sheet_does(self) -> None:
        app = (REPO / "80_APP" / "web" / "app.js").read_text(encoding="utf-8")
        self.assertIn("function lensKeys(graph)", app)
        self.assertIn('name: "from_level"', app)
        self.assertIn("det.dropped = true", app)
        self.assertNotIn("(payload.parameters && payload.parameters.length)) return null", app)
        self.assertIn("if (lens) applyLens();", app)



class TestTheSecondReviewOfTheMediumRound(unittest.TestCase):
    """The second review, of the first review's fixes, held (2026-11-30)."""

    def test_a_tile_placed_twice_keeps_the_box_it_sits_in_on_its_line(self) -> None:
        model = seeded_model()
        view = bind(_views()["framework-landscape"], {"framework": "FW-CRI"}, model)
        graph = resolve(model, view)
        inner = {n.key: n.groups[-1] for n in graph.nodes if n.groups}
        payload = _payload(model, view)
        seen = 0
        for e in payload["elements"]:
            said = (e["data"].get("places") or {}).get("FW-CRI") or []
            if said:
                seen += 1
                self.assertGreater(len(said), 1)
                self.assertIn(inner.get(e["data"]["id"]), said)
        self.assertTrue(seen)

    def test_the_grids_advice_is_in_the_text_exports(self) -> None:
        from terrane.render_mermaid import render
        graph = resolve(seeded_model(), _views()["capability-assessment"])
        text = render(graph, Palette())
        for word in ("Low maturity (0-2): Invest", "High maturity (3-5): Rationalize"):
            self.assertIn(word, text)

    def test_the_band_with_no_importance_is_not_counted_as_a_level(self) -> None:
        from terrane.draw.tiles import tile_meta
        model = seeded_model()
        record = next(c for c in model.all_of("capabilities") if c.get("capability_level") == "L1")
        was = record.get("strategic_importance")
        record["strategic_importance"] = ""
        try:
            meta = tile_meta(_payload(model, _views()["capability-assessment"]))
        finally:
            record["strategic_importance"] = was
        self.assertIn("3 importance levels", meta)

    def test_a_grid_of_other_things_has_its_own_key_sentence(self) -> None:
        from terrane.matrix import words_of
        self.assertNotIn("framework", words_of("tech_services", "systems")["key"])
        self.assertIn("follows the framework", words_of("frameworks", "capabilities")["key"])



class TestTheLowRound(unittest.TestCase):
    """The capability audit's low findings, fixed (2026-11-30)."""

    def test_a_relation_that_selects_says_those_lacking_it_are_left_off(self) -> None:
        app = (REPO / "80_APP" / "web" / "app.js").read_text(encoding="utf-8")
        said = app[app.index("function needSaid"):app.index("function needsUrl")]
        branch = said[said.index('n.kind === "relation"'):]
        # The comment quotes the old sentence, so the code's own string.
        drawn = branch.index('" drawn have none."')
        self.assertLess(branch.index(".selects"), drawn)
        self.assertIn("so they are left off", branch[:drawn])
        self.assertIn('capability_references_framework: "Placement in the framework"', app)

    def test_the_needs_behind_it_count_the_estate_for_a_selecting_relation(self) -> None:
        from terrane.needs import needs_of
        model = seeded_model()
        view = bind(_views()["framework-landscape"], {"framework": "FW-BIAN"}, model)
        need = next(n for n in needs_of(model, view).needs if n.field == "capability_references_framework")
        self.assertIn("selects", need.roles)
        drawn = sum(1 for n in resolve(model, view).nodes if n.entity_type == "capabilities")
        self.assertEqual(need.asked - len(need.lacking), drawn)

    def test_an_investment_tile_names_its_packages(self) -> None:
        from terrane import assessment
        model = seeded_model()
        payload = _payload(model, _views()["capability-investment"])
        nodes = {e["data"]["id"]: e["data"] for e in payload["elements"] if "entityType" in e["data"]}
        counted = assessment.investment(model)
        for key, data in nodes.items():
            # As many names as the color counts: None, One, Two or more.
            many = len(data["packages"])
            self.assertEqual(counted[key], "Two or more" if many >= 2 else ("One" if many else "None"))
        self.assertTrue(any(len(d["packages"]) >= 2 for d in nodes.values()))
        names = {str(w.get("name")) for w in model.all_of("work_packages")}
        self.assertTrue(all(set(d["packages"]) <= names for d in nodes.values()))
        # Only there: the map itself carries no such field.
        plain = _payload(model, _views()["capability-map"])
        self.assertFalse(any("packages" in e["data"] for e in plain["elements"]))
        app = (REPO / "80_APP" / "web" / "app.js").read_text(encoding="utf-8")
        self.assertIn('d.packages.join(", ")', app)

    def test_the_maps_domains_follow_the_companys_order(self) -> None:
        from terrane import rollup
        from terrane.draw.tiles import is_banded, tree
        model = seeded_model()
        names = rollup.order(model)
        self.assertTrue(names)
        rank = {name: i for i, name in enumerate(names)}
        by_name = {str(c.get("name")): c for c in model.all_of("capabilities")}
        for view_id in ("capability-map", "capability-risk"):
            graph = resolve(model, _views()[view_id])
            tops = [path[0] for path in graph.groups if len(path) == 1]
            keys = [(rank.get(str(rollup.value_of(model, by_name[t], "company_domain") or ""), len(names)), t)
                    for t in tops]
            self.assertEqual(keys, sorted(keys))
            self.assertNotEqual(tops, sorted(tops))
            # An order, not lanes: the tiles are not banded into one column.
            self.assertFalse(graph.view.lanes.get("parent_capability_id"))
            payload = _payload(model, _views()[view_id])
            self.assertFalse(is_banded(payload, tree(payload)))

    def test_a_placement_on_a_line_is_said_as_its_tile_says_it(self) -> None:
        model = seeded_model()
        view = bind(_views()["capability-alignment"], {"capability": "CAP-CARD"}, model)
        said = [e.label for e in resolve(model, view).edges if e.kind == "capability_references_framework"]
        self.assertTrue(said)
        self.assertIn("Issued Device Administration", said)
        self.assertFalse([s for s in said if " > " in s])

    def test_a_framework_whose_boxes_go_by_code_says_why(self) -> None:
        model = seeded_model()
        said = {}
        for framework in ("FW-CRI", "FW-BIAN", "FW-ITIL", "FW-DMBOK", "FW-APQC"):
            view = bind(_views()["framework-landscape"], {"framework": framework}, model)
            said[framework] = [n for n in resolve(model, view).notes if "go by their codes" in n]
        self.assertEqual(said["FW-CRI"], ["Extend's categories go by their codes: the CRI Profile names them "
                                          "in its own text, which is not copied here."])
        self.assertFalse(any(said[f] for f in said if f != "FW-CRI"))
        view = bind(_views()["framework-landscape"], {"framework": "FW-CRI"}, model)
        svg = render_svg(_payload(model, view))
        self.assertIn("go by their codes", svg)

    def test_a_tile_maps_legend_keys_are_tiles(self) -> None:
        from terrane.draw.svg import legend_rows
        model = seeded_model()
        payload = _payload(model, _views()["capability-map"])
        rows = legend_rows(payload, tiles=True)
        keys = [k for r in rows for k in r["keys"] if k["kind"] == "shape"]
        self.assertTrue(keys)
        self.assertEqual({k["shape"] for k in keys}, {"round-rectangle"})
        self.assertLessEqual({k["width"] for k in keys}, {1.0, 2.0})
        svg = render_svg(payload)
        foot = svg[svg.rindex('stroke="#d2dae5"'):]
        self.assertNotIn("M5 1h10l4 6-4 6H5L1 7z", foot)
        # A graph of capabilities keeps the hexagon.
        self.assertFalse([k for r in legend_rows(payload) for k in r["keys"] if k.get("shape")])
        app = (REPO / "80_APP" / "web" / "app.js").read_text(encoding="utf-8")
        self.assertIn("tileKeyed(payload) ? shapeKey(\"\"", app)

    def test_the_sheets_captions_are_words_not_code(self) -> None:
        model = seeded_model()
        svg = render_svg(_payload(model, _views()["capability-map"]))
        self.assertIn(">Type<", svg)
        self.assertNotIn(">TYPE<", svg)
        self.assertNotIn("#2841b9", svg)
        app = (REPO / "80_APP" / "web" / "app.js").read_text(encoding="utf-8")
        self.assertNotIn("row.cap.toUpperCase()", app)

    def test_a_tile_map_keeps_room_for_its_legend(self) -> None:
        css = (REPO / "80_APP" / "web" / "styles.css").read_text(encoding="utf-8")
        self.assertIn(".tiles { padding-bottom: var(--foot-room, 80px); }", css)
        app = (REPO / "80_APP" / "web" / "app.js").read_text(encoding="utf-8")
        self.assertIn("renderLegend(payload);\n    keepFootRoom();", app)

    def test_a_system_realizing_a_domain_and_nothing_in_it_is_said(self) -> None:
        from terrane.validate import _realized_at_domain
        model = seeded_model()
        # The card issuer's five were re-pointed at the owner's word; the
        # five rows that remain on a domain are systems that realize
        # something inside it too, counted there.
        self.assertEqual(_realized_at_domain(model), [])
        rows = model.relations["system_realizes_capability"]
        model.relations["system_realizes_capability"] = rows + [
            {"system_id": "SYS-STATEMENTS", "capability_id": "CAP-SERV"}]
        try:
            found = [f.message for f in _realized_at_domain(model)]
        finally:
            model.relations["system_realizes_capability"] = rows
        self.assertEqual(len(found), 1)
        self.assertIn("system SYS-STATEMENTS realizes capability CAP-SERV", found[0])

    def test_the_domain_check_leaves_a_retired_system_and_a_product_alone(self) -> None:
        from terrane.validate import _realized_at_domain
        model = seeded_model()
        rows = model.relations["system_realizes_capability"]
        model.relations["system_realizes_capability"] = rows + [
            {"system_id": "SYS-STATEMENTS", "capability_id": "CAP-SERV"}]
        record = model.get("systems", "SYS-STATEMENTS")
        was = record.get("status")
        record["status"] = "Retired"
        try:
            found = [f.message for f in _realized_at_domain(model)]
        finally:
            record["status"] = was
            model.relations["system_realizes_capability"] = rows
        self.assertFalse([m for m in found if "SYS-STATEMENTS" in m])

    def test_every_relation_has_words_in_the_needs_list(self) -> None:
        import re
        from terrane.schema import RELATION_TYPES
        app = (REPO / "80_APP" / "web" / "app.js").read_text(encoding="utf-8")
        block = app[app.index("var RELATION_WORDS = {"):]
        block = block[:block.index("};")]
        named = set(re.findall(r"(\w+):\s*\"", block))
        self.assertLessEqual(set(RELATION_TYPES) | {"interfaces"}, named)

    def test_place_and_label_share_a_line_and_place_is_refused_where_it_cannot_be(self) -> None:
        from terrane.query import ViewError
        model = seeded_model()
        base = bind(_views()["capability-alignment"], {"capability": "CAP-CARD"}, model)
        edges = [dict(e) for e in base.edges]
        for e in edges:
            if e.get("via") == "capability_references_framework":
                e.pop("text", None)
                e["text"] = "{place} ({label})"
        said = [x.label for x in resolve(model, base._replace(edges=edges)).edges
                if x.kind == "capability_references_framework"]
        self.assertTrue(said)
        self.assertFalse([s for s in said if "{" in s])
        self.assertIn("Issued Device Administration (", said[0] if said[0].startswith("Issued") else
                      next(s for s in said if s.startswith("Issued")))
        wrong = [dict(e, text="{place}") if e.get("via") == "system_realizes_capability" else e for e in edges]
        with self.assertRaises(ViewError):
            resolve(model, base._replace(edges=wrong))

    def test_the_domain_check_stops_where_the_depths_stop(self) -> None:
        from terrane.validate import _realized_at_domain
        model = seeded_model()
        record = model.get("capabilities", "CAP-COLL")
        was = record.get("parent_capability_id")
        record["parent_capability_id"] = "CAP-GONE"
        try:
            found = [f.message for f in _realized_at_domain(model)]
        finally:
            record["parent_capability_id"] = was
        # SYS-COLLECT-API realizes CAP-COLL and capabilities beneath it: a
        # dangling parent above CAP-COLL does not make that unrealized.
        self.assertFalse([m for m in found if "SYS-COLLECT-API" in m])

    def test_a_grids_card_counts_its_rows_and_columns(self) -> None:
        import importlib
        from _fixture import Sandbox
        with Sandbox(seed=True) as root:
            sys.path.insert(0, str(REPO / "80_APP" / "app"))
            import server as server_module
            importlib.reload(server_module)
            server_module.REPO_ROOT = root
            self.addCleanup(importlib.reload, server_module)
            views = {v["viewId"]: v for v in server_module.api_overview({}, None)["views"]}
            self.assertEqual(views["frameworks"]["facts"], "29 domains, 11 frameworks")
            self.assertEqual(views["capability-map"]["facts"], "")
        app = (REPO / "80_APP" / "web" / "app.js").read_text(encoding="utf-8")
        self.assertIn("if (v.facts) return v.facts;", app)

    def test_with_no_business_domains_the_map_stays_in_name_order(self) -> None:
        model = seeded_model()
        was = model.config
        model.config = {k: v for k, v in (was or {}).items() if k != "company_domains"}
        try:
            graph = resolve(model, _views()["capability-map"])
        finally:
            model.config = was
        tops = [path[0] for path in graph.groups if len(path) == 1]
        self.assertEqual(tops, sorted(tops))


if __name__ == "__main__":
    unittest.main()
