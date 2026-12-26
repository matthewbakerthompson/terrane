"""The agent's tools served over the Model Context Protocol, so any MCP
client (Copilot Studio, a desktop assistant, an editor) can draw from a
catalog and propose to it with whatever model it brings.

This is the only module that imports the MCP SDK, which is the `mcp`
extra and not a dependency: the engine installs with none. Everything a
tool does is in `terrane.agent`; here each is given the typed signature
the SDK turns into the schema a client reads, and nothing else. There is
no model in this server and no key: the client's model calls the tools.

Alone it has no sign-in and serves this machine only. At an address of an
organization's own, each call carries its person's token (`terrane.entra`)
and the canvas is reached through the same address (`terrane.public_door`).
"""

from __future__ import annotations

import base64
import contextlib
import hashlib
import json
import re
import tempfile
import threading
from pathlib import Path
from typing import Any, Dict, List, Optional

from . import agent, draw_text

#: The hosts the HTTP server may bind while it has no sign-in.
LOOPBACK = ("127.0.0.1", "localhost", "::1")

#: The longer edge of a picture sent in a reply, in pixels. A chat shows
#: about this much and a model reads no more; the landscape at full size
#: was 2438 wide and the capability map over a megabyte.
PICTURE_EDGE = 1800


def _scale(svg: str) -> float:
    """The scale that brings the drawing's longer side to `PICTURE_EDGE`,
    and no more than one and a half, which is sharp enough for a small one."""
    box = re.search(r'viewBox="\s*[-\d.]+[\s,]+[-\d.]+[\s,]+([\d.]+)[\s,]+([\d.]+)', svg[:2000])
    longer = max(float(box.group(1)), float(box.group(2))) if box else 0.0
    return min(1.5, PICTURE_EDGE / longer) if longer > 0 else 1.0


INSTRUCTIONS = (
    "These tools read an organization's architecture catalog and draw diagrams. What is recorded is drawn from "
    "the catalog: find every id with search_catalog, never invent a record or a connection, and say so plainly "
    "when something is not recorded. A diagram of something not recorded is drawn from text you write "
    "(draw_diagram): it is that diagram's own drawing and not the catalog, and you say so. New records are "
    "proposals a person approves; nothing you call writes to the catalog.")


def default_out(root: Path) -> Path:
    """Where the pictures and proposals go when nobody said: a folder of
    the machine's own for this estate, never one inside it. An editor that
    starts the server is given one line to do it with, and the same estate
    is given the same folder each time, so a proposal made ready in one
    conversation can be sent in the next."""
    root = Path(root).resolve()
    mark = hashlib.sha256(str(root).encode("utf-8")).hexdigest()[:8]
    return Path(tempfile.gettempdir()) / "terrane-mcp" / ("%s-%s" % (root.name or "estate", mark))


_ORIGIN = re.compile(r"^https?://(?:[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)*|\[[0-9A-Fa-f:]+\])(?::\d{1,5})?$")


def checked_origins(origins) -> List[str]:
    """The origins a browser may call the server from, each held to a whole
    origin: scheme, host and port, no path and no wildcard. The server has
    no sign-in, so an origin let in is a page that can read the catalog
    from the person's own browser; every one is named, and `*` is refused."""
    out: List[str] = []
    for origin in origins or []:
        if not isinstance(origin, str) or not _ORIGIN.match(origin):
            raise ValueError("%r is not an origin to let in: an origin is a scheme, a host and a port, as "
                             "http://localhost:8080, with no path and no wildcard; each page let in is named"
                             % (origin,))
        if origin not in out:
            out.append(origin)
    return out


def http_app(server, origins):
    """The server's Streamable HTTP app with the named origins let in: for a
    host that is a page in a browser and connects from there, as the MCP
    project's reference host does. The browser refuses such a call unless
    the server says the page's origin may make it, and reads the session's
    id only where the server says it may."""
    from mcp.server.transport_security import TransportSecuritySettings
    from starlette.middleware.cors import CORSMiddleware

    origins = checked_origins(origins)
    # The SDK's own guard on this machine's addresses, and the origins named beside them.
    security = TransportSecuritySettings(
        enable_dns_rebinding_protection=True,
        allowed_hosts=["127.0.0.1:*", "localhost:*", "[::1]:*"],
        allowed_origins=["http://127.0.0.1:*", "http://localhost:*", "http://[::1]:*"] + origins)
    app = server.streamable_http_app(transport_security=security)
    app.add_middleware(CORSMiddleware, allow_origins=origins, allow_methods=["GET", "POST", "DELETE", "OPTIONS"],
                       allow_headers=["*"], expose_headers=["mcp-session-id", "mcp-protocol-version"])
    return app


