"""What a capability export says (terrane/placements.py, the estate workbook,
the Model page's table).

On 2026-11-30 the owner exported the sample's capabilities and found no BIAN
roll-up and no company mapping: 224 of 266 rows had no business domain, the
inherited ones written as blank, and BIAN was "BIAN: Customer Offer" with
nothing above it. These tests hold the columns that say both, a sheet per
framework in its own levels and order with its gaps, the workbook set to be
read, and the way back: nothing read-only comes back as an edit, and a
domain remapped in Excel carries its capabilities rather than pinning them.
"""

from __future__ import annotations

import io
import sys
import unittest
import zipfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from terrane import placements  # noqa: E402
from terrane.render_excel import estate_book, estate_workbook  # noqa: E402

from _fixture import REPO, Sandbox, seeded_model, seeded_views, setup_shared, teardown_shared  # noqa: E402


def setUpModule() -> None:
    setup_shared()


def tearDownModule() -> None:
    teardown_shared()


class TestTheColumns(unittest.TestCase):

    @classmethod
    def setUpClass(cls) -> None:
        cls.model = seeded_model()
        cls.views = seeded_views()

    def test_every_capability_has_its_business_domain_and_whence(self) -> None:
        cells = placements.domain_cells(self.model)
        self.assertEqual(len(cells), 266)
        self.assertTrue(all(value for value, _from in cells.values()))
        self.assertEqual(cells["CAP-ACQ-01"], ("MarTech", "Campaign Management"))
        self.assertEqual(cells["CAP-SERV-02"], ("Servicing", ""))

    def test_the_map_opens_on_bian_so_bians_levels_are_columns(self) -> None:
        lens = placements.lens_frameworks(self.model, self.views)
        self.assertEqual(lens, ["FW-BIAN"])
        columns, cells = placements.lens_cells(self.model, lens)
        self.assertEqual(columns, ["bian.business_area", "bian.business_domain", "bian.service_domain"])
        self.assertEqual(cells["CAP-DEP-04"], {"bian.business_area": "Operations and Execution",
                                               "bian.business_domain": "Loans and Deposits",
                                               "bian.service_domain": "Term Deposit"})

    def test_a_shared_level_is_said_once_and_differing_ones_line_up(self) -> None:
        _columns, cells = placements.lens_cells(self.model, ["FW-BIAN"])
        offer = cells["CAP-ACQ-02"]
        self.assertEqual(offer["bian.business_area"], "Sales and Service")
        self.assertEqual(offer["bian.service_domain"], "Customer Offer; Product Matching")
        for capability, row in cells.items():
            parts = [len(v.split("; ")) for v in row.values()]
            with self.subTest(capability=capability):
                self.assertTrue(all(n in (1, max(parts)) for n in parts))

    def test_short_names_fit_a_tab(self) -> None:
        for record in self.model.all_of("frameworks"):
            self.assertLessEqual(len(placements.short_name(record)), 31)
        self.assertEqual(placements.short_name({"framework_id": "FW-BIAN", "name": "BIAN", "version": "14"}), "BIAN 14")
        self.assertEqual(placements.short_name({"framework_id": "FW-ITIL", "name": "ITIL 4", "version": "4"}), "ITIL 4")


class TestTheFrameworkSheets(unittest.TestCase):

    @classmethod
    def setUpClass(cls) -> None:
        cls.model = seeded_model()
        cls.sheets = {s.name: s for s in placements.framework_sheets(cls.model, seeded_views())}

    def test_one_sheet_per_framework_with_an_outline_and_a_placement(self) -> None:
        self.assertEqual(list(self.sheets), ["BIAN 14", "APQC 7.4", "CRI 2.0", "DMBOK 2", "ITIL 4"])

    def test_bian_lists_every_service_domain_in_its_own_levels(self) -> None:
        sheet = self.sheets["BIAN 14"]
        self.assertEqual(sheet.rows[0][:5], ["Business area", "Business domain", "Service domain",
                                             "Behavior qualifier", "Service operation"])
        domains = {tuple(r[:3]) for r in sheet.rows[1:]}
        self.assertEqual(len(domains), 341)
        self.assertEqual(sheet.frozen, 3)

    def test_the_gaps_are_the_service_domains_nothing_is_placed_in(self) -> None:
        sheet = self.sheets["BIAN 14"]
        placed = {tuple(r[:3]) for r in sheet.rows[1:] if r[5]}
        gaps = [sheet.rows[n - 1] for n in sheet.gaps]
        self.assertTrue(gaps)
        self.assertTrue(all(r[6] == placements.NOTHING and tuple(r[:3]) not in placed for r in gaps))
        self.assertEqual(len(gaps) + len(placed), 341)

    def test_a_qualifier_is_in_its_own_column_under_its_service_domain(self) -> None:
        sheet = self.sheets["BIAN 14"]
        row = next(r for r in sheet.rows if r[5] == "CAP-DEP-04-01" and r[2] == "Term Deposit")
        self.assertEqual(row[3], "Interest")
        self.assertEqual(row[8:], ["Deposit Management", "Deposits"])

    def test_a_placement_the_outline_cannot_read_is_listed_after(self) -> None:
        model = seeded_model()
        rows = model.relation_rows("capability_references_framework")
        rows.append({"capability_id": "CAP-ACQ-01", "framework_id": "FW-APQC", "ref": "99.0 Nothing Like It"})
        sheet = placements.framework_sheet(model, "FW-APQC")
        self.assertEqual(sheet.rows[-1][0], "%s: 99.0 Nothing Like It" % placements.OUTSIDE)
        self.assertEqual(len(sheet.rows[-1]), len(sheet.rows[0]))
        rows.pop()


