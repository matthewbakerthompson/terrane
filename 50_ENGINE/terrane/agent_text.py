"""A diagram an assistant draws from text it writes.

The text is read and laid out by the canvas alone (`terrane.draw_text`), so
what is here only keeps the file: it writes the text on the draft, has the
canvas draw it, and notes what was drawn. That note, a short hash of each
shape, is how a later call knows a person has been at the drawing since, and
does not draw over their work without being told to.

What a text draws is drawing and not the catalog, and every reply says so. A
person may put records on the same diagram, and those are the catalog's.
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import threading
import time
from pathlib import Path
from typing import Any, Callable, Dict, Optional

from .agent import AgentError
from .agent_diagram import _folder, _open, _own, _path, _picture, _pins, _raised, _said, _write
from .draw_text import LIMIT
from .loader import read_data_file, write_whole
from .query import VIEW_DRAWINGS

#: (draft_id, text, kind) -> what `draw_text.draw` gives, or None when there
#: is no app to open or no browser to open it in.
Drawer = Callable[[str, str, str], Optional[dict]]

#: What a text can be drawn as: `estate` is a drawing of records.
KINDS = tuple(kind for kind in VIEW_DRAWINGS if kind != "estate")

# One draw or change at a time: a second call on a diagram would otherwise read
# what the first had half written, and write that back over what it drew.
# Re-entrant, since `change_diagram` holds it around what it calls here.
LOCK = threading.RLock()

# Before a draw the file is marked `from_text.waiting`. The page's save sends a
# `from_text` of its own, which takes the mark off. A canvas sends one only with
# the first save that lands after it has drawn a text, so a person moving a box
# leaves the file's, mark and all. While the mark is fresh, and from the page's
# save to the revision rising, the app holds a person's save and does not keep
# the draft (`_being_drawn` in the app's server.py), so nothing of theirs is
# written over, or over the drawing. That, and nothing about the shapes, is how a page
# that did not answer is known to have saved or not: a redraw gives the same
# keys and often the same lines, and a person may move everything meanwhile.

# The revision rises in the last write of a draw and never before it: an open
# canvas reloads when it rises, and one that loaded the new number with the old
# shapes would not reload again, and would save the old shapes over the new.


def _checked_text(text: Any) -> str:
    if not isinstance(text, str) or not text.strip():
        raise AgentError("text is what the diagram says, written as the skill shows for its kind; none was given")
    if len(text) > LIMIT:
        raise AgentError("the text is %d characters and %d is the most; draw fewer things, or two diagrams"
                         % (len(text), LIMIT))
    # The file does not keep a trailing line break, so none is sent either.
    return text.replace("\r\n", "\n").rstrip()


def shapes(data: dict) -> Dict[str, dict]:
    """Every shape and line of the diagram's own, on all its pages, by key."""
    found: Dict[str, dict] = {}
    for page in [data] + [p for p in data.get("pages") or [] if isinstance(p, dict)]:
        for item in _own(page):
            found.setdefault(str(item.get("key")), item)
    return found


def _hash(item: dict) -> str:
    canonical = json.dumps(item, sort_keys=True, separators=(",", ":"), default=str)
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()[:12]


def of_text(data: dict) -> bool:
    """Whether this diagram has a text it is drawn from, whatever else is on
    it. Not told by the hashes of a draw made here: a person's save carries
    the text without them."""
    kept = data.get("from_text")
    return isinstance(kept, dict) and bool(kept.get("text"))


def edited(data: dict) -> bool:
    """Whether a person may have changed what the text drew. What cannot be
    vouched for is asked about: a key with no hash was last written by a
    person's browser, which may hold moves of theirs, and drawing over those
    unasked loses them. A shape of theirs inside a frame the text drew counts
    too: replacing the frame removes what sits in it, with nothing else to
    show it was there."""
    kept = data.get("from_text") or {}
    keys = set(kept.get("keys") or [])
    drawn = kept.get("drawn") or {}
    now = shapes(data)
    if any(key not in now or key not in drawn or _hash(now[key]) != drawn[key] for key in keys):
        return True
    return any(keys & set(item.get("in") or []) for key, item in now.items() if key not in keys)


def text_keys(data: dict) -> set:
    """The keys of what the text drew: drawing of the text's, never a sketch
    box of anyone's."""
    return set(data["from_text"].get("keys") or []) if of_text(data) else set()