def start_app(root: Path, drafts: Path, public=None):
    """The app's own server on a free port of this machine, in a thread:
    what a diagram's link opens. It reads the estate and the folder of
    drafts, and is the same server `terrane app` starts, so the canvas a
    person lands on is the canvas. Returns the server, its address at
    `.server_address`; None where this terrane has no app in it.

    With `public` (a `terrane.public_door.Public`), people reach it at that
    address: pinned to the estate, the catalog read only, and nobody in
    without the name their sign-in gives. They come to a second listener,
    `.people`; the first stays this server's own, for the browser that draws
    a diagram's text, which signs in nowhere."""
    import importlib.util

    from .shipped import shipped_app

    file = shipped_app()
    if file is None:
        return None
    spec = importlib.util.spec_from_file_location("terrane_app_server_for_mcp", file)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    module.REPO_ROOT = Path(root).resolve()
    module.DRAFTS = Path(drafts).resolve()
    handler = module.Handler
    if public is not None:
        module.PINNED = module.READ_ONLY = True
        module.USER_HEADER = public.user_header or "X-Nobody"
        module.ALLOWED_HOSTS = module.ALLOWED_HOSTS | {module._host_of(public.host)}

        class handler(module.Handler):  # noqa: N801 - it stands where the module's does
            def _user(self) -> str:
                return "Terrane"

    served = module.Server(("127.0.0.1", 0), handler)
    threading.Thread(target=served.serve_forever, name="terrane-app", daemon=True).start()
    served.people = None
    if public is not None and public.user_header:
        served.people = module.Server(("127.0.0.1", 0), module.Handler)
        threading.Thread(target=served.people.serve_forever, name="terrane-canvas", daemon=True).start()
    return served


