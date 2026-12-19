"""Every string the engine writes into a YAML file reads back as itself.

A system named "Ledger #2" was written plain and read back as "Ledger": a
space before `#` starts a comment. "API:" was written plain and its file
then failed to parse. The writers decide plain or quoted by one rule
(`yamlish.must_quote`), and this holds that rule to both readers, the
bundled one and PyYAML, for a table of awkward strings, through every
writer that turns a value into YAML text.
"""

from __future__ import annotations

import sys
import unittest
from pathlib import Path
from typing import Any, Callable, List

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from terrane import estate, importer, records, scaffold, sketch, sources, yamlish  # noqa: E402

try:
    import yaml as pyyaml
except ImportError:  # pragma: no cover
    pyyaml = None

if pyyaml is not None:
    from terrane.loader import _ModelLoader  # noqa: E402

# The strings, each one a way a value has been, or could be, misread.
AWKWARD = [
    # A comment starts at a space or a tab before `#`.
    "Ledger #2", "a #b", "x\t#y", "# leading", "Fast #1 path", "C#", "a#b",
    # A colon at the end, or before a space, opens a mapping.
    "API:", "a:", "key: value", "http://example.test/x", "a:b", "a :b",
    # Indicators that mean something at the start of a plain scalar.
    "- leading", "? leading", ": leading", "@at", "`tick", "%percent",
    "&anchor", "*alias", "!tag", "|pipe", ">fold", "[bracket", "{brace",
    "]x", "}x", ",comma", "-", "---", "...", "-5", "-foo", "?", ":",
    # Flow indicators inside the text, which matter only inside a [list].
    "a, b", "a,b", "x[1]", "plain [text] here", "a{b}", "a]b", "a{b", "x@{y}",
    'a", b', "?x", ":x", "a?b",
    # Quotes and backslashes.
    "'single'", "it's", '"double"', 'say "hi"', "a\\b", "a\\nb", "C:\\temp\\new",
    'ends with backslash\\', '\\"', "a\\\"b",
    # Whitespace at the edges, and nothing at all.
    " leading space", "trailing space ", "  both  ", "", " ",
    # Words both readers turn into a boolean or a null, in several cases.
    "yes", "Yes", "YES", "no", "No", "NO", "true", "True", "TRUE", "false",
    "False", "null", "Null", "NULL", "~", "on", "On", "ON", "off", "Off",
    "OFF", "y", "n", "yEs",
    # Numbers in the forms one reader or the other takes as a number.
    "123", "007", "017", "1.5", "1e3", "1E3", "1e+3", "0x1F", "0o17", "0b101",
    "1_000", "1_000.5", ".5", "5.", "+1", "-1", "+1.5", "12:30", "1:20:30",
    "inf", "Infinity", "-inf", ".inf", ".Inf", "-.inf", "nan", "NaN", ".nan",
    "1.2.3", "12-34", "3D Print Service", "2.0 platform", "v1.5",
    # Merge and value keys mean something to PyYAML.
    "<<", "=",
    # Dates: the engine keeps them as text (see the test below).
    "2026-12-14", "2026-12-14 10:30:00", "2026-12-14T10:30:00Z",
    # Text a person writes.
    "Payments (EU)", "Café Zürich", "naïve façade", "\U0001F680 Launch",
    "日本語", "Ledger 2", "Lending: Ops", "50%", "R&D", "a & b",
    # Breaks and other characters no plain scalar may carry.
    "line one\nline two", "trailing newline\n", "\nleading newline",
    "two\n\nparagraphs", "carriage\r\nreturn", "tab\tinside", "\ttab first",
    "bell\x07", "nul\x00", "del\x7f", "next\x85line", "line\u2028separator",
    "para\u2029separator", "  indented\nfirst line", "blank\n   \nline",
    # A long line, which no reader may fold.
    " ".join(["word%d" % i for i in range(60)]),
]


def _date_like(text: str) -> bool:
    """Whether PyYAML's own `safe_load` would read `text` plain as a date."""
    for tag, regexp in pyyaml.SafeLoader.yaml_implicit_resolvers.get(text[:1], []):
        if tag == "tag:yaml.org,2002:timestamp" and regexp.match(text):
            return True
    return False


def _flat(text: str) -> str:
    """What `records.field_lines` keeps of a string: its words, one space apart."""
    return " ".join(text.split())


