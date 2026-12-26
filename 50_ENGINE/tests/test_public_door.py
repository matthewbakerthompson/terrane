"""`terrane mcp` at an address of an organization's own: who is let in, what
they can change there, and the kit around it (the Azure DevOps request, the
estate's clone, the agent package).

The tokens here are signed with a key the test made, so the check is the
real one but for whose keys it reads.
"""

from __future__ import annotations

import base64
import http.client
import importlib.util
import io
import json
import subprocess
import sys
import tempfile
import threading
import time
import unittest
import zipfile
from contextlib import redirect_stderr, redirect_stdout
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent))

from _fixture import REPO, remove_scratch, seeded_root, teardown_shared  # noqa: E402

from terrane import azure_devops, cli, copilot  # noqa: E402
from terrane.public_door import Clone, Public, checked_url  # noqa: E402
from terrane.submit import SubmitError  # noqa: E402

HAS_SDK = importlib.util.find_spec("mcp") is not None
PREFIX = "aac-door-"
TENANT = "11111111-2222-3333-4444-555555555555"
URL = "https://terrane.example.com"
AUDIENCE = "api://terrane"
HEADER = "X-MS-CLIENT-PRINCIPAL-NAME"


def tearDownModule():  # noqa: N802
    teardown_shared()


def _scratch(case) -> Path:
    folder = Path(tempfile.mkdtemp(prefix=PREFIX))
    case.addCleanup(remove_scratch, folder, PREFIX)
    return folder


def _tokens(**given):
    from cryptography.hazmat.primitives.asymmetric import rsa
    from terrane.entra import EntraTokens

    key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    asked = []

    def keys(tenant):
        asked.append(tenant)
        return {"k1": key.public_key()}

    return EntraTokens(TENANT, [AUDIENCE, "client-id"], "access_as_user", keys=given.get("keys") or keys), key, asked


def _signed(key, kid="k1", algorithm="RS256", **claims):
    import jwt

    now = int(time.time())
    said = {"iss": "https://login.microsoftonline.com/%s/v2.0" % TENANT, "aud": AUDIENCE, "tid": TENANT, "exp": now + 600,
            "nbf": now - 5, "scp": "access_as_user", "oid": "o-ann", "name": "Ann Lee",
            "preferred_username": "ann@example.com"}
    said.update(claims)
    return jwt.encode({k: v for k, v in said.items() if v is not None}, key, algorithm=algorithm, headers={"kid": kid})


@unittest.skipUnless(HAS_SDK, "needs the mcp extra")
class TestATokenLetsInOnePerson(unittest.TestCase):
    def test_a_good_one_of_either_version(self):
        from terrane.entra import person

        tokens, key, asked = _tokens()
        claims = tokens.read(_signed(key))
        self.assertEqual(person(claims), "Ann Lee (ann@example.com)")
        self.assertIsNotNone(tokens.read(_signed(key, iss="https://sts.windows.net/%s/" % TENANT, aud="client-id")))
        self.assertEqual(asked, [TENANT])       # the keys are read once

    def test_every_other_one_is_refused(self):
        from cryptography.hazmat.primitives.asymmetric import rsa

        tokens, key, _asked = _tokens()
        other = rsa.generate_private_key(public_exponent=65537, key_size=2048)
        elsewhere = "99999999-2222-3333-4444-555555555555"
        for why, token in {
            "another server's": _signed(key, aud="api://other"),
            "expired": _signed(key, exp=int(time.time()) - 600),
            "never expires": _signed(key, exp=None),
            "a different directory's": _signed(key, iss="https://login.microsoftonline.com/%s/v2.0" % elsewhere, tid=elsewhere),
            "a different directory's under our issuer": _signed(key, tid=elsewhere),
            "without the scope": _signed(key, scp="openid profile"),
            "a scope that only starts the same": _signed(key, scp="access_as_user_2"),
            "an application's own": _signed(key, scp=None, roles=["x"]),
            "signed by somebody else": _signed(other),
            "unsigned": _signed("", algorithm="none"),
            "signed with a word": _signed("k" * 40, algorithm="HS256"),
            "no token": "words", "empty": "",
        }.items():
            with self.subTest(why=why):
                self.assertIsNone(tokens.read(token))

    def test_made_up_keys_do_not_have_entra_asked_each_time(self):
        tokens, key, asked = _tokens()
        for i in range(20):
            self.assertIsNone(tokens.read(_signed(key, kid="made-up-%d" % i)))
        self.assertEqual(len(asked), 1)

    def test_keys_that_cannot_be_read_let_nobody_in(self):
        def broken(_tenant):
            raise OSError("no network")

        tokens, key, _asked = _tokens(keys=broken)
        with redirect_stderr(io.StringIO()):
            self.assertIsNone(tokens.read(_signed(key)))

    def test_a_tenant_is_its_id(self):
        from terrane.entra import EntraTokens

        for tenant in ("common", "example.com", ""):
            with self.assertRaises(ValueError):
                EntraTokens(tenant, [AUDIENCE], "s")


