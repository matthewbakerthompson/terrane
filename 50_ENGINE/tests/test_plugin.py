"""The plugin kit under `plugins/terrane`: the files an assistant's client
reads to start `terrane mcp`. Nothing runs them here, so they are held to
the command they start and the tools they talk about."""

from __future__ import annotations

import json
import re
import unittest

from _fixture import REPO

import terrane
from terrane import agent, cli

KIT = REPO / "plugins" / "terrane"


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
        self.assertEqual(named - set(agent.TOOLS) - states, set())
        for tool in ("search_catalog", "draw_view", "propose_change"):
            self.assertIn(tool, named)

    def test_the_readme_says_how_each_client_is_set_up(self) -> None:
        readme = (KIT / "README.md").read_text(encoding="utf-8")
        for words in ('pip install "terrane[mcp]"', "Claude Code", "Cursor", "VS Code", ".cursor/mcp.json",
                      ".vscode/mcp.json", "--submit"):
            self.assertIn(words, readme)


if __name__ == "__main__":
    unittest.main()
