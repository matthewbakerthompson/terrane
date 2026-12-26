"""The MCP door: what the command refuses, and, where the SDK is
installed, that the server offers the agent's tools and no others."""

from __future__ import annotations

import asyncio
import base64
import importlib.util
import io
import json
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest import mock

from _fixture import remove_scratch, seeded_root
from test_draw_text import EXAMPLES

from terrane import agent, cli

HAS_SDK = importlib.util.find_spec("mcp") is not None

#: A name from each kind's example, which its picture has to show.
NAMED = {"cloud": "CloudFront", "er": "order_lines", "uml": "Savings", "sequence": "Warehouse",
         "process": "Warehouse", "flow": "Refuse"}


def _page_meta(server) -> dict:
    """What the server says of the diagram's page to a client: its `_meta`."""
    from terrane import mcp_panel

    listed = asyncio.run(server.list_resources())
    page = [r for r in listed if str(r.uri) == mcp_panel.URI][0]
    return dict(page.meta or {})


class TestTheCommand(unittest.TestCase):
    def setUp(self) -> None:
        self.out = Path(tempfile.mkdtemp(prefix="aac-mcp-"))
        self.addCleanup(remove_scratch, self.out, "aac-mcp-")

    def _run(self, *argv: str):
        said = io.StringIO()
        with redirect_stdout(said), redirect_stderr(said):
            code = cli.main(["--root", str(seeded_root()), "mcp", "--out", str(self.out), *argv])
        return code, said.getvalue()

    def test_a_host_beyond_this_machine_is_refused(self) -> None:
        for host in ("0.0.0.0", "192.168.1.20"):
            code, said = self._run("--host", host)
            self.assertEqual(code, 2, said)
            self.assertIn("no sign-in", said)

    def test_a_folder_that_is_not_an_estate_is_refused(self) -> None:
        said = io.StringIO()
        with redirect_stdout(said), redirect_stderr(said):
            code = cli.main(["--root", str(self.out), "mcp", "--out", str(self.out), "--stdio"])
        self.assertEqual(code, 2, said.getvalue())
        self.assertIn("10_MODEL", said.getvalue())

    def test_output_inside_the_estate_is_refused(self) -> None:
        # The tools write nothing under the estate's root, and the folder
        # their pictures go to is not to be the way round that.
        root = seeded_root()
        for flag, path in (("--out", root / "pictures"), ("--log", root / "10_MODEL" / "calls.jsonl")):
            said = io.StringIO()
            with redirect_stdout(said), redirect_stderr(said):
                argv = ["--root", str(root), "mcp", "--stdio", "--out", str(self.out)]
                argv[argv.index("--out") + 1 if flag == "--out" else len(argv):] = (
                    [str(path)] if flag == "--out" else ["--log", str(path)])
                code = cli.main(argv)
            self.assertEqual(code, 2, said.getvalue())
            self.assertIn("outside the estate", said.getvalue())
            self.assertFalse(path.exists())

    def test_without_out_the_pictures_go_to_a_folder_of_the_machines_and_never_the_estates(self) -> None:
        # An editor that starts the server is given one line to do it with,
        # and a folder to be thought of first is one more thing to get wrong.
        from terrane import mcp_server

        self.assertIsNone(cli.build_parser().parse_args(["mcp"]).out)
        root = seeded_root()
        where = mcp_server.default_out(root)
        self.assertIn(Path(tempfile.gettempdir()).resolve(), where.resolve().parents)
        self.assertNotIn(root.resolve(), [where.resolve(), *where.resolve().parents])
        self.assertEqual(where, mcp_server.default_out(root))
        self.assertNotEqual(where, mcp_server.default_out(root.parent))

    def test_an_origin_let_in_is_named_whole_and_never_every_one(self) -> None:
        # With no sign-in, every origin let in is a page that can read the
        # catalog from the person's browser: named one by one, or not at all.
        for origin in ("*", "http://localhost:8080/path", "localhost:8080", "https://*.example.com", ""):
            code, said = self._run("--allow-origin", origin)
            self.assertEqual(code, 2, (origin, said))
            self.assertIn("origin", said)
        code, said = self._run("--stdio", "--allow-origin", "http://localhost:8080")
        self.assertEqual(code, 2, said)
        self.assertIn("--stdio", said)

    @unittest.skipIf(HAS_SDK, "the SDK is installed here")
    def test_without_the_sdk_it_says_what_to_install(self) -> None:
        code, said = self._run("--stdio")
        self.assertEqual(code, 2, said)
        self.assertIn('pip install "terrane[mcp]"', said)


