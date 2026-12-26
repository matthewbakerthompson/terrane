"""A diagram an agent makes for a person to go on editing.

A picture in a reply is finished the moment it is sent, and nobody's
diagram is. So what an agent makes here is a drawing that stays open: a
view in the canvas's own format, the one the app writes, with the
catalog's records pinned on it by id and, beside them, things that are
only drawing (`annotations`): a box for something nobody has recorded, a
note, a line. The person changes it by hand on the canvas or by asking,
and both change the same file.

It is a draft. It is kept under the server's output folder and never in
the estate, so an agent still writes nothing to the catalog or its views;
keeping a diagram in the estate is a person's act, on the canvas.

A box that is only drawing is said to be, everywhere it is named. It can
be proposed (`promote_sketch`): the proposal goes the way every new record
goes, and once the record is in the catalog the box becomes it.

A diagram can also be drawn from text the assistant writes, with no record
on it at all; what that takes is in `terrane.agent_text`.
"""

from __future__ import annotations

import hashlib
import json
import re
import time
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple

from .agent import AgentError, _checked_subject, _view, propose_change
from .loader import read_data_file, write_whole
from .model import load
from .schema import ENTITY_TYPES
from .sketch import yaml_text

#: A draft's id: what the title says, and six characters so two of one
#: title are two diagrams.
_DIAGRAM = re.compile(r"^draft-[a-z0-9]+(?:-[a-z0-9]+)*$")

#: A sketch box's key, when whoever draws it names it.
_KEY = re.compile(r"^[a-z][a-z0-9]*(?:-[a-z0-9]+)*$")

#: What a sketch box may be: a box, a note or plain text. Frames, lanes
#: and the rest are the canvas's to draw, by hand.
SKETCH_ROLES = ("shape", "note", "text")

#: The key order the canvas writes a diagram's file in, so a file changed
#: here and one changed there differ only in what changed.
_ORDER = ("view_id", "title", "page", "description", "category", "section", "status", "drawing", "kind", "look", "saved_styles", "layers",
          "groups", "places", "layout", "node_label", "group_by", "scope", "edges", "style", "limits",
          "from_text", "rev")
_LAST = ("annotations", "positions", "pages")

_BOX = (180, 64)
_GAP = 24


def _folder(out_dir: Path) -> Path:
    return Path(out_dir) / "diagrams"


def _path(out_dir: Path, diagram: Any) -> Path:
    if not isinstance(diagram, str) or not _DIAGRAM.match(diagram):
        raise AgentError("%r is not a diagram's id; make_diagram gives one, as draft-card-servicing-0a1b2c"
                         % (diagram,))
    path = _folder(out_dir) / ("%s.view.yaml" % diagram)
    if not path.is_file():
        raise AgentError("there is no diagram %s here; make one with make_diagram" % diagram)
    return path


def _ordered(data: dict) -> dict:
    out = {key: data[key] for key in _ORDER if data.get(key) not in (None, "", [], {})}
    out.update({key: value for key, value in data.items() if key not in _ORDER and key not in _LAST
                and value not in (None, "", [], {})})
    out.update({key: data[key] for key in _LAST if data.get(key) not in (None, "", [], {})})
    return out


def _write(out_dir: Path, data: dict) -> None:
    folder = _folder(out_dir)
    folder.mkdir(parents=True, exist_ok=True)
    write_whole(folder / ("%s.view.yaml" % data["view_id"]), yaml_text(_ordered(data)).encode("utf-8"))


def _notes_path(out_dir: Path, diagram: str) -> Path:
    return _folder(out_dir) / ("%s.json" % diagram)


def _promoted(out_dir: Path, diagram: str) -> Dict[str, dict]:
    path = _notes_path(out_dir, diagram)
    return (json.loads(path.read_text(encoding="utf-8")).get("promoted") or {}) if path.is_file() else {}


def _keep_promoted(out_dir: Path, diagram: str, promoted: Dict[str, dict]) -> None:
    _notes_path(out_dir, diagram).write_text(json.dumps({"promoted": promoted}, indent=2), encoding="utf-8")