def _writers() -> List[tuple]:
    """(name, write, read back the value from the parsed document, expect)."""
    def same(text: str) -> Any:
        return text

    return [
        # The record's key, written by `_yaml_scalar` itself, as it is.
        ("record key", lambda s: records.record_lines("systems", s, {}),
         lambda d: d["system_id"], same),
        # A field, whitespace folded to single spaces as the form sends it.
        ("record field", lambda s: records.record_lines("systems", "SYS-X", {"name": s}),
         lambda d: d.get("name"), lambda s: _flat(s) if s != "" else None),
        # A list field, written in flow style.
        ("record list item", lambda s: records.record_lines("systems", "SYS-X", {"tags": [s]}),
         lambda d: d.get("tags"), lambda s: [s.strip()] if s.strip() else None),
        # The relation and archetype writers that call `_yaml_scalar` directly.
        ("scalar in a sequence", lambda s: ["- system_id: %s" % importer._yaml_scalar(s)],
         lambda d: d[0]["system_id"], same),
        # The app's items of a list in an instance file's `extra:`.
        ("scalar in a flow list", lambda s: ["k: [%s]" % importer._yaml_scalar(s, flow=True)],
         lambda d: d["k"], lambda s: [s]),
        # `terrane new`, and a source's mapping file.
        ("scaffold", lambda s: ["k: %s" % scaffold._yaml_value(s)], lambda d: d["k"], same),
        ("source mapping", lambda s: ["k: %s" % sources._q(s)], lambda d: d["k"], same),
        # Views, sketches, positions and corrections. A value with a line
        # break goes out as a `|-` block where that carries it, its trailing
        # breaks dropped, as they always were.
        ("dump value", lambda s: sketch.dump_yaml({"k": s}), lambda d: d["k"],
         lambda s: s.rstrip("\n") if sketch._literal(s) and "\n" in s else s),
        ("dump flow item", lambda s: sketch.dump_yaml({"k": [s]}), lambda d: d["k"], lambda s: [s]),
        ("dump block item", lambda s: sketch.dump_yaml({"k": [s, {"a": 1}]}),
         lambda d: d["k"][0], same),
        ("dump key", lambda s: sketch.dump_yaml({s: 1}), lambda d: list(d), lambda s: [s]),
        # An estate's settings.
        ("estate setting", lambda s: ["name: %s" % estate._quoted(s)], lambda d: d["name"], same),
    ]


class TestEveryStringReadsBackAsItself(unittest.TestCase):
    def _check(self, read: Callable[[str], Any], reader: str, skip_dates: bool = False) -> None:
        for name, write, pick, expect in _writers():
            for value in AWKWARD:
                if skip_dates and _date_like(value):
                    continue
                with self.subTest(writer=name, value=value, reader=reader):
                    wanted = expect(value)
                    text = "\n".join(write(value)) + "\n"
                    try:
                        got = pick(read(text))
                    except Exception as error:  # noqa: BLE001 - the failure is the finding
                        self.fail("%s wrote %r, which %s refuses: %s" % (name, text, reader, error))
                    self.assertEqual(got, wanted, "%s wrote %r" % (name, text))

    def test_the_bundled_reader(self) -> None:
        self._check(yamlish.loads, "the bundled reader")

    @unittest.skipIf(pyyaml is None, "PyYAML is not installed")
    def test_the_engine_s_pyyaml_reader(self) -> None:
        # What loads the model when PyYAML is there: its safe loader without
        # the timestamp resolver, so a date stays text.
        self._check(lambda text: pyyaml.load(text, Loader=_ModelLoader), "PyYAML (the engine's loader)")

    @unittest.skipIf(pyyaml is None, "PyYAML is not installed")
    def test_pyyaml_safe_load(self) -> None:
        # Plain `safe_load` as well, dates aside: the committed model writes
        # `last_reviewed: 2026-08-24` plain and the engine reads it as text on
        # purpose, so the writer keeps writing a date plain, as every file of
        # the model already holds one.
        self._check(pyyaml.safe_load, "PyYAML safe_load", skip_dates=True)


class TestWhatIsWrittenPlainStaysPlain(unittest.TestCase):
    """The rule quotes what must be quoted and nothing more, so a record
    rewritten by the app keeps the lines it had."""

    def test_ordinary_values(self) -> None:
        for value in ("Ledger 2", "Payments (EU)", "Café Zürich", "http://example.test/x",
                      "a:b", "C#", "a#b", "2026-12-14", "1.2.3", "3D Print Service",
                      "x[1]", "plain [text] here", "it's", 'say "hi"', "a\\b", "50%"):
            with self.subTest(value=value):
                self.assertEqual(importer._yaml_scalar(value), value)

    def test_list_items(self) -> None:
        self.assertEqual(records.field_lines("tags", ["pci", "payments", "tier-1"]),
                         ["tags: [pci, payments, tier-1]"])


class TestAListOfSeveral(unittest.TestCase):
    def test_two_items_each_with_an_apostrophe_stay_two(self) -> None:
        # Plain, the bundled reader took the first apostrophe for an opening
        # quote and the second for its close: one item, "it's, b's".
        text = "\n".join(records.field_lines("tags", ["it's", "b's", 'say "hi", then'])) + "\n"
        self.assertEqual(yamlish.loads(text)["tags"], ["it's", "b's", 'say "hi", then'])
        if pyyaml is not None:
            self.assertEqual(pyyaml.safe_load(text)["tags"], ["it's", "b's", 'say "hi", then'])


class TestTheReadersEscapes(unittest.TestCase):
    def test_an_escape_is_read_as_pyyaml_reads_it(self) -> None:
        text = 'k: "C:\\\\new \\u00e9 \\x41 \\U0001F680 \\t"\n'
        self.assertEqual(yamlish.loads(text), {"k": "C:\\new \u00e9 A \U0001F680 \t"})
        if pyyaml is not None:
            self.assertEqual(pyyaml.safe_load(text), yamlish.loads(text))

    def test_an_escape_pyyaml_does_not_know_is_refused(self) -> None:
        with self.assertRaises(yamlish.YamlishError):
            yamlish.loads('k: "\\d+"\n')
        if pyyaml is not None:
            with self.assertRaises(pyyaml.YAMLError):
                pyyaml.safe_load('k: "\\d+"\n')


if __name__ == "__main__":
    unittest.main()
