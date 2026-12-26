"""The readers refuse an archive or a document that asks for too much."""

import io
import re
import sys
import unittest
import zipfile
import zlib
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent))

from terrane import limits, loader  # noqa: E402


def _zip(members: dict) -> bytes:
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as archive:
        for name, body in members.items():
            archive.writestr(name, body)
    return buffer.getvalue()


class TestLimits(unittest.TestCase):
    def test_too_many_members(self):
        data = _zip({"m%d.xml" % i: b"<a/>" for i in range(limits.MAX_MEMBERS + 1)})
        with self.assertRaises(limits.TooLarge):
            limits.open_archive(data)

    def test_a_member_larger_than_it_declares_stops_at_the_limit(self):
        with mock.patch.object(limits, "MAX_MEMBER_BYTES", 1024):
            archive = limits.open_archive(_zip({"big.xml": b"0" * 4096}))
            with self.assertRaises(limits.TooLarge):
                limits.read_member(archive, "big.xml")

    def test_declared_total_past_the_limit(self):
        with mock.patch.object(limits, "MAX_UNPACKED_BYTES", 1024):
            with self.assertRaises(limits.TooLarge):
                limits.open_archive(_zip({"a.xml": b"0" * 800, "b.xml": b"0" * 800}))

    def test_an_entity_declaration_is_refused(self):
        bomb = '<!DOCTYPE a [<!ENTITY x "xxxx">]><a>&x;</a>'
        with self.assertRaises(ValueError):
            limits.parse_xml(bomb)

    def test_an_ordinary_document_parses(self):
        self.assertEqual(limits.parse_xml("<a><b/></a>").tag, "a")


    def test_an_entity_declaration_is_refused_in_any_encoding(self):
        bomb = '<!DOCTYPE a [<!ENTITY x "xxxx">]><a>&x;</a>'
        for encoding in ("utf-16", "utf-16-le", "utf-16-be", "utf-32", "utf-8-sig"):
            with self.subTest(encoding=encoding):
                with self.assertRaises(ValueError):
                    limits.parse_xml(bomb.encode(encoding))

    def test_an_ordinary_utf16_document_parses(self):
        self.assertEqual(limits.parse_xml("<a><b/></a>".encode("utf-16")).tag, "a")

    def test_inflate_stops_at_the_limit(self):
        packed = zlib.compress(b"0" * 4096)
        with mock.patch.object(limits, "MAX_MEMBER_BYTES", 1024):
            with self.assertRaises(limits.TooLarge):
                limits.inflate(packed, 15)

    def test_inflate_round_trips_a_small_payload(self):
        raw = zlib.compressobj(wbits=-15)
        packed = raw.compress(b"<a/>") + raw.flush()
        self.assertEqual(limits.inflate(packed, -15), b"<a/>")

    def _packed(self) -> bytes:
        raw = zlib.compressobj(wbits=-15)
        return raw.compress(b"<a>" + b"b" * 500 + b"</a>") + raw.flush()

    def test_inflate_refuses_a_stream_cut_short_as_zlib_decompress_did(self):
        packed = self._packed()
        cut = packed[:len(packed) // 2]
        with self.assertRaises(zlib.error):
            zlib.decompress(cut, -15)
        with self.assertRaises(zlib.error):
            limits.inflate(cut, -15)

    def test_inflate_ignores_bytes_after_the_end_as_zlib_decompress_did(self):
        packed = self._packed() + b"garbage!"
        self.assertEqual(limits.inflate(packed, -15), zlib.decompress(packed, -15))

    def test_the_limits_are_what_an_inventory_needs(self):
        # 256 MB a member let a 1 MB upload take several GB: the trees and
        # rows built from a sheet are about nineteen times its bytes.
        self.assertEqual(limits.MAX_MEMBER_BYTES, 64 * 1024 * 1024)
        self.assertEqual(limits.MAX_UNPACKED_BYTES, 128 * 1024 * 1024)

    def test_the_bytes_read_count_against_the_total(self):
        # A workbook whose many sheets all name one member read it whole
        # each time: the headers' sum was within the total, the reads not.
        archive = limits.open_archive(_zip({"sheet.xml": b"0" * 800, "other.xml": b"<a/>"}))
        with mock.patch.object(limits, "MAX_UNPACKED_BYTES", 1500):
            self.assertEqual(len(limits.read_member(archive, "sheet.xml")), 800)
            self.assertEqual(limits.read_member(archive, "other.xml"), b"<a/>")
            with self.assertRaises(limits.TooLarge):
                limits.read_member(archive, "sheet.xml")

    def test_each_archive_keeps_its_own_total(self):
        data = _zip({"sheet.xml": b"0" * 800})
        with mock.patch.object(limits, "MAX_UNPACKED_BYTES", 1000):
            for _ in range(3):
                limits.read_member(limits.open_archive(data), "sheet.xml")


def nested_aliases(levels: int = 8) -> str:
    """A record whose description is ten to the `levels` copies of `a`,
    written in a few hundred bytes: the security review's document."""
    lines = ["system_id: SYS-ALIASES", "l0: &l0 [a,a,a,a,a,a,a,a,a,a]"]
    lines += ["l%d: &l%d [%s]" % (i, i, ",".join(["*l%d" % (i - 1)] * 10)) for i in range(1, levels + 1)]
    lines.append("description: *l%d" % levels)
    return "\n".join(lines) + "\n"


class TestNoAnchorsOrAliases(unittest.TestCase):
    """A model file's aliases expand when the record is walked: a 742-byte
    record saved through the app answered 110 MB from the records table."""

    def setUp(self) -> None:
        import tempfile

        from _fixture import remove_scratch

        self.folder = Path(tempfile.mkdtemp(prefix="aac-test-alias-"))
        self.addCleanup(remove_scratch, self.folder, "aac-test-alias-")

    def _file(self, text: str) -> Path:
        path = self.folder / "aliases.yaml"
        path.write_text(text, encoding="utf-8")
        return path

    @unittest.skipIf(loader._pyyaml is None, "PyYAML is not installed")
    def test_pyyaml_refuses_nested_aliases_at_once(self) -> None:
        # Refused before anything is built: PyYAML's load is never called, so
        # no tree of shared lists exists to be walked. A wall-clock limit
        # would say the same and could fail under a loaded suite.
        path = self._file(nested_aliases())
        with mock.patch.object(loader._pyyaml, "load", side_effect=AssertionError("built")) as load:
            with self.assertRaises(loader.ModelFileError) as caught:
                loader.read_data_file(path)
            self.assertEqual(caught.exception.message, "anchors and aliases are not read")
            with self.assertRaises(loader.ModelFileError) as caught:
                loader.parse_data_text(nested_aliases(), "aliases.yaml")
            self.assertEqual(caught.exception.message, "anchors and aliases are not read")
        load.assert_not_called()

    @unittest.skipIf(loader._pyyaml is None, "PyYAML is not installed")
    def test_an_anchor_alone_is_refused_too(self) -> None:
        with self.assertRaises(loader.ModelFileError):
            loader.read_data_file(self._file("a: &x 1\nb: 2\n"))

    def test_the_bundled_reader_reads_them_as_text(self) -> None:
        with mock.patch.object(loader, "_pyyaml", None):
            data = loader.read_data_file(self._file(nested_aliases()))
        self.assertEqual(data["description"], "*l8")

    def test_an_ampersand_or_asterisk_in_a_value_still_reads(self) -> None:
        data = loader.read_data_file(self._file("name: R&D *core* systems\nnote: \"*\"\n"))
        self.assertEqual(data, {"name": "R&D *core* systems", "note": "*"})


class TestTheReadersUseThem(unittest.TestCase):
    def test_no_reader_opens_or_parses_on_its_own(self):
        folder = Path(__file__).resolve().parents[1] / "terrane"
        for name in ("visio_import", "excel_import", "drawio_import", "archimate_import"):
            source = (folder / (name + ".py")).read_text(encoding="utf-8")
            for banned in ("zipfile.ZipFile(io.BytesIO", "ElementTree.fromstring(", "archive.read(", "zlib.decompress("):
                self.assertNotIn(banned, source, "%s still holds %s" % (name, banned))

    def test_no_other_module_unpacks_or_parses_a_file(self):
        """The four above were named by hand, so a reader added later was in
        no list. Every module is read; one that parses says here why."""
        #: `draw/iconpath.py` parses the shipped icons' own markup, wrapped in
        #: an element, where a document type declaration is a parse error.
        #: `team.py` unpacks what `git archive` has just written of a commit
        #: already checked out beside it, so no one's file is read, and an
        #: upload's limits would refuse Propose on a large estate.
        own = {"limits.py", "draw/iconpath.py", "team.py"}
        opens = re.compile(r"\.fromstring\(|\.iterparse\(|ElementTree\.parse\(|ET\.parse\(|zlib\.decompress\(|"
                           r"\.decompressobj\(|ZipFile\((?![^)]*[\"']w[\"'])")
        folder = Path(__file__).resolve().parents[1] / "terrane"
        found = [path.relative_to(folder).as_posix() for path in sorted(folder.rglob("*.py"))
                 if opens.search(path.read_text(encoding="utf-8"))]
        self.assertEqual(set(found) - own, set(), "read the file through terrane.limits")


if __name__ == "__main__":
    unittest.main()