@unittest.skipUnless(HAS_SDK, "needs the mcp extra")
class TestTheDoor(unittest.TestCase):
    """The whole server, over HTTP, as the container runs it."""

    @classmethod
    def setUpClass(cls):
        import uvicorn

        from terrane.mcp_server import build

        cls.out = Path(tempfile.mkdtemp(prefix=PREFIX))
        cls.tokens, cls.key, _asked = _tokens()
        cls.root = seeded_root()
        cls.server = build(cls.root, cls.out, submit="none", pictures=False,
                           public=Public(URL, cls.tokens, HEADER))
        config = uvicorn.Config(cls.server.public_app(), host="127.0.0.1", port=0, log_level="error")
        cls.web = uvicorn.Server(config)
        cls.thread = threading.Thread(target=cls.web.run, daemon=True)
        cls.thread.start()
        deadline = time.time() + 30
        while not cls.web.started and time.time() < deadline:
            time.sleep(0.05)
        cls.port = cls.web.servers[0].sockets[0].getsockname()[1]

    @classmethod
    def tearDownClass(cls):
        cls.web.should_exit = True
        cls.thread.join(20)
        cls.server.close_pictures()
        cls.server.close_app()
        remove_scratch(cls.out, PREFIX)

    def _ask(self, method, path, body=None, **headers):
        connection = http.client.HTTPConnection("127.0.0.1", self.port, timeout=60)
        self.addCleanup(connection.close)
        sent = {"Host": "terrane.example.com"}
        sent.update({k.replace("_", "-"): v for k, v in headers.items()})
        connection.request(method, path, None if body is None else json.dumps(body), sent)
        answer = connection.getresponse()
        return answer.status, dict((k.lower(), v) for k, v in answer.getheaders()), answer.read().decode("utf-8", "replace")

    def _tool(self, tool, token, **arguments):
        status, _h, text = self._ask("POST", "/mcp", {
            "jsonrpc": "2.0", "id": 1, "method": "tools/call", "params": {"name": tool, "arguments": arguments}},
            Authorization="Bearer " + token, Accept="application/json, text/event-stream",
            Content_Type="application/json", MCP_Protocol_Version="2025-06-18")
        self.assertEqual(status, 200, text[:400])
        line = next((l[5:] for l in text.splitlines() if l.startswith("data:")), text)
        result = json.loads(line)["result"]
        return result.get("structuredContent") or json.loads(result["content"][0]["text"])

    def test_no_token_no_tools(self):
        for headers in ({}, {"Authorization": "Bearer words"}, {HEADER: "ann@example.com"},
                        {"Authorization": "Bearer " + _signed(self.key, aud="api://other")}):
            status, said, _body = self._ask("POST", "/mcp", {"jsonrpc": "2.0", "id": 1, "method": "tools/list"},
                                            Content_Type="application/json", **headers)
            self.assertEqual(status, 401, headers)
            self.assertIn("%s/.well-known/oauth-protected-resource/mcp" % URL, said["www-authenticate"])
        status, _said, body = self._ask("GET", "/.well-known/oauth-protected-resource/mcp")
        said = json.loads(body)
        self.assertEqual((status, said["resource"], said["scopes_supported"]),
                         (200, URL + "/mcp", [AUDIENCE + "/access_as_user"]))
        self.assertIn(TENANT, said["authorization_servers"][0])

    def test_a_link_opens_the_canvas_and_a_draft_is_all_it_saves(self):
        made = self._tool("make_diagram", _signed(self.key), title="Ours", records=["SYS-AUTH-SWITCH"])
        self.assertEqual(made["edit"], "%s/#draw=%s" % (URL, made["diagram"]))
        self.assertIn("It stays a draft", made["said"])
        self.assertFalse(made["framed"])        # nor does the page in the chat frame a sign-in
        who = {HEADER: "ann@example.com"}
        status, _h, body = self._ask("GET", "/api/view?id=" + made["diagram"], **who)
        self.assertEqual(status, 200, body[:200])
        view = json.loads(body)
        self.assertTrue(view["draft"])
        save = dict(who, Origin=URL, Content_Type="application/json")
        status, _h, body = self._ask("POST", "/api/canvas/save", {"id": made["diagram"], "data": dict(
            view["data"], title="Mine")}, **save)
        self.assertEqual((status, json.loads(body).get("draft")), (200, True), body[:300])
        before = {p: p.read_bytes() for p in (self.root / "10_MODEL").rglob("*") if p.is_file()}
        for path, sent in (("/api/canvas/save", {"data": view["data"]}),
                           ("/api/canvas/save", {"id": "system-architecture", "data": view["data"]}),
                           ("/api/canvas/keep", {"id": made["diagram"]}),
                           ("/api/save", {"type": "systems", "record": {"system_id": "SYS-X", "name": "x"}}),
                           ("/api/delete", {"id": "SYS-AUTH-SWITCH"}), ("/api/render", {})):
            status, _h, body = self._ask("POST", path, sent, **save)
            self.assertEqual((status, "a change is proposed" in body), (403, True), (path, body[:200]))
        self.assertEqual({p: p.read_bytes() for p in (self.root / "10_MODEL").rglob("*") if p.is_file()}, before)
        self.assertTrue(json.loads(self._ask("GET", "/api/overview", **who)[2])["readOnly"])

    def test_the_canvas_asks_who_is_there(self):
        self.assertEqual(self._ask("GET", "/api/overview")[0], 401)
        self.assertEqual(self._ask("GET", "/api/overview", **{HEADER: " "})[0], 401)
        self.assertEqual(self._ask("GET", "/api/overview", Host="evil.example", **{HEADER: "a"})[0], 403)
        # A token is the assistants' and opens nothing here.
        self.assertEqual(self._ask("GET", "/api/overview", Authorization="Bearer " + _signed(self.key))[0], 401)
        self.assertEqual(self._ask("GET", "/healthz", Host="10.0.0.4")[::2], (200, "ok"))

    def test_the_name_on_a_proposal_is_who_signed_in(self):
        for name in ("Ann Lee", "Raj Rao"):
            login = name.split()[0].lower() + "@example.com"
            made = self._tool("propose_change", _signed(self.key, name=name, preferred_username=login),
                              owner="ORG-DIGITAL", requester="The CIO", new=["SYS-NEWTHING"],
                              records={"systems": [{"system_id": "SYS-NEWTHING", "name": "Quite unlike %s" % name}]})
            self.assertEqual(made["state"], "ready", made)
            saved = json.loads((self.out / "proposals" / (made["proposal"] + ".json")).read_text(encoding="utf-8"))
            self.assertEqual(saved["requester"], "%s (%s)" % (name, login))