def _svg(root: Path, model, data: dict, sheet: bool = True, faces: bool = True) -> str:
    """The diagram drawn, as the app draws it: the same resolve, the same
    painter, what was moved by hand where it was put."""
    from . import places
    from .blocks import load_components
    from .draw import Undrawable, render_svg
    from .estate import views_of
    from .icons import IconMap, web_dir
    from .palette import Palette
    from .payload import graph_payload
    from .query import ViewError, parse_view
    from .quick import _fonts, shipped_root

    shipped = shipped_root()
    web = web_dir(root) or web_dir(shipped) or shipped / "web"
    icons = IconMap(web)
    try:
        view = places.attach(parse_view(dict(data), Path("%s.view.yaml" % data["view_id"])), views_of(root))
        payload = graph_payload(model, view, Palette(model.config.get("palette")), icons, load_components(root))
        return render_svg(payload, icon_loader=icons.read, font_loader=_fonts(web) if faces else None,
                          sheet=sheet, model_name=str(model.config.get("name") or ""))
    except (ViewError, Undrawable) as exc:
        raise AgentError("the diagram could not be drawn: %s" % exc) from exc


def _picture(root: Path, model, data: dict, **how: bool) -> str:
    """The drawing, or "" for a diagram from text with nothing to show: one
    waiting to be drawn has at most the picture of its old text, which would
    pass for the new one."""
    from . import agent_text

    if agent_text.of_text(data):
        empty = not _own(data) and not _pins(data) and not data.get("places")
        if data["from_text"].get("pending") or data["from_text"].get("waiting") or empty:
            return ""
    return _svg(root, model, data, **how)


def _raised(data: dict) -> int:
    """The revision after this write. An open canvas reloads when it rises,
    so every write an assistant's tool makes to a diagram raises it."""
    return int(data.get("rev") or 0) + 1


def _pins(data: dict) -> List[str]:
    return [str(i) for i in ((data.get("scope") or {}).get("pin") or [])]


def _own(data: dict) -> List[dict]:
    return [a for a in (data.get("annotations") or []) if isinstance(a, dict)]


def _said(out_dir: Path, data: dict, svg: str) -> dict:
    """What a diagram holds, for whoever asked: the records on it, and
    what is only drawing, each named for what it is."""
    from . import agent_text

    diagram = data["view_id"]
    file = _folder(out_dir) / ("%s.svg" % diagram)
    if svg:
        file.write_text(svg, encoding="utf-8")
    # A diagram can have records on it, a text, or both, and each is named
    # for what it is: what the text drew is never listed as sketch.
    textual = agent_text.text_keys(data)
    promoted = _promoted(out_dir, diagram)
    own = [a for a in _own(data) if a.get("key") not in textual]
    sketch = [{"key": a["key"], "label": str(a.get("label") or ""), "in_catalog": False,
               "proposal": (promoted.get(a["key"]) or {}).get("proposal", "")}
              for a in own if a.get("role") != "line"]
    lines = [{"key": a["key"], "from": a.get("from"), "to": a.get("to"), "label": str(a.get("label") or "")}
             for a in own if a.get("role") == "line"]
    has_text = agent_text.of_text(data)
    said = ""
    if sketch or lines:
        # A box beside a text with no records is not one promote_sketch takes.
        said = ("%d box(es) and %d line(s) on this diagram are only drawing: they are not in the catalog, and no "
                "other diagram shows them. Say so when you describe it; %s proposes one for the catalog"
                % (len(sketch), len(lines), "propose_change" if has_text and not _pins(data) else "promote_sketch"))
    reply = {"state": "drawn", "diagram": diagram, "title": str(data.get("title") or ""), "records": _pins(data),
             "sketch": sketch, "lines": lines, "said": said}
    if svg:
        reply["file"] = str(file)
    if has_text:
        kept = data["from_text"]
        words = agent_text.said(data, sketched=bool(sketch or lines))
        reply.update(kind=str(data.get("drawing") or kept.get("kind") or ""), text=kept["text"],
                     drawn=not (kept.get("pending") or kept.get("waiting")), edited=agent_text.edited(data),
                     said=" ".join(part for part in (words, said) if part))
    return reply


def _checked_ids(model, records: Any, what: str) -> List[str]:
    if isinstance(records, (str, bytes)) or not isinstance(records, (list, tuple)):
        raise AgentError("%s is a list of record ids, from search_catalog" % what)
    out: List[str] = []
    for entity_id in records:
        if not isinstance(entity_id, str) or model.find(entity_id) is None:
            raise AgentError("the catalog has no record %r, so it cannot be put on a diagram as a record; find the "
                             "id with search_catalog, or draw it as a sketch box, which is only drawing"
                             % (entity_id,))
        if entity_id not in out:
            out.append(entity_id)
    return out