def said(data: dict, sketched: bool = False) -> str:
    """What a reply says of the text and the records of a diagram that has a
    text. `sketched` is whether it has boxes or lines beside the text's, which
    the caller says for itself. Who put a record there is not known here, so
    it is not said."""
    recorded = bool((data.get("scope") or {}).get("pin") or (data.get("scope") or {}).get("include")
                    or data.get("places"))
    stand = sum(1 for item in shapes(data).values() if item.get("stands_for"))
    if not recorded and not sketched and not stand:
        words = ("This diagram is drawing made from text: nothing on it is in the catalog. Say so when you "
                 "describe it.")
    else:
        words = "The shapes drawn from its text are not in the catalog%s. Say so when you describe them." % (
            ", but for any that stands for a record" if stand else "")
        if recorded:
            words += " The records listed on it are records of the catalog."
        if stand:
            words += " %d of its shapes and lanes %s for a record of the catalog." % (
                stand, "stands" if stand == 1 else "stand")
    if (data.get("from_text") or {}).get("waiting"):
        words += (" A draw of it did not finish, so there is no picture: send its text again, or open its link "
                  "to see what is there.")
    elif (data.get("from_text") or {}).get("pending"):
        words += (" It has not been drawn yet, so there is no picture: the text is kept, and the person's browser "
                  "draws it when they open the diagram from its link.")
    return words


def draw_diagram(root: Path, out_dir: Path, title: str, text: str, kind: str = "",
                 drawer: Optional[Drawer] = None) -> dict:
    """A new diagram of the kind asked for, or of the kind the text is, drawn
    by the canvas. A text the canvas refuses leaves no draft."""
    root, out_dir = Path(root), Path(out_dir)
    title = " ".join(str(title or "").split())
    if not title:
        raise AgentError("a diagram needs a title: a few words a person would know it by")
    kind = str(kind or "").strip().lower()
    if kind and kind not in KINDS:
        raise AgentError("there is no kind of diagram %r; kind is one of %s, or leave it out and the text says"
                         % (kind, ", ".join(KINDS)))
    text = _checked_text(text)
    slug = re.sub(r"[^a-z0-9]+", "-", title.lower()).strip("-")[:48].strip("-") or "diagram"
    mark = hashlib.sha256(("%s|%s|%r" % (title, text, time.time())).encode("utf-8")).hexdigest()[:6]
    data: Dict[str, Any] = {"view_id": "draft-%s-%s" % (slug, mark), "title": title, "category": "Application",
                            "kind": "diagram", "edges": [{"via": "interfaces"}],
                            "from_text": {"text": text, "kind": kind, "keys": [], "waiting": True}}
    if kind:
        data["drawing"] = kind
    with LOCK:
        _write(out_dir, data)
        # The exact file this call wrote, and the only one it may remove.
        path = _folder(out_dir) / ("%s.view.yaml" % data["view_id"])
        try:
            got = drawer(data["view_id"], text, kind) if drawer else None
        except BaseException:
            path.unlink()
            raise
        if got is not None and "error" in got and not got.get("unreachable"):
            path.unlink()
            return {"state": "refused", "said": got["error"]}
        now = read_data_file(path)
        # A page that ran out of time may have saved all the same, so the file
        # is asked and not the answer.
        if got is None or not _page_saved(now):
            _keep_waiting_for_a_person(out_dir, now)
        else:
            _note_what_was_drawn(out_dir, now)
        return _reply(root, out_dir, data["view_id"], got)