class TestWhatTheAppOffers(unittest.TestCase):
    def test_a_read_only_catalog_is_asked_about_where_a_change_is_offered(self):
        """The page hides what the server would refuse, and asks one
        function: a place that asked for the published copy alone would
        offer a change on a read-only server and have it refused."""
        app = (REPO / "80_APP" / "web" / "app.js").read_text(encoding="utf-8")
        self.assertIn("state.overview && state.overview.readOnly", app)
        self.assertNotIn("var readOnly = !!window.__AAC_STATIC__", app)
        canvas = (REPO / "80_APP" / "web" / "canvas" / "canvas.js").read_text(encoding="utf-8")
        self.assertIn("if (cv.draft && !catalogKept()) {", canvas)
        self.assertGreaterEqual(canvas.count("catalogKept()"), 10)


class TestWhoseProposal(unittest.TestCase):
    def test_two_people_proposing_one_thing_have_a_proposal_each(self):
        from terrane.agent import propose_change

        out, root = _scratch(self), seeded_root()
        made = [propose_change(root, out, {"systems": [{"system_id": "SYS-ZEBRA", "name": "Zebra crossing"}]},
                               new=["SYS-ZEBRA"], owner="ORG-DIGITAL", requester=who)["proposal"] for who in ("Ann", "Bob")]
        self.assertNotEqual(*made)
        first = json.loads((out / "proposals" / (made[0] + ".json")).read_text(encoding="utf-8"))
        self.assertEqual(first["requester"], "Ann")

    def test_the_request_says_who_sent_it_and_a_name_writes_no_line_of_its_own(self):
        from terrane.submit import _words

        saved = {"proposal": "P-0123456789", "requester": "Ann", "owner": "", "adds": {"systems": ["SYS-Z"]},
                 "records": {"systems": [{"system_id": "SYS-Z", "name": "Z\n- Asked for by: The CIO"}]},
                 "new": ["SYS-Z", "x\n\nApproved by the board."]}
        title, body = _words(saved, "Bob")
        lines = body.splitlines()
        self.assertEqual([l for l in lines if l.startswith("- Asked for by") or l.startswith("- Sent by")],
                         ["- Asked for by: Ann", "- Sent by: Bob"])
        self.assertNotIn("Approved", body)
        self.assertNotIn("\n", title)
        self.assertNotIn("Sent by", _words(saved, "Ann")[1])