def build(root: Path, out_dir: Path, log: Optional[Path] = None, submit: Optional[str] = None,
          pictures: bool = True, app: bool = True, panel: bool = True, public=None, clone=None):
    """The server for the estate at `root`, its pictures and proposals
    written under `out_dir`, every call appended to `log` when given. With
    `submit`, the provider pull requests are opened through, the tool that
    sends a proposal is offered too; without it a client is not shown it.
    With `pictures`, a drawing and a proposal's picture come back in the
    reply as a PNG as well as a path: the path is on the server's disk,
    and a person in a chat cannot open it. With `app`, a diagram comes
    back with a link that opens it on the canvas, the app started beside
    this server, on this machine, the first time a diagram is made. With
    `panel`, the diagram tools carry the page a client that shows MCP apps
    puts beside their reply (`terrane.mcp_panel`): the diagram in the chat
    itself. A client that shows none ignores it and has the picture.
    With `public`, every call needs a token and a proposal is in the name of
    the person it is of; the server's app is `server.public_app()`. `clone`
    keeps the estate current (`terrane.public_door.Clone`)."""
    # Imported here and not above, so the command can refuse a host and say
    # what to install without the SDK there to import.
    from mcp.server.mcpserver import MCPServer

    from . import mcp_panel

    root, out_dir = Path(root), Path(out_dir)
    serving: List[Any] = []
    apps = None
    if panel:
        from mcp.server.apps import Apps, ResourceCsp

        apps = Apps()
        csp = None
        if app:
            # The page frames the canvas itself, and a client lets it frame
            # only what is named here, so the app is up, on its port, before
            # the page is described; without the page it waits for a diagram.
            serving.append(start_app(root, out_dir / "diagrams", public))
            # At a public address the canvas is behind a sign-in, and says
            # it is framed by nobody: the page has the picture and the link.
            if serving[0] is not None and public is None:
                csp = ResourceCsp(frame_domains=["http://127.0.0.1:%d" % serving[0].server_address[1]])
        apps.add_html_resource(mcp_panel.URI, mcp_panel.HTML, name="Diagram",
                               description="A diagram, drawn where the conversation is", csp=csp)

    def started() -> Any:
        """The app, started on first need: a server asked only to search
        opens no port. None where there is none to start."""
        if not app:
            return None
        if not serving:
            serving.append(start_app(root, out_dir / "diagrams", public))
        return serving[0]

    def drawer(draft_id: str, text: str, kind: str) -> Optional[dict]:
        """A diagram's text drawn by the app's own canvas. None with no app
        or no browser: the person's browser draws it then."""
        served = started()
        if served is None:
            return None
        try:
            return draw_text.draw("http://127.0.0.1:%d" % served.server_address[1], draft_id, text, kind)
        except draw_text.NoBrowser:
            return None

    def run(tool: str, **arguments: Any) -> dict:
        caller = ""
        if public is not None:
            # Who asked is who signed in, whatever the model was told.
            from mcp.server.auth.middleware.auth_context import get_access_token

            from .entra import person

            token = get_access_token()
            caller = person(token.claims if token else None)
            if "requester" in arguments:
                arguments["requester"] = caller
        with clone.held() if clone is not None else contextlib.nullcontext():
            return agent.call(root, out_dir, tool, arguments, log=log, submit=submit, drawer=drawer, sender=caller)

    def linked(result: dict) -> dict:
        """The result of a diagram tool, and the link that opens the
        diagram on the canvas."""
        if not isinstance(result, dict) or result.get("state") != "drawn" or not result.get("diagram"):
            return result
        served = started()
        if served is None or public is not None and served.people is None:
            return result
        at = public.url if public is not None else "http://127.0.0.1:%d" % served.server_address[1]
        result["edit"] = "%s/#draw=%s" % (at, result["diagram"])
        if public is not None:
            result["framed"] = False
        kept = "and keep it in the estate when it is right." if public is None else \
            "and what they do is saved. It stays a draft: the catalog is not changed there."
        result["said"] = ("%s Give the person the link in `edit`: it opens this diagram on the canvas, where they "
                          "can move, add and draw, %s" % (result.get("said") or "", kept)).strip()
        return result

    def close_app() -> None:
        draw_text.close()
        while serving:
            served = serving.pop()
            for one in (served, getattr(served, "people", None)):
                if one is not None:
                    one.shutdown()
                    one.server_close()

    shooting: List[Any] = []
    # One browser, and calls come on threads of their own: two at once were
    # drawn at each other's scale.
    camera = threading.Lock()

    def shown(result: dict) -> Any:
        """The result, and its picture beside it where one was drawn and
        the machine can make a PNG (a browser, or resvg-py)."""
        path = (result.get("file") if result.get("state") == "drawn"
                else result.get("picture") if result.get("state") == "ready" else None)
        if not pictures or not path:
            return result
        from mcp import types

        from .draw.raster import LazyRasterizer, NoRasterizer

        try:
            svg = Path(path).read_text(encoding="utf-8")
            with camera:
                if not shooting:
                    shooting.append(LazyRasterizer(scale=1.5))
                shot = shooting[0].at(_scale(svg))
                try:
                    png = shot(svg)
                except NoRasterizer:
                    raise
                except (OSError, RuntimeError):
                    # A browser that died is opened again, once: every picture
                    # after it was refused until the server was restarted.
                    shot.close()
                    png = shot(svg)
        except (NoRasterizer, OSError, RuntimeError) as exc:
            # Said, not hidden: the reply is the path alone, and why.
            result.setdefault("notes", []).append("no picture in this reply (%s); the SVG is at the path" % exc)
            return result
        return [types.TextContent(type="text", text=json.dumps(result, indent=2, default=str)),
                types.ImageContent(type="image", data=base64.b64encode(png).decode("ascii"), mime_type="image/png")]

    def close_pictures() -> None:
        while shooting:
            shooting.pop().close()

    def describe_catalog() -> dict:
        return run("describe_catalog")

    def search_catalog(query: str, type: str = "", limit: int = 10) -> dict:
        return run("search_catalog", query=query, type=type, limit=limit)

    def draw_view(view: str, subject: str = "") -> Any:
        return shown(run("draw_view", view=view, subject=subject))

    def impact_of(record_id: str, depth: int = 2) -> dict:
        return run("impact_of", record_id=record_id, depth=depth)

    def propose_change(records: Dict[str, Any], same: Optional[Dict[str, str]] = None,
                       new: Optional[List[str]] = None, owner: str = "", requester: str = "") -> Any:
        return shown(run("propose_change", records=records, same=same or {}, new=new or [], owner=owner,
                         requester=requester))

    def submit_proposal(proposal: str) -> dict:
        return run("submit_proposal", proposal=proposal)

    def make_diagram(title: str, view: str = "", subject: str = "", records: Optional[List[str]] = None) -> Any:
        return shown(linked(run("make_diagram", title=title, view=view, subject=subject, records=records or [])))

    def draw_diagram(title: str, text: str, kind: str = "") -> Any:
        return shown(linked(run("draw_diagram", title=title, text=text, kind=kind)))

    def change_diagram(diagram: str, add: Optional[List[str]] = None, remove: Optional[List[str]] = None,
                       title: str = "", sketch: Optional[List[Dict[str, str]]] = None,
                       connect: Optional[List[Dict[str, str]]] = None,
                       remove_sketch: Optional[List[str]] = None, text: str = "",
                       replace_edited: bool = False) -> Any:
        return shown(linked(run("change_diagram", diagram=diagram, add=add or [], remove=remove or [], title=title,
                                sketch=sketch or [], connect=connect or [], remove_sketch=remove_sketch or [],
                                text=text, replace_edited=replace_edited)))

    def read_diagram(diagram: str) -> Any:
        return shown(linked(run("read_diagram", diagram=diagram)))

    def promote_sketch(diagram: str, key: str, type: str = "systems", id: str = "",
                       fields: Optional[Dict[str, Any]] = None, owner: str = "", requester: str = "",
                       same: Optional[Dict[str, str]] = None, new: Optional[List[str]] = None) -> Any:
        return shown(run("promote_sketch", diagram=diagram, key=key, type=type, id=id, fields=fields or {},
                         owner=owner, requester=requester, same=same or {}, new=new or []))

    served = {"describe_catalog": describe_catalog, "search_catalog": search_catalog, "draw_view": draw_view,
              "impact_of": impact_of, "propose_change": propose_change, "submit_proposal": submit_proposal,
              "make_diagram": make_diagram, "draw_diagram": draw_diagram, "change_diagram": change_diagram,
              "read_diagram": read_diagram, "promote_sketch": promote_sketch}
    # One list, the agent's: a tool added there and not here is said at
    # start, not found by a client that cannot call it.
    if set(served) != set(agent.TOOLS):
        raise RuntimeError("the server's tools and the agent's differ: %s" % sorted(set(served) ^ set(agent.TOOLS)))
    if submit is None:
        del served["submit_proposal"]
    shows = ("make_diagram", "draw_diagram", "change_diagram", "read_diagram") if apps else ()
    for name in shows:
        apps.tool(resource_uri=mcp_panel.URI, name=name, description=agent.TOOLS[name])(served[name])
    if apps:
        def diagram_panel(diagram: str) -> dict:
            result = run("diagram_panel", diagram=diagram)
            if public is not None:
                result["framed"] = False
            return result

        # The page's own, to fetch the drawing with: a model is not shown it.
        apps.tool(resource_uri=mcp_panel.URI, visibility=["app"], name="diagram_panel",
                  description="The diagram's drawing, for the page that shows it.")(diagram_panel)
    # Made last: an extension's tools are read off it when the server is made.
    # The version said outright: left out, the server told a client it was
    # version "", and a client's list of servers showed terrane with none.
    from . import __version__
    signed_in: Dict[str, Any] = {}
    if public is not None:
        from mcp.server.auth.settings import AuthSettings

        signed_in = {"token_verifier": public.tokens, "auth": AuthSettings(
            issuer_url=public.tokens.issuers[0], resource_server_url=public.url + "/mcp",
            required_scopes=[public.tokens.scope], validate_token_resource=False,
            scopes_supported=["%s/%s" % (public.tokens.audiences[0], public.tokens.scope)])}
    server = MCPServer("terrane", version=__version__, instructions=INSTRUCTIONS,
                       extensions=[apps] if apps else None, **signed_in)

    def public_app() -> Any:
        """The ASGI app at the public address: the tools and the canvas."""
        from mcp.server.transport_security import TransportSecuritySettings

        from .public_door import Clone, door

        served_app = started()
        people = getattr(served_app, "people", None)
        # Each call stands alone. A session kept open answered every later
        # call as whoever opened it, and a proposal has one name on it.
        tools = server.streamable_http_app(stateless_http=True, transport_security=TransportSecuritySettings(
            enable_dns_rebinding_protection=True, allowed_hosts=[public.host], allowed_origins=[public.url]))
        return door(tools, public, people.server_address[1] if people else None, clone or Clone(root, 0))
    for name, function in served.items():
        if name not in shows:
            server.add_tool(function, name=name, description=agent.TOOLS[name])
    # For whoever built the server to close the browser and the app it may have opened.
    server.close_pictures = close_pictures  # type: ignore[attr-defined]
    server.close_app = close_app  # type: ignore[attr-defined]
    server.public_app = public_app  # type: ignore[attr-defined]
    return server