class TestTheWorkbook(unittest.TestCase):

    @classmethod
    def setUpClass(cls) -> None:
        cls.model = seeded_model()
        cls.views = seeded_views()
        cls.sheets, cls.looks = estate_book(cls.model, cls.views)
        cls.data = estate_workbook(cls.model, cls.views)

    def test_the_capabilities_sheet_says_both(self) -> None:
        rows = dict(self.sheets)["capabilities"]
        header = rows[0]
        for column in ("company_domain", placements.DOMAIN_FROM, "bian.business_area", "bian.service_domain"):
            self.assertIn(column, header)
        at = header.index("company_domain")
        self.assertEqual(header[at + 1], placements.DOMAIN_FROM)
        self.assertTrue(all(row[at] for row in rows[1:]))

    def test_read_only_columns_are_shaded_and_ids_frozen(self) -> None:
        look = self.looks["capabilities"]
        self.assertIn(placements.DOMAIN_FROM, look.readonly)
        self.assertIn("bian.service_domain", look.readonly)
        self.assertNotIn("company_domain", look.readonly)
        self.assertEqual(look.freeze, 2)

    def test_the_contents_links_every_sheet(self) -> None:
        names = [n for n, _rows in self.sheets]
        links = self.looks["Contents"].links
        self.assertEqual(sorted(set(links.values())), sorted(set(names) - {"Contents"}))

    def test_the_same_bytes_twice(self) -> None:
        self.assertEqual(estate_workbook(self.model, self.views), self.data)

    def test_the_file_carries_the_styles_filters_and_links(self) -> None:
        with zipfile.ZipFile(io.BytesIO(self.data)) as z:
            book = z.read("xl/workbook.xml").decode("utf-8")
            styles = z.read("xl/styles.xml").decode("utf-8")
            sheets = {n: z.read(n).decode("utf-8") for n in z.namelist() if n.startswith("xl/worksheets/")}
        self.assertIn("_xlnm._FilterDatabase", book)
        self.assertIn('cellXfs count="8"', styles)
        self.assertTrue(any("<hyperlinks>" in s for s in sheets.values()))
        self.assertTrue(any("<autoFilter " in s for s in sheets.values()))
        self.assertTrue(any('xSplit="3"' in s for s in sheets.values()))


class TestTheWayBack(unittest.TestCase):
    """The workbook read back as corrections: nothing it wrote read-only or
    inherited is an edit, and a remapped domain carries its capabilities."""

    def _adopt(self, root: Path, data: bytes):
        import terrane
        path = root / "estate-back.xlsx"
        path.write_bytes(data)
        return terrane.adopt(str(path), str(root), dry_run=True, correct=True)

    def test_straight_back_is_no_change(self) -> None:
        from terrane.model import load
        with Sandbox(seed=True) as root:
            got = self._adopt(root, estate_workbook(load(root)))
            self.assertEqual(got.changes, [])
            self.assertFalse(any("left alone: 'company_domain_from'" in n or "bian." in n for n in got.notes
                                 if "columns" in n))

    def test_a_remapped_domain_is_one_change(self) -> None:
        # Edited with the engine's own reader and writer, as a person's
        # Excel would leave it: one cell changed, the rest as written.
        from terrane.excel_import import sheets as read_sheets
        from terrane.model import load
        from terrane.render_excel import workbook_bytes
        with Sandbox(seed=True) as root:
            book = read_sheets(estate_workbook(load(root)))
            rows = dict(book)["capabilities"]
            at = rows[0].index("company_domain")
            for row in rows[1:]:
                if row[0] == "CAP-ACQ":
                    row[at] = "Servicing"
            got = self._adopt(root, workbook_bytes(book))
            self.assertEqual(got.changes, ["CAP-ACQ company_domain: MarTech -> Servicing"])


class TestTheModelTable(unittest.TestCase):

    def test_the_table_says_both(self) -> None:
        import importlib
        with Sandbox(seed=True) as root:
            sys.path.insert(0, str(REPO / "80_APP" / "app"))
            import server as server_module
            importlib.reload(server_module)
            server_module.REPO_ROOT = root
            self.addCleanup(importlib.reload, server_module)
            table = server_module.api_table({"type": ["capabilities"]}, None)
            names = [c["name"] for c in table["columns"]]
            self.assertIn(placements.DOMAIN_FROM, names)
            self.assertIn("bian.service_domain", names)
            row = next(r for r in table["rows"] if r["capability_id"] == "CAP-ACQ-01")
            self.assertEqual((row["company_domain"], row[placements.DOMAIN_FROM]), ("MarTech", "Campaign Management"))
            derived = {c["name"] for c in table["columns"] if c.get("derived")}
            self.assertIn("bian.business_area", derived)


if __name__ == "__main__":
    unittest.main()