@unittest.skipUnless(HAS_SDK, "needs the mcp extra")
class TestTheServer(unittest.TestCase):
    def setUp(self) -> None:
        from terrane import mcp_server

        self.out = Path(tempfile.mkdtemp(prefix="aac-mcp-"))
        self.addCleanup(remove_scratch, self.out, "aac-mcp-")
        self.server = mcp_server.build(seeded_root(), self.out, log=self.out / "calls.jsonl")

    def test_it_says_which_terrane_it_is(self) -> None:
        # A client was told version "", the library's default.
        import terrane

        self.assertEqual(self.server.version, terrane.__version__)

    def test_it_offers_the_agents_tools_and_no_others(self) -> None:
        offered = asyncio.run(self.server.list_tools())
        # The tool that sends a proposal is not shown unless the server was started with it.
        self.assertEqual(sorted(tool.name for tool in offered),
                         sorted(set(agent.TOOLS) - {"submit_proposal"} | {"diagram_panel"}))
        from terrane import mcp_server

        sending = asyncio.run(mcp_server.build(seeded_root(), self.out, submit="none").list_tools())
        self.assertEqual(sorted(tool.name for tool in sending), sorted(set(agent.TOOLS) | {"diagram_panel"}))
        described = {tool.name: tool.description for tool in offered}
        self.assertEqual(described["draw_view"], agent.TOOLS["draw_view"])
        # A client is told each tool's arguments by name, and nothing of
        # where the server keeps its files.
        schema = {tool.name: tool.input_schema for tool in offered}
        self.assertEqual(sorted(schema["draw_view"]["properties"]), ["subject", "view"])
        self.assertIn("records", schema["propose_change"]["properties"])

    def test_a_drawing_comes_back_as_a_picture_the_client_can_show(self) -> None:
        # A path on the server's disk is no picture to a person in a chat.
        from terrane import mcp_server
        from terrane.draw.raster import LazyRasterizer, NoRasterizer

        try:
            LazyRasterizer().close()
        except NoRasterizer:
            self.skipTest("no browser and no resvg-py to make a PNG with")
        server = mcp_server.build(seeded_root(), self.out)
        try:
            result = asyncio.run(server.call_tool("draw_view", {"view": "application-landscape"}))
            said = json.loads(result.content[0].text)
            self.assertEqual(said["state"], "drawn")
            pictures = [part for part in result.content if part.type == "image"]
            self.assertEqual(len(pictures), 1)
            self.assertEqual(pictures[0].mime_type, "image/png")
            png = base64.b64decode(pictures[0].data)
            self.assertTrue(png.startswith(b"\x89PNG"))
            # Sized for a chat: the landscape came back 2438 pixels wide and
            # the capability map over a megabyte, more than a client shows.
            wide, high = int.from_bytes(png[16:20], "big"), int.from_bytes(png[20:24], "big")
            self.assertLessEqual(max(wide, high), mcp_server.PICTURE_EDGE + 2)
            self.assertGreater(max(wide, high), mcp_server.PICTURE_EDGE // 2)
            refused = asyncio.run(server.call_tool("draw_view", {"view": "quantum-topology"}))
            self.assertEqual([part.type for part in refused.content], ["text"])
        finally:
            server.close_pictures()
        plain = mcp_server.build(seeded_root(), self.out, pictures=False)
        result = asyncio.run(plain.call_tool("draw_view", {"view": "application-landscape"}))
        self.assertEqual([part.type for part in result.content], ["text"])

    def test_a_diagram_comes_back_with_a_link_that_opens_it_on_the_canvas(self) -> None:
        # The picture is a preview. The link is the diagram itself, open
        # for the person to go on with, on this machine's own app.
        import urllib.request

        from terrane import mcp_server

        server = mcp_server.build(seeded_root(), self.out, pictures=False)
        try:
            made = json.loads(asyncio.run(server.call_tool(
                "make_diagram", {"title": "Ledgers", "records": ["SYS-GL", "SYS-CORE-LEDGER"]})).content[0].text)
            self.assertEqual(made["state"], "drawn", made)
            self.assertRegex(made["edit"], r"^http://127\.0\.0\.1:\d+/#draw=%s$" % made["diagram"])
            base = made["edit"].split("/#")[0]
            with urllib.request.urlopen("%s/api/view?id=%s" % (base, made["diagram"]), timeout=30) as answer:
                opened = json.loads(answer.read().decode("utf-8"))
            self.assertTrue(opened["draft"])
            self.assertEqual(opened["data"]["scope"]["pin"], ["SYS-GL", "SYS-CORE-LEDGER"])
            with urllib.request.urlopen(base + "/", timeout=30) as page:
                self.assertIn(b"<html", page.read()[:2000].lower())
            # One app for the server's life: the next diagram's link is on the same port.
            again = json.loads(asyncio.run(server.call_tool(
                "change_diagram", {"diagram": made["diagram"], "sketch": [{"label": "Ledger Sync"}]})).content[0].text)
            self.assertEqual(again["edit"], made["edit"])
        finally:
            server.close_app()
        plain = mcp_server.build(seeded_root(), self.out, pictures=False, app=False)
        made = json.loads(asyncio.run(plain.call_tool(
            "make_diagram", {"title": "Ledgers", "records": ["SYS-GL"]})).content[0].text)
        self.assertNotIn("edit", made)

    def test_a_diagram_drawn_from_text_is_drawn_by_the_canvas(self) -> None:
        # The one test through the real page: a fake drawer cannot show that
        # what the canvas saves is drawn here, or read back as unchanged.
        from terrane import draw_text, mcp_server
        from terrane.draw.browser import browser_path

        if not browser_path():
            self.skipTest("no browser on this machine")
        # Sixteen test files share the cores; how fast the canvas opens is
        # not what is tested here.
        patience = mock.patch.object(draw_text, "TIMEOUT", 150.0)
        patience.start()
        self.addCleanup(patience.stop)
        server = mcp_server.build(seeded_root(), self.out)
        try:
            for kind, text in EXAMPLES.items():
                with self.subTest(kind=kind):
                    result = asyncio.run(server.call_tool(
                        "draw_diagram", {"title": "Drawn %s" % kind, "text": text, "kind": kind}))
                    said = json.loads(result.content[0].text)
                    self.assertEqual((said["state"], said.get("drawn"), said.get("kind")),
                                     ("drawn", True, kind), said)
                    self.assertRegex(said["edit"], r"/#draw=%s$" % said["diagram"])
                    self.assertEqual([part.type for part in result.content], ["text", "image"])
                    self.assertIn(NAMED[kind], Path(said["file"]).read_text(encoding="utf-8"))
                    read = json.loads(asyncio.run(server.call_tool(
                        "read_diagram", {"diagram": said["diagram"]})).content[0].text)
                    self.assertEqual((read["edited"], read["text"]), (False, text))
            changed = json.loads(asyncio.run(server.call_tool("change_diagram", {
                "diagram": said["diagram"], "text": "Open > Shipped"})).content[0].text)
            self.assertEqual((changed["state"], changed["drawn"]), ("drawn", True), changed)
            self.assertIn("Shipped", Path(changed["file"]).read_text(encoding="utf-8"))
        finally:
            server.close_app()
            server.close_pictures()
        # A server with no app draws nothing and says so.
        plain = mcp_server.build(seeded_root(), self.out, app=False)
        result = asyncio.run(plain.call_tool("draw_diagram", {"title": "Later", "text": "A > B"}))
        said = json.loads(result.content[0].text)
        self.assertEqual((said["state"], said["drawn"]), ("drawn", False), said)
        self.assertEqual([part.type for part in result.content], ["text"])

    def test_a_diagram_tool_carries_the_panel_a_client_shows_beside_it(self) -> None:
        from terrane import mcp_panel, mcp_server

        server = mcp_server.build(seeded_root(), self.out, pictures=False, app=False)
        offered = {tool.name: tool for tool in asyncio.run(server.list_tools())}
        for name in ("make_diagram", "draw_diagram", "change_diagram", "read_diagram"):
            self.assertEqual(offered[name].meta["ui"]["resourceUri"], mcp_panel.URI, name)
        self.assertNotIn("ui", offered["search_catalog"].meta or {})
        # The tool the page calls for the drawing is the page's, not the model's.
        self.assertEqual(offered["diagram_panel"].meta["ui"]["visibility"], ["app"])
        pages = asyncio.run(server.read_resource(mcp_panel.URI))
        page = pages.contents[0] if hasattr(pages, "contents") else list(pages)[0]
        text = getattr(page, "text", None) or getattr(page, "content", "")
        self.assertIn("ui/initialize", text)
        self.assertEqual(getattr(page, "mime_type", "text/html;profile=mcp-app"), "text/html;profile=mcp-app")
        # One page, with nothing fetched from anywhere: a client gives it no network.
        self.assertNotRegex(text, r"(src|href)=[\"']https?://")
        made = json.loads(asyncio.run(server.call_tool(
            "make_diagram", {"title": "Ledgers", "records": ["SYS-GL"]})).content[0].text)
        panel = json.loads(asyncio.run(server.call_tool(
            "diagram_panel", {"diagram": made["diagram"]})).content[0].text)
        self.assertIn('data-id="SYS-GL"', panel["svg"])
        # With the app beside it, the page may frame the canvas itself, and
        # says to the client which address that is; with none, it frames nothing.
        self.assertNotIn("frameDomains", json.dumps(_page_meta(server)))
        with_app = mcp_server.build(seeded_root(), self.out, pictures=False)
        try:
            made = json.loads(asyncio.run(with_app.call_tool(
                "make_diagram", {"title": "Ledgers", "records": ["SYS-GL"]})).content[0].text)
            origin = made["edit"].split("/#")[0]
            self.assertEqual(_page_meta(with_app)["ui"]["csp"]["frameDomains"], [origin])
        finally:
            with_app.close_app()
        self.assertIn("embed=1", text)                 # the canvas, asked for without its surroundings
        self.assertIn("simpler view", text)            # and what is said where it cannot be shown
        plain = mcp_server.build(seeded_root(), self.out, pictures=False, app=False, panel=False)
        offered = {tool.name: tool for tool in asyncio.run(plain.list_tools())}
        self.assertNotIn("diagram_panel", offered)
        self.assertNotIn("ui", offered["make_diagram"].meta or {})

    def test_a_host_in_a_browser_is_let_in_from_the_origins_named_and_no_others(self) -> None:
        # The MCP project's reference host connects from its page, and was
        # refused by the browser until the server said its origin might.
        from starlette.testclient import TestClient

        from terrane import mcp_server

        server = mcp_server.build(seeded_root(), self.out, pictures=False, app=False)
        app = mcp_server.http_app(server, ["http://localhost:8080"])
        ask = {"Access-Control-Request-Method": "POST", "Access-Control-Request-Headers": "content-type,mcp-session-id"}
        # Asked at this machine's own address: the server's guard turns any other host away.
        with TestClient(app, base_url="http://127.0.0.1:8765") as client:
            let_in = client.options("/mcp", headers=dict(ask, Origin="http://localhost:8080"))
            self.assertEqual(let_in.headers.get("access-control-allow-origin"), "http://localhost:8080")
            kept_out = client.options("/mcp", headers=dict(ask, Origin="https://elsewhere.example"))
            self.assertIsNone(kept_out.headers.get("access-control-allow-origin"))
            # And a call from the origin let in is answered, its session's id where the page can read it.
            hello = client.post("/mcp", headers={"Origin": "http://localhost:8080",
                                                 "Accept": "application/json, text/event-stream"},
                                json={"jsonrpc": "2.0", "id": 1, "method": "initialize",
                                      "params": {"protocolVersion": "2025-06-18", "capabilities": {},
                                                 "clientInfo": {"name": "t", "version": "0"}}})
            self.assertEqual(hello.status_code, 200, hello.text[:300])
            self.assertEqual(hello.headers.get("access-control-allow-origin"), "http://localhost:8080")
            self.assertIn("mcp-session-id", (hello.headers.get("access-control-expose-headers") or "").lower())
        with self.assertRaises(ValueError):
            mcp_server.http_app(server, ["*"])

    def test_the_tool_that_sends_is_the_agents_too(self) -> None:
        from terrane import mcp_server

        server = mcp_server.build(seeded_root(), self.out, submit="none")
        result = asyncio.run(server.call_tool("submit_proposal", {"proposal": "P-0000000000"}))
        said = json.loads(result.content[0].text)
        self.assertEqual(said["state"], "refused")
        self.assertIn("P-0000000000", said["said"])

    def test_a_client_that_starts_the_server_itself_is_answered_over_stdio(self) -> None:
        # How an editor's assistant reaches it: the command, started by the
        # client, speaking over standard input and output.
        import mcp

        async def ask():
            started = mcp.StdioServerParameters(
                command=sys.executable,
                args=["-m", "terrane", "--root", str(seeded_root()), "mcp", "--stdio", "--out", str(self.out),
                      "--no-pictures"],
                cwd=str(Path(cli.__file__).resolve().parents[1]))
            async with mcp.Client(started) as client:
                tools = sorted(tool.name for tool in (await client.list_tools()).tools)
                found = await client.call_tool("search_catalog", {"query": "card servicing", "limit": 1})
                return tools, json.loads(found.content[0].text)

        tools, found = asyncio.run(ask())
        # The page's own tool is listed to a client, which keeps it from the model.
        self.assertEqual(tools, sorted(set(agent.TOOLS) - {"submit_proposal"} | {"diagram_panel"}))
        self.assertEqual(found["hits"][0]["id"], "PRD-CARD-SERVICING")

    def test_a_call_through_the_server_is_the_agents_and_is_logged(self) -> None:
        asyncio.run(self.server.call_tool("search_catalog", {"query": "card servicing"}))
        logged = (self.out / "calls.jsonl").read_text(encoding="utf-8")
        self.assertIn("PRD-CARD-SERVICING", logged)


if __name__ == "__main__":
    unittest.main()
