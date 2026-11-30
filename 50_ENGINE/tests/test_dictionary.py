"""The data dictionary (terrane/dictionary.py): every column an export writes
has a definition.

On 2026-11-30 the owner asked whether the exports defined their columns, and
had seen a relation table headed `_left` and `_right`. These tests hold the
dictionary complete, so a field, a qualifier or a derived column added later
fails here until it is defined, and hold the workbook's Columns sheet and the
Model page's tooltips to it.
"""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from terrane.assessment import COLUMNS as DERIVED  # noqa: E402
from terrane.dictionary import ENTRIES, define, define_column  # noqa: E402
from terrane.placements import DOMAIN_FROM  # noqa: E402
from terrane.render_excel import estate_book  # noqa: E402
from terrane.schema import ENTITY_TYPES, RELATION_TYPES  # noqa: E402

from _fixture import REPO, Sandbox, seeded_model, seeded_views, setup_shared, teardown_shared  # noqa: E402


def setUpModule() -> None:
    setup_shared()


def tearDownModule() -> None:
    teardown_shared()


class TestComplete(unittest.TestCase):

    def test_every_field_of_every_type(self) -> None:
        missing = [(t, f.name) for t, et in ENTITY_TYPES.items() for f in et.fields
                   if define_column(f.name, t) is None]
        self.assertEqual(missing, [])

    def test_every_id(self) -> None:
        for type_name, entity_type in ENTITY_TYPES.items():
            self.assertIsNotNone(define_column(entity_type.pk, type_name), type_name)

    def test_every_qualifier(self) -> None:
        missing = [(n, s.qualifier) for n, s in RELATION_TYPES.items()
                   if s.qualifier and define(s.qualifier, n) is None]
        self.assertEqual(missing, [])

    def test_every_derived_column(self) -> None:
        for column in list(DERIVED) + ["frameworks", DOMAIN_FROM, "bian.business_area", "bian.business_domain",
                                       "bian.service_domain"]:
            self.assertIsNotNone(define(column, "capabilities"), column)

    def test_no_definition_is_empty(self) -> None:
        # American spelling is test_style's, which reads this module too.
        for entry in ENTRIES:
            with self.subTest(column=entry.column, where=entry.applies_to):
                self.assertTrue(entry.definition.strip())

    def test_the_two_business_domains_are_told_apart(self) -> None:
        level = define("<level>", "framework sheets").definition
        self.assertIn("unrelated", level)
        self.assertIn("company", define("Company domain", "framework sheets").definition.lower())


class TestInUse(unittest.TestCase):

    def test_every_column_of_the_workbook_is_on_the_columns_sheet_with_a_definition(self) -> None:
        sheets, _looks = estate_book(seeded_model(), seeded_views())
        rows = dict(sheets)["Columns"]
        listed = {(r[0], r[1]) for r in rows[1:]}
        for name, sheet_rows in sheets:
            if name == "Columns" or not sheet_rows:
                continue
            for column in sheet_rows[0]:
                self.assertIn((name, column), listed)
        undefined = [r[:2] for r in rows[1:] if not r[2].strip()]
        self.assertEqual(undefined, [])

    def test_read_only_columns_say_so(self) -> None:
        sheets, _looks = estate_book(seeded_model(), seeded_views())
        rows = {(r[0], r[1]): r[4] for r in dict(sheets)["Columns"][1:]}
        self.assertEqual(rows[("capabilities", DOMAIN_FROM)], "Yes")
        self.assertEqual(rows[("capabilities", "company_domain")], "")
        self.assertEqual(rows[("BIAN 14", "Service domain")], "Yes")

    def test_the_model_page_headings_carry_a_definition(self) -> None:
        import importlib
        with Sandbox(seed=True) as root:
            sys.path.insert(0, str(REPO / "80_APP" / "app"))
            import server as server_module
            importlib.reload(server_module)
            server_module.REPO_ROOT = root
            self.addCleanup(importlib.reload, server_module)
            for query in ({"type": ["capabilities"]}, {"type": ["systems"]},
                          {"relation": ["capability_references_framework"]}):
                table = server_module.api_table(query, None)
                blank = [c["name"] for c in table["columns"] if not c.get("help")]
                with self.subTest(query=query):
                    self.assertEqual(blank, [])


if __name__ == "__main__":
    unittest.main()