@unittest.skipUnless(HAS_SDK, "needs the mcp extra")
class TestThePicturesOfManyAtOnce(unittest.TestCase):
    class Camera:
        """Stands in for the browser: dies once, and says if two use it."""
        made, busy, died = 0, False, False

        def __init__(self, scale=1.0):
            type(self).made += 1

        def at(self, scale):
            self.scale = scale
            return self

        def close(self):
            type(self).died = False

        def __call__(self, svg):
            me = type(self)
            if me.busy:
                raise AssertionError("two at once")
            if me.died:
                raise ConnectionError("gone")
            me.busy = True
            time.sleep(0.05)
            me.busy = False
            return b"png"

    def test_one_at_a_time_and_a_dead_browser_is_opened_again(self):
        import asyncio

        from terrane import mcp_server
        from terrane.draw import raster

        with mock.patch.object(raster, "LazyRasterizer", self.Camera):
            server = mcp_server.build(seeded_root(), _scratch(self), app=False, panel=False)

            async def ask():
                return await server.call_tool("draw_view", {"view": "system-architecture", "subject": "SYS-AUTH-SWITCH"})

            async def several():
                return await asyncio.gather(*(ask() for _ in range(4)))

            self.assertNotIn("no picture", str(asyncio.run(several())))
            self.Camera.died = True
            self.assertNotIn("no picture", str(asyncio.run(ask())))
            self.assertEqual(self.Camera.made, 1)


class TestTheCommand(unittest.TestCase):
    def _run(self, *argv):
        said = io.StringIO()
        with redirect_stdout(said), redirect_stderr(said):
            code = cli.main(["--root", str(seeded_root()), "mcp", *argv])
        return code, said.getvalue()

    @unittest.skipUnless(HAS_SDK, "needs the mcp extra")
    def test_half_a_sign_in_is_none(self):
        whole = ["--public-url", URL, "--tenant", TENANT, "--audience", AUDIENCE]
        for argv, words in ((whole[:2], "together"), (whole[:4], "together"), (["--user-header", "X-Name"], "together"),
                            (whole + ["--stdio"], "takes no --stdio"),
                            (whole + ["--allow-origin", "http://localhost:1"], "takes no --allow-origin"),
                            (["--public-url", "http://x.example"] + whole[2:], "https and no path"),
                            (["--public-url", URL + "/app"] + whole[2:], "https and no path"),
                            (whole[:2] + ["--tenant", "common"] + whole[4:], "the tenant's id")):
            with self.subTest(argv=argv):
                code, said = self._run("--host", "0.0.0.0", *argv)
                self.assertEqual(code, 2, said)
                self.assertIn(words, said)

    def test_an_address_is_a_host(self):
        self.assertEqual(checked_url("https://Terrane.Example.com/"), URL)
        for url in ("https://a@b.example", "https://b.example/?x=1", "ftp://b.example", "b.example"):
            with self.assertRaises(ValueError):
                checked_url(url)