def make_diagram(root: Path, out_dir: Path, title: str, records: Sequence[str] = (), view: str = "",
                 subject: str = "") -> dict:
    """A new diagram: the records a view draws (and how it draws them), or
    records named one by one, pinned so that each can be taken off and
    others put on. What comes back is its id, which every later change
    takes, and its picture."""
    from .query import ViewError, bind, resolve

    root, out_dir = Path(root), Path(out_dir)
    title = " ".join(str(title or "").split())
    if not title:
        raise AgentError("a diagram needs a title: a few words a person would know it by")
    model = load(root)
    data: Dict[str, Any] = {"title": title, "category": "Application", "kind": "diagram",
                            "edges": [{"via": "interfaces"}]}
    pins: List[str] = []
    if view:
        found = _view(root, str(view))
        values = _checked_subject(model, found, str(subject or ""))
        try:
            graph = resolve(model, bind(found, values, model) if values else found)
        except ViewError as exc:
            raise AgentError("%s could not be read: %s" % (found.view_id, exc)) from exc
        pins = [str(node.key) for node in graph.nodes if model.find(str(node.key)) is not None]
        if not pins:
            raise AgentError("%s draws no record%s, so there is nothing to start a diagram from"
                             % (found.view_id, " for %s" % subject if subject else ""))
        # Drawn as the view drew them: its lines, its boundaries, its direction.
        data.update(category=found.category, edges=[dict(e) for e in found.edges] or data["edges"])
        for key, value in (("group_by", list(found.group_by)), ("layout", found.layout),
                           ("node_label", found.node_label), ("style", dict(found.style or {}))):
            if value:
                data[key] = value
    pins += [i for i in _checked_ids(model, records or [], "records") if i not in pins]
    if not pins:
        raise AgentError("a diagram starts from a view (view, and subject where the view is about one record) or "
                         "from records (records); sketch boxes are added to it after, with change_diagram")
    data["scope"] = {"pin": pins}
    slug = re.sub(r"[^a-z0-9]+", "-", title.lower()).strip("-")[:48].strip("-") or "diagram"
    mark = hashlib.sha256(("%s|%s|%r" % (title, ",".join(pins), time.time())).encode("utf-8")).hexdigest()[:6]
    data["view_id"] = "draft-%s-%s" % (slug, mark)
    svg = _svg(root, model, data)
    _write(out_dir, data)
    return _said(out_dir, data, svg)


def draw_diagram(root: Path, out_dir: Path, title: str, text: str, kind: str = "", drawer=None) -> dict:
    """A new diagram from text (`terrane.agent_text.draw_diagram`)."""
    from . import agent_text

    return agent_text.draw_diagram(root, out_dir, title, text, kind, drawer)


def _settle(out_dir: Path, model, data: dict) -> bool:
    """A sketch box whose proposal was approved becomes the record it was
    proposed as: pinned in the box's place, the lines that were proposed
    with it left to the catalog's own, any other line moved onto the
    record. True when something changed."""
    diagram = data["view_id"]
    promoted = _promoted(out_dir, diagram)
    changed = False
    for key, was in list(promoted.items()):
        if model.get(was["type"], was["id"]) is None:
            continue
        own = []
        for item in _own(data):
            if item["key"] == key:
                continue
            if item.get("role") == "line" and key in (item.get("from"), item.get("to")):
                interface = (was.get("lines") or {}).get(item["key"])
                if interface and model.get("interfaces", interface) is not None:
                    continue
                item = dict(item, **{end: was["id"] for end in ("from", "to") if item.get(end) == key})
            own.append(item)
        data["annotations"] = own
        pins = _pins(data)
        if was["id"] not in pins:
            pins.append(was["id"])
        data.setdefault("scope", {})["pin"] = pins
        del promoted[key]
        changed = True
    if changed:
        _keep_promoted(out_dir, diagram, promoted)
        data["rev"] = _raised(data)
        _write(out_dir, data)
    return changed


