"""The canvas drawn from text without a person.

The only reader of a diagram's text, and the only layout of what it says,
are the canvas's own (`drawFromText` in the app's `canvas.js`): a second one
here would draw something else. So the app's page is opened on the draft in
a headless browser, asked to draw the text, and it saves the diagram itself.
Nothing else in the engine knows that a browser is how this is done.

One browser for the process, opened by the first draw and kept for the next;
a tab a draw, closed after it; one draw at a time.

A caller who asks for a kind has the text read before it is drawn, so one of
another kind changes nothing. The canvas's `textKind` reads it with the
draft's `drawing:` already set, and leans on that for a text that could be
read two ways: on a draft that says it is an entity or a sequence diagram,
boxes and lines read as that kind.
"""

from __future__ import annotations

import atexit
import json
import threading
import time
from typing import Optional
from urllib.parse import quote

from .draw.browser import Chrome, Page, browser_path

#: The longest text a caller should send; refused by the caller, before a
#: browser is opened.
LIMIT = 20000
#: Seconds one draw is given: the page to load, the canvas to come up and the
#: text to be drawn and saved. Starting the browser has its own limit.
TIMEOUT = 30.0
#: Seconds from a draw being asked for to its answer, at the most: the browser
#: may take thirty of its own to start. A file marked as being drawn for longer
#: was left so by a server that was killed.
LONGEST = 2 * TIMEOUT + 5

#: The canvas keeps a diagram's kind and text in the browser's storage, by the
#: diagram's id. The browser is this module's own and is kept between draws,
#: so without this a draft was drawn by what an earlier draw of it had left
#: there, over what its file says.
_FORGET = "try { localStorage.clear(); } catch (e) {}"

#: The kinds a text says it is by how it is written. A cloud diagram and a
#: flow chart are both boxes and lines, and neither says which it is.
_WRITTEN = ("er", "uml", "sequence", "process")
_NAMES = {
    "cloud": "a cloud architecture diagram", "er": "an entity relationship diagram",
    "uml": "a UML class diagram", "sequence": "a sequence diagram",
    "process": "a process diagram", "flow": "a flow chart", "": "boxes and lines",
}

_LOCK = threading.Lock()
_browser: Optional[Chrome] = None


class NoBrowser(Exception):
    """This machine has no Chrome or Edge that will start."""


def draw(app_url: str, draft_id: str, text: str, kind: str = "") -> dict:
    """Draw `text` on the diagram `draft_id` of the app at `app_url`:
    `{"keys": [...], "kind": "er", "reads": "er"}` once it is drawn and saved,
    or `{"error": "..."}` for a text the canvas refuses, with nothing saved.
    `kind` is the one asked for: a text that reads as another is refused the
    same way, with what it `reads` as and what was `asked`.
    A page that does not load or come up, or `TIMEOUT` passing, is
    `{"error": ..., "unreachable": True}`. Raises `NoBrowser`."""
    if not browser_path():
        raise NoBrowser("no Chrome or Edge found; set TERRANE_CHROME to a chrome.exe or msedge.exe")
    with _LOCK:
        browser, page = _tab()
        if page is None:
            return _unreachable("The headless browser did not open a page.")
        try:
            return _draw_on(page, app_url.rstrip("/") + "/#draw=" + quote(draft_id), text, kind)
        except TimeoutError:
            return _unreachable("The diagram was not drawn in %.0f seconds." % TIMEOUT)
        except (OSError, RuntimeError, ValueError) as exc:
            return _unreachable("The diagram's page failed: %s" % exc)
        finally:
            browser.close_page(page)


def close() -> None:
    """End the kept browser; safe to call when none was opened."""
    with _LOCK:
        _discard()


atexit.register(close)


def _draw_on(page: Page, url: str, text: str, kind: str) -> dict:
    deadline = time.monotonic() + TIMEOUT

    def left() -> float:
        return max(deadline - time.monotonic(), 0.01)

    # Opened a second time before giving up: one file of the page that did not
    # load, on a busy machine, is a page with no canvas, and nothing has been
    # drawn or saved yet. By way of a blank page, since going to an address
    # that differs from this one by nothing loads nothing.
    for again in (False, True):
        if again:
            page.send("Page.navigate", url="about:blank")
        # An address nothing answers at is said at once, not waited out.
        failed = page.send("Page.navigate", url=url).get("errorText")
        if failed:
            return _unreachable("The diagram's page did not load: %s" % failed)
        page.wait_for("!!window.TerraneCanvasReady", timeout=left())
        if page.await_js("window.TerraneCanvasReady", left()):
            break
    else:
        return _unreachable("The canvas did not open the diagram.")
    reads = page.evaluate("window.TerraneApp.Canvas.textKind(%s)" % json.dumps(text))
    if _another_kind(kind, reads):
        return {"error": "The text reads as %s, and %s was asked for; send text of that kind, or ask for "
                         "the kind the text is." % (_NAMES[reads], _NAMES[kind]),
                "reads": reads, "asked": kind}
    drawn = page.await_js("window.TerraneApp.Canvas.drawTextAndSave(%s)" % json.dumps(text), left())
    return drawn if "error" in drawn else dict(drawn, reads=reads)


def _another_kind(asked: str, reads: str) -> bool:
    if asked in _WRITTEN:
        return reads != asked
    return asked in ("cloud", "flow") and reads in _WRITTEN


def _unreachable(why: str) -> dict:
    return {"error": why, "unreachable": True}


def _tab():
    """The kept browser and a new tab of it. A browser that has gone, or no
    longer answers, is started again once; None for the tab if that one does
    not give one either."""
    for _ in range(2):
        browser = _running()
        try:
            return browser, browser.page("about:blank", init_script=_FORGET)
        except (OSError, RuntimeError, ValueError):
            _discard()
    return None, None


def _running() -> Chrome:
    global _browser
    if _browser is not None and _browser.process is not None and _browser.process.poll() is not None:
        _discard()
    if _browser is None:
        browser = Chrome()
        try:
            browser.__enter__()
        except (OSError, RuntimeError) as exc:
            # Not entered, so nothing else would end it or remove its profile.
            browser.__exit__(None, None, None)
            raise NoBrowser("the browser would not start: %s" % exc) from None
        _browser = browser
    return _browser


def _discard() -> None:
    global _browser
    browser, _browser = _browser, None
    if browser is not None:
        browser.__exit__(None, None, None)
