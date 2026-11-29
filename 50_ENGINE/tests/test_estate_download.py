"""Tests for downloading the whole estate from the app's Model page.

The command line wrote the estate as a workbook and as CSVs since round
eighty; the app downloaded only the one table on screen. The Model page's
Export now saves the whole estate either way, from `/api/export/estate` in
the local app and from two files the site build bakes on the hosted copy.
These tests hold the download to the export the command line writes, the
same bytes each time, and the answer to what it was asked.
"""

from __future__ import annotations

import importlib
import io
import sys
import tempfile
import threading
import unittest
import urllib.error
import urllib.request
import zipfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from terrane import exports  # noqa: E402
from terrane.model import load  # noqa: E402

from _fixture import REPO, remove_scratch, seeded_root, setup_shared, teardown_shared  # noqa: E402


def setUpModule() -> None:
    setup_shared()


def tearDownModule() -> None:
    teardown_shared()


def _server_for(root: Path):
    """The app server module, pointed at an estate, without an HTTP server."""
    sys.path.insert(0, str(REPO / "80_APP" / "app"))
    import server as server_module

    importlib.reload(server_module)
    server_module.REPO_ROOT = root
    return server_module


class TestTheExportBehindIt(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.model = load(seeded_root())

    def test_the_zip_holds_the_files_the_folder_export_writes(self) -> None:
        scratch = Path(tempfile.mkdtemp(prefix="aac-download-"))
        try:
            written = exports.export_csv(self.model, scratch / "csv")
            on_disk = {p.relative_to(scratch / "csv").as_posix(): p.read_bytes() for p in written}
        finally:
            remove_scratch(scratch, "aac-download-")
        archive = zipfile.ZipFile(io.BytesIO(exports.csv_zip(self.model, folder="estate-csv")))
        zipped = {name[len("estate-csv/"):]: archive.read(name) for name in archive.namelist()}
        self.assertEqual(zipped, on_disk)
        self.assertIn("systems.csv", zipped)
        self.assertIn("relations/capability_references_framework.csv", zipped)
        # Every file under the one folder, so it unpacks into a folder of its own.
        self.assertTrue(all(name.startswith("estate-csv/") for name in archive.namelist()))

    def test_the_same_estate_downloads_as_the_same_bytes(self) -> None:
        self.assertEqual(exports.csv_zip(self.model), exports.csv_zip(self.model))
        # Rows end in a bare newline whatever the platform: the folder
        # export is committed, and Windows' text mode wrote CRLF.
        self.assertNotIn(b"\r\n", exports.csv_files(self.model)[0][1].encode("utf-8"))


class TestTheEndpoint(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.server = _server_for(seeded_root())

    def test_the_workbook_and_the_zip_are_named_for_the_estate(self) -> None:
        body, content_type, name = self.server.api_export_estate({"format": ["xlsx"]})
        self.assertEqual(content_type, "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")
        self.assertEqual(name, "architecture-model.xlsx")
        book = zipfile.ZipFile(io.BytesIO(body))
        self.assertIn("xl/workbook.xml", book.namelist())
        sheets = book.read("xl/workbook.xml").decode("utf-8")
        # The contents first, the systems next (the spreadsheet reader takes
        # the workbook back), the relations last.
        self.assertLess(sheets.index('name="Contents"'), sheets.index('name="systems"'))
        self.assertLess(sheets.index('name="systems"'), sheets.index('name="relations"'))
        body, content_type, name = self.server.api_export_estate({"format": ["csv"]})
        self.assertEqual((content_type, name), ("application/zip", "architecture-model-csv.zip"))
        self.assertIn("architecture-model-csv/systems.csv", zipfile.ZipFile(io.BytesIO(body)).namelist())
        # Asked for nothing, the workbook, the form a person is sent.
        self.assertEqual(self.server.api_export_estate({})[2], "architecture-model.xlsx")

    def test_a_format_it_does_not_write_is_refused_with_the_ones_it_does(self) -> None:
        with self.assertRaises(self.server.ApiError) as caught:
            self.server.api_export_estate({"format": ["pdf"]})
        self.assertEqual(caught.exception.status, 400)
        self.assertEqual(caught.exception.message, "format is csv or xlsx, not 'pdf'")

    def test_a_name_becomes_a_file_name(self) -> None:
        self.assertEqual(self.server.estate_slug("Thurman Health"), "thurman-health")
        self.assertEqual(self.server.estate_slug("  Halbrook / Flow & Co. "), "halbrook-flow-co")
        self.assertEqual(self.server.estate_slug("!!!"), "estate")

    def test_the_overview_says_what_the_downloads_are_saved_as(self) -> None:
        overview = self.server.api_overview({}, {})
        self.assertEqual(overview["estateSlug"], "architecture-model")

    def test_it_is_sent_as_a_file_to_save(self) -> None:
        # An ephemeral port, so this runs beside the rest of the suite.
        httpd = self.server.ThreadingHTTPServer(("127.0.0.1", 0), self.server.Handler)
        thread = threading.Thread(target=httpd.serve_forever, daemon=True)
        thread.start()
        try:
            base = "http://127.0.0.1:%d" % httpd.server_address[1]
            with urllib.request.urlopen(base + "/api/export/estate?format=csv", timeout=120) as reply:
                self.assertEqual(reply.headers["Content-Disposition"],
                                 'attachment; filename="architecture-model-csv.zip"')
                self.assertTrue(zipfile.is_zipfile(io.BytesIO(reply.read())))
            with self.assertRaises(urllib.error.HTTPError) as caught:
                urllib.request.urlopen(base + "/api/export/estate?format=pdf", timeout=60)
            self.assertEqual(caught.exception.code, 400)
        finally:
            httpd.shutdown()
            httpd.server_close()


class TestThePage(unittest.TestCase):
    def test_the_model_page_offers_both_and_the_hosted_copy_links_the_baked_files(self) -> None:
        app = (REPO / "80_APP" / "web" / "app.js").read_text(encoding="utf-8")
        site = (REPO / "80_APP" / "tools" / "export_site.py").read_text(encoding="utf-8")
        self.assertIn("estateExport(),", app)
        for baked in ("estate.xlsx", "estate-csv.zip"):
            self.assertIn('"%s"' % baked, app)
            self.assertIn('"%s"' % baked, site)
        self.assertIn('"/api/export/estate?format=" + format', app)


if __name__ == "__main__":
    unittest.main()