def _open(root: Path, out_dir: Path, diagram: Any) -> Tuple[Any, dict]:
    path = _path(Path(out_dir), diagram)
    data = read_data_file(path)
    if not isinstance(data, dict) or data.get("view_id") != diagram:
        raise AgentError("the file of diagram %s is not a diagram any more; make a new one with make_diagram"
                         % diagram)
    model = load(Path(root))
    if _promoted(Path(out_dir), diagram):
        # Settling writes the file, so it waits for a draw in progress and
        # reads again what that left.
        from . import agent_text

        with agent_text.LOCK:
            data = read_data_file(path)
            _settle(Path(out_dir), model, data)
    return model, data


def read_diagram(root: Path, out_dir: Path, diagram: str) -> dict:
    """The diagram as it is now, drawn again: what a person moved, added
    or took off on the canvas since it was made is in the file, and so here."""
    model, data = _open(root, out_dir, diagram)
    return _said(Path(out_dir), data, _picture(Path(root), model, data))


def diagram_panel(root: Path, out_dir: Path, diagram: str) -> dict:
    """The diagram for the page that shows it in a chat: what
    `read_diagram` says, and the drawing itself as text, since the page has
    no disk to read a path from. Without the sheet's title block, which the
    page says itself, and without the faces, which a client does not let
    such a page load."""
    model, data = _open(root, out_dir, diagram)
    said = _said(Path(out_dir), data, _picture(Path(root), model, data))
    said["svg"] = _picture(Path(root), model, data, sheet=False, faces=False)
    return said


def _free_corner(root: Path, model, data: dict) -> Tuple[float, float]:
    """Where the next sketch box goes: under the drawing, right of the
    sketch boxes already there, so it lands on nothing."""
    plain = dict(data)
    plain.pop("annotations", None)
    found = re.search(r'viewBox="\s*[-\d.]+[\s,]+[-\d.]+[\s,]+([\d.]+)[\s,]+([\d.]+)',
                      _svg(root, model, plain, sheet=False)[:2000])
    under = (float(found.group(2)) if found else 0.0) + _GAP
    right = 0.0
    for item in _own(data):
        at, size = item.get("at"), item.get("size")
        if (item.get("role") != "line" and not item.get("in") and isinstance(at, list) and isinstance(size, list)
                and at[1] + size[1] >= under):
            right = max(right, at[0] + size[0] + _GAP)
            under = min(under, at[1]) if at[1] >= under - _GAP else under
    return right, under


def _next_key(data: dict, stem: str) -> str:
    taken = {str(item.get("key")) for item in _own(data)}
    n = 1
    while "%s-%d" % (stem, n) in taken:
        n += 1
    return "%s-%d" % (stem, n)


def change_diagram(root: Path, out_dir: Path, diagram: str, add: Sequence[str] = (), remove: Sequence[str] = (),
                   title: str = "", sketch: Sequence[dict] = (), connect: Sequence[dict] = (),
                   remove_sketch: Sequence[str] = (), text: str = "", replace_edited: bool = False,
                   drawer=None) -> dict:
    """Change a diagram and draw it again: records put on (`add`) or taken
    off (`remove`), a new title, sketch boxes (`sketch`, each a label) and
    sketch lines (`connect`, each from one thing on the diagram to
    another) drawn on it, or sketch things taken off by key. A diagram that
    has a text is given its whole new text (`text`), in a call of its own; one
    with a text and no records takes nothing else but a title. Nothing here
    touches the catalog: taking a record off a diagram leaves the record."""
    from . import agent_text

    # Held from the first read: what kind of diagram this is, and what is in
    # it, must not be read while a draw on it is half written.
    with agent_text.LOCK:
        return _changed(Path(root), Path(out_dir), diagram, add, remove, title, sketch, connect, remove_sketch,
                        text, replace_edited, drawer)


