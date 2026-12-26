"""The plugin kit under `plugins/terrane`: the files an assistant's client
reads to start `terrane mcp`. Nothing runs them here, so they are held to
the command they start and the tools they talk about."""

from __future__ import annotations

import json
import re
import unittest

from _fixture import REPO

import terrane
from terrane import agent, cli, diagram_kinds, query

KIT = REPO / "plugins" / "terrane"
SKILL = KIT / "skills" / "architecture-diagrams" / "SKILL.md"
CANVAS = REPO / "80_APP" / "web" / "canvas" / "canvas.js"

#: Each form the canvas's help gives, as the help writes it, and what finds it
#: used in one of the examples, which the canvas is made to draw
#: (test_draw_text).
FORMS = (
    ("A name is a box", r"(?m)^ +Load Balancer$"),
    ("A > B: words", r"(?m) > [^:\n]+: \w"),
    ("A - B", r"(?m)^[\w ]+ - [\w ]+: \w"),
    ("A --> B", r"(?m)^\w[\w ]* --> "),
    ("A <> B", r"Orders <> Cache"),
    ("A > B > C", r"(?m)^[^\n:]+ > [^\n:]+ > "),
    ("A > B, C", r" > \w+, \w+"),
    ("Name { A, B }", r"Finance \{|\{\n +[^\n{]+, "),
    ("[icon: aws-lambda", r"\[icon: aws-lambda\]"),
    ("shape: diamond", r"shape: diamond"),
    ("color: red", r"color: red"),
    ("direction down", r"(?m)^direction down$"),
    ("users { id string pk, name string }", r"(?m)^\w+ \{ id \w+ pk, "),
    ("orders.user_id > users.id", r"(?m)^\w+\.\w+ > \w+\.\w+$"),
    ("Client > Server: request", r"(?m)^Web app > Orders API: "),
    ("activate Server", r"(?m)^activate "),
    ("loop [label: until done] {", r"(?m)^loop \[label: [^\]]+\] \{$"),
    ("Approve [type: activity]", r"\[type: activity\]"),
    ("Paid? [type: gateway]", r"\[type: gateway\]"),
    ("Done [type: event]", r"\[type: event\]"),
    ("classDiagram", r"(?m)^classDiagram$"),
    ("-UUID accountId", r"(?m)^ +-UUID \w+$"),
    ("-accountId: UUID", r"(?m)^ +-\w+: \w+$"),
    ("+close(reason: Text) void", r"\+close\(reason: Text\) void"),
    ("$", r"\)\$ "),
    ("*", r"\)\* "),
    ("~ package", r"(?m)^ +~\w"),
    ("# protected", r"(?m)^ +#\w"),
    ("<<interface>>", r"<<interface>>"),
    ("<<abstract>>", r"(?m)^ +<<abstract>>$"),
    ("<<enumeration>>", r"(?m)^ +<<enumeration>>$"),
    ("<<interface>> Owner", r"(?m)^<<interface>> Owner$"),
    ("<|--", r" <\|-- "),
    ("<|..", r" <\|\.\. "),
    ("*--", r" \*-- "),
    ("o--", r"(?m)^\w+ \"1\" o-- \"0\.\.\*\" \w+"),
    ("A --> B", r'"0\.\.\*" Account'),
    ("A -- B", r"(?m)^Customer \"1\" -- "),
    ("..>", r" \.\.> "),
    ('Account "1" *-- "0..*" Transaction : holds', r'Account "1" \*-- "0\.\.\*" Transaction : holds'),
)


def _json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def _servers():
    """Each client's file, the key its servers sit under, and the server."""
    return [(name, _json(KIT / name)[key]["terrane"])
            for name, key in ((".mcp.json", "mcpServers"), ("cursor/mcp.json", "mcpServers"),
                              ("vscode/mcp.json", "servers"))]