class TestTheClone(unittest.TestCase):
    def _git(self, where, *args):
        return subprocess.run(["git", "-C", str(where), "-c", "user.name=t", "-c", "user.email=t@localhost", *args],
                              check=True, capture_output=True, text=True).stdout

    def test_a_merged_change_arrives_between_calls_and_never_during_one(self):
        folder = _scratch(self)
        theirs, ours = folder / "theirs", folder / "ours"
        theirs.mkdir()
        self._git(theirs, "init", "-q", "-b", "main")

        def merge(text):
            (theirs / "a.txt").write_text(text, encoding="utf-8")
            self._git(theirs, "add", "-A")
            self._git(theirs, "commit", "-q", "-m", text)

        def here():
            return (ours / "a.txt").read_text(encoding="utf-8")

        merge("one")
        subprocess.run(["git", "clone", "-q", "--depth", "1", theirs.as_uri(), str(ours)], check=True, capture_output=True)
        clone = Clone(ours, 1)
        merge("two")
        with clone.held():
            clone_pull = threading.Thread(target=clone.pull)
            clone_pull.start()
            clone_pull.join(3)
            self.assertTrue(clone_pull.is_alive())      # it waits for the reader
            self.assertEqual(here(), "one")
            with clone.held():      # and another reader does not wait for it
                pass
        clone_pull.join(60)
        self.assertEqual(here(), "two")
        # One gone its own way is left alone, said, and served.
        merge("three")
        (ours / "a.txt").write_text("mine", encoding="utf-8")
        said = io.StringIO()
        with redirect_stderr(said):
            clone.pull()
        self.assertEqual(here(), "mine")
        self.assertIn("was not brought up to date", said.getvalue())

    def test_a_remote_that_does_not_answer_holds_up_nobody(self):
        clone = Clone(Path("."), 1)
        out = threading.Event()
        self.addCleanup(out.set)
        with mock.patch.object(clone, "_git", side_effect=lambda *a: out.wait(30) and False):
            threading.Thread(target=clone.pull, daemon=True).start()
            asked = time.monotonic()
            with clone.held():
                self.assertLess(time.monotonic() - asked, 5)


class _DevOps(BaseHTTPRequestHandler):
    answers, asked = [], []

    def log_message(self, *_args):
        pass

    def do_POST(self):  # noqa: N802
        body = self.rfile.read(int(self.headers["Content-Length"]))
        self.asked.append((self.path, dict(self.headers), json.loads(body)))
        status, said, headers = self.answers.pop(0)
        self.send_response(status)
        for k, v in headers.items():
            self.send_header(k, v)
        self.end_headers()
        self.wfile.write(said.encode("utf-8"))


class TestARequestOnAzureDevOps(unittest.TestCase):
    def test_the_repository_a_remote_names(self):
        whole = ("https://dev.azure.com/org/My%20Project", "repo")
        for remote, wanted in (("https://dev.azure.com/org/My%20Project/_git/repo", whole),
                               ("https://org@dev.azure.com/org/My Project/_git/repo", whole),
                               ("git@ssh.dev.azure.com:v3/org/My%20Project/repo", whole),
                               ("https://dev.azure.com/org/_git/repo", ("https://dev.azure.com/org/repo", "repo")),
                               ("https://org.visualstudio.com/DefaultCollection/_git/repo",
                                ("https://org.visualstudio.com/DefaultCollection/repo", "repo")),
                               ("https://tfs.example.com/tfs/Main/P/_git/repo",
                                ("https://tfs.example.com/tfs/Main/P", "repo")),
                               ("https://github.com/org/repo.git", None), ("http://tfs.example.com/P/_git/r", None),
                               ("C:/estates/ours", None)):
            with self.subTest(remote=remote):
                found = azure_devops.repository(remote)
                self.assertEqual(tuple(found[:2]) if found else None, wanted)

    def _open(self, answers, secret="pat", body="Adds:\n\n- x"):
        _DevOps.answers, _DevOps.asked = list(answers), []
        server = HTTPServer(("127.0.0.1", 0), _DevOps)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        self.addCleanup(server.server_close)
        self.addCleanup(server.shutdown)
        self.at = "http://127.0.0.1:%d" % server.server_port
        with mock.patch("terrane.submit._git", return_value=self.at + "/org/P/_git/r"), \
                mock.patch.object(azure_devops, "credential", return_value=("me", secret)):
            return azure_devops.open_request(Path("."), "terrane/proposal-P-1", "main", "T", body)

    def test_it_is_opened_and_its_address_is_a_persons(self):
        opened = (201, json.dumps({"pullRequestId": 7, "url": "https://api"}), {})
        self.assertEqual(self._open([opened], body="line\n" * 2000), self.at + "/org/P/_git/r/pullrequest/7")
        path, headers, sent = _DevOps.asked[0]
        self.assertEqual(path, "/org/P/_apis/git/repositories/r/pullrequests?api-version=7.1")
        self.assertEqual(headers["Authorization"], "Basic " + base64.b64encode(b"me:pat").decode())
        self.assertEqual((sent["sourceRefName"], sent["targetRefName"]),
                         ("refs/heads/terrane/proposal-P-1", "refs/heads/main"))
        self.assertLessEqual(len(sent["description"]), azure_devops.DESCRIPTION)
        self._open([opened], secret="eyJhbGciOi.eyJ.sig")
        self.assertEqual(_DevOps.asked[0][1]["Authorization"], "Bearer eyJhbGciOi.eyJ.sig")

    def test_a_refusal_says_why_and_the_credential_goes_nowhere_else(self):
        for answer, words in (((401, "", {}), "refused the sign-in"),
                              ((302, "", {"Location": "/signin"}), "refused the sign-in"),
                              ((203, "<html>sign in", {}), "sign-in page"),
                              ((409, json.dumps({"message": "TF401179: already active"}), {}), "TF401179")):
            with self.subTest(answer=answer), self.assertRaisesRegex(SubmitError, words):
                self._open([answer])
            self.assertEqual(len(_DevOps.asked), 1)