def _changed(root: Path, out_dir: Path, diagram: str, add, remove, title: str, sketch, connect, remove_sketch,
             text: str, replace_edited: bool, drawer) -> dict:
    from . import agent_text

    pieces = add or remove or sketch or connect or remove_sketch
    model, data = _open(root, out_dir, diagram)
    has_text = agent_text.of_text(data)
    if text and pieces:
        raise AgentError("one call sends a diagram's new text (text) or changes what is on it (add, remove, sketch, "
                         "connect, remove_sketch), not both; ask for one and then the other")
    text_alone = has_text and not _pins(data)
    if pieces and text_alone:
        raise AgentError("this diagram is drawn from its text and has no records on it, so it is changed by sending "
                         "its whole text again (text)")
    if text:
        return agent_text.change_text(root, out_dir, diagram, text, title, replace_edited, drawer)
    if replace_edited:
        raise AgentError("replace_edited goes with text, the new text of a diagram made from text")
    if text_alone:
        if not title:
            raise AgentError("a diagram made from text is changed by sending its whole text again (text), or "
                             "its title")
        return agent_text.change_title(root, out_dir, diagram, title)
    pins = _pins(data)
    for entity_id in _checked_ids(model, remove or [], "remove"):
        if entity_id not in pins:
            raise AgentError("%s is not on this diagram, so it cannot be taken off; the records on it are %s"
                             % (entity_id, ", ".join(pins) or "none"))
        pins.remove(entity_id)
    pins += [i for i in _checked_ids(model, add or [], "add") if i not in pins]
    data.setdefault("scope", {})["pin"] = pins
    if title:
        data["title"] = " ".join(str(title).split())
    own = _own(data)
    for key in remove_sketch or []:
        if key in agent_text.text_keys(data):
            raise AgentError("%r was drawn by the diagram's text, not sketched; change it by sending new text (text)"
                             % (key,))
        if not any(item["key"] == key for item in own):
            raise AgentError("there is no sketch box or line %r on this diagram; read_diagram lists them" % (key,))
        own = [item for item in own if item["key"] != key
               and not (item.get("role") == "line" and key in (item.get("from"), item.get("to")))]
    data["annotations"] = own
    if sketch:
        if isinstance(sketch, (str, bytes, dict)) or not all(isinstance(box, dict) for box in sketch):
            raise AgentError("sketch is a list of boxes, each with a label")
        x, y = _free_corner(root, model, data)
        for box in sketch:
            label = " ".join(str(box.get("label") or "").split())
            role = str(box.get("role") or "shape")
            if not label or role not in SKETCH_ROLES:
                raise AgentError("a sketch box has a label, and is a %s" % " or a ".join(SKETCH_ROLES))
            key = box.get("key")
            if key is None:
                key = _next_key(data, "sk")
            elif (not isinstance(key, str) or not _KEY.match(key) or model.find(key) is not None
                  or any(item["key"] == key for item in own)):
                # A caller may name its box, to draw a line to it in the same
                # asking; not with a name that is taken, or that is a record's.
                raise AgentError("%r cannot be a sketch box's key: a key is a short name in small letters, digits "
                                 "and hyphens that nothing on the diagram has, or leave it out and one is given"
                                 % (key,))
            own.append({"key": key, "role": role, "label": label, "at": [round(x), round(y)], "size": list(_BOX)})
            data["annotations"] = own
            x += _BOX[0] + _GAP
    if connect:
        if isinstance(connect, (str, bytes, dict)) or not all(isinstance(line, dict) for line in connect):
            raise AgentError("connect is a list of lines, each with from and to")
        on = set(pins) | {item["key"] for item in own if item.get("role") != "line"}
        # A sketch box by what it says, where one box says it: what a person calls it.
        said: Dict[str, List[str]] = {}
        for item in own:
            if item.get("role") != "line":
                said.setdefault(str(item.get("label") or "").lower(), []).append(item["key"])
        for line in connect:
            ends = [line.get("from"), line.get("to")]
            for at, end in enumerate(ends):
                named = said.get(end.lower(), []) if isinstance(end, str) and end not in on else []
                if len(named) == 1:
                    ends[at] = end = named[0]
                if not isinstance(end, str) or end not in on:
                    raise AgentError("a sketch line runs from one thing on the diagram to another, each a record "
                                     "id, a sketch box's key or its label; %r is not on it" % (end,))
            item = {"key": _next_key(data, "ln"), "role": "line", "from": ends[0], "to": ends[1]}
            if line.get("label"):
                item["label"] = " ".join(str(line["label"]).split())
            own.append(item)
            data["annotations"] = own
    if not pins and not own:
        raise AgentError("that would leave the diagram with nothing on it")
    # With its last record gone it is a diagram of its text alone, which takes
    # no sketch, and what was sketched on it could not be changed or taken off.
    if remove and not pins and agent_text.of_text(data):
        raise AgentError("that would take the last record off a diagram that also has a text; to put another record "
                         "in its place, send add and remove in one call")
    # Not the plain drawing: a text still waiting would be pictured as its old shapes.
    svg = _picture(root, model, data)
    data["rev"] = _raised(data)
    _write(out_dir, data)
    return _said(out_dir, data, svg)