class TestThePluginKit(unittest.TestCase):
    def test_every_client_starts_a_command_the_parser_takes(self) -> None:
        for name, server in _servers():
            self.assertEqual(server["command"], "terrane", name)
            # Whatever a client puts in a placeholder's place is a folder.
            args = [re.sub(r"\$\{[^}]+\}", "an-estate", a) for a in server["args"]]
            parsed = cli.build_parser().parse_args(args)
            self.assertIs(parsed.func, cli.cmd_mcp, name)
            self.assertTrue(parsed.stdio, name)       # a client that starts the server speaks stdio
            self.assertEqual(parsed.root, "an-estate", name)
            self.assertIsNone(parsed.submit, name)    # sending is the owner's to turn on, never the kit's

    def test_the_claude_plugin_asks_for_the_estate_it_names(self) -> None:
        manifest = _json(KIT / ".claude-plugin" / "plugin.json")
        self.assertEqual(manifest["name"], "terrane")
        self.assertEqual(manifest["version"], terrane.__version__)
        asked = set(manifest["userConfig"])
        used = set(re.findall(r"\$\{user_config\.(\w+)\}", (KIT / ".mcp.json").read_text(encoding="utf-8")))
        self.assertEqual(asked, used)
        market = _json(REPO / ".claude-plugin" / "marketplace.json")
        entry = market["plugins"][0]
        self.assertEqual(entry["name"], manifest["name"])
        self.assertTrue((REPO / entry["source"]).resolve() == KIT.resolve())

    def test_the_plugin_has_the_icon_a_listing_asks_for(self) -> None:
        # Claude Code's validator asks for a square PNG, 512 to 2048 on a side.
        png = (KIT / ".claude-plugin" / "icon.png").read_bytes()
        self.assertEqual(png[1:4], b"PNG")
        wide, high = int.from_bytes(png[16:20], "big"), int.from_bytes(png[20:24], "big")
        self.assertEqual(wide, high)
        self.assertTrue(512 <= wide <= 2048)

    def test_the_skill_names_only_tools_there_are(self) -> None:
        skill = (KIT / "skills" / "architecture-diagrams" / "SKILL.md").read_text(encoding="utf-8")
        self.assertTrue(skill.startswith("---\n"))
        self.assertIn("description:", skill.split("---")[1])
        named = set(re.findall(r"`([a-z]+_[a-z_]+)`", skill))
        self.assertTrue(named)
        # A tool's name, or a state a result comes back with; nothing else in code type.
        states = {"needs_decision", "nothing_new", "not_submitted", "already_submitted"}
        # And the one argument a person's answer is needed for.
        states.add("replace_edited")
        self.assertEqual(named - set(agent.TOOLS) - states, set())
        for tool in ("search_catalog", "draw_view", "propose_change"):
            self.assertIn(tool, named)

    def test_the_skill_holds_what_the_engine_says_of_each_kind(self) -> None:
        text = SKILL.read_text(encoding="utf-8")
        held = text.split("<!-- kinds:start -->")[1].split("<!-- kinds:end -->")[0]
        self.assertEqual(held.strip(), diagram_kinds.skill_section().strip(),
                         "run `python -m terrane.diagram_kinds` from 50_ENGINE and paste what it prints between "
                         "the skill's kinds:start and kinds:end markers")

    def test_the_kinds_are_the_canvas_s_and_each_is_taught_in_ten_lines(self) -> None:
        self.assertEqual(list(diagram_kinds.KINDS), [k for k in query.VIEW_DRAWINGS if k != "estate"])
        for name, kind in diagram_kinds.KINDS.items():
            with self.subTest(kind=name):
                self.assertEqual(kind.name, name)
                self.assertLessEqual(len(kind.how.split("\n")), 10)
                self.assertIn("(%s): %s" % (name, kind.short), agent.TOOLS["draw_diagram"])

    def test_every_line_of_help_the_canvas_gives_is_taught(self) -> None:
        canvas = CANVAS.read_text(encoding="utf-8")
        lines = []
        for name in ("TEXT_HOW", "UML_HOW"):
            block = re.search(r"var %s = (.*?);\n" % name, canvas, re.S).group(1)
            said = "".join(json.loads('"%s"' % part) for part in re.findall(r'"((?:[^"\\]|\\.)*)"', block))
            lines += said.split("\n")
        hows = "\n".join(k.how for k in diagram_kinds.KINDS.values())
        examples = "\n".join(k.example for k in diagram_kinds.KINDS.values())
        for form, used in FORMS:
            with self.subTest(form=form):
                self.assertTrue(any(form in line for line in lines), "the canvas's help no longer gives it")
                # A sign alone is in any prose, so it is looked for in code.
                self.assertIn("`%s`" % form if len(form) == 1 else form, hows)
                self.assertRegex(examples, used)
        # A line added to the help is one more to teach.
        for line in lines:
            with self.subTest(line=line):
                self.assertTrue(any(form in line for form, _ in FORMS))

    def test_the_server_s_own_words_allow_for_a_drawing_that_is_not_the_catalog_s(self) -> None:
        # Read as text: the module imports the `mcp` library only when served,
        # and this holds without it.
        from terrane.mcp_server import INSTRUCTIONS

        self.assertIn("draw_diagram", INSTRUCTIONS)
        self.assertNotIn("draw only what is recorded", INSTRUCTIONS)

    def test_the_readme_says_how_each_client_is_set_up(self) -> None:
        readme = (KIT / "README.md").read_text(encoding="utf-8")
        for words in ('pip install "terrane[mcp]"', "Claude Code", "Cursor", "VS Code", ".cursor/mcp.json",
                      ".vscode/mcp.json", "--submit"):
            self.assertIn(words, readme)


if __name__ == "__main__":
    unittest.main()