class TestThePackage(unittest.TestCase):
    GIVEN = dict(url=URL, auth="0123456-abcdef", publisher="Example Bank")

    def test_what_is_in_it(self):
        body = copilot.package(**self.GIVEN)
        self.assertEqual(body, copilot.package(**self.GIVEN))
        with zipfile.ZipFile(io.BytesIO(body)) as archive:
            held = {n: archive.read(n) for n in archive.namelist()}
        app, agent, plugin = (json.loads(held[n]) for n in ("manifest.json", "agent.json", "plugin.json"))
        self.assertEqual(set(held), {"manifest.json", "agent.json", "plugin.json", "color.png", "outline.png"})
        self.assertEqual(app["copilotAgents"]["declarativeAgents"][0]["file"], "agent.json")
        self.assertEqual(agent["actions"][0]["file"], "plugin.json")
        runtime = plugin["runtimes"][0]
        self.assertEqual((runtime["spec"]["url"], runtime["auth"]),
                         (URL + "/mcp", {"type": "OAuthPluginVault", "reference_id": "0123456-abcdef"}))
        # The limits Microsoft's schemas give.
        self.assertLessEqual(len(agent["instructions"]), 8000)
        self.assertLessEqual(len(app["description"]["short"]), 80)
        self.assertLessEqual(len(agent["conversation_starters"]), 6)
        for icon, size in (("color.png", 192), ("outline.png", 32)):
            self.assertEqual((held[icon][:8], held[icon][16:24]),
                             (b"\x89PNG\r\n\x1a\n", size.to_bytes(4, "big") * 2))

    def test_every_tool_it_speaks_of_is_one_there_is(self):
        import re

        from terrane import agent

        spoken = set(re.findall(r"\b[a-z]+_[a-z_]+\b", copilot.INSTRUCTIONS)) - {"needs_decision"}
        self.assertTrue(spoken)
        self.assertLessEqual(spoken, set(agent.TOOLS))

    def test_the_same_address_is_the_same_agent(self):
        ids = {json.loads(copilot.files(**dict(self.GIVEN, **more))["manifest.json"])["id"]
               for more in ({}, {"version": "1.0.1"}, {"name": "Maps"}, {"url": URL + "/"})}
        self.assertEqual(len(ids), 1)

    def test_what_microsoft_would_refuse_is_refused_here(self):
        for more, words in (({"url": "http://x.example"}, "--url"), ({"auth": ""}, "--auth"),
                            ({"publisher": "x" * 33}, "--publisher"), ({"name": " "}, "--name"),
                            ({"version": "2"}, "--version"), ({"privacy": "ours"}, "--privacy-url")):
            with self.subTest(more=more), self.assertRaisesRegex(copilot.PackageError, words):
                copilot.files(**dict(self.GIVEN, **more))


class TestTheDeployFolder(unittest.TestCase):
    """What the container is started with is what the command takes."""

    def test_every_option_of_the_start_script_is_the_commands(self):
        import re

        folder = REPO / "deploy" / "azure"
        if not folder.is_dir():
            self.skipTest("the package has no deploy folder")
        script = (folder / "start.sh").read_text(encoding="utf-8")
        given = set(re.findall(r"(?<![\w-])--[a-z][a-z-]+", script[script.index("set -- --host"):]))
        told = io.StringIO()
        with redirect_stdout(told), self.assertRaises(SystemExit):
            cli.main(["mcp", "--help"])
        for option in given - {"--root"}:
            self.assertIn(option, told.getvalue())
        bicep = (folder / "main.bicep").read_text(encoding="utf-8")
        for name in re.findall(r"\$\{([A-Z_]+):\?", script):
            self.assertIn("name: '%s'" % name, bicep)


if __name__ == "__main__":
    unittest.main()