def _an_id(model, type_name: str, label: str) -> str:
    """An id for a new record of this type, in the way its type's ids go:
    the prefix most of them start with, and the name in capitals."""
    pk = ENTITY_TYPES[type_name].pk
    counts: Dict[str, int] = {}
    for record in model.all_of(type_name):
        prefix = str(record.get(pk) or "").split("-")[0]
        if prefix:
            counts[prefix] = counts.get(prefix, 0) + 1
    prefix = max(counts, key=lambda p: (counts[p], p)) if counts else type_name[:3].upper()
    return "%s-%s" % (prefix, re.sub(r"[^A-Z0-9]+", "-", label.upper()).strip("-") or "NEW")


def promote_sketch(root: Path, out_dir: Path, diagram: str, key: str, type: str = "systems", id: str = "",
                   fields: Optional[dict] = None, owner: str = "", requester: str = "",
                   same: Optional[Dict[str, str]] = None, new: Sequence[str] = ()) -> dict:
    """Propose a sketch box as a record of the catalog, with the sketch
    lines between it and systems as the connections they stand for. It is
    `propose_change`, so what comes back is what that gives: a question
    for the person, a refusal, or a proposal ready to be approved. The box
    stays a sketch until the record is in the catalog, and is then it."""
    root, out_dir = Path(root), Path(out_dir)
    model, data = _open(root, out_dir, diagram)
    from . import agent_text

    # With no records on it, all it holds is its text's, drawn again whole by
    # the next one: there is no sketch, and nowhere for a record to go.
    if agent_text.of_text(data) and not _pins(data):
        raise AgentError("this diagram is made from text and has no sketch boxes to promote; propose the record "
                         "itself with propose_change")
    if key in agent_text.text_keys(data):
        raise AgentError("%r was drawn by the diagram's text, not sketched; propose the record with propose_change"
                         % (key,))
    box = next((item for item in _own(data) if item["key"] == key and item.get("role") != "line"), None)
    if box is None:
        raise AgentError("there is no sketch box %r on this diagram; read_diagram lists them" % (key,))
    # Promoted, a class's lines were settled onto the record's id, and a
    # relationship that ends at a record does not load.
    if box.get("shape") == "class":
        raise AgentError("%s is a class, which is drawn on its diagram and is not a record of the catalog, so it "
                         "cannot be promoted; a sketch box can" % key)
    if type not in ENTITY_TYPES:
        return {"state": "refused", "problems": ["the catalog has no record type %r, and a proposal cannot add one; "
                                                 "its types are %s" % (type, ", ".join(ENTITY_TYPES))]}
    label = str(box.get("label") or key)
    entity_id = str(id or _an_id(model, type, label))
    record = dict(fields or {})
    record.setdefault("name", label)
    record[ENTITY_TYPES[type].pk] = entity_id
    records: Dict[str, List[dict]] = {type: [record]}
    lines: Dict[str, str] = {}
    if type == "systems":
        for item in _own(data):
            if item.get("role") != "line" or key not in (item.get("from"), item.get("to")):
                continue
            ends = [entity_id if end == key else end for end in (item.get("from"), item.get("to"))]
            if all(isinstance(end, str) and (end == entity_id or model.get("systems", end)) for end in ends):
                short = [end.split("-", 1)[-1] for end in ends]
                interface = {"interface_id": "INT-%s-%s" % (short[0], short[1]), "source_system_id": ends[0],
                             "target_system_id": ends[1]}
                records.setdefault("interfaces", []).append(interface)
                lines[item["key"]] = interface["interface_id"]
    result = propose_change(root, out_dir, records, same=same, new=new, owner=owner, requester=requester)
    result["diagram"] = diagram
    if result.get("state") == "ready":
        promoted = _promoted(out_dir, diagram)
        promoted[key] = {"proposal": result["proposal"], "type": type, "id": (same or {}).get(entity_id, entity_id),
                         "lines": lines}
        _keep_promoted(out_dir, diagram, promoted)
        result["said"] = ("the sketch box %r is proposed as %s and stays a sketch on the diagram until the catalog's "
                          "owner approves it; nothing is written to the catalog" % (label, entity_id))
    return result
