"""`terrane mcp` at an address of an organization's own, one container with
two doors.

`/mcp` is for assistants, each call with its person's Entra ID token
(`terrane.entra`). Everything else is the canvas, for the browser a
diagram's link opens in: that one signs in at the platform's own page, and a
header the platform sets says who it is. One gate cannot serve both, since a
browser is sent to a login page and an assistant has nobody to send there.

The canvas's own server stays on the loopback address and is reached through
here, so there is one port to open and one address to give out.
"""

from __future__ import annotations

import contextlib
import http.client
import os
import subprocess
import sys
import threading
import time
from pathlib import Path
from typing import Any, Iterator, List, NamedTuple, Optional, Tuple
from urllib.parse import urlsplit

#: The largest body passed on to the canvas, which refuses more itself.
LARGEST = 64 * 1024 * 1024
#: Headers that are one connection's and not the message's (RFC 9110, 7.6.1).
_HOP = {"connection", "keep-alive", "proxy-authenticate", "proxy-authorization", "te", "trailer",
        "transfer-encoding", "upgrade", "content-length"}


class Public(NamedTuple):
    """An address beyond this machine, and what lets a caller in."""
    url: str                    # https://terrane.example.com, no path
    tokens: Any                 # terrane.entra.EntraTokens
    #: The header the sign-in proxy names a browser's person in; empty, the
    #: canvas is not served and a diagram comes with no link.
    user_header: str = ""

    @property
    def host(self) -> str:
        return urlsplit(self.url).netloc


def checked_url(url: str) -> str:
    """The address, held to https and to a host alone."""
    parts = urlsplit(str(url).strip())
    if parts.scheme != "https" or not parts.hostname or parts.path not in ("", "/") or parts.query or parts.fragment \
            or parts.username:
        raise ValueError("--public-url is the address people reach this server at, https and no path, as "
                         "https://terrane.example.com; not %r" % url)
    return "https://%s" % parts.netloc.lower()


class Clone:
    """The estate's working copy, brought up to date between calls."""

    def __init__(self, root: Path, minutes: float) -> None:
        self.root, self.every = Path(root), minutes * 60
        self._turn, self._reading = threading.Condition(), 0

    def start(self) -> "Clone":
        """Keep it up to date from now on, in a thread of its own: a remote
        that does not answer holds up nobody's call, and the first call of a
        morning reads this morning's catalog."""
        if self.every:
            threading.Thread(target=self._keep, name="terrane-pull", daemon=True).start()
        return self

    def _keep(self) -> None:
        while True:
            time.sleep(self.every)
            self.pull()

    def _git(self, *args: str) -> bool:
        try:
            done = subprocess.run(["git", "-c", "core.longpaths=true", "-C", str(self.root), *args],
                                  capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=120,
                                  env=dict(os.environ, GIT_TERMINAL_PROMPT="0"))
            why = "" if done.returncode == 0 else (done.stderr or done.stdout).strip() or "it failed"
        except (OSError, subprocess.TimeoutExpired) as exc:
            why = str(exc)
        if why:
            print("terrane mcp: the estate was not brought up to date (git %s: %s); the copy here is served"
                  % (args[0], why.splitlines()[-1]), file=sys.stderr)
        return not why

    def pull(self) -> None:
        # Never a merge and never a reset: this copy is only read, and one
        # that has gone its own way is for a person to look at. Only the
        # second half touches the files, and it alone waits for the readers.
        if not self._git("fetch", "--quiet"):
            return
        with self._turn:
            if self._turn.wait_for(lambda: not self._reading, timeout=300):
                self._git("merge", "--quiet", "--ff-only", "@{upstream}")

    @contextlib.contextmanager
    def held(self) -> Iterator[None]:
        """The files as they are until the caller is done, so no call ever
        sees half of a pull."""
        with self._turn:
            self._reading += 1
        try:
            yield
        finally:
            with self._turn:
                self._reading -= 1
                self._turn.notify_all()


def _forward(port: int, method: str, target: str, headers: List[Tuple[str, str]], body: bytes
             ) -> Tuple[int, List[Tuple[bytes, bytes]], bytes]:
    connection = http.client.HTTPConnection("127.0.0.1", port, timeout=120)
    try:
        connection.putrequest(method, target, skip_host=True, skip_accept_encoding=True)
        for name, value in headers:
            connection.putheader(name, value)
        if body or method == "POST":
            connection.putheader("Content-Length", str(len(body)))
        connection.endheaders(body or None)
        answer = connection.getresponse()
        kept = [(k.lower().encode("latin-1"), v.encode("latin-1")) for k, v in answer.getheaders()
                if k.lower() not in _HOP]
        return answer.status, kept, answer.read()
    finally:
        connection.close()


def door(assistants: Any, public: Public, canvas_port: Optional[int], clone: Clone) -> Any:
    """The ASGI app at the address. `assistants` is the SDK's own app, which
    checks each token; `canvas_port` where the canvas's server listens on
    this machine, None when there is none to reach."""
    import anyio

    async def say(send: Any, status: int, body: bytes, headers: Any = ((b"content-type", b"text/plain"),),
                  method: str = "GET") -> None:
        await send({"type": "http.response.start", "status": status,
                    "headers": list(headers) + [(b"content-length", str(len(body)).encode())]})
        await send({"type": "http.response.body", "body": b"" if method == "HEAD" else body})

    async def canvas(scope: Any, receive: Any, send: Any) -> None:
        method = scope["method"]
        if canvas_port is None or method not in ("GET", "HEAD", "POST"):
            await say(send, 404 if canvas_port is None else 405, b"not here", method=method)
            return
        headers = [(k.decode("latin-1"), v.decode("latin-1")) for k, v in scope["headers"]
                   if k.decode("latin-1").lower() not in _HOP]
        named = [v for k, v in headers if k.lower() == public.user_header.lower()]
        body = b""
        # Nobody is read from before they are known; the canvas's server
        # then answers the missing name itself.
        if len(named) == 1 and named[0].strip():
            more = method == "POST"
            while more:
                part = await receive()
                if part["type"] == "http.disconnect":
                    return
                body += part.get("body", b"")
                more = part.get("more_body", False)
                if len(body) > LARGEST:
                    await say(send, 413, b"larger than the canvas reads (64 MB)")
                    return
        target = (scope.get("raw_path") or scope["path"].encode()).decode("latin-1")
        if scope.get("query_string"):
            target += "?" + scope["query_string"].decode("latin-1")

        def ask() -> Any:
            with clone.held():
                return _forward(canvas_port, method, target, headers, body)

        try:
            status, kept, answer = await anyio.to_thread.run_sync(ask)
        except (OSError, http.client.HTTPException) as exc:
            print("terrane mcp: the canvas did not answer: %s" % exc, file=sys.stderr)
            await say(send, 502, b"the canvas did not answer", method=method)
            return
        await say(send, status, answer, kept, method)

    async def app(scope: Any, receive: Any, send: Any) -> None:
        if scope["type"] != "http":
            await assistants(scope, receive, send)
            return
        path = scope["path"]
        if path == "/healthz":
            await say(send, 200, b"ok", method=scope["method"])
        elif path == "/mcp" or path.startswith("/.well-known/oauth-protected-resource"):
            await assistants(scope, receive, send)
        else:
            await canvas(scope, receive, send)

    return app