def change_text(root: Path, out_dir: Path, diagram: str, text: str, title: str = "", replace_edited: bool = False,
                drawer: Optional[Drawer] = None) -> dict:
    """The whole new text of a diagram, drawn in place of what the old one
    drew. A draw that does not happen leaves the file as it was."""
    root, out_dir = Path(root), Path(out_dir)
    text = _checked_text(text)
    with LOCK:
        _open(root, out_dir, diagram)
        path = _path(out_dir, diagram)
        # Read after that, which read the estate too: a person's save in that
        # half second was not seen as theirs, and was written back over.
        before_bytes, before, stat = path.read_bytes(), read_data_file(path), path.stat()
        # The file's time is when its draw began, which says whether a mark on
        # it is of a draw still going: put back, it is no newer than it was.
        was = (stat.st_atime_ns, stat.st_mtime_ns)
        data = dict(before)
        if not of_text(data):
            raise AgentError("this diagram has no text: it is made from records, so it is not changed by sending "
                             "text; send add or remove, or make a new diagram with draw_diagram")
        if replace_edited is not True and edited(data):
            raise AgentError("the shapes of this diagram are not as you last drew them: the person changed them, or "
                             "their browser drew them, and new text would draw over that; tell them so and ask, "
                             "then pass replace_edited true if they say to draw over it")
        old = before["from_text"]
        kind = str(before.get("drawing") or old.get("kind") or "")
        kind = kind if kind in KINDS else ""
        data["from_text"] = {"text": text, "kind": kind, "keys": list(old.get("keys") or []), "waiting": True}
        if title:
            data["title"] = " ".join(str(title).split())
        _write(out_dir, data)
        written = path.read_bytes()
        # A mark already there is a draw that was killed, and a refusal here
        # puts it back with the rest of the file.
        unfinished = (" An earlier draw of this diagram did not finish, so it is still not drawn."
                      if old.get("waiting") else "")
        try:
            got = drawer(diagram, text, kind) if drawer else None
        except BaseException:
            _put_back(out_dir, path, before_bytes, before, written, was)
            raise
        now = read_data_file(path)
        if got is not None and "error" in got and not got.get("unreachable"):
            _put_back(out_dir, path, before_bytes, before, written, was)
            return {"state": "refused", "said": got["error"] + unfinished}
        if got is None:
            # The old hashes stay with the old keys, so that a hand's changes
            # to what is still on the sheet are seen before the next text.
            now["from_text"] = dict(now["from_text"], drawn=dict(old.get("drawn") or {}))
            _keep_waiting_for_a_person(out_dir, now)
            return _reply(root, out_dir, diagram, got)
        if not _page_saved(now):
            _put_back(out_dir, path, before_bytes, before, written, was)
            return {"state": "refused", "said": "%s The new text was not drawn, and the diagram keeps its old text. "
                                                "Try again, or give the person its link.%s"
                                                % (got.get("error", "The page did not save."), unfinished)}
        _note_what_was_drawn(out_dir, now)
        reply = _reply(root, out_dir, diagram, got)
        theirs = set(shapes(before)) - set(old.get("keys") or [])
        # A new line may be given the key of one that went, so a key of theirs
        # that the new text now holds is one they lost.
        kept = set(shapes(now)) - set(now["from_text"].get("keys") or [])
        lost = len(theirs - kept)
        if lost:
            # Beside records, what was drawn besides the text may be a sketch
            # of the assistant's own.
            whose = "drawn beside the text, by hand or as sketch," if _pins(data) else "the person drew"
            reply["said"] += " %d of the lines and shapes %s went with what was replaced; tell them." % (lost, whose)
        return reply


def change_title(root: Path, out_dir: Path, diagram: str, title: str) -> dict:
    """A new name for a diagram made from text. The file is read and written
    with the lock held: read before a draw had saved, it would be written back
    with the shapes the draw replaced."""
    with LOCK:
        _, data = _open(root, out_dir, diagram)
        data["title"] = " ".join(str(title).split())
        data["rev"] = _raised(data)
        _write(out_dir, data)
        return _reply(root, out_dir, diagram, None)


def _page_saved(data: dict) -> bool:
    """Whether the page has saved since the file was marked."""
    return "waiting" not in (data.get("from_text") or {})


def _keep_waiting_for_a_person(out_dir: Path, data: dict) -> None:
    """A text nothing here could draw, left for the person's browser."""
    kept = dict(data["from_text"], pending=True)
    kept.pop("waiting", None)
    data["from_text"] = kept
    data["rev"] = _raised(data)
    _write(out_dir, data)


def _put_back(out_dir: Path, path: Path, before_bytes: bytes, before: dict, written: bytes, was: tuple) -> None:
    """The file as it was. Where a person's canvas saved over what was
    written here, their save stays and only the text and revision go back."""
    if path.read_bytes() == written:
        write_whole(path, before_bytes)
        os.utime(path, ns=was)
        return
    now = read_data_file(path)
    now.update({key: before.get(key) for key in ("from_text", "rev", "title")})
    _write(out_dir, now)


def _note_what_was_drawn(out_dir: Path, data: dict) -> None:
    """The hash of each shape the text drew, as the canvas saved it, and the
    revision raised: the one write that says there is a new drawing."""
    kept = dict(data.get("from_text") or {})
    kept.pop("pending", None)
    now = shapes(data)
    kept["drawn"] = {key: _hash(now[key]) for key in kept.get("keys") or [] if key in now}
    data["from_text"] = kept
    data["rev"] = _raised(data)
    _write(out_dir, data)


def _reply(root: Path, out_dir: Path, diagram: str, got: Optional[dict]) -> dict:
    model, data = _open(root, out_dir, diagram)
    # The file is written by now, so a picture that cannot be made is said and
    # is not a refusal, which would read as nothing having changed.
    unpictured = ""
    try:
        svg = _picture(root, model, data)
    except Exception as exc:
        svg, unpictured = "", " There is no picture of it here (%s); the link shows it." % exc
    reply = _said(out_dir, data, svg)
    reply["said"] += unpictured
    if got is not None and got.get("unreachable") and not reply["drawn"]:
        reply["said"] = "%s %s" % (got["error"], reply["said"])
    return reply
