"""Local web app for the architecture model.

Standard library only, binds to loopback, no outbound calls. It reads the model
in `10_MODEL/`, serves it as a graph you can pan around, and writes edits back
as YAML files that look like something a person would have written.

The point is that editing the model and looking at the model are the same
activity. A model you can only change from a command line gets changed by one
person; a model you can change in a browser gets changed by the team that owns
the systems, which is the only way it stays current.

    python 80_APP/app/server.py --port 8020
"""

from __future__ import annotations

import argparse
import contextlib
import hashlib
import json
import logging
import mimetypes
import os
import re
import sys
import threading
import time
import traceback
from collections import Counter
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Tuple
from urllib.parse import parse_qs, unquote, urlencode, urlparse

APP_DIR = Path(__file__).resolve().parent
REPO_ROOT = APP_DIR.parents[1]
WEB_DIR = APP_DIR.parent / "web"

sys.path.insert(0, str(REPO_ROOT / "50_ENGINE"))

from terrane import exports, impact as impact_module, importer, validate  # noqa: E402
from terrane import icons as icons_module  # noqa: E402
from terrane import sources as sources_module  # noqa: E402
from terrane import records as records_module  # noqa: E402
from terrane import regroup as regroup_module  # noqa: E402
from terrane import places as places_module  # noqa: E402
from terrane import levels as levels_module  # noqa: E402
from terrane import needs as needs_module  # noqa: E402
from terrane import search as search_module  # noqa: E402
from terrane import match as match_module  # noqa: E402
from terrane.connections import kind_of, load_connections, sorted_by_kind  # noqa: E402
from terrane.archetype import ArchetypeError, expand, parse_archetype  # noqa: E402
from terrane.blocks import LibraryError, load_blocks, load_components, offered  # noqa: E402
from terrane.blocks import expand as block_expand  # noqa: E402
from terrane.loader import ModelFileError, parse_data_text, read_data_file, write_whole  # noqa: E402
from terrane import draw_text  # noqa: E402
from terrane.model import ModelError, load  # noqa: E402
from terrane import rollup as rollup_module  # noqa: E402
from terrane import placements as placements_module  # noqa: E402
from terrane import dictionary as dictionary_module  # noqa: E402
from terrane import team as team_module  # noqa: E402
from terrane.outlines import FRAMEWORKS_COLUMN, OutlineError, framework_cells, load_outlines, outline_of  # noqa: E402
from terrane import assessment as assessment_module  # noqa: E402
from terrane.schema import SCALE_BASIS, SCALE_EVIDENCE  # noqa: E402
from terrane.palette import TONES, Palette  # noqa: E402
from terrane.estate import is_shipped_view, views_of  # noqa: E402
from terrane.shipped import sample_inventory  # noqa: E402
from terrane.query import VIEW_CATEGORIES, VIEW_STATUSES, ViewError, bind, load_views, parse_view  # noqa: E402
from terrane.query import render_targets, resolve, subject_slug  # noqa: E402
from terrane.render_mermaid import render as render_mermaid  # noqa: E402
from terrane.render_mermaid import render_markdown, render_timeline  # noqa: E402
from terrane.render_sequence import all_flows, steps_for  # noqa: E402
from terrane.render_sequence import render as render_sequence  # noqa: E402
from terrane.render_structurizr import render_workspace  # noqa: E402
from terrane.schema import ENTITY_TYPES, RELATION_TYPES  # noqa: E402
from terrane.importer import LIST_FIELDS, _yaml_scalar as _yaml_value  # noqa: E402
from terrane.blocks import PATTERN_STATUS, load_patterns  # noqa: E402
from terrane.answers import adopted_patterns, estate_answers  # noqa: E402
from terrane.adoption import candidates as shape_candidates, drifts as shape_drifts  # noqa: E402
from terrane.cmdb import KINDS as CMDB_KINDS, load_field_sot, read_ci_exports, sample_exports  # noqa: E402
from terrane.cmdb import exports_in as cmdb_exports_in, set_aside_sentence as cmdb_set_aside_sentence  # noqa: E402
from terrane.cmdb import reconcile as reconcile_cmdb  # noqa: E402
from terrane.archetype import landing_providers  # noqa: E402
from terrane.build_types import BuildTypeError, load_build_types, uses_by_build_types  # noqa: E402
from terrane.archetype import (  # noqa: E402
    ArchetypeError as _ArchetypeError,
    effective_bind,
    landing_providers,
    landing_zone_gaps,
    landing_zone_index,
    resolve_kind,
)
from terrane.modules import (  # noqa: E402
    MODULES_DIR, ModuleError, load_modules, members_of, parse_module, provided_count, uses_of,
)
from terrane.archetype import ARCHETYPES_DIR  # noqa: E402
from terrane.library import (  # noqa: E402
    LAYER_FOLDERS, REPLACES, LibraryRoot, library_of, library_roots, own_root,
    shown as _shown,
    summary as library_summary,
)
from terrane.sketch import (  # noqa: E402
    SketchError, guess_slug, module_text_from_sketch, view_text_from_sketch,
)
from terrane.compose import (  # noqa: E402
    keep_comments,
    ASSEMBLED_HEADER, shaped_header, shaped_text,
    VOCABULARY, ComposeError, archetype_text_from_parts, assembled_text, blocks_needed, inline_shape,
)
from terrane.sketch import dump_yaml, yaml_text  # noqa: E402
from terrane.annotations import AnnotationError, estate_styles  # noqa: E402
from terrane.draw import Undrawable, drawing_mode, render_svg  # noqa: E402
from terrane.icons import IconMap  # noqa: E402
from terrane.payload import GOVERNANCE_EDGES, PLATFORM_EDGES, graph_payload  # noqa: E402,F401
from terrane.payload import edge_style as _edge_style  # noqa: E402,F401

_LOCK = threading.Lock()

_LOG = logging.getLogger("terrane.app")

#: What an id is when it becomes a file's name. It ends on a letter, a digit,
#: `_` or `-`, holds no `..`, and `\Z` rather than `$`: `x.` passed the old
#: pattern and wrote `x..yaml`, a name the eye reads as a way up, and `$`
#: let a trailing newline in.
SAFE_ID = re.compile(r"^(?!.*\.\.)[A-Za-z0-9](?:[A-Za-z0-9._-]*[A-Za-z0-9_-])?\Z")


class ApiError(Exception):
    def __init__(self, message: str, status: int = 400, more: Optional[dict] = None) -> None:
        super().__init__(message)
        self.status = status
        self.message = message
        #: What the answer holds beside `error`.
        self.more = more or {}


# --------------------------------------------------------------------------
# model access
# --------------------------------------------------------------------------


#: The parsed model and views, and the fingerprints of the files each came
#: from. They are kept apart because a view is read by nothing the model
#: loads: a pin or a hide used to reparse 894 entities and their shapes,
#: most of the six seconds the click took.
_CACHE: Dict[str, Any] = {
    "fingerprint": None, "model": None, "views": None, "root": None, "views_mark": None,
}

#: The layers the model's loader expands products with, in every library:
#: shapes, component types, blocks and parts. With the records, they are
#: what the model is made of, and a change to any of them means the cached
#: parse is stale. Only the shapes were watched once, so a part changed
#: while the app ran was expanded from its old text until a model file
#: changed.
_MODEL_LAYERS = ("20_ARCHETYPES", "25_COMPONENTS", "26_BLOCKS", "28_MODULES")
_VIEWS_WATCHED = ("30_VIEWS",)


def _roots() -> List[LibraryRoot]:
    """The libraries the model names, or the shipped one alone when
    `library_paths` cannot be read: the load says what is wrong with it."""
    try:
        return library_roots(REPO_ROOT)
    except LibraryError:
        return [LibraryRoot(REPO_ROOT, "")]


def _watched() -> List[Any]:
    return ["10_MODEL"] + [base.path / layer for base in _roots() for layer in _MODEL_LAYERS]


def _fingerprint(folders=None):
    """A cheap answer to "has anything changed".

    Stat-walking the tree costs a few milliseconds; parsing it costs most of a
    second, and every request used to pay that. Size is in the fingerprint as
    well as mtime because a same-second edit can leave mtime unmoved on some
    filesystems, and a wrong answer here means an edit that does not appear.
    """
    # Walked once for one question: a GET changes nothing, so every walk it
    # asks for gives the answer the first gave (`_held_still`). The home
    # page's one request walked the model's files 73 times, nine of its
    # twelve seconds on this estate.
    held = getattr(_REQUEST, "marks", None)
    key = (str(REPO_ROOT), None if folders is None else tuple(str(f) for f in folders))
    if held is not None and key in held:
        return held[key]
    marks = []
    for folder in _watched() if folders is None else folders:
        base = REPO_ROOT / folder
        if not base.is_dir():
            continue
        for path in sorted(base.rglob("*")):
            if path.is_file():
                stat = path.stat()
                marks.append((str(path), stat.st_mtime_ns, stat.st_size))
    if held is not None:
        held[key] = tuple(marks)
    return tuple(marks)


#: What one request has already asked of the disk, per thread: set while a
#: GET is answered, and nothing otherwise, so a POST that writes a file and
#: reads the model again sees what it wrote. And `user`, who the request is
#: from (`current_user`): a global would give one person's name to another's
#: request answered at the same time.
_REQUEST = threading.local()


class _held_still:
    """While a GET is answered, the folders are walked once each."""

    def __enter__(self):
        _REQUEST.marks = {}

    def __exit__(self, *_exc):
        _REQUEST.marks = None


def _load_all():
    # Held still by a caller that knows nothing changes underneath it: the
    # site export calls six thousand handlers against one model, and walking
    # the folders before each was more than half of its time.
    if _CACHE.get("frozen") and _CACHE["model"] is not None and _CACHE["root"] == REPO_ROOT:
        return _CACHE["model"], _CACHE["views"]
    fingerprint = _fingerprint()
    views_mark = _fingerprint(_VIEWS_WATCHED)
    same_root = _CACHE["root"] == REPO_ROOT
    if same_root and _CACHE["fingerprint"] == fingerprint:
        model = _CACHE["model"]
    else:
        model = load(REPO_ROOT)
    if same_root and _CACHE["views_mark"] == views_mark and _CACHE["views"] is not None:
        views = _CACHE["views"]
    else:
        views = views_of(REPO_ROOT)
    _CACHE.update({
        "fingerprint": fingerprint, "views_mark": views_mark,
        "model": model, "views": views, "root": REPO_ROOT,
    })
    return model, views


#: Validation reads every layer of every library, so they key the memo
#: below alongside the model itself.
def _library_watched() -> List[Any]:
    return [base.path / layer for base in _roots() for layer in LAYER_FOLDERS]


_REPORT: Dict[str, Any] = {"model": None, "views": None, "library": None, "report": None}


def _report(model, views):
    """Validation of the model as loaded, once. A write validated, and the
    overview the app fetched straight after validated the same model again,
    each run most of a second of the wait after a click."""
    library = _fingerprint(_library_watched())
    if _REPORT["model"] is model and _REPORT["views"] is views and _REPORT["library"] == library:
        return _REPORT["report"]
    report = validate.run(model, views)
    _REPORT.update({"model": model, "views": views, "library": library, "report": report})
    return report


def _write_text(path: Path, text: str) -> None:
    """A file as the repository keeps it: LF, whatever the platform. Written
    with Windows line endings, a pin undone left a file git called modified
    though not a character in it had changed."""
    path.write_text(text, encoding="utf-8", newline="\n")


def _held(path: Path, root: Optional[Path] = None, reading: bool = False) -> Path:
    """`path`, when it is the open estate (or `root`) or inside it; refused
    otherwise.

    Written for one person on their own machine, the server joined request
    text into paths and trusted the result. On a shared server the estate's
    folder sits beside other people's files, and a write that leaves it is a
    write into theirs. Resolved, so a folder linked out of the estate is
    caught as well as a `..`; an id pattern says what a name is, this says
    where a write may go, and a write passes both.

    Read as written first, touching nothing: resolving `\\\\host\\share\\x`
    on Windows opens it, which is a connection to that host made because a
    request said so. Only a path inside as written is resolved, for links.

    `reading` is for the few reads held the same way (a CMDB export named
    by the request, a view's file opened in the editor), whose refusal
    said "nothing was written" of a request that wrote nothing anyway."""
    refused = ApiError("that is outside this estate" if reading
                       else "that is outside this estate; nothing was written", 403)
    root = Path(REPO_ROOT if root is None else root)

    def inside(child: str, parent: str) -> bool:
        child, parent = os.path.normcase(child), os.path.normcase(parent)
        return child == parent or child.startswith(parent.rstrip(os.sep) + os.sep)

    if "\x00" in str(path):
        raise refused
    if not inside(os.path.abspath(str(path)), os.path.abspath(str(root))):
        raise refused
    try:
        resolved = Path(path).resolve()
    except (OSError, ValueError):
        raise refused
    if not inside(str(resolved), str(root.resolve())):
        raise refused
    return path


#: One estate, held to it: set by `--pinned`, for a copy of the app an
#: organization runs for its people behind a sign-in proxy. Opening, starting
#: or joining another estate, reading a folder the request names, saving into
#: the shared library and an error's own text are all turned off by it.
PINNED = False


def _scrub(text: str) -> str:
    """When pinned, `text` with the estate's whole path taken out, so a
    message names a file from the estate's root and not where the server
    keeps the folder. Both slash forms, and any case, since Windows
    paths come back in either; the message otherwise stays whole, because
    the person needs to know which file it is about.

    The temporary folder goes too, after the estate (which may lie inside
    it): a staged upload that did not read named the server's temporary
    folder and the user it runs as. Each path is cut only where a name
    ends: with the separator that follows it, before a character no name
    goes on with (a colon, a quote, a space, a bracket), or at the end of
    the text. `C:\\estates\\a` inside `C:\\estates\\ab\\file` left
    `b\\file`; a sibling named `C:\\estates\\a b` would still lose its
    first part, which was judged the smaller cost than leaving
    `<estate>: message` whole."""
    if not PINNED:
        return text
    return _scrubber()(text)


def _scrubber() -> Callable[[str], str]:
    """`_scrub`'s patterns, made once for a whole answer: the estate's
    path, then the folder of drafts' and the temporary folder's, each as
    written and resolved. The drafts before the temporary folder, which they
    may lie in; a draft that does not read is named by its file."""
    import tempfile

    patterns = []
    drafts = [] if DRAFTS is None else [Path(DRAFTS)]
    for place in [Path(REPO_ROOT)] + drafts + [Path(tempfile.gettempdir())]:
        # Longest first, so a resolved form that extends the other is cut whole.
        for form in sorted({str(place).rstrip("/\\"), str(place.resolve()).rstrip("/\\")}, key=len, reverse=True):
            pattern = "[/\\\\]".join(re.escape(part) for part in re.split(r"[/\\]", form))
            patterns.append(re.compile(pattern + r"(?:[/\\]|(?=[^\w.\-])|$)", re.IGNORECASE))

    def scrub(text: str) -> str:
        if "/" not in text and "\\" not in text:
            return text  # no path in it, which is nearly every string
        for compiled in patterns:
            text = compiled.sub("", text)
        return text

    return scrub


def _scrub_answer(data: Any) -> Any:
    """When pinned, every string of a JSON answer through `_scrub`, keys
    included, walking mappings and lists (a tuple becomes the list JSON
    makes of it anyway); unpinned, `data` itself. One door for every
    answer: about eighteen routes answered a save's validation errors with
    each record's whole path, and a bring-in of an export twice named
    every record it found already there by its file, while `_scrub` was
    applied to error answers only."""
    if not PINNED:
        return data
    scrub = _scrubber()

    def walk(value: Any) -> Any:
        if isinstance(value, str):
            return scrub(value)
        if isinstance(value, dict):
            return {(scrub(k) if isinstance(k, str) else k): walk(v) for k, v in value.items()}
        if isinstance(value, (list, tuple)):
            return [walk(v) for v in value]
        return value

    return walk(data)


def _held_without_a_library(path: Path) -> Path:
    """`path` when it is in the estate; when pinned, an estate with no
    library of its own has nowhere to save a shape or part, and the shipped
    library is not the place."""
    if not PINNED:
        return path
    try:
        return _held(path)
    except ApiError:
        raise ApiError("this estate has no library of its own; nothing was written", 403) from None


def _held_in_a_library(path: Path) -> Path:
    """`path`, held inside the library root it lies in, of those the app
    resolved from the model (`_roots`), or else inside the estate.

    An estate with no library of its own saves a new shape or part into the
    shipped library, which is outside it, and refusing that took the save
    away from a person on their own machine; the root is the app's choice
    and never the request's, and a name in the request still cannot leave it.

    Pinned, only the estate: the shipped library is shared by every app
    run from the same install, so a save into it changes what the others
    read."""
    if PINNED:
        return _held_without_a_library(path)
    for base in _roots():
        try:
            return _held(path, base.path)
        except ApiError:
            continue
    return _held(path)


def _entity_path(type_name: str, entity_id: str) -> Path:
    entity_type = ENTITY_TYPES[type_name]
    return _held(REPO_ROOT / "10_MODEL" / entity_type.folder / ("%s.yaml" % entity_id))


def _write_entity(type_name: str, entity_id: str, values: Dict[str, Any]) -> Path:
    """Write a new entity as its own file, in metamodel field order.

    Only ever a new one: an entity that exists is changed where it lives, by
    `_save_existing`. Writing every save here is what once put a second copy
    of a harvested system beside the first and left a model that would not
    load."""
    path = _entity_path(type_name, entity_id)
    if path.exists():
        raise ApiError(
            "%s already exists and is not %s; nothing was written"
            % (path.relative_to(REPO_ROOT), entity_id),
            409,
        )
    try:
        lines = records_module.record_lines(type_name, entity_id, values)
    except ValueError as exc:
        raise ApiError(str(exc))
    lines.insert(0, "# Added in the app. `terrane validate` is the gate, not this form.")
    path.parent.mkdir(parents=True, exist_ok=True)
    _write_text(path, "\n".join(lines) + "\n")
    return path


def _restore(touched: List[Tuple[Path, Optional[str]]]) -> None:
    """Put back what a failed write changed: a file it made goes, a file it
    rewrote gets its old text."""
    for path, previous in reversed(touched):
        if previous is None:
            if path.exists():
                path.unlink()
        else:
            _write_text(path, previous)


def _save_existing(type_name: str, entity_id: str, record: dict, values: Dict[str, Any]):
    """Change an entity where it lives. Returns the files touched, with what
    each held before, the file it lives in now, and a sentence when it moved."""
    planned: Dict[Path, Tuple[Optional[str], str]] = {}
    try:
        path, moved = records_module.change(REPO_ROOT, type_name, entity_id, record, values, planned)
    except records_module.Refused as exc:
        raise ApiError(str(exc), 409)
    except ValueError as exc:
        raise ApiError(str(exc))
    except KeyError:
        home = records_module.home_of(type_name, record)
        raise ApiError("%s is not in %s any more; reload and try again" % (entity_id, home.path.name), 409)
    return _write_planned(planned), path, moved


def _write_planned(planned: Dict[Path, Tuple[Optional[str], str]]) -> List[Tuple[Path, Optional[str]]]:
    """Write what the engine planned, a new file first so a record that
    moves is never in neither place; returns the files touched, with what
    each held before, for `_restore`."""
    touched: List[Tuple[Path, Optional[str]]] = []
    order = sorted(planned, key=lambda p: planned[p][0] is not None)
    # Every path the engine planned is held before any is written, so a
    # refusal leaves nothing half done.
    for path in order:
        _held(path)
    try:
        for path in order:
            before, after = planned[path]
            if before is None:
                path.parent.mkdir(parents=True, exist_ok=True)
            touched.append((path, before))
            _write_text(path, after)
    except OSError as exc:
        _restore(touched)
        raise ApiError("could not write %s: %s" % (path.name, exc), 500)
    return touched


_ICONS = None


def _icon_map() -> IconMap:
    """The shipped marks, read once; `web/icons/map.json` is a file in the
    app, not in the model, so the model cache does not govern it."""
    global _ICONS
    if _ICONS is None:
        _ICONS = IconMap(WEB_DIR)
    return _ICONS


def _palette(model, query=None) -> Palette:
    """The estate's palette in the tone the page asked for. The app sends
    its tone with every request, so a drawing on screen matches the shell
    around it; a request without one (a script, an export) gets the
    estate's own base, which is classic unless `palette: base:` says."""
    tone = ((query or {}).get("tone") or [""])[0]
    return Palette(model.config.get("palette"), tone if tone in TONES else None)


def _tone(model) -> str:
    """The tone the app opens in: the estate's base when it is one of the
    app's tones, else the first of them."""
    base = (model.config.get("palette") or {}).get("base") if isinstance(model.config.get("palette"), dict) else None
    return base if base in TONES else TONES[0]


def _graph_payload(model, view, palette) -> dict:
    """The view as drawn, from the engine's builder (`terrane.payload`), with
    the app's icon map and the library's component types; the same
    dictionary `terrane render` draws its SVG from."""
    components = {}
    try:
        components = load_components(REPO_ROOT)
    except LibraryError:
        pass
    return graph_payload(model, view, palette, _icon_map(), components)


# --------------------------------------------------------------------------
# API handlers
# --------------------------------------------------------------------------


def _grid_facts(graph) -> str:
    from terrane.draw.tiles import plural
    from terrane.matrix import matrix_of
    grid = matrix_of(graph)
    if grid is None:
        return ""
    one, other = grid.words["facts"]
    rows = sum(len(group.rows) for group in grid.groups)
    return "%d %s, %d %s" % (rows, plural(rows, one), len(grid.columns), plural(len(grid.columns), other))


def _on_canvas(view) -> bool:
    """Whether a view is a drawing rather than a query: it places other views,
    or it is only the things pinned to it. Edit opens it on the canvas."""
    own = view.own or view
    return bool(own.places) or (bool(own.scope.get("pin")) and not own.scope.get("include"))


def api_overview(query, _body) -> dict:
    result = _overview(query)
    if PINNED:
        # Only when true, so nothing baked or committed changes for the app
        # as it runs on a person's own machine.
        result["pinned"] = True
    if USER_HEADER:
        result["user"] = current_user()
    result["team"] = bool(TEAM)
    if READ_ONLY:
        result["readOnly"] = True
    return result


def _overview(query) -> dict:
    model, views = _load_all()
    report = _report(model, views)
    try:
        modules = load_modules(REPO_ROOT)
    except ModuleError:
        modules = {}
    view_summaries = []
    palette = Palette(model.config.get("palette"))
    for view in views:
        # A diagram is listed once: its pages after the first are in it.
        if view.page_of:
            continue
        try:
            # A parameterized view has no single graph. Summarize the one
            # `render_for` would draw first, so the rail shows a real count
            # rather than marking it broken.
            graph = resolve(model, bind(
                view,
                dict(render_targets(model, view)) if view.parameters else None,
                model,
            ))
            view_summaries.append(
                {
                    "viewId": view.view_id,
                    "title": view.title,
                    "category": view.category,
                    "section": view.section,
                    "status": view.status,
                    "kind": view.kind,
                    "canvas": _on_canvas(view),
                    "parameters": [p.name for p in view.parameters],
                    "subject": _subject_of(model, view),
                    "up": view.up,
                    "description": view.description,
                    "nodes": len(graph.nodes),
                    "edges": len(graph.edges),
                    # What the boxes are, so a card can say "22 capabilities"
                    # rather than "22 nodes".
                    "types": dict(Counter(node.entity_type for node in graph.nodes)),
                    # A grid's card counts its rows and columns as the sheet's
                    # head does: it said "277 rows" for 29 (the review of
                    # 2026-11-30).
                    "facts": _grid_facts(graph),
                    "ok": True,
                }
            )
        except ViewError as exc:
            view_summaries.append(
                {
                    "viewId": view.view_id,
                    "title": view.title,
                    "category": view.category,
                    "section": view.section,
                    "status": view.status,
                    "kind": view.kind,
                    "canvas": _on_canvas(view),
                    "parameters": [p.name for p in view.parameters],
                    "subject": _subject_of(model, view),
                    "up": view.up,
                    "description": view.description,
                    "nodes": 0,
                    "edges": 0,
                    "ok": False,
                    "problem": str(exc),
                }
            )
    return {
        "modelName": model.config.get("name") or "Architecture Model",
        # What the estate's downloads are saved as: architecture-model.xlsx.
        "estateSlug": estate_slug(model.config.get("name") or "Architecture Model"),
        # Which estate this is, so the sample can say it is one and point at
        # starting your own, and the estate menu can mark the open one.
        "estate": {"path": REPO_ROOT.name if PINNED else str(REPO_ROOT), "folder": REPO_ROOT.name, "sample": bool(model.config.get("sample_estate"))},
        "tone": _tone(model),
        "tones": list(TONES),
        # The tone's hue per entity type, for the places the page colors by
        # type with no drawing at hand: the layers in the sidebar, the
        # spectrum, the sequence's heads.
        "swatches": {name: {"fill": s.fill, "stroke": s.stroke, "ink": s.ink}
                     for name, s in _palette(model, query).types.items()},
        "counts": model.counts(),
        "entityCount": sum(len(v) for v in model.entities.values()),
        "relationCount": sum(len(v) for v in model.relations.values()),
        "flowCount": len(model.all_of("flows")),
        "views": view_summaries,
        "errors": len(report.errors),
        "warnings": len(report.warnings),
        "empty": not any(model.entities.values()),
        "archetypes": [
            {
                "id": a.archetype_id,
                "title": a.title,
                "description": a.description,
                "appliesTo": a.applies_to,
                "provides": sum(len(v) for v in a.provides.values()) + sum(
                    m.get("provides", 0) for m in _module_summaries(a, modules) if not m.get("kit")
                ),
                "modules": _module_summaries(a, modules),
                "slots": _slot_summaries(a, modules),
                "parameters": [
                    dict({"name": p.name}, **_asked(p, estate_answers(model.config)))
                    for p in a.parameters
                ],
            }
            for a in sorted(model.archetypes.values(), key=lambda x: x.archetype_id)
        ],
    }


def _subject_of(model, view):
    """What a view is about, for the views about one thing: the parameter's
    name and the type of record or the field whose value it takes."""
    param = levels_module.subject_parameter(view)
    if param is None:
        return None
    out = {"name": param.name, "type": param.type, "field": param.field,
           "short": levels_module.short_title(view, param)}
    # The records a `picker` view is drawn for, so a box's menu and a
    # double-click, which do not ask the server, offer it for those alone.
    if param.type and not param.field and (view.render_for or {}).get("picker"):
        pk = ENTITY_TYPES[param.type].pk
        out["only"] = sorted(str(r[pk]) for r in model.all_of(param.type)
                             if levels_module.drawn_for(model, view, param, str(r[pk])))
    return out


def api_schema(_query, _body) -> dict:
    model, _views = _load_all()
    out = {}
    for name, entity_type in ENTITY_TYPES.items():
        out[name] = {
            "pk": entity_type.pk,
            "label": entity_type.label,
            "folder": entity_type.folder,
            "fields": [
                {
                    "name": f.name,
                    "required": f.required,
                    "enum": list(f.enum) if f.enum else None,
                    "ref": f.ref,
                    "extension": f.extension,
                    # A rating's words, the index being the number stored,
                    # what each level needs, and where its evidence goes.
                    "scale": list(f.scale) if f.scale else None,
                    "evidence": list(SCALE_EVIDENCE.get(f.name, ())) or None,
                    "basis": SCALE_BASIS.get(f.name),
                }
                for f in entity_type.fields
            ],
        }
    return {
        "entities": out,
        # The company's own business domains, in its order (rollup.py): the
        # form offers them for a capability's company_domain.
        "companyDomains": rollup_module.order(model),
        # And the subdomains each lists, by the domain's name: the form and
        # the canvas offer a record's subdomain from its domain's.
        "companySubdomains": rollup_module.subdomains(model),
        "relations": {
            name: {
                "left": spec.left,
                "right": spec.right,
                "leftColumn": spec.left_column,
                "rightColumn": spec.right_column,
                "qualifier": spec.qualifier,
            }
            for name, spec in RELATION_TYPES.items()
        },
    }


#: How `terrane render` names one subject's copy of a parameterized view.
BOUND_SEPARATOR = "--"


def _find_view(views, view_id: str):
    """A view and the parameters baked into its id, if any.

    `system-architecture--sys-auth-switch` is the committed artifact's name.
    Resolving it back to the view plus a subject is what makes every generated
    file addressable rather than a dead end.
    """
    for view in views:
        if view.view_id == view_id:
            return view, {}
    if BOUND_SEPARATOR not in view_id:
        return None, {}
    base, _, tail = view_id.rpartition(BOUND_SEPARATOR)
    for view in views:
        if view.view_id != base or not view.parameters:
            continue
        param = view.parameters[0]
        if param.field:
            # A subject that is words is named by its slug, and the slug
            # does not give the words back: `risk-and-compliance` is found
            # among the values the view is drawn for.
            model, _views = _load_all()
            for value in levels_module.subject_choices(model, view, param):
                if subject_slug(value) == tail:
                    return view, {param.name: value}
            return view, {param.name: tail}
        return view, {param.name: tail.upper()}
    return None, {}


def api_graph(query, _body) -> dict:
    view_id = (query.get("view") or [""])[0]
    model, views = _load_all()
    palette = _palette(model, query)
    view, from_id = _find_view(views, view_id)
    if view is None:
        raise ApiError("unknown view %r" % view_id, 404)
    declared = view
    supplied: Dict[str, str] = dict(from_id)

    if view.parameters:
        # `p_<name>=<id>` in the query string. A parameterized view with
        # nothing supplied falls back to the first thing `render_for` picks,
        # so a link to it always draws something rather than erroring.
        for p in view.parameters:
            asked = (query.get("p_" + p.name) or [""])[0]
            if asked:
                supplied[p.name] = asked
        for parameter, value in render_targets(model, view):
            supplied.setdefault(parameter, "")
            if not supplied[parameter]:
                supplied[parameter] = value
        try:
            view = bind(view, supplied, model)
        except ViewError as exc:
            raise ApiError(str(exc), 400)

    try:
        payload = _graph_payload(model, view, palette)
    except ViewError as exc:
        raise ApiError(str(exc), 409)
    payload["viewId"] = view_id
    # The value drawn, not the value asked for: with nothing supplied the
    # server picks one, and a picker showing something else is a lie.
    payload["parameters"] = [
        {
            "name": p.name,
            "type": p.type,
            "field": p.field,
            "description": p.description,
            "value": supplied.get(p.name, ""),
            # A field's values have no list of records to pick from; the
            # picker offers the values the view is drawn for.
            # A field's picker, the values the view is drawn for, an empty
            # list when none (never every record of the index); a record's,
            # the records `render_for` draws it for when it says `picker`,
            # the one drawn always among them, so a box's "About it" opens a
            # picker that shows its subject rather than a blank.
            "choices": _choices_with(levels_module.subject_choices(model, declared, p), supplied.get(p.name, ""))
            if (p.field or (declared.render_for or {}).get("picker")) else None,
        }
        for p in declared.parameters
    ]
    payload["membership"] = _membership(model, declared)
    # The levels above a view about one thing, for the crumb, and the other
    # views about the same subject, for the tabs beside its picker.
    payload["up"] = levels_module.way_up(model, views, declared, supplied)
    payload["across"] = levels_module.across(model, views, declared, supplied)
    _boundary_diagrams(model, views, payload)
    return payload


def _choices_with(choices, drawn: str) -> list:
    """A picker's choices with the subject drawn among them, first when
    it was not there."""
    out = list(choices or [])
    if drawn and drawn not in out:
        out.insert(0, drawn)
    return out


def _boundary_diagrams(model, views, payload) -> None:
    """A boundary that is one value of a field some view is drawn for opens
    that view: the Servicing boundary on the landscape leads to Servicing's
    own landscape. Written on the boundary's element, so a baked page has it
    without another request."""
    for element in payload.get("elements") or []:
        data = element.get("data") or {}
        if data.get("isGroup") and data.get("field") and data.get("stored"):
            found = levels_module.boundary_diagrams(model, views, data["field"], str(data["stored"]))
            if found:
                data["diagrams"] = found


def _listed(value) -> List[str]:
    if value in (None, ""):
        return []
    if isinstance(value, (list, tuple)):
        return [str(v).strip() for v in value if str(v).strip()]
    return [str(value).strip()]


def _membership(model, view) -> dict:
    """What a person pinned to this drawing or hid from it, by name, so the
    summary shows the decisions rather than leaving them in the file. A pin
    is the one place a view names a thing instead of describing it, and a
    drawing that says so is one nobody mistakes for a query."""

    def named(ids):
        out = []
        for entity_id in ids:
            found = model.find(entity_id)
            out.append({
                "id": entity_id,
                "name": (found[1].get("name") if found else None) or entity_id,
                "type": found[0] if found else None,
                "gone": found is None,
            })
        return out

    return {
        "pinned": named(_listed(view.scope.get("pin"))),
        "hidden": named(_listed(view.scope.get("hide"))),
        "editable": bool(view.source_file),
    }


def _with_places(view):
    """A view read from a file's data, merged with the views it places as
    they are now. Parsed alone, a diagram drawn on the canvas would draw
    without the boundaries it was drawn on."""
    if not view.places:
        return view
    _model, views = _load_all()
    return places_module.attach(view, views)


def _drawn(model, data: dict, subject: Dict[str, str]) -> set:
    """The ids a view's data draws, bound to the subject on screen."""
    try:
        view = _with_places(parse_view(data))
        if view.parameters:
            supplied = {k: str(v) for k, v in (subject or {}).items() if v}
            for parameter, value in render_targets(model, view):
                supplied.setdefault(parameter, value)
            view = bind(view, supplied, model)
        return {node.key for node in resolve(model, view).nodes}
    except ViewError:
        return set()


def api_view_membership(_query, body) -> dict:
    """Pin a thing to one drawing, or hide it from one, with the smallest
    change to the view's file that does it.

    *Show* takes a thing off the view's hidden list and pins it only if it is
    still not drawn; *hide* unpins it and hides it only if it is still drawn.
    So a thing the query already brings is never pinned, and one only a pin
    brought is never hidden as well: the file says as little as it can, and
    the query stays the thing that decides.
    """
    view_id = str(body.get("view") or "").strip()
    asked = {key: _listed(body.get(key)) for key in ("show", "hide", "unpin", "unhide")}
    subject = body.get("subject") or {}
    if not any(asked.values()):
        raise ApiError("nothing to change")
    with _LOCK:
        _shipped_only(view_id)
        path = _existing_view_file(view_id)
        if path is None:
            raise ApiError("unknown view %r" % view_id, 404)
        # Held to no mark on a team server: what is sent is the one change, made
        # here to the file as it is now, so nobody else's is written over.
        old = path.read_text(encoding="utf-8-sig")
        data = parse_data_text(old, path.name)
        if not isinstance(data, dict) or str(data.get("view_id") or "") != view_id:
            raise ApiError("%s does not hold only %s" % (path.name, view_id), 409)
        model, _views = _load_all()
        for entity_id in asked["show"] + asked["hide"]:
            if model.find(entity_id) is None:
                raise ApiError("unknown entity %r" % entity_id, 404)

        scope = dict(data.get("scope") or {})
        pins, hides = _listed(scope.get("pin")), _listed(scope.get("hide"))
        changes: List[Tuple[str, str]] = []

        def with_lists():
            out = dict(scope)
            for key, values in (("pin", pins), ("hide", hides)):
                if values:
                    out[key] = list(values)
                else:
                    out.pop(key, None)
            return dict(data, scope=out)

        for entity_id in asked["unpin"]:
            if entity_id in pins:
                pins.remove(entity_id)
                changes.append(("unpinned", entity_id))
        for entity_id in asked["unhide"]:
            if entity_id in hides:
                hides.remove(entity_id)
                changes.append(("shown", entity_id))
        for entity_id in asked["show"]:
            if entity_id in hides:
                hides.remove(entity_id)
                changes.append(("shown", entity_id))
            if entity_id not in _drawn(model, with_lists(), subject):
                pins.append(entity_id)
                changes.append(("pinned", entity_id))
        for entity_id in asked["hide"]:
            if entity_id in pins:
                pins.remove(entity_id)
                changes.append(("unpinned", entity_id))
            if entity_id in _drawn(model, with_lists(), subject):
                hides.append(entity_id)
                changes.append(("hidden", entity_id))

        named = {}
        for _what, entity_id in changes:
            found = model.find(entity_id)
            named[entity_id] = (found[1].get("name") if found else None) or entity_id
        if not changes:
            return {"view": view_id, "changes": [], "path": path.relative_to(REPO_ROOT).as_posix(), **_marked(path)}

        new = with_lists()
        _write_text(path, records_module.rewrite(old, new))
        try:
            model, views = _load_all()
        except (ModelError, ArchetypeError, ViewError, ModelFileError) as exc:
            _write_text(path, old)
            raise ApiError("that change would break the model: %s" % exc, 409)
        # Only this view changed, so only this view is checked: a hide that
        # left it drawing nothing is the one thing a pin or a hide can break.
        problem = None
        if not _drawn(model, new, subject):
            problem = "%s draws nothing now; undo the last change or add something to it." % view_id
        marked = _marked(path)

    return {
        **marked,
        "view": view_id,
        "path": path.relative_to(REPO_ROOT).as_posix(),
        "changes": [{"what": what, "id": entity_id, "name": named[entity_id]} for what, entity_id in changes],
        "problem": problem,
    }


#: Every way two things can be joined, so a neighborhood view draws all of it.
#: An authored view picks its edges deliberately; a focus view is exploratory
#: and hiding a connection is the one thing it must not do.
FOCUS_EDGES = (
    [{"via": "interfaces"}, {"via": "owner"}, {"via": "source_of_truth"}]
    + [{"via": name} for name in RELATION_TYPES]
)

#: Past this the picture stops being a neighborhood and becomes the landscape.
FOCUS_MAX_DEPTH = 4


def focus_view(model, entity_id: str, depth: int):
    """A view built on the fly, centered on one entity.

    Twenty-two authored views answer twenty-two questions well. The question
    asked while exploring — what is around this thing — is not one of them, and
    a view file per entity is not an answer to it.
    """
    found = model.find(entity_id)
    if found is None:
        raise ApiError("unknown entity %r" % entity_id, 404)
    type_name, record = found
    name = record.get("name") or entity_id
    return parse_view(
        {
            "view_id": "focus",
            "title": "%s, %d hop%s out" % (name, depth, "" if depth == 1 else "s"),
            "description": (
                "Everything within %d relationship hop%s of %s, across every kind "
                "of connection. Built on the fly rather than from a view file."
                % (depth, "" if depth == 1 else "s", entity_id)
            ),
            "scope": {
                "include": [{"type": type_name, "where": {"id_in": [entity_id]}}],
                "expand": [{"depth": depth}],
            },
            "edges": FOCUS_EDGES,
            "layout": "cose" if depth > 1 else "LR",
            "limits": {"max_nodes": 240},
        }
    )


def api_focus(query, _body) -> dict:
    entity_id = (query.get("id") or [""])[0]
    try:
        depth = int((query.get("depth") or ["1"])[0] or 1)
    except ValueError:
        raise ApiError("depth must be a number")
    depth = max(1, min(depth, FOCUS_MAX_DEPTH))

    model, _views = _load_all()
    view = focus_view(model, entity_id, depth)
    payload = _graph_payload(model, view, _palette(model, query))
    payload["focusId"] = entity_id
    payload["depth"] = depth
    payload["maxDepth"] = FOCUS_MAX_DEPTH
    return payload


def api_entity(query, _body) -> dict:
    entity_id = (query.get("id") or [""])[0]
    model, _views = _load_all()
    found = model.find(entity_id)
    if found is None:
        raise ApiError("unknown entity %r" % entity_id, 404)
    type_name, record = found
    entity_type = ENTITY_TYPES[type_name]

    related = []
    for name, spec in RELATION_TYPES.items():
        for row in model.relation_rows(name):
            left, right = row.get(spec.left_column), row.get(spec.right_column)
            other = None
            if left == entity_id:
                other, direction = right, "out"
            elif right == entity_id:
                other, direction = left, "in"
            if other:
                located = model.find(str(other))
                related.append(
                    {
                        "relation": name,
                        "direction": direction,
                        "otherId": other,
                        "otherName": located[1].get("name") if located else other,
                        "qualifier": row.get(spec.qualifier) if spec.qualifier else None,
                    }
                )
    for record_i in model.all_of("interfaces"):
        src, dst = record_i.get("source_system_id"), record_i.get("target_system_id")
        if entity_id in (src, dst):
            other = dst if src == entity_id else src
            located = model.find(str(other)) if other else None
            related.append(
                {
                    "relation": "interface",
                    "direction": "out" if src == entity_id else "in",
                    "otherId": other,
                    "otherName": located[1].get("name") if located else other,
                    "qualifier": record_i.get("protocol"),
                    "via": record_i.get("interface_id"),
                }
            )
        elif record_i.get("offered_interface_id") == entity_id:
            # What goes through an interface: the system at the far end of
            # each connection, the one that is not its owner.
            owner = record.get("system_id")
            other = dst if src == owner else src
            located = model.find(str(other)) if other else None
            related.append(
                {
                    "relation": "through",
                    "direction": "in",
                    "otherId": other,
                    "otherName": located[1].get("name") if located else other,
                    "qualifier": record_i.get("protocol"),
                    "via": record_i.get("interface_id"),
                }
            )
    # What a system offers, and the system an interface is offered by: a
    # reference field the relation tables above do not hold.
    for offered in model.all_of("offered_interfaces"):
        if offered.get("system_id") == entity_id:
            related.append({"relation": "offers", "direction": "out", "otherId": offered["offered_interface_id"],
                            "otherName": offered.get("name") or offered["offered_interface_id"],
                            "qualifier": offered.get("protocol")})
    if type_name == "offered_interfaces" and record.get("system_id"):
        located = model.find(str(record["system_id"]))
        related.append({"relation": "offers", "direction": "in", "otherId": record["system_id"],
                        "otherName": located[1].get("name") if located else record["system_id"],
                        "qualifier": None})

    clean = {k: v for k, v in record.items() if not k.startswith("_")}
    # What the record takes from its parent where it says none: a
    # capability's business domain (terrane/rollup.py). Said apart from the
    # record, which the form saves: written into it, the inherited value
    # would become the capability's own and stop following a remap.
    inherited = {}
    for field in rollup_module.INHERITED.get(type_name, {}):
        value, source = rollup_module.inherited(model, type_name, record, field)
        if value and source:
            located = model.get(type_name, source)
            inherited[field] = {"value": value, "from": source,
                                "fromName": str((located or {}).get("name") or source)}
    return {
        "type": type_name,
        "pk": entity_type.pk,
        "label": entity_type.label,
        "record": clean,
        "inherited": inherited,
        "sourceFile": str(Path(record.get("_source_file", "")).relative_to(REPO_ROOT))
        if record.get("_source_file")
        else "",
        "generated": bool(record.get("archetype_instance")),
        "home": _home_payload(type_name, record),
        "related": related,
        # The drawings a person can open from this box: about it, about
        # what it sits in, about the domain it carries.
        "diagrams": levels_module.diagrams_of(model, _views, entity_id),
    }


def _home_payload(type_name: str, record: dict) -> dict:
    """Where the record lives and what a save would do, so the inspector can
    say it before anyone fills in a form."""
    home = records_module.home_of(type_name, record)
    where = ""
    if home.path is not None:
        try:
            where = str(home.path.relative_to(REPO_ROOT))
        except ValueError:
            where = str(home.path)
    return {"kind": home.kind, "file": where, "note": home.note,
            # Why a delete here would not last, or "" when it would.
            "kept": records_module.kept_by_backstage(type_name, record)}


def api_impact(query, _body) -> dict:
    """What else is affected if this entity changes."""
    entity_id = (query.get("id") or [""])[0]
    depth = int((query.get("depth") or ["3"])[0])
    model, _views = _load_all()
    try:
        result = impact_module.analyze(model, entity_id, max_distance=max(1, min(depth, 5)))
    except KeyError:
        raise ApiError("unknown entity %r" % entity_id, 404)
    return impact_module.to_payload(result)


#: Relations written by the app land here, so hand-authored relation files are
#: never rewritten by a form. Everything else in `relations/` stays yours.
APP_RELATIONS = "app_edits.yaml"


def _relation_targets(model, spec, side: str) -> List[dict]:
    """Candidate entities for one end of a relation, for the picker."""
    type_name = spec.left if side == "left" else spec.right
    entity_type = ENTITY_TYPES[type_name]
    return [
        {
            "id": record[entity_type.pk],
            "name": record.get("name") or record[entity_type.pk],
            "type": type_name,
        }
        for record in sorted(
            model.all_of(type_name), key=lambda r: str(r.get("name") or "").lower()
        )
    ]


def api_relations(query, _body) -> dict:
    """What can be linked to what, and what already is.

    Drives the linkage picker: for a given entity, which relations it can take
    part in, which end it sits on, and the candidates for the other end.
    """
    entity_id = (query.get("id") or [""])[0]
    model, _views = _load_all()
    found = model.find(entity_id)
    if found is None:
        raise ApiError("unknown entity %r" % entity_id, 404)
    type_name, _record = found

    options = []
    for name, spec in RELATION_TYPES.items():
        for side in ("left", "right"):
            if (spec.left if side == "left" else spec.right) != type_name:
                continue
            other_side = "right" if side == "left" else "left"
            options.append(
                {
                    "relation": name,
                    "side": side,
                    "otherType": spec.right if side == "left" else spec.left,
                    "otherLabel": ENTITY_TYPES[
                        spec.right if side == "left" else spec.left
                    ].label,
                    "qualifier": spec.qualifier,
                    "candidates": _relation_targets(model, spec, other_side),
                }
            )

    existing = []
    for name, spec in RELATION_TYPES.items():
        for row in model.relation_rows(name):
            left, right = str(row.get(spec.left_column)), str(row.get(spec.right_column))
            if entity_id not in (left, right):
                continue
            other = right if left == entity_id else left
            located = model.find(other)
            existing.append(
                {
                    "relation": name,
                    "left": left,
                    "right": right,
                    "otherId": other,
                    "otherName": located[1].get("name") if located else other,
                    "qualifier": row.get(spec.qualifier) if spec.qualifier else None,
                    "editable": Path(str(row.get("_source", ""))).name == APP_RELATIONS,
                }
            )
    return {"id": entity_id, "type": type_name, "options": options, "existing": existing}


def _load_app_relations(filename: str = APP_RELATIONS) -> dict:
    path = REPO_ROOT / "10_MODEL" / "relations" / filename
    if not path.exists():
        return {}
    return read_data_file(path) or {}


def _write_app_relations(data: dict, filename: str = APP_RELATIONS) -> Path:
    lines = [
        "# Relations created in the app.",
        "#",
        "# Kept separate so a form never rewrites a hand-authored relation file.",
        "# Editing this by hand is fine; the app reads it back the same way.",
    ]
    for name in sorted(data):
        rows = data[name]
        if not rows:
            continue
        spec = RELATION_TYPES[name]
        columns = [spec.left_column, spec.right_column]
        if spec.qualifier:
            columns.append(spec.qualifier)
        lines.append("")
        lines.append("%s:" % name)
        for row in rows:
            first = True
            for column in columns:
                if not row.get(column):
                    continue
                lines.append(
                    "%s%s: %s"
                    % ("  - " if first else "    ", column, _yaml_value(row[column]))
                )
                first = False
    path = _held(REPO_ROOT / "10_MODEL" / "relations" / filename)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return path


def api_relate(_query, body) -> dict:
    """Create one relation row."""
    name = body.get("relation")
    left = str(body.get("left") or "").strip()
    right = str(body.get("right") or "").strip()
    qualifier = str(body.get("qualifier") or "").strip()

    if name not in RELATION_TYPES:
        raise ApiError("unknown relation %r" % name)
    spec = RELATION_TYPES[name]
    if not (SAFE_ID.match(left) and SAFE_ID.match(right)):
        raise ApiError("both ends must be identifiers")

    with _LOCK:
        model, _views = _load_all()
        for end, expected in ((left, spec.left), (right, spec.right)):
            located = model.find(end)
            if located is None:
                raise ApiError("unknown entity %r" % end, 404)
            if located[0] != expected:
                raise ApiError(
                    "%s is a %s; %s expects a %s on that end"
                    % (end, located[0], name, expected)
                )

        for row in model.relation_rows(name):
            if (str(row.get(spec.left_column)), str(row.get(spec.right_column))) == (left, right):
                if not spec.qualifier or str(row.get(spec.qualifier) or "") == qualifier:
                    raise ApiError("that link already exists", 409)

        data = _load_app_relations()
        row = {spec.left_column: left, spec.right_column: right}
        if spec.qualifier and qualifier:
            row[spec.qualifier] = qualifier
        data.setdefault(name, []).append(row)
        path = _write_app_relations(data)

        model, views = _load_all()
        report = _report(model, views)
    return {
        "linked": "%s %s %s" % (left, name, right),
        "path": str(path.relative_to(REPO_ROOT)),
        "errors": [f.format() for f in report.errors],
        "warnings": len(report.warnings),
    }


def api_unrelate(_query, body) -> dict:
    """Remove one relation row, if the app is the one that wrote it."""
    name = body.get("relation")
    left = str(body.get("left") or "").strip()
    right = str(body.get("right") or "").strip()
    if name not in RELATION_TYPES:
        raise ApiError("unknown relation %r" % name)
    spec = RELATION_TYPES[name]

    with _LOCK:
        data = _load_app_relations()
        rows = data.get(name) or []
        keep = [
            r for r in rows
            if (str(r.get(spec.left_column)), str(r.get(spec.right_column))) != (left, right)
        ]
        if len(keep) == len(rows):
            raise ApiError(
                "that link is not in %s. Relations written by hand are removed by "
                "hand, so the app never edits a file it did not create." % APP_RELATIONS,
                409,
            )
        data[name] = keep
        _write_app_relations(data)
        model, views = _load_all()
        report = _report(model, views)
    return {
        "unlinked": "%s %s %s" % (left, name, right),
        "errors": [f.format() for f in report.errors],
        "warnings": len(report.warnings),
    }


def api_flows(query, _body) -> dict:
    """Every flow, with its ordered steps resolved to names."""
    model, _views = _load_all()
    out = []
    for flow_id in all_flows(model):
        record = model.get("flows", flow_id) or {}
        steps = []
        for step in steps_for(model, flow_id):
            interface = step["interface"]
            source = model.get("systems", str(interface.get("source_system_id"))) or {}
            target = model.get("systems", str(interface.get("target_system_id"))) or {}
            steps.append(
                {
                    "sequence": step["sequence"],
                    "interfaceId": interface["interface_id"],
                    "fromId": interface.get("source_system_id"),
                    "from": source.get("name") or interface.get("source_system_id"),
                    "toId": interface.get("target_system_id"),
                    "to": target.get("name") or interface.get("target_system_id"),
                    "protocol": interface.get("protocol"),
                    "style": interface.get("integration_style"),
                }
            )
        out.append(
            {
                "id": flow_id,
                "name": record.get("name") or flow_id,
                "description": record.get("description") or "",
                "trigger": record.get("trigger") or "",
                "target": record.get("target_latency") or "",
                "criticality": record.get("criticality") or "",
                "status": record.get("status") or "",
                "mermaid": render_sequence(model, flow_id),
                "steps": steps,
            }
        )
    # Every step joins two systems, so the heads of a sequence are drawn
    # in the systems' swatch of the tone the page asked for.
    swatch = _palette(model, query).type_swatch("systems")
    return {"flows": out, "swatch": {"fill": swatch.fill, "stroke": swatch.stroke, "ink": swatch.ink}}


def api_source(query, _body) -> dict:
    """The diagram source for whatever is on screen.

    A PNG is what you show someone; the source is what you commit, paste into a
    pull request, or hand to a wiki that renders Mermaid. Focus views have no
    artifact on disk, so this is the only way to get one out of them at all.
    """
    view_id = (query.get("view") or [""])[0]
    focus_id = (query.get("focus") or [""])[0]
    model, views = _load_all()
    palette = Palette(model.config.get("palette"))

    if focus_id:
        try:
            depth = int((query.get("depth") or ["1"])[0] or 1)
        except ValueError:
            raise ApiError("depth must be a number")
        view = focus_view(model, focus_id, max(1, min(depth, FOCUS_MAX_DEPTH)))
    else:
        view, from_id = _find_view(views, view_id)
        if view is None:
            raise ApiError("unknown view %r" % view_id, 404)
        if view.parameters:
            targets = from_id or dict(render_targets(model, view))
            if not targets:
                # An empty selection, not a missing argument: nothing on this
                # model qualifies for the view yet, and saying so beats asking
                # for a value there is no candidate for.
                raise ApiError(
                    "view %s takes %s and nothing qualifies yet; there is nothing to draw"
                    % (view.view_id, ", ".join(p.name for p in view.parameters)),
                    404,
                )
            try:
                view = bind(view, targets, model)
            except ViewError as exc:
                raise ApiError(str(exc), 400)

    try:
        graph = resolve(model, view)
    except ViewError as exc:
        raise ApiError(str(exc), 409)

    # The app and `terrane render` must not be two renderers: a timeline's Mermaid
    # is the same gantt the artifact holds. Its Structurizr DSL is of the
    # graph -- the packages and the systems they reach -- which stands.
    mermaid_text = render_timeline(graph) if view.kind == "timeline" else render_mermaid(graph, palette, model)
    return {
        "viewId": view.view_id,
        "title": view.title,
        "formats": [
            {
                "id": "mermaid",
                "label": "Mermaid",
                "extension": "mmd",
                "text": mermaid_text,
            },
            {
                "id": "structurizr",
                "label": "Structurizr DSL",
                "extension": "dsl",
                "text": render_workspace(model, [graph], palette, name=view.title),
            },
        ],
    }


#: A view file has to be named after its own id, so the folder stays browsable
#: and two files can never claim the same view.
VIEW_SUFFIX = ".view.yaml"

STARTER_VIEW = """\
view_id: %s
title: %s
description: >
  One sentence on the question this diagram answers, and what a reader should
  do about what they see. A view without this is a picture nobody can act on.
layout: LR
node_label: name
renderers: [mermaid]

# What is on the diagram. Every clause names an entity type and an optional
# `where`; the results are unioned.
scope:
  include:
    - type: systems
      where:
        status: [Active]
  # Optional. Pulls in neighbors of what `include` selected.
  # expand:
  #   - relation: interfaces
  #     depth: 1
  #     types: [systems]

# Boundaries. A single field, or a list for nested containers.
# group_by: company_domain

# What to draw between the nodes. `interfaces`, `owner`, `source_of_truth`,
# or any relation name.
edges:
  - via: interfaces
    label: protocol

style:
  color_by: criticality

limits:
  max_nodes: 60
"""


#: A folder of draft diagrams outside the estate, or None: where an agent
#: keeps the diagrams it makes (`terrane.agent_diagram`), so that the canvas
#: can open one for a person to go on with. Set by whoever starts the
#: server (`--drafts`, or `terrane mcp`). A draft is not a view of the
#: estate's: nothing lists it, and it is the estate's only once kept.
#: Pinned, it stays on: the folder is the one named at the start and never a
#: request's, and what a request names in it is one file, by a draft's id.
DRAFTS: Optional[Path] = None
#: Set by `--catalog-read-only`: a draft is saved, and nothing of the
#: estate's is changed from here. For an app many people reach, where the
#: catalog changes by an approved proposal and the canvas would otherwise be
#: the way round the approval.
READ_ONLY = False
#: What is still answered then. A list of what may be and not of what may
#: not: a route added later is refused until somebody says it writes nothing.
READ_ONLY_POSTS = {"/api/canvas/save", "/api/canvas/kit", "/api/view/preview", "/api/regroup/options",
                   "/api/archetype/preview", "/api/block/preview", "/api/assemble/preview"}
_READ_ONLY_SAYS = ("The catalog is not changed from here: a change is proposed, and is in it once a person approves "
                   "it. A diagram opened from its link is saved as a draft.")
DRAFT_ID = re.compile(r"^draft-[a-z0-9]+(?:-[a-z0-9]+)*\Z")


def _draft_file(view_id: str) -> Optional[Path]:
    """The file of a draft diagram of this server's, or None. The id is
    held to a draft's own shape before it is made into a path, and the path
    to the folder of drafts: every read, save and removal of one is of the
    file found here, and a link in the folder would carry them out of it."""
    if DRAFTS is None or not DRAFT_ID.match(view_id or ""):
        return None
    path = _held(Path(DRAFTS) / (view_id + VIEW_SUFFIX), Path(DRAFTS), reading=True)
    return path if path.is_file() else None


def _view_path(view_id: str, reading: bool = False) -> Path:
    if not SAFE_ID.match(view_id):
        raise ApiError("a view id must be an identifier: letters, digits, . _ -")
    return _held(REPO_ROOT / "30_VIEWS" / (view_id + VIEW_SUFFIX), reading=reading)


def _existing_view_file(view_id: str, reading: bool = False) -> Optional[Path]:
    """Where a view actually lives, which need not be the canonical name."""
    folder = REPO_ROOT / "30_VIEWS"
    canonical = _view_path(view_id, reading)
    if canonical.exists():
        return canonical
    for path in sorted(folder.glob("*")):
        if path.suffix.lower() not in (".yaml", ".yml", ".json"):
            continue
        try:
            data = read_data_file(path)
        except ModelFileError:
            continue
        if isinstance(data, dict) and str(data.get("view_id") or "") == view_id:
            # Whatever its name, the save, the pin, the compose and the delete
            # write or remove the file found here, so it is held as the
            # canonical name is: a view file linked out of the estate is not
            # one of its own.
            return _held(path, reading=reading)
    return None


def _shipped_view_file(view_id: str) -> Optional[Path]:
    """The installed terrane's file for a shipped view the estate reads and
    has no copy of its own: read to show, never written."""
    if _existing_view_file(view_id) is not None or not is_shipped_view(REPO_ROOT, view_id):
        return None
    from terrane.shipped import shipped_root

    folder = shipped_root() / "30_VIEWS"
    for path in [folder / (view_id + VIEW_SUFFIX)] + sorted(folder.glob("*")):
        if path.is_file() and path.suffix.lower() in (".yaml", ".yml", ".json"):
            data = read_data_file(path)
            if isinstance(data, dict) and str(data.get("view_id") or "") == view_id:
                return path
    return None


def _shipped_only(view_id: str) -> None:
    """Refuse a change to a shipped view the estate has no copy of, saying how
    to make one: the editor's save writes the estate's own copy, which says
    `replaces:`, and a pin or a hide then changes that copy."""
    if _shipped_view_file(view_id) is not None:
        raise ApiError("%r is a view shipped with terrane. Open it in the view editor and save it to make "
                       "this estate's own copy, which stands in for the shipped one; change that copy." % view_id,
                       409)


def _with_replaces(text: str, view_id: str) -> str:
    """A shipped view's text as the estate's copy of it: `replaces:` with its
    own id, under the `view_id` line, unless it says so already."""
    if re.search(r"^replaces\s*:", text, re.M):
        return text
    lines = text.splitlines(keepends=True)
    for i, line in enumerate(lines):
        if re.match(r"^view_id\s*:", line):
            return "".join(lines[:i + 1] + ["replaces: %s\n" % view_id] + lines[i + 1:])
    return "replaces: %s\n" % view_id + text


def _yaml_complaint(message: str) -> str:
    """The parser's complaint, minus the parts that mean nothing in a text box.

    PyYAML answers with a source name (`<unicode string>`), a position, a copy
    of the offending line and a caret under it. In a file that is helpful; in a
    textarea the person is already looking at the line, so what is left worth
    saying is what went wrong and where.
    """
    lines = [line for line in str(message).splitlines() if line.strip()]
    complaints: List[str] = []
    where = ""
    skip_snippet = False
    for line in lines:
        stripped = line.strip()
        if stripped == "^":
            continue
        position = re.search(r"line (\d+), column (\d+)(:?)", stripped)
        if position:
            where = "line %s, column %s" % position.groups()[:2]
            # PyYAML's own parser follows a position ending in a colon with the
            # source line, echoed back; libyaml's has no colon and no echo, and
            # the line after it is the complaint itself.
            skip_snippet = bool(position.group(3))
            continue
        if skip_snippet:
            skip_snippet = False
            continue
        if complaints and stripped == complaints[-1]:
            continue
        complaints.append(stripped)

    if not complaints:
        detail = "could not parse it"
    elif len(complaints) == 1:
        detail = complaints[0]
    else:
        # The last line names what actually broke; the first names the context.
        detail = "%s (%s)" % (complaints[-1], complaints[0])
    return detail + (" at " + where if where else "")


def view_mark(path: Path) -> str:
    """What says whether a view's file is the one a page read: the hash of its
    bytes, and "" when there is no file."""
    try:
        return hashlib.sha256(path.read_bytes()).hexdigest()
    except FileNotFoundError:
        return ""


def _marked(path: Path) -> Dict[str, str]:
    """The mark as an answer carries it: on a team server only."""
    return {} if TEAM is None else {"mark": view_mark(path)}


def _not_moved(body: dict, path: Path) -> None:
    """On a team server, refuse a save of the view at `path` made from an
    older file than is there. Everyone edits one copy and a page sends the
    whole view, so the last to save took the others' work out unasked.
    Called inside the `_LOCK` block that writes, or the file could change
    between the look and the write."""
    if TEAM is None:
        return
    mark = body.get("mark")
    if not isinstance(mark, str):
        # A page loaded before the server was updated does not know to send it.
        raise ApiError("reload the page to go on saving", 409, {"saved": False})
    now = view_mark(path)
    if mark != now:
        raise ApiError("someone else changed this diagram", 409, {"saved": False, "moved": True, "mark": now})


def _view_from_text(text: str, expect_id: Optional[str] = None):
    """Parse editor text into a View, with the failure the editor should show."""
    try:
        data = parse_data_text(text, "the view you are editing")
    except ModelFileError as exc:
        raise ApiError("that is not valid YAML: %s" % _yaml_complaint(exc.message), 422)
    if not isinstance(data, dict):
        raise ApiError("a view is a mapping of fields, not a %s" % type(data).__name__, 422)
    try:
        view = parse_view(data)
    except ViewError as exc:
        raise ApiError(str(exc), 422)
    if not SAFE_ID.match(str(view.view_id)):
        raise ApiError("a view id must be an identifier: letters, digits, . _ -", 422)
    if expect_id and str(view.view_id) != expect_id:
        raise ApiError(
            "this file is %s; changing view_id to %r would leave two views claiming "
            "one file. Save it as a new view instead." % (expect_id, view.view_id),
            409,
        )
    return _with_places(view)


def api_view(query, _body) -> dict:
    """The source of one view, plus what the editor needs to help someone write.

    Every diagram in here is a query, so the honest thing to let someone edit
    is the query -- not a canvas that pretends the diagram is the artifact.
    """
    view_id = (query.get("id") or [""])[0]
    model, _views = _load_all()

    marked = {} if TEAM is None else {"mark": ""}
    if view_id:
        path = _existing_view_file(view_id, reading=True)
        if path is not None:
            # Before the text is read: written in between, the file is then
            # newer than its mark, and the save is refused, not let through.
            marked = _marked(path)
        shipped = _shipped_view_file(view_id) if path is None else None
        draft = _draft_file(view_id) if path is None and shipped is None else None
        if path is None and shipped is None and draft is None:
            raise ApiError("unknown view %r" % view_id, 404)
        if draft is not None:
            text = draft.read_text(encoding="utf-8-sig")
            where = "a draft, not in the estate yet"
        elif shipped is not None:
            # The shipped text, shown; a save writes the estate's own copy.
            text = shipped.read_text(encoding="utf-8-sig")
            where = "shipped with terrane; saving writes %s" % (Path("30_VIEWS") / (view_id + VIEW_SUFFIX)).as_posix()
        else:
            text = path.read_text(encoding="utf-8-sig")
            where = str(path.relative_to(REPO_ROOT))
    else:
        # A starter that resolves to something on the first preview. An empty
        # box is a worse place to begin than a working example.
        text = STARTER_VIEW % ("my-view", "My View")
        where = str(Path("30_VIEWS") / ("my-view" + VIEW_SUFFIX))

    try:
        data = parse_data_text(text, where)
    except ModelFileError:
        data = None
    return {
        "id": view_id,
        "text": text,
        "data": data if isinstance(data, dict) else None,
        "path": where,
        "isNew": not view_id,
        "draft": bool(view_id) and _draft_file(view_id) is not None and _existing_view_file(view_id) is None,
        "help": _view_help(model),
        "vocab": _view_vocabulary(model),
        **marked,
    }


#: Fields a filter or a box has no use for: free text, and the bookkeeping of
#: a shape. The composer lists every other field a type has.
_UNFILTERED = ("name", "description", "archetype_instance", "module", "last_reviewed")


def _view_vocabulary(model) -> dict:
    """What the composer offers, read out of the model: for each type, how
    many there are and each field with the values it holds -- the declared
    list where the metamodel has one, else the values in use, most used
    first -- and every relation with its two ends. A value nobody has used
    yet is still typed, never refused."""
    types: Dict[str, Any] = {}
    for type_name, entity_type in ENTITY_TYPES.items():
        records = list(model.entities.get(type_name, {}).values())
        fields = []
        for spec in entity_type.fields:
            if spec.name in _UNFILTERED or spec.name == entity_type.pk:
                continue
            seen: Dict[str, int] = {}
            for record in records:
                value = record.get(spec.name)
                for item in (value if isinstance(value, list) else [value]):
                    if item in (None, "") or isinstance(item, dict):
                        continue
                    seen[str(item)] = seen.get(str(item), 0) + 1
            if not seen and not spec.enum and not spec.scale:
                continue
            values = list(spec.enum) if spec.enum else [str(n) for n in range(len(spec.scale))] if spec.scale else [
                v for v, _n in sorted(seen.items(), key=lambda kv: (-kv[1], kv[0]))[:60]
            ]
            fields.append({"name": spec.name, "values": values, "ref": spec.ref, "used": sum(seen.values())})
        if type_name == "capabilities":
            # What the model works out about a capability: colored and
            # grouped by, never filtered on or set, so it says so.
            for name, dimension in assessment_module.DIMENSIONS.items():
                fields.append({"name": name, "values": list(dimension.words), "ref": None, "used": len(records),
                               "derived": True, "label": dimension.label})
        types[type_name] = {"label": entity_type.label, "count": len(records), "fields": fields}
    relations = [
        {"name": name, "left": spec.left, "right": spec.right, "qualifier": spec.qualifier}
        for name, spec in sorted(RELATION_TYPES.items())
    ]
    return {"types": types, "relations": relations}


def _view_help(model) -> dict:
    """The vocabulary, taken from the model rather than from a document.

    A cheatsheet written by hand goes stale; this cannot.
    """
    group_fields = set()
    for type_name, entity_type in ENTITY_TYPES.items():
        for record in model.entities.get(type_name, {}).values():
            for field in entity_type.fields:
                if record.get(field.name) not in (None, "") and not field.ref:
                    group_fields.add(field.name)
    for skip in ("name", "description", "tags"):
        group_fields.discard(skip)

    return {
        "types": sorted(ENTITY_TYPES),
        "relations": sorted(RELATION_TYPES),
        "edgeVia": ["interfaces", "owner", "source_of_truth"] + sorted(RELATION_TYPES),
        "operators": [
            {"name": "tags_any", "note": "matches if the record carries any of these tags"},
            {"name": "tags_all", "note": "matches only if it carries all of them"},
            {"name": "tags_none", "note": "excludes anything carrying one of them"},
            {"name": "has_any", "note": "relation names: at least one of them exists"},
            {"name": "has_all", "note": "every one of those relations exists"},
            {"name": "has_none", "note": "none of those relations exists"},
            {"name": "id_in", "note": "an explicit list of ids"},
            {"name": "id_prefix", "note": "every id starting with this"},
            {"name": "<field>: [a, b]", "note": "field equals any of these values"},
            {"name": "<field>: {not: [a]}", "note": "field is none of these"},
            {"name": "<field>: {exists: true}", "note": "field is present and not empty"},
        ],
        "groupFields": sorted(group_fields),
        "layouts": ["LR", "TB"],
    }


def api_view_preview(query, body) -> dict:
    """Draw the view in the editor without writing anything to disk.

    Given text, the text is drawn and handed back parsed, which is how the
    file editor returns to the composer. Given data, the data is drawn and
    handed back as the file it would be saved as: the view's own file
    rewritten by value, or a new one written plain. The composer shows that
    text, and saves a new view from it."""
    data = body.get("data")
    view_id = str(body.get("id") or "").strip() or None
    if isinstance(data, dict):
        try:
            view = _with_places(parse_view(data))
        except ViewError as exc:
            raise ApiError(str(exc), 422)
        existing = _existing_view_file(view_id) if view_id else None
        if existing is not None:
            text = records_module.rewrite(existing.read_text(encoding="utf-8-sig"), data)
        else:
            text = yaml_text(data)
    else:
        text = str(body.get("text") or "")
        view = _view_from_text(text)
        data = parse_data_text(text, "the view you are editing")
    model, _views = _load_all()
    try:
        payload = _graph_payload(model, view, _palette(model, query))
    except ViewError as exc:
        raise ApiError(str(exc), 409)
    payload["preview"] = True
    payload["text"] = text
    payload["data"] = data
    return payload


def api_view_save(_query, body) -> dict:
    text = str(body.get("text") or "")
    editing = str(body.get("id") or "").strip() or None

    with _LOCK:
        copying = editing is not None and _shipped_view_file(editing) is not None
        if editing is not None and _existing_view_file(editing) is None and not copying:
            _not_moved(body, _view_path(editing))
            raise ApiError("unknown view %r" % editing, 404)

        view = _view_from_text(text, expect_id=editing)
        view_id = str(view.view_id)
        existing = _existing_view_file(view_id)
        if editing is None and existing is not None:
            raise ApiError(
                "a view called %r already exists in %s. Open it and edit it, or "
                "choose another id." % (view_id, existing.relative_to(REPO_ROOT)),
                409,
            )
        if editing is None and _shipped_view_file(view_id) is not None:
            raise ApiError(
                "%r is the id of a view shipped with terrane. Open that view and save it to make this "
                "estate's own copy, or choose another id." % view_id, 409)
        if copying:
            # The estate's own copy of a shipped view, standing in for it.
            text = _with_replaces(text, view_id)
        path = _held(existing if existing is not None else _view_path(view_id))

        _not_moved(body, path)
        previous = path.read_text(encoding="utf-8-sig") if path.exists() else None
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text if text.endswith("\n") else text + "\n", encoding="utf-8")

        # Everything is loaded again from disk: a view that only parses in
        # memory is not saved, it is a file the next start would refuse.
        try:
            model, views = _load_all()
        except (ModelError, ArchetypeError, ViewError, ModelFileError) as exc:
            if previous is None:
                path.unlink()
            else:
                path.write_text(previous, encoding="utf-8")
            raise ApiError("saving that would break the model: %s" % exc, 409)

        report = _report(model, views)
        problem = None
        try:
            graph = resolve(model, view)
            counts = {"nodes": len(graph.nodes), "edges": len(graph.edges)}
            notes = list(graph.notes)
        except ViewError as exc:
            # Saved anyway. Someone stopping halfway through an edit should not
            # lose the work, but they should be told the view draws nothing.
            counts = {"nodes": 0, "edges": 0}
            notes = []
            problem = str(exc)
        marked = _marked(path)

    return {
        **marked,
        "id": view_id,
        "title": view.title,
        "path": str(path.relative_to(REPO_ROOT)),
        "created": previous is None,
        "counts": counts,
        "notes": notes,
        "problem": problem,
        "errors": [f.format() for f in report.errors],
        "warnings": len(report.warnings),
    }


def api_view_compose(_query, body) -> dict:
    """Save a view from its data rather than its text, keeping every line of
    the file whose value did not change: the comment beside an expansion
    rule, a description wrapped by hand. The composer and the connect
    chooser's "draw these lines here" both write this way, so the file stays
    one a person would recognize as theirs."""
    view_id = str(body.get("id") or "").strip()
    data = body.get("data")
    if not isinstance(data, dict):
        raise ApiError("a view is a mapping of fields", 422)
    with _LOCK:
        path = _existing_view_file(view_id)
        if path is None:
            _not_moved(body, _view_path(view_id))
            _shipped_only(view_id)
            raise ApiError("unknown view %r" % view_id, 404)
        if str(data.get("view_id") or "") != view_id:
            raise ApiError(
                "this file is %s; changing view_id would leave two views claiming one file" % view_id, 409)
        try:
            view = _with_places(parse_view(data))
        except ViewError as exc:
            raise ApiError(str(exc), 422)
        _not_moved(body, path)
        old = path.read_text(encoding="utf-8-sig")
        _write_text(path, records_module.rewrite(old, data))
        try:
            model, views = _load_all()
        except (ModelError, ArchetypeError, ViewError, ModelFileError) as exc:
            _write_text(path, old)
            raise ApiError("saving that would break the model: %s" % exc, 409)
        problem = None
        try:
            graph = resolve(model, view) if not view.parameters else None
            counts = {"nodes": len(graph.nodes), "edges": len(graph.edges)} if graph else None
        except ViewError as exc:
            counts = {"nodes": 0, "edges": 0}
            problem = str(exc)
        marked = _marked(path)
    return {
        **marked,
        "id": view_id,
        "path": path.relative_to(REPO_ROOT).as_posix(),
        "counts": counts,
        "problem": problem,
    }


def _field_via(field_name: str) -> List[str]:
    """The edge kinds that draw a reference field, for "does this view show
    it"; `owner` and `source_of_truth` are the names views use for the two
    every drawing knows."""
    out = [field_name]
    if field_name == "owner_org_id":
        out.append("owner")
    return out


def _qualifier_values(model, name: str, spec) -> List[str]:
    """What has been written in a relation's qualifier before, most used
    first, so the chooser offers the words the model already uses rather
    than a box to type a new spelling of one into."""
    seen: Dict[str, int] = {}
    for row in model.relation_rows(name):
        value = str(row.get(spec.qualifier) or "").strip()
        if value:
            seen[value] = seen.get(value, 0) + 1
    return [v for v, _n in sorted(seen.items(), key=lambda kv: (-kv[1], kv[0]))][:10]


def api_connect_options(query, _body) -> dict:
    """Every way the metamodel lets two things be joined, both ways round,
    and which of them already are: a relation row, an interface between two
    systems, or one of them naming the other in a reference field. With a
    view, each says whether that drawing draws such a line, so a connection
    made on a drawing that would not show it can say so."""
    a = (query.get("from") or [""])[0]
    b = (query.get("to") or [""])[0]
    view_id = (query.get("view") or [""])[0]
    model, views = _load_all()
    found_a, found_b = model.find(a), model.find(b)
    if found_a is None or found_b is None:
        raise ApiError("unknown entity %r" % (a if found_a is None else b), 404)
    if a == b:
        raise ApiError("a thing is not connected to itself here")
    ta, ra = found_a
    tb, rb = found_b

    drawn_vias = None
    if view_id:
        view, _from_id = _find_view(views, view_id)
        if view is not None:
            drawn_vias = {str(e.get("via")) for e in (view.edges or [{"via": "interfaces"}])}

    def drawn(vias):
        if drawn_vias is None:
            return None
        return any(v in drawn_vias for v in vias)

    options: List[dict] = []
    for name, spec in sorted(RELATION_TYPES.items()):
        pairs = [(a, b, ta, tb), (b, a, tb, ta)] if a != b else [(a, b, ta, tb)]
        for left, right, left_type, right_type in pairs:
            if spec.left != left_type or spec.right != right_type:
                continue
            exists = [
                str(row.get(spec.qualifier) or "") if spec.qualifier else ""
                for row in model.relation_rows(name)
                if str(row.get(spec.left_column)) == left and str(row.get(spec.right_column)) == right
            ]
            options.append({
                "kind": "relation", "relation": name, "from": left, "to": right,
                "qualifier": spec.qualifier,
                "values": _qualifier_values(model, name, spec) if spec.qualifier else [],
                "exists": bool(exists), "existing": exists,
                "drawn": drawn([name]),
            })
    if ta == "systems" and tb == "systems":
        # Every kind of connection the library knows, for the second step: a
        # new interface is proposed with the chosen kind's fields. And what
        # either end offers that the connection could go through: the API
        # the one called offers, the topic the one publishing offers.
        kinds = _connection_kinds()
        for source, target in ((a, b), (b, a)):
            found = [
                r for r in model.all_of("interfaces")
                if r.get("source_system_id") == source and r.get("target_system_id") == target
            ]
            offered = [_offered_payload(model, r) for r in model.all_of("offered_interfaces")
                       if (r.get("system_id") == target and r.get("integration_style") != "Event")
                       or (r.get("system_id") == source and r.get("integration_style") == "Event")]
            options.append({
                "kind": "interface", "from": source, "to": target,
                "exists": bool(found), "existing": [str(r.get("interface_id")) for r in found],
                "existingKinds": sorted({kinds[k].name for k in (kind_of(r, kinds) for r in found) if k}),
                "kinds": [_kind_payload(k) for k in kinds.values()],
                "offered": sorted(offered, key=lambda o: o["name"].lower()),
                "drawn": drawn(["interfaces"]),
            })
    if {ta, tb} == {"systems", "offered_interfaces"}:
        # A system dropped on an interface another system offers: a
        # connection between the two systems, through it. Made the way the
        # traffic runs: the caller to the API's owner, a topic's publisher
        # to its reader.
        door, door_record, other = (b, rb, a) if tb == "offered_interfaces" else (a, ra, b)
        owner = str(door_record.get("system_id") or "")
        if owner and owner != other:
            event = door_record.get("integration_style") == "Event"
            source, target = (owner, other) if event else (other, owner)
            found = [r for r in model.all_of("interfaces")
                     if r.get("offered_interface_id") == door
                     and r.get("source_system_id") == source and r.get("target_system_id") == target]
            located = model.find(owner)
            options.insert(0, {
                "kind": "through", "from": source, "to": target, "door": _offered_payload(model, door_record),
                "ownerName": located[1].get("name") if located else owner,
                "exists": bool(found), "existing": [str(r.get("interface_id")) for r in found],
                "drawn": drawn(["interfaces"]),
            })
    for holder, other, holder_type, other_type, record in ((a, b, ta, tb, ra), (b, a, tb, ta, rb)):
        for spec in ENTITY_TYPES[holder_type].fields:
            if spec.ref != other_type or spec.name in ("source_system_id", "target_system_id"):
                continue
            home = records_module.home_of(holder_type, record)
            editable = home.kind in ("own", "shared", "harvested")
            options.append({
                "kind": "field", "field": spec.name, "from": holder, "to": other,
                "current": record.get(spec.name) or None,
                "exists": str(record.get(spec.name) or "") == other,
                "editable": editable, "why": None if editable else home.note,
                "drawn": drawn(_field_via(spec.name)),
            })

    return {
        "from": {"id": a, "type": ta, "name": ra.get("name") or a},
        "to": {"id": b, "type": tb, "name": rb.get("name") or b},
        # Ordered by what the estate does, each with its reason (V15).
        "options": match_module.rank_connections(model, options, _connection_kinds()),
    }


def _offered_payload(model, record: dict) -> dict:
    """An offered interface as the connect chooser offers it: what a new
    connection through it is proposed with."""
    owner = model.find(str(record.get("system_id") or ""))
    return {
        "id": record["offered_interface_id"], "name": record.get("name") or record["offered_interface_id"],
        "system": record.get("system_id"), "systemName": owner[1].get("name") if owner else record.get("system_id"),
        "protocol": record.get("protocol") or "", "integration_style": record.get("integration_style") or "",
        "auth_method": record.get("auth_method") or "", "data_classification": record.get("data_classification") or "",
        "frequency": record.get("frequency") or "",
    }


def api_regroup_options(_query, body) -> dict:
    """What dropping a box into another boundary would change, asked before
    anything is written. A boundary is one value of a field, so the answer
    is the field set on the record, from what to what, and every drawing
    grouped by that field the box moves on, joins or leaves -- or why this
    record cannot be moved from here. The write is the one-field save."""
    entity_id = str(body.get("id") or "").strip()
    into = []
    for level in body.get("into") or []:
        if not isinstance(level, dict) or not str(level.get("field") or "").strip():
            raise ApiError("each level of `into` is a field and a value")
        into.append((str(level["field"]).strip(), level.get("value")))
    if not into:
        raise ApiError("nothing to move it into")
    model, views = _load_all()
    try:
        plan = regroup_module.plan(model, views, entity_id, into)
    except KeyError:
        raise ApiError("unknown entity %r" % entity_id, 404)
    fields = {f.name: f for f in ENTITY_TYPES[plan.entity_type].fields}
    # The drawing the box was dropped on, so the chooser can call the rest
    # "other" views, and warn when the move takes the box off this one.
    here, from_id = _find_view(views, str(body.get("view") or ""))
    here_subject = str(body.get("subject") or next(iter(from_id.values()), ""))

    def said(field, value):
        # A reference field holds an id, and the boundary was labeled with
        # the name; the chooser says it the way the drawing did.
        if value in (None, ""):
            return ""
        spec = fields.get(field)
        if spec is not None and spec.ref:
            located = model.get(spec.ref, str(value))
            if located and located.get("name"):
                return str(located["name"])
        return str(value)

    def plain(value):
        return value if value is None or isinstance(value, (str, int, float, bool)) else str(value)

    return {
        "entity": {"id": plan.entity_id, "type": plan.entity_type, "name": plan.name},
        "changes": [
            {
                "field": c.field,
                "words": regroup_module.words(c.field),
                "before": plain(c.before), "beforeLabel": said(c.field, c.before),
                "after": plain(c.after), "afterLabel": said(c.field, c.after),
            }
            for c in plan.changes
        ],
        "blocked": plan.blocked,
        "note": plan.note,
        "drawings": [
            {
                "view": d.view_id, "title": d.title, "subject": d.subject,
                "subjectName": d.subject_name, "effect": d.effect,
                "here": here is not None and d.view_id == here.view_id
                and (not d.subject or d.subject == here_subject),
            }
            for d in plan.drawings
        ],
    }


def api_view_delete(_query, body) -> dict:
    view_id = str(body.get("id") or "").strip()
    with _LOCK:
        path = _existing_view_file(view_id)
        if path is None:
            _not_moved(body, _view_path(view_id))
            _shipped_only(view_id)
            raise ApiError("unknown view %r" % view_id, 404)
        # A view file holds exactly one view, so removing it removes one thing.
        # The entity delete guard exists because that is not true of every file.
        data = read_data_file(path)
        if not isinstance(data, dict) or str(data.get("view_id") or "") != view_id:
            raise ApiError("%s does not hold only %s" % (path.name, view_id), 409)
        _not_moved(body, path)
        path.unlink()
        model, views = _load_all()
        report = _report(model, views)
        marked = _marked(path)
    return {
        **marked,
        "deleted": view_id,
        "path": str(path.relative_to(REPO_ROOT)),
        "errors": [f.format() for f in report.errors],
        "warnings": len(report.warnings),
    }


ARCHETYPE_SUFFIX = ".yaml"

STARTER_ARCHETYPE = """\
archetype_id: %s
title: %s
version: 0.1.0
applies_to: products
description: >
  What this shape actually creates, and why the pieces are the ones they are.
  An archetype is the difference between onboarding being a small edit and
  onboarding being a new diagram, so it is worth saying what it stands for.

# Values supplied per instance. `{name}` in any string below is replaced, and
# `{name|upper}`, `|lower`, `|slug` and `|title` are available as filters.
parameters:
  - name: slug
    required: true
    description: Short lower-case token used in identifiers, e.g. lending
  - name: product_name
    required: true
  - name: owner_org
    required: true

# Applied to every entity this creates, unless the entity overrides it.
defaults:
  status: Planned
  architecture_domain: Application
  togaf_layer: Application

provides:
  systems:
    - system_id: "SYS-{slug|upper}-API"
      name: "{product_name} API"
      description: The service this product exposes.
      criticality: High
      network_zone: Private-App

    - system_id: "SYS-{slug|upper}-STORE"
      name: "{product_name} Store"
      description: Where this product keeps its own state.
      criticality: High
      network_zone: Private-Data

  interfaces:
    - interface_id: "INT-{slug|upper}-API-STORE"
      name: "{product_name} API to Store"
      source_system_id: "SYS-{slug|upper}-API"
      target_system_id: "SYS-{slug|upper}-STORE"
      protocol: SQL
      integration_style: Request-response

relations:
  product_includes_system:
    - system_id: "SYS-{slug|upper}-API"
    - system_id: "SYS-{slug|upper}-STORE"
"""


def _archetype_path(archetype_id: str) -> Path:
    """Where a new shape is written: the organization's library when the
    model names one, the shipped one when it does not."""
    if not SAFE_ID.match(archetype_id):
        raise ApiError("an archetype id must be an identifier: letters, digits, . _ -")
    return own_root(REPO_ROOT).path / ARCHETYPES_DIR / (archetype_id + ARCHETYPE_SUFFIX)


def _existing_archetype_file(archetype_id: str) -> Optional[Path]:
    """The file holding the shape the model reads. The libraries are searched
    last first, so a shape the organization replaced opens as its own
    version, which is the one every product is built from."""
    if not SAFE_ID.match(str(archetype_id)):
        # Joined into a path below: `../10_MODEL/model` found model.yaml as
        # its canonical file, and the delete would have removed it.
        return None
    for base in reversed(_roots()):
        folder = base.path / ARCHETYPES_DIR
        canonical = folder / (archetype_id + ARCHETYPE_SUFFIX)
        if canonical.exists():
            return canonical
        for path in sorted(folder.glob("*")):
            if path.suffix.lower() not in (".yaml", ".yml", ".json"):
                continue
            try:
                data = read_data_file(path)
            except ModelFileError:
                continue
            if isinstance(data, dict) and str(data.get("archetype_id") or "") == archetype_id:
                return path
    return None


def _says_replaces(text: str, record_id: str) -> bool:
    """Whether a file's text says it stands in for `record_id`."""
    try:
        data = parse_data_text(text, "the file")
    except ModelFileError:
        return False
    items = data if isinstance(data, list) else [data]
    return any(
        isinstance(item, dict) and str(item.get(REPLACES) or "").strip() == record_id
        for item in items
    )


def _not_ours(kind: str, record_id: str, where: Path, home: LibraryRoot) -> ApiError:
    """The refusal for a save that would edit a library read before the
    organization's: say which, and the one line that makes it a replacement."""
    owner = library_of(REPO_ROOT, where)
    return ApiError(
        "%s %s is %s's (%s), and this model keeps its own library in %s/. Add `%s: %s` "
        "to save it there as your version, or choose another id."
        % (kind, record_id, "`%s/`" % owner if owner else "the shipped library",
           _shown(REPO_ROOT, where), home.name, REPLACES, record_id),
        409,
    )


def _archetype_from_text(text: str, expect_id: Optional[str] = None):
    try:
        data = parse_data_text(text, "the archetype you are editing")
    except ModelFileError as exc:
        raise ApiError("that is not valid YAML: %s" % _yaml_complaint(exc.message), 422)
    if not isinstance(data, dict):
        raise ApiError(
            "an archetype is a mapping of fields, not a %s" % type(data).__name__, 422
        )
    try:
        archetype = parse_archetype(data)
    except ArchetypeError as exc:
        raise ApiError(str(exc), 422)
    if not SAFE_ID.match(str(archetype.archetype_id)):
        raise ApiError("an archetype id must be an identifier: letters, digits, . _ -", 422)
    if archetype.applies_to not in ENTITY_TYPES:
        raise ApiError("applies_to names an unknown entity type %r" % archetype.applies_to, 422)
    if expect_id and str(archetype.archetype_id) != expect_id:
        raise ApiError(
            "this file is %s; changing archetype_id to %r would leave two archetypes "
            "claiming one file. Save it as a new archetype instead."
            % (expect_id, archetype.archetype_id),
            409,
        )
    return archetype


def _sample_instance(archetype) -> dict:
    """A stand-in instance, so a preview can show what the shape produces.

    Required parameters with no default get their own name as the value. That
    is obviously a placeholder in the output, which is the point: the preview
    is about the shape, not about a particular product.
    """
    entity_type = ENTITY_TYPES[archetype.applies_to]
    parameters = {}
    for param in archetype.parameters:
        if param.default is not None:
            parameters[param.name] = param.default
        elif param.required:
            parameters[param.name] = "sample-" + param.name
    return {
        entity_type.pk: "SAMPLE-" + str(archetype.archetype_id).upper(),
        "name": "Sample %s" % archetype.title,
        "status": "Planned",
        "archetype": archetype.archetype_id,
        "parameters": parameters,
    }


def _archetype_instances(model, archetype_id: str) -> List[str]:
    """The records that ask for a shape, not the ones the shape made.

    Generated entities carry the archetype name as well, so filtering on that
    field alone answers "every box this produced" when the question was "who
    asked for it".
    """
    return sorted(
        str(record[ENTITY_TYPES[type_name].pk])
        for type_name in ENTITY_TYPES
        for record in model.all_of(type_name)
        if record.get("archetype") == archetype_id
        and not record.get("archetype_instance")
    )


def api_archetype(query, _body) -> dict:
    """The source of one archetype, or a starter for a new one.

    An archetype is what makes onboarding a product a small edit instead of a
    new diagram, so being unable to write one in the app left the most valuable
    thing in the repository as a text-editor-only feature.
    """
    archetype_id = (query.get("id") or [""])[0]
    if archetype_id:
        path = _existing_archetype_file(archetype_id)
        if path is None:
            raise ApiError("unknown archetype %r" % archetype_id, 404)
        text = path.read_text(encoding="utf-8-sig")
        where = _shown(REPO_ROOT, path)
    else:
        text = STARTER_ARCHETYPE % ("my-archetype", "My Archetype")
        where = _shown(REPO_ROOT, _archetype_path("my-archetype"))

    model, _views = _load_all()
    return {
        "id": archetype_id,
        "text": text,
        "path": where,
        "isNew": not archetype_id,
        "instances": _archetype_instances(model, archetype_id) if archetype_id else [],
        "help": _archetype_help(),
    }


def _archetype_help() -> dict:
    return {
        "types": sorted(ENTITY_TYPES),
        "relations": sorted(RELATION_TYPES),
        "filters": [
            {"name": "{x|upper}", "note": "UPPER CASE, for identifiers"},
            {"name": "{x|lower}", "note": "lower case"},
            {"name": "{x|slug}", "note": "lower case with hyphens"},
            {"name": "{x|title}", "note": "Title Case, for names"},
        ],
        "instanceKeys": [
            {"name": "overrides", "note": "change a field on one generated entity"},
            {"name": "exclude", "note": "drop a generated entity, and what depended on it"},
            {"name": "extra", "note": "add entities alongside what the shape provides"},
            {"name": "patterns", "note": "patterns this instance applies beyond the shape's"},
            {"name": "choose", "note": "slot name to the option this instance takes, or `none`"},
        ],
        "shapeKeys": [
            {"name": "entity_defaults", "note": "what every entity has in common, by type, plus `all`"},
            {"name": "blocks", "note": "building blocks the shape is built on; `bind` names what is shared, `landing-zone` for the zone's own"},
            {"name": "provider", "note": "the cloud every block resolves against"},
            {"name": "runs_on", "note": "on a system: `block` or `block.component` it runs on"},
            {"name": "uses", "note": "on a system: shared tech service ids it runs on, or kinds the landing zone answers"},
            {"name": "patterns", "note": "patterns every instance applies"},
            {"name": "slots", "note": "where the shape varies: a need, its options, and the default"},
            {"name": "bind", "note": "the landing zone by kind: component type to the shared service that is that kind here"},
        ],
    }


def api_archetype_preview(_query, body) -> dict:
    """What this shape would create, without writing anything."""
    archetype = _archetype_from_text(str(body.get("text") or ""))
    try:
        expansion = expand(
            _sample_instance(archetype), archetype, archetype.applies_to, _expansion_library()
        )
    except ArchetypeError as exc:
        raise ApiError(str(exc), 409)

    produced = []
    for type_name, records in sorted(expansion.entities.items()):
        pk = ENTITY_TYPES[type_name].pk
        for record in records:
            produced.append(
                {
                    "type": type_name,
                    "id": str(record.get(pk) or ""),
                    "name": str(record.get("name") or ""),
                }
            )
    return {
        "id": archetype.archetype_id,
        "title": archetype.title,
        "appliesTo": archetype.applies_to,
        "parameters": [
            {"name": p.name, "required": p.required, "default": p.default,
             "description": p.description}
            for p in archetype.parameters
        ],
        "produces": produced,
        "relations": {name: len(rows) for name, rows in sorted(expansion.relations.items())},
        "counts": {
            "entities": len(produced),
            "relations": sum(len(r) for r in expansion.relations.values()),
        },
    }


def api_archetype_save(_query, body) -> dict:
    text = str(body.get("text") or "")
    editing = str(body.get("id") or "").strip() or None

    with _LOCK:
        if editing is not None and _existing_archetype_file(editing) is None:
            raise ApiError("unknown archetype %r" % editing, 404)

        archetype = _archetype_from_text(text, expect_id=editing)
        archetype_id = str(archetype.archetype_id)
        existing = _existing_archetype_file(archetype_id)
        home = own_root(REPO_ROOT)
        # A shape read from a library before the organization's is never
        # written in place while the model keeps one of its own: the save
        # goes to the organization's library as a replacement, which it has
        # to say it is.
        theirs = (
            existing is not None and home.name
            and library_of(REPO_ROOT, existing) != home.name
        )
        if theirs:
            if not _says_replaces(text, archetype_id):
                raise _not_ours("shape", archetype_id, existing, home)
            path = _archetype_path(archetype_id)
        elif editing is None and existing is not None:
            raise ApiError(
                "an archetype called %r already exists in %s. Open it and edit it, "
                "or choose another id." % (archetype_id, _shown(REPO_ROOT, existing)),
                409,
            )
        else:
            path = existing if existing is not None else _archetype_path(archetype_id)
        # Held inside the library it goes to, which for an estate with none
        # of its own is the shipped one, outside the estate.
        # (Pinned, the shipped library is refused here.)
        _held_in_a_library(path)
        previous = path.read_text(encoding="utf-8-sig") if path.exists() else None

        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text if text.endswith("\n") else text + "\n", encoding="utf-8")

        # Editing a shape re-expands every instance of it. If that breaks, the
        # edit is undone: a saved archetype that will not load is worse than a
        # rejected save, because the model stops loading at all.
        try:
            model, views = _load_all()
        except (ModelError, ArchetypeError, ViewError, ModelFileError) as exc:
            if previous is None:
                path.unlink()
            else:
                path.write_text(previous, encoding="utf-8")
            raise ApiError("saving that would break the model: %s" % exc, 409)

        report = _report(model, views)
        instances = _archetype_instances(model, archetype_id)
        generated = sum(
            1
            for type_name in ENTITY_TYPES
            for record in model.all_of(type_name)
            if str(record.get("archetype_instance") or "") in set(instances)
        )

    return {
        "id": archetype_id,
        "title": archetype.title,
        "path": _shown(REPO_ROOT, path),
        "created": previous is None,
        "instances": instances,
        "generated": generated,
        "errors": [f.format() for f in report.errors],
        "warnings": len(report.warnings),
    }


def api_archetype_delete(_query, body) -> dict:
    archetype_id = str(body.get("id") or "").strip()
    with _LOCK:
        path = _existing_archetype_file(archetype_id)
        if path is None:
            raise ApiError("unknown archetype %r" % archetype_id, 404)
        model, _views = _load_all()
        used_by = _archetype_instances(model, archetype_id)
        if used_by:
            # Removing it would delete every entity it generates, silently.
            raise ApiError(
                "%s is instantiated by %s. Delete those first, or change them to "
                "another archetype." % (archetype_id, ", ".join(used_by)),
                409,
            )
        _held_in_a_library(path).unlink()
        model, views = _load_all()
        report = _report(model, views)
    # Deleting the organization's version of a shape brings back the one it
    # replaced; the reply says so rather than leaving it to be noticed.
    restored = model.archetypes.get(archetype_id)
    return {
        "deleted": archetype_id,
        "path": _shown(REPO_ROOT, path),
        "restored": _shown(REPO_ROOT, restored.source_file) if restored is not None else "",
        "errors": [f.format() for f in report.errors],
        "warnings": len(report.warnings),
    }


def api_entity_source(query, _body) -> dict:
    """The YAML file behind one entity, for the times a form cannot say it."""
    entity_id = (query.get("id") or [""])[0]
    model, _views = _load_all()
    found = model.find(entity_id)
    if found is None:
        raise ApiError("unknown entity %r" % entity_id, 404)
    type_name, record = found

    source = record.get("_source_file")
    if not source:
        raise ApiError("%s was generated, so it has no file of its own" % entity_id, 409)
    path = Path(str(source))
    if not path.is_absolute():
        path = REPO_ROOT / path
    if not path.exists():
        raise ApiError("%s is recorded in %s, which is not there" % (entity_id, source), 404)

    data = read_data_file(path)
    instance = record.get("archetype_instance")
    why = None
    if instance:
        # Editing the output of a shape is editing the wrong thing: the next
        # expansion overwrites it, and the change is lost without a trace.
        why = (
            "%s is generated by the archetype instance %s. Edit that instance, or "
            "the archetype, and this is regenerated." % (entity_id, instance)
        )
    elif not isinstance(data, dict):
        # A file holding several records is edited as a whole or not at all,
        # and rewriting it from one entity's editor is how the other records in
        # it get lost. The same reason delete refuses to touch shared files.
        why = (
            "This file holds several records, so editing it here would rewrite "
            "the others. Open it in an editor."
        )
    return {
        "id": entity_id,
        "type": type_name,
        "text": path.read_text(encoding="utf-8-sig"),
        "path": str(path.relative_to(REPO_ROOT)),
        "editable": why is None,
        "why": why,
    }


def api_entity_source_save(_query, body) -> dict:
    entity_id = str(body.get("id") or "").strip()
    text = str(body.get("text") or "")

    with _LOCK:
        current = api_entity_source({"id": [entity_id]}, None)
        if not current["editable"]:
            raise ApiError(current["why"] or "that file is not editable here", 409)

        try:
            data = parse_data_text(text, current["path"])
        except ModelFileError as exc:
            raise ApiError("that is not valid YAML: %s" % _yaml_complaint(exc.message), 422)
        if not isinstance(data, dict):
            raise ApiError("this file holds one record, so it is a mapping", 422)

        pk = ENTITY_TYPES[current["type"]].pk
        if str(data.get(pk) or "") != entity_id:
            raise ApiError(
                "this file is %s. Changing %s renames the entity, which would leave "
                "every reference to it dangling; use the model tools for that."
                % (entity_id, pk),
                409,
            )

        path = _held(REPO_ROOT / current["path"])
        previous = path.read_text(encoding="utf-8-sig")
        path.write_text(text if text.endswith("\n") else text + "\n", encoding="utf-8")
        try:
            model, views = _load_all()
        except (ModelError, ArchetypeError, ViewError, ModelFileError) as exc:
            path.write_text(previous, encoding="utf-8")
            raise ApiError("saving that would break the model: %s" % exc, 409)
        report = _report(model, views)

    return {
        "id": entity_id,
        "path": current["path"],
        "errors": [f.format() for f in report.errors],
        "warnings": len(report.warnings),
    }


#: Keys the loader adds that are not part of anyone's model.
# The loader's own marks on a record, never a column: `_type` showed in every
# record table and its CSV until 2026-11-30, beside `_left` and `_right`.
INTERNAL_KEYS = ("_source", "_source_file", "_type")


def _cell(value) -> object:
    """A value a table can render and a CSV can hold."""
    if value is None or isinstance(value, (str, int, float, bool)):
        return value
    if isinstance(value, (list, tuple)):
        return ", ".join(str(v) for v in value)
    if isinstance(value, dict):
        return "; ".join("%s=%s" % (k, v) for k, v in sorted(value.items()))
    return str(value)


def _where(record: dict) -> str:
    source = record.get("_source_file") or record.get("_source") or ""
    if not source:
        return ""
    path = Path(str(source))
    try:
        return str(path.relative_to(REPO_ROOT))
    except ValueError:
        return str(source)


def _entity_table(model, type_name: str) -> dict:
    entity_type = ENTITY_TYPES[type_name]
    records = sorted(
        model.all_of(type_name),
        key=lambda r: str(r.get("name") or r.get(entity_type.pk) or "").lower(),
    )

    # Columns in the order the schema declares them, then anything the records
    # carry that the schema does not know about -- which is worth seeing, since
    # a field nobody declared is either a typo or a convention forming.
    declared = [f.name for f in entity_type.fields]
    ordered = [entity_type.pk] + [n for n in declared if n != entity_type.pk]
    extra = sorted(
        {
            key
            for record in records
            for key in record
            if key not in ordered and key not in INTERNAL_KEYS
            and not (type_name == "capabilities" and key in assessment_module.DIMENSIONS)
        }
    )

    columns = []
    for name in ordered + extra:
        field = next((f for f in entity_type.fields if f.name == name), None)
        filled = sum(1 for r in records if r.get(name) not in (None, "", [], {}))
        columns.append(
            {
                "name": name,
                "pk": name == entity_type.pk,
                "required": bool(field and field.required),
                "ref": field.ref if field else None,
                "enum": list(field.enum) if field and field.enum else None,
                "scale": list(field.scale) if field and field.scale else None,
                "declared": field is not None,
                "filled": filled,
            }
        )
    columns.append(
        {"name": SOURCE_FILE, "pk": False, "required": False, "ref": None,
         "enum": None, "declared": False, "derived": True, "filled": len(records)}
    )

    rows = []
    for record in records:
        row = {name: _cell(record.get(name)) for name in ordered + extra}
        row[SOURCE_FILE] = _where(record)
        rows.append(row)

    if type_name == "capabilities":
        # A capability's frameworks are relations, so a table of its fields
        # showed none; written out beside its name, read-only.
        cells = framework_cells(model)
        for row in rows:
            row[FRAMEWORKS_COLUMN] = cells.get(str(row[entity_type.pk]), "")
        columns.insert(2, {"name": FRAMEWORKS_COLUMN, "pk": False, "required": False, "ref": None, "enum": None,
                           "declared": False, "derived": True,
                           "filled": sum(1 for row in rows if row[FRAMEWORKS_COLUMN])})
        # And what the model works out about each one, after its
        # frameworks, read-only: the heat maps' dimensions as columns.
        worked = assessment_module.cells(model)
        for offset, name in enumerate(assessment_module.COLUMNS, 3):
            for row in rows:
                row[name] = worked.get(str(row[entity_type.pk]), {}).get(name, "")
            columns.insert(offset, {"name": name, "pk": False, "required": False, "ref": None, "enum": None,
                                    "declared": False, "derived": True,
                                    "filled": sum(1 for row in rows if row[name])})
        # The business domain each capability is in, its own or its
        # parent's, and where an inherited one comes from; and the levels of
        # its places in the framework the map opens on. The workbook writes
        # the same (`terrane.placements`): the table showed 224 of the
        # sample's 266 with no business domain (2026-11-30).
        domains = placements_module.domain_cells(model)
        for row in rows:
            held, source = domains.get(str(row[entity_type.pk]), ("", ""))
            row["company_domain"] = held
            row[placements_module.DOMAIN_FROM] = source
        for column in columns:
            if column["name"] == "company_domain":
                column["filled"] = sum(1 for row in rows if row["company_domain"])
        at = next(i for i, column in enumerate(columns) if column["name"] == "company_domain") + 1
        columns.insert(at, {"name": placements_module.DOMAIN_FROM, "pk": False, "required": False, "ref": None,
                            "enum": None, "declared": False, "derived": True,
                            "filled": sum(1 for row in rows if row[placements_module.DOMAIN_FROM])})
        lens_columns, lens = placements_module.lens_cells(model, placements_module.lens_frameworks(model))
        for row in rows:
            row.update({c: "" for c in lens_columns})
            row.update(lens.get(str(row[entity_type.pk]), {}))
        at = 3 + len(assessment_module.COLUMNS)
        for offset, name in enumerate(lens_columns):
            columns.insert(at + offset, {"name": name, "pk": False, "required": False, "ref": None, "enum": None,
                                         "declared": False, "derived": True,
                                         "filled": sum(1 for row in rows if row[name])})

    # What each column holds, for the heading's tooltip (terrane/dictionary.py).
    for column in columns:
        entry = dictionary_module.define_column(column["name"], type_name)
        if column["name"] == SOURCE_FILE:
            entry = dictionary_module.define(SOURCE_FILE, "relation tables") or entry
        column["help"] = entry.definition if entry else ""
    return {
        "kind": "entity",
        "id": type_name,
        "label": entity_type.label,
        "plural": type_name.replace("_", " "),
        "pk": entity_type.pk,
        "columns": columns,
        "rows": rows,
        "count": len(rows),
    }


#: The column a table names the file a record or a row is kept in.
SOURCE_FILE = "source_file"


def _name_column(id_column: str) -> str:
    """The column beside an id that names what it points at:
    `capability_id` is read by `capability_name`."""
    return (id_column[:-3] if id_column.endswith("_id") else id_column) + "_name"


def _relation_table(model, name: str) -> dict:
    spec = RELATION_TYPES[name]
    rows_in = model.relation_rows(name)
    ordered = [spec.left_column, spec.right_column]
    if spec.qualifier:
        ordered.append(spec.qualifier)
    extra = sorted(
        {
            key
            for row in rows_in
            for key in row
            if key not in ordered and key not in INTERNAL_KEYS
        }
    )

    def label_of(entity_id) -> str:
        located = model.find(str(entity_id))
        return str(located[1].get("name") or entity_id) if located else str(entity_id)

    # The ids are the record; the names are what makes it readable. Each is
    # named for the end it reads, `capability_name` beside `capability_id`:
    # until 2026-11-30 they were `_left` and `_right`, keys the table and its
    # CSV showed as headers.
    left_name, right_name = _name_column(spec.left_column), _name_column(spec.right_column)
    rows = []
    for row in rows_in:
        out = {name_: _cell(row.get(name_)) for name_ in ordered + extra}
        out[left_name] = label_of(row.get(spec.left_column))
        out[right_name] = label_of(row.get(spec.right_column))
        out[SOURCE_FILE] = _where(row)
        rows.append(out)
    rows.sort(key=lambda r: (str(r.get(left_name) or "").lower(), str(r.get(right_name) or "").lower()))

    columns = [
        {"name": spec.left_column, "pk": True, "required": True, "ref": spec.left,
         "enum": None, "declared": True, "filled": len(rows)},
        {"name": left_name, "pk": False, "required": False, "ref": None,
         "enum": None, "declared": False, "derived": True, "filled": len(rows)},
        {"name": spec.right_column, "pk": True, "required": True, "ref": spec.right,
         "enum": None, "declared": True, "filled": len(rows)},
        {"name": right_name, "pk": False, "required": False, "ref": None,
         "enum": None, "declared": False, "derived": True, "filled": len(rows)},
    ]
    if spec.qualifier:
        columns.append(
            {"name": spec.qualifier, "pk": False, "required": False, "ref": None,
             "enum": None, "declared": True,
             "filled": sum(1 for r in rows if r.get(spec.qualifier))}
        )
    for name_ in extra:
        columns.append(
            {"name": name_, "pk": False, "required": False, "ref": None,
             "enum": None, "declared": False,
             "filled": sum(1 for r in rows if r.get(name_) not in (None, "", [], {}))}
        )
    columns.append(
        {"name": SOURCE_FILE, "pk": False, "required": False, "ref": None,
         "enum": None, "declared": False, "derived": True, "filled": len(rows)}
    )

    for column in columns:
        if column["name"] in (spec.left_column, spec.right_column):
            entry = dictionary_module.define("<id>", "relation tables")
        elif column["name"] in (left_name, right_name):
            entry = dictionary_module.define("<end>_name", "relation tables")
        else:
            entry = (dictionary_module.define(column["name"], name)
                     or dictionary_module.define(column["name"], "relation tables"))
        column["help"] = entry.definition if entry else ""
    return {
        "kind": "relation",
        "id": name,
        "label": name.replace("_", " "),
        "left": spec.left,
        "right": spec.right,
        "columns": columns,
        "rows": rows,
        "count": len(rows),
    }


def api_outline(query, _body) -> dict:
    """A framework's outline, for Map to a framework to suggest from: every
    place in it a capability can be placed, at the level a capability
    answers to and below, written as a placement writes it. Until
    2026-11-24 the form offered only the places the model already used, so
    the first capability placed in a part of BIAN had its path typed from
    memory. A framework with no outline answers with no places."""
    framework_id = (query.get("framework") or [""])[0]
    model, _views = _load_all()
    record = model.get("frameworks", framework_id)
    if record is None:
        raise ApiError("unknown framework %r" % framework_id, 404)
    try:
        outline = outline_of(record, load_outlines(model.root))
    except OutlineError as exc:
        raise ApiError(str(exc), 422)
    if outline is None:
        return {"framework": framework_id, "outline": None, "counted": None, "paths": []}
    paths = [outline.written_path(n) for n in outline.walk()
             if n.kind == "node" and n.depth >= outline.counted_depth]
    return {"framework": framework_id, "outline": outline.title, "counted": outline.counted, "paths": paths}


def api_table(query, _body) -> dict:
    """The model as tables: every field of every record, nothing hidden.

    A diagram answers a question somebody already had. A table is where you go
    when you do not know what you are looking for yet, and it is the one thing
    a model in files cannot show you without a text editor open.
    """
    type_name = (query.get("type") or [""])[0]
    relation = (query.get("relation") or [""])[0]
    model, _views = _load_all()

    if type_name:
        if type_name not in ENTITY_TYPES:
            raise ApiError("unknown entity type %r" % type_name, 404)
        return _entity_table(model, type_name)
    if relation:
        if relation not in RELATION_TYPES:
            raise ApiError("unknown relation %r" % relation, 404)
        return _relation_table(model, relation)

    return {
        "kind": "catalog",
        "entities": [
            {"id": name, "label": ENTITY_TYPES[name].label,
             "plural": name.replace("_", " "),
             "count": len(model.all_of(name))}
            for name in sorted(ENTITY_TYPES)
        ],
        "relations": [
            {"id": name, "label": name.replace("_", " "),
             "left": RELATION_TYPES[name].left, "right": RELATION_TYPES[name].right,
             "count": len(model.relation_rows(name))}
            for name in sorted(RELATION_TYPES)
        ],
    }


def _field_coverage(model) -> List[dict]:
    out = []
    for type_name in sorted(ENTITY_TYPES):
        entity_type = ENTITY_TYPES[type_name]
        records = model.all_of(type_name)
        fields = []
        for field in entity_type.fields:
            if field.name == entity_type.pk:
                continue
            filled = sum(1 for r in records if r.get(field.name) not in (None, "", [], {}))
            fields.append(
                {
                    "name": field.name,
                    "required": field.required,
                    "filled": filled,
                    "share": round(filled / len(records), 3) if records else 0.0,
                }
            )
        out.append(
            {
                "type": type_name,
                "label": entity_type.label,
                "plural": type_name.replace("_", " "),
                "count": len(records),
                "fields": fields,
            }
        )
    return out


def _ends(model, relation: str, side: str) -> set:
    spec = RELATION_TYPES[relation]
    column = spec.left_column if side == "left" else spec.right_column
    return {str(row.get(column)) for row in model.relation_rows(relation) if row.get(column)}


def _gap(model, key: str, title: str, why: str, type_name: str, ids) -> dict:
    entity_type = ENTITY_TYPES[type_name]
    items = []
    for entity_id in sorted(ids):
        record = model.get(type_name, entity_id) or {}
        items.append({"id": entity_id, "name": record.get("name") or entity_id,
                      "type": type_name})
    return {
        "key": key,
        "title": title,
        "why": why,
        "type": type_name,
        "total": len(model.all_of(type_name)),
        "items": items,
        "count": len(items),
    }


#: What each drift category asks of a person, the same words the report uses.
DRIFT_ACTIONS = {
    "LINKED_OK": "Nothing. Linked and agreeing.",
    "ATTR_MISMATCH": "Decide per field. field_sot.yaml records who wins.",
    "UNLINKED_MATCH": "Record cmdb_ci_sys_id on the record to make the link durable.",
    "CANDIDATE_MATCH": "Human confirmation. Not applied automatically.",
    "AMBIGUOUS": "Disambiguate the model names, then re-run.",
    "MODEL_ONLY": "Either the CI is missing from ServiceNow, or the record is stale.",
    "CMDB_ONLY": "Either the model is incomplete, or the CI is junk. Usually the latter, for now.",
}


def api_cmdb_drift(query, _body) -> dict:
    """The model against a CMDB export, read-only: the same reconciliation
    `terrane cmdb drift` runs, for the Drift panel. `export` names a CSV inside
    the repository, or a source's folder, whose every CI export is read with
    its own field_sot.yaml, as its Sources card counts them; left out, the
    sample exports, one per table. Nothing is written to ServiceNow or to
    the model."""
    asked = (query.get("export") or [""])[0].strip()
    base = REPO_ROOT / "60_SOURCES" / "servicenow"
    if asked:
        path = _held(REPO_ROOT / asked, reading=True).resolve()
        if not path.exists():
            raise ApiError("CI export not found: %s" % asked, 404)
        if path.is_dir():
            # A source's card counts every export in its folder; opened from
            # the card, Checks read only the first by name, which since
            # 2026-11-25 was the capabilities' and not the applications'.
            paths = cmdb_exports_in(path)
            if not paths:
                raise ApiError("no CI export in %s" % asked, 404)
            if (path / "field_sot.yaml").exists():
                base = path
        else:
            paths = [path]
    else:
        paths = sample_exports(REPO_ROOT)
        if not paths:
            raise ApiError("no sample CI export in 60_SOURCES/servicenow", 404)
    model, _views = _load_all()
    rows = read_ci_exports(paths)
    field_sot = load_field_sot(base / "field_sot.yaml") if (base / "field_sot.yaml").exists() else {}
    shown = ", ".join(str(p.resolve().relative_to(REPO_ROOT.resolve())).replace("\\", "/") for p in paths)
    result = reconcile_cmdb(model, rows, field_sot=field_sot, export_path=shown)
    plural = {k.type_name: k.plural for k in CMDB_KINDS}
    return {
        "export": shown,
        "ciRecords": len(rows),
        # Per kind the export holds CIs of: a record linked by its sys_id
        # counts once, however many of its fields disagree.
        "coverage": [
            {"type": type_name, "label": plural.get(type_name, type_name), "records": total, "linked": linked,
             "percent": round(100.0 * linked / total) if total else None}
            for type_name, (linked, total) in (result.coverage or {}).items()
        ],
        "counts": dict(sorted(result.counts.items())),
        "setAside": result.set_aside,
        "setAsideNote": cmdb_set_aside_sentence(result.set_aside, markdown=False) if result.set_aside else "",
        "actions": DRIFT_ACTIONS,
        "fieldSot": dict(result.field_sot),
        "rows": [row._asdict() for row in result.rows],
    }


def api_diff(query, _body) -> dict:
    """What changed in the architecture since a revision, in the model's own
    terms: `since` is any git revision (default the previous commit), `until`
    a later one or, left out, the working tree with its uncommitted edits."""
    from terrane import diff as diff_module

    if PINNED:
        # `git -C` finds the nearest repository above the estate, which on
        # a shared server can be one that is not the estate's at all.
        raise ApiError("comparing revisions reads git, which this app does not run when it serves one estate", 403)
    since = (query.get("since") or ["HEAD~1"])[0].strip() or "HEAD~1"
    until = (query.get("until") or [""])[0].strip() or None
    try:
        result = diff_module.between(REPO_ROOT, since, until)
    except diff_module.DiffError as exc:
        raise ApiError(str(exc), 400)
    payload = diff_module.as_dict(result)
    payload["markdown"] = diff_module.format_markdown(result)
    return payload


def api_log(query, _body) -> dict:
    """The last few commits, for the home page: what changed, when, in the
    words of whoever changed it. Read from git where the app runs; the
    hosted copy bakes the log of the commit it was built from, so the page
    and the deck beside it describe the same revision. A checkout with no
    history says so rather than inventing one."""
    import subprocess

    if PINNED:
        # `git -C` walks up to the nearest repository: an estate in a folder
        # inside another checkout answered with that history, commit
        # subjects that are not the estate's among it.
        return {"commits": []}
    try:
        count = max(1, min(50, int((query.get("n") or ["8"])[0])))
    except ValueError:
        count = 8
    try:
        run = subprocess.run(
            ["git", "-C", str(REPO_ROOT), "log", "-n", str(count), "--date=short",
             "--format=%h%x1f%ad%x1f%s"],
            capture_output=True, text=True, encoding="utf-8", errors="replace",
        )
    except OSError:
        return {"commits": [], "why": "git is not installed here"}
    if run.returncode != 0:
        return {"commits": [], "why": "not a git checkout"}
    commits = []
    for line in run.stdout.splitlines():
        parts = line.split("\x1f")
        if len(parts) == 3:
            commits.append({"sha": parts[0], "date": parts[1], "subject": parts[2]})
    return {"commits": commits}


def api_coverage(_query, _body) -> dict:
    """What the model does not say, which is the half people forget to look at.

    Validation answers "is anything wrong". This answers "what is missing",
    which is a different question: a model with no errors and no owners
    recorded is a model that will not survive its first incident.
    """
    model, views = _load_all()
    gaps: List[dict] = []

    realized = _ends(model, "system_realizes_capability", "right") | _ends(
        model, "product_realizes_capability", "right"
    )
    all_capabilities = {str(c["capability_id"]) for c in model.all_of("capabilities")}
    gaps.append(_gap(
        model, "capability.unrealized", "Capabilities nothing realizes",
        "The business says it does this and the estate does not show how. Either a "
        "system is missing from the model, or the capability is aspirational.",
        "capabilities", all_capabilities - realized,
    ))

    realizing = _ends(model, "system_realizes_capability", "left")
    all_systems = {str(s["system_id"]) for s in model.all_of("systems")}
    gaps.append(_gap(
        model, "system.no-capability", "Systems no capability claims",
        "Something is running that no business capability accounts for. Usually "
        "the capability map is incomplete; occasionally the system is.",
        "systems", all_systems - realizing,
    ))

    for type_name in sorted(ENTITY_TYPES):
        if not any(f.name == "owner_org_id" for f in ENTITY_TYPES[type_name].fields):
            continue
        pk = ENTITY_TYPES[type_name].pk
        unowned = {
            str(r[pk]) for r in model.all_of(type_name)
            if not r.get("owner_org_id")
            # An external actor has no internal owner by definition. Flagging
            # every cardholder and regulator is how a gap report gets ignored.
            and str(r.get("internal", "Yes")).strip().lower() != "no"
        }
        if unowned:
            gaps.append(_gap(
                model, "owner.missing." + type_name,
                "%ss with no owner" % ENTITY_TYPES[type_name].label.capitalize(),
                "The first question in an incident is who to call, and this is the "
                "field that answers it.",
                type_name, unowned,
            ))

    gaps.append(_gap(
        model, "data.no-sot", "Data with no system of record",
        "Without one, every copy is equally authoritative, which is the same as "
        "none of them being.",
        "data_assets",
        {str(d["data_asset_id"]) for d in model.all_of("data_assets")
         if not d.get("source_of_truth")},
    ))

    writers: Dict[str, set] = {}
    for row in model.relation_rows("system_reads_writes"):
        if str(row.get("operation") or "").lower() in ("write", "readwrite"):
            writers.setdefault(str(row.get("data_asset_id")), set()).add(
                str(row.get("system_id"))
            )
    gaps.append(_gap(
        model, "data.many-writers", "Data more than one system writes",
        "Not necessarily wrong, but it is where reconciliation problems come from, "
        "and it should be a decision rather than an accident.",
        "data_assets",
        {asset for asset, systems in writers.items() if len(systems) > 1},
    ))

    connected = set()
    for record in model.all_of("interfaces"):
        for key in ("source_system_id", "target_system_id"):
            if record.get(key):
                connected.add(str(record[key]))
    gaps.append(_gap(
        model, "system.no-interface", "Systems connected to nothing",
        "An estate has very few genuinely standalone systems. Usually this means "
        "the integrations exist and are not written down.",
        "systems", all_systems - connected,
    ))

    hosted = _ends(model, "system_uses_tech_service", "left")
    gaps.append(_gap(
        model, "system.no-platform", "Systems with nothing recorded about where they run",
        "Nothing to answer a platform change impact question with, so any answer "
        "given about them is a guess.",
        "systems", all_systems - hosted,
    ))

    gaps.append(_gap(
        model, "system.no-cmdb", "Systems not linked to the CMDB",
        "Reconciliation can only cover what is linked; the rest is invisible to "
        "the drift report either way.",
        "systems",
        {str(s["system_id"]) for s in model.all_of("systems")
         if not s.get("cmdb_ci_sys_id")},
    ))

    carrying = _ends(model, "interface_transports_data_asset", "left")
    gaps.append(_gap(
        model, "interface.no-payload", "Interfaces with no payload recorded",
        "The line is on the diagram but what crosses it is unknown, which is the "
        "question a privacy or data-lineage review actually asks.",
        "interfaces",
        {str(i["interface_id"]) for i in model.all_of("interfaces")} - carrying,
    ))

    gaps.append(_gap(
        model, "actor.no-system", "Actors that touch nothing",
        "An actor with no entry point cannot appear on a context diagram, which "
        "is the only thing actors are for.",
        "actors",
        {str(a["actor_id"]) for a in model.all_of("actors")}
        - _ends(model, "actor_uses_system", "left"),
    ))

    gaps.append(_gap(
        model, "flow.no-steps", "Flows with no steps",
        "A flow with no steps renders an empty sequence diagram, which is worse "
        "than not having the flow.",
        "flows",
        {str(f["flow_id"]) for f in model.all_of("flows")}
        - _ends(model, "flow_step", "left"),
    ))

    # Anything on no diagram is in the model and invisible, which is how a
    # model and the picture people work from drift apart.
    #
    # Interfaces are the exception worth handling rather than reporting: they
    # are drawn as the edges between systems, never as nodes, so counting
    # nodes alone said all of them were missing from every diagram.
    drawn = set()
    for view in views:
        try:
            graph = resolve(model, bind(
                view,
                dict(render_targets(model, view)) if view.parameters else None,
                model,
            ))
        except ViewError:
            continue
        keys = set()
        for node in graph.nodes:
            drawn.add(node.key)
            keys.add(node.key)
        if any(spec.get("via") == "interfaces" for spec in (view.edges or [{"via": "interfaces"}])):
            for record in model.all_of("interfaces"):
                if (str(record.get("source_system_id")) in keys
                        and str(record.get("target_system_id")) in keys):
                    drawn.add(str(record["interface_id"]))

    for type_name in sorted(ENTITY_TYPES):
        # A flow is not on a view at all: it renders its own sequence diagram,
        # and `flow.no-steps` above is the gap that actually applies to it.
        if type_name == "flows":
            continue
        pk = ENTITY_TYPES[type_name].pk
        missing = {str(r[pk]) for r in model.all_of(type_name)} - drawn
        if missing:
            gaps.append(_gap(
                model, "undrawn." + type_name,
                "%ss on no diagram" % ENTITY_TYPES[type_name].label.capitalize(),
                "In the model and on none of the views, so nobody looking at a "
                "diagram will ever see it. Either a view is missing, or it is.",
                type_name, missing,
            ))

    gaps.extend(_governance_gaps(model))
    gaps.extend(_library_gaps(model))

    gaps = [g for g in gaps if g["count"]]
    gaps.sort(key=lambda g: (-g["count"], g["key"]))

    return {
        "gaps": gaps,
        "fields": _field_coverage(model),
        "totals": {
            "entities": sum(len(model.all_of(n)) for n in ENTITY_TYPES),
            "relations": sum(len(model.relation_rows(n)) for n in RELATION_TYPES),
            "views": len(views),
            "drawn": len(drawn),
            "gaps": sum(g["count"] for g in gaps),
        },
    }


def _governance_gaps(model) -> List[dict]:
    """Where the control register and the estate do not meet.

    The register says what must be enforced; the estate says where. Each gap
    is one way the two fail to line up, and every one of them is a question
    an audit will ask sooner or later. Nothing is reported for a model with no
    register: a gap that fires on every system in every model is noise.
    """
    gaps: List[dict] = []
    if not model.all_of("controls"):
        return gaps

    live = ("Active", "Planned")
    governed_systems = _ends(model, "system_governed_by_control", "left")
    enforced = _ends(model, "system_governed_by_control", "right") | _ends(
        model, "data_governed_by_control", "right"
    )
    gaps.append(_gap(
        model, "control.unenforced", "Controls nothing in the estate enforces",
        "The register says this must happen and the estate does not say where. "
        "Either the enforcement point is not modeled, or the control is a "
        "document rather than a mechanism.",
        "controls",
        {str(c["control_id"]) for c in model.all_of("controls")} - enforced,
    ))

    gaps.append(_gap(
        model, "system.restricted-no-control", "Restricted systems recording no control",
        "A system handling Restricted data with no control recorded is either "
        "uncontrolled or undocumented, and an assessor will assume the first.",
        "systems",
        {
            str(s["system_id"]) for s in model.all_of("systems")
            if str(s.get("data_classification_supported")) == "Restricted"
            and str(s.get("status")) in live
        } - governed_systems,
    ))

    # The inference gap, and the reason the capability join is imported at
    # all. The business says the capability is governed by a control; the
    # estate says this system realizes the capability and records no control
    # for it. One of those two statements is incomplete.
    expected: Dict[str, set] = {}
    for row in model.relation_rows("capability_governed_by_control"):
        expected.setdefault(str(row["capability_id"]), set()).add(str(row["control_id"]))
    recorded: Dict[str, set] = {}
    for row in model.relation_rows("system_governed_by_control"):
        recorded.setdefault(str(row["system_id"]), set()).add(str(row["control_id"]))
    unrecorded = set()
    for row in model.relation_rows("system_realizes_capability"):
        system_id = str(row["system_id"])
        wanted = expected.get(str(row["capability_id"]), set())
        record = model.get("systems", system_id) or {}
        if wanted and str(record.get("status")) in live and not (
            wanted & recorded.get(system_id, set())
        ):
            unrecorded.add(system_id)
    gaps.append(_gap(
        model, "system.inherited-control-unrecorded",
        "Systems realizing a governed capability and recording none of its controls",
        "The business layer says the capability is governed by a control, and "
        "the estate says this system realizes the capability without recording "
        "any control for it. Either the system enforces it and nobody wrote that "
        "down, or the control is enforced somewhere this system is not.",
        "systems", unrecorded,
    ))

    gaps.append(_gap(
        model, "data.pii-no-policy", "Personal data subject to no policy",
        "Every privacy regime starts from which policy governs the data. A "
        "personal data asset with none recorded cannot answer that.",
        "data_assets",
        {
            str(d["data_asset_id"]) for d in model.all_of("data_assets")
            if str(d.get("pii_flag")) == "Yes"
        } - _ends(model, "data_subject_to_policy", "left"),
    ))

    if model.all_of("policies"):
        with_controls = {
            str(c.get("policy_id")) for c in model.all_of("controls") if c.get("policy_id")
        }
        gaps.append(_gap(
            model, "policy.no-control", "Policies with no control under them",
            "A policy nothing enforces is a statement of intent. That may be all "
            "it is meant to be, but it should be a decision rather than a gap.",
            "policies",
            {str(p["policy_id"]) for p in model.all_of("policies")} - with_controls,
        ))
    return gaps


def _library_gaps(model) -> List[dict]:
    """Where the estate and the pattern catalog do not meet.

    Two questions a review board asks of a catalog: who is on a pattern we
    have retired, and who is on no pattern at all. The second is not a fault
    -- a product can be built without one -- but a product that names none is
    a design nobody has compared against the catalog.
    """
    gaps: List[dict] = []
    try:
        _components, _blocks, patterns = _library()
    except LibraryError:
        return gaps
    if not patterns:
        return gaps
    retired = {p.pattern_id for p in patterns.values() if p.status in ("Deprecated", "Retired")}
    on_retired = set()
    on_none = set()
    for record in model.all_of("products"):
        applied = set(model.list_of(record, "patterns"))
        if applied & retired:
            on_retired.add(str(record["product_id"]))
        if not applied and str(record.get("status")) in ("Active", "Planned"):
            on_none.add(str(record["product_id"]))
    gaps.append(_gap(
        model, "product.deprecated-pattern", "Products applying a deprecated pattern",
        "The board has retired the pattern and the product is still on it. Each one "
        "is a migration nobody has scheduled.",
        "products", on_retired,
    ))
    gaps.append(_gap(
        model, "product.no-pattern", "Products applying no pattern",
        "Not necessarily wrong: nothing has to be built from a pattern. But a product "
        "that names none is a design nobody has held up against the catalog.",
        "products", on_none,
    ))
    return gaps


#: Blocks written from the app land here, for the same reason app-written
#: relations do: a form never rewrites a file somebody authored by hand.
BLOCK_ADDITIONS = "from_blocks.yaml"


def _library():
    components = load_components(REPO_ROOT)
    blocks = load_blocks(REPO_ROOT, components)
    return components, blocks, load_patterns(REPO_ROOT, blocks)


def _expansion_library():
    """What `expand` needs: component types, blocks and modules, the landing
    zone a part's kinds resolve against, and what the estate answers for the
    parameters that ask it -- without which every preview of a vendor
    product failed on who owns the private egress."""
    components = load_components(REPO_ROOT)
    model, _views = _load_all()
    return (
        components,
        load_blocks(REPO_ROOT, components),
        load_modules(REPO_ROOT),
        landing_zone_index(model.all_of("tech_services")),
        estate_answers(model.config),
    )


def _unanswered(kind: str, provider: str, service):
    """Why a kind has no bound service, for the form to say instead of
    "binds none": nothing of that kind is tagged on this landing zone."""
    if not kind or service:
        return None
    return "no %s service of kind `%s` is tagged landing-zone" % (provider or "shared", kind)


def _module_summaries(archetype, modules) -> List[dict]:
    """The parts of a shape, as the New form and the overview show them.

    A kit appears as a header carrying its own parameters, followed by its
    members as parts in their own right: each still droppable on its own
    terms, each still asking what the kit did not bind for it. The header is
    not a switch -- a kit is dropped by dropping its members, and a kit with
    a member that cannot be dropped cannot be dropped either -- so the form
    shows a group where the shape shows one name.

    Parameters the shape already binds with `with` are not asked again; the
    ones left are what the instance has to say.
    """
    out: List[dict] = []
    try:
        zone = effective_bind(archetype)
    except _ArchetypeError:
        zone = dict(archetype.bind)
    landing = _landing_zone()
    answers = _estate_answers()

    def resolved(kind: str):
        return zone.get(kind) or resolve_kind(kind, archetype.provider, landing)[0]

    def walk(entry: dict, in_kit: str) -> None:
        module_id = str(entry.get("module"))
        alias = str(entry.get("as") or module_id)
        bound = set((entry.get("with") or {}).keys())
        module = modules.get(module_id)
        if module is None:
            out.append({"alias": alias, "id": module_id, "name": module_id, "missing": True})
            return
        summary = {
            "alias": alias,
            "id": module_id,
            "name": module.name,
            "category": module.category,
            "description": module.description,
            "optional": module.optional,
            "requires": list(module.requires),
            "provides": provided_count(module, modules),
            "kit": module.is_kit,
            "in_kit": in_kit,
            "members": members_of(module, modules) if module.is_kit else [],
            "parameters": [
                {
                    "name": p.name,
                    **_asked(p, answers),
                    # A kind, and what the shape binds it to: the form shows
                    # the bound service as the value the product gets unless
                    # it says otherwise.
                    "component": p.component,
                    "bound": resolved(p.component) if p.component else None,
                    "gap": _unanswered(p.component, archetype.provider, resolved(p.component))
                    if p.component else None,
                }
                for p in module.parameters if p.name not in bound
            ],
        }
        out.append(summary)
        if module.is_kit:
            for member in module.modules:
                walk(member, alias)

    for entry in archetype.modules:
        walk(entry, "")
    return out


def _estate_answers() -> Dict[str, Any]:
    """What the estate answers under `answers` in model.yaml, off the model
    on disk; nothing when it says nothing or does not load."""
    try:
        model, _views = _load_all()
        return estate_answers(model.config)
    except Exception:  # noqa: BLE001 -- a summary must not fail for this
        return {}


def _asked(p, answers: Dict[str, Any]) -> dict:
    """`required`, `default` and `description` for a form, with the estate's
    answer where the parameter takes one. Without this every vendor product's
    form asked, starred, who owns the private egress, which the estate says
    once for all of them."""
    if not getattr(p, "estate", False):
        return {"required": p.required, "default": p.default, "description": p.description}
    said = answers.get(p.name)
    note = ("The estate answers this with %s, in model.yaml." % (
        ", ".join(str(x) for x in said) if isinstance(said, list) else said)
        if p.name in answers else "The estate answers this, under `answers` in model.yaml.")
    return {
        "required": p.required and p.name not in answers,
        "default": said if p.name in answers else p.default,
        "description": ("%s. %s" % (p.description.strip().rstrip("."), note)) if p.description else note,
    }


def _landing_zone():
    """The landing zone by provider and kind, off the model on disk."""
    try:
        model, _views = _load_all()
    except Exception:  # noqa: BLE001 -- a summary must not fail for this
        return {}
    return landing_zone_index(model.all_of("tech_services"))


def _slot_summaries(archetype, modules) -> List[dict]:
    """Where a shape varies, as the New form shows it: one radio group per
    slot, the default checked, `none` offered where the slot allows it."""
    out = []
    try:
        zone = effective_bind(archetype)
    except _ArchetypeError:
        zone = dict(archetype.bind)
    landing = _landing_zone()
    answers = _estate_answers()

    def resolved(kind: str):
        return zone.get(kind) or resolve_kind(kind, archetype.provider, landing)[0]

    for slot in archetype.slots:
        options = []
        for option in slot.options:
            module = modules.get(option)
            answered = dict(slot.answers.get(option) or {})
            options.append({
                "id": option,
                "name": module.name if module else option,
                "description": module.description if module else "",
                "provides": provided_count(module, modules) if module else 0,
                # The shape binds nothing on an option by kind; what it can
                # answer from its own parameters it says under the slot's
                # `with`, and the rest is the product's to say -- once the
                # option is chosen.
                "answered": answered,
                "parameters": [
                    {"name": p.name, **_asked(p, answers), "component": p.component,
                     "answered": answered.get(p.name),
                     "bound": resolved(p.component) if p.component else None,
                     "gap": _unanswered(p.component, archetype.provider, resolved(p.component))
                     if p.component else None}
                    for p in (module.parameters if module else [])
                ],
            })
        out.append({
            "name": slot.name,
            "description": slot.description,
            "default": slot.default,
            "optional": slot.optional,
            "options": options,
        })
    return out


def api_library(_query, _body) -> dict:
    """The component types, the blocks made of them, and the patterns above.

    Three levels rather than one because they answer different questions. A
    component type is what a box on a diagram *is*; a block is what you reach
    for when designing, because nobody assembles a workload by picking forty
    individual services; a pattern is the block plus the decision, which is
    what a review board actually governs.
    """
    components, blocks, patterns = _library()
    by_category: Dict[str, List[dict]] = {}
    for component in components.values():
        by_category.setdefault(component.category, []).append({
            "id": component.component_type_id,
            "name": component.name,
            "appliesTo": component.applies_to,
            "description": component.description,
            "shape": component.shape,
            "providers": component.providers,
            "defaults": component.defaults,
            "library": component.library,
            "replaced": component.replaced,
        })
    for entries in by_category.values():
        entries.sort(key=lambda c: c["name"].lower())

    model, _views = _load_all()
    # Who owns each pattern and what it meets are the estate's, in its
    # model.yaml, not the shipped pattern's (terrane/answers.py).
    patterns = adopted_patterns(patterns, model.config)
    in_use: Dict[str, int] = {}
    for type_name in ENTITY_TYPES:
        for record in model.all_of(type_name):
            key = str(record.get("component_type") or "")
            if key:
                in_use[key] = in_use.get(key, 0) + 1

    in_patterns: Dict[str, List[str]] = {}
    for pattern in patterns.values():
        for block_id in pattern.blocks:
            in_patterns.setdefault(block_id, []).append(pattern.name)
    products = model.all_of("products")
    interfaces = model.all_of("interfaces")
    status_order = {status: index for index, status in enumerate(PATTERN_STATUS)}

    def by_name(records, pk):
        return sorted(records, key=lambda r: str(r.get("name") or r[pk]).lower())

    def control_ref(control_id: str) -> dict:
        record = model.get("controls", control_id)
        return {"id": control_id, "name": (record or {}).get("name") or control_id}

    return {
        "components": [
            {"category": name, "types": by_category[name]}
            for name in sorted(by_category)
        ],
        "blocks": [
            {
                "id": block.building_block_id,
                "name": block.name,
                "category": block.category,
                "description": block.description,
                "provides": [
                    {
                        "component": p.component,
                        "name": components[p.component].name,
                        "shape": components[p.component].shape,
                        "category": components[p.component].category,
                    }
                    for p in block.provides
                ],
                "relations": [{"from": a, "to": b} for a, b in block.relations],
                "defaults": block.defaults,
                "inPatterns": sorted(in_patterns.get(block.building_block_id, [])),
                "library": block.library,
                "replaced": block.replaced,
            }
            for block in sorted(blocks.values(), key=lambda b: (b.category, b.name))
        ],
        # The decision, and who has taken it: adoption is read off the
        # `patterns` field of every product, not off a register.
        "patterns": [
            {
                "id": pattern.pattern_id,
                "name": pattern.name,
                "status": pattern.status,
                "category": pattern.category,
                "blocks": list(pattern.blocks),
                "intent": pattern.intent,
                "consequences": pattern.consequences,
                "whenNotToUse": pattern.when_not_to_use,
                "satisfies": [control_ref(c) for c in pattern.satisfies],
                "owner": pattern.owner_org_id,
                "decisionRef": pattern.decision_ref,
                "methodRef": pattern.method_ref,
                "library": pattern.library,
                "replaced": pattern.replaced,
                # Products first, then the interfaces on the pattern: three
                # of the method's patterns are about how two systems talk,
                # and the interface is the record that knows.
                "appliedBy": [
                    {"id": r["product_id"], "name": r.get("name") or r["product_id"],
                     "kind": "product"}
                    for r in by_name(products, "product_id")
                    if pattern.pattern_id in model.list_of(r, "patterns")
                ] + [
                    {"id": r["interface_id"], "name": r.get("name") or r["interface_id"],
                     "kind": "interface"}
                    for r in by_name(interfaces, "interface_id")
                    if pattern.pattern_id in model.list_of(r, "patterns")
                ],
            }
            for pattern in sorted(
                patterns.values(),
                key=lambda p: (status_order.get(p.status, 9), p.name.lower()),
            )
        ],
        "providers": sorted(
            {name for c in components.values() for name in c.providers}
        ),
        "inUse": in_use,
        # The parts, and which shapes are composed from each.
        "modules": _library_modules(model),
        "landingZones": _library_landing_zones(model),
        "adoption": _library_adoption(model),
        "connections": _library_connections(model),
        "libraries": _library_sources(model, components, blocks, patterns),
    }


def _library_sources(model, components, blocks, patterns) -> List[dict]:
    """The organization's libraries, each with what it adds and replaces by
    layer, for the line the Library opens with. Empty while the model names
    none, and then the page says nothing about it."""
    try:
        modules = load_modules(REPO_ROOT)
    except ModuleError:
        modules = {}
    try:
        types = load_build_types(REPO_ROOT)
    except BuildTypeError:
        types = {}
    layers = {
        "shape": model.archetypes, "connection kind": _connection_kinds(),
        "component type": components, "building block": blocks, "pattern": patterns,
        "part": modules, "build type": types,
    }
    return [
        {"name": name,
         "adds": {layer: added for layer, (added, _r) in counts.items() if added},
         "replaces": {layer: replaced for layer, (_a, replaced) in counts.items() if replaced}}
        for name, counts in library_summary(REPO_ROOT, layers)
    ]


def _connection_kinds() -> dict:
    try:
        return load_connections(REPO_ROOT)
    except LibraryError:
        # `terrane validate` says what is wrong with the file; the chooser and the
        # Library carry on without kinds rather than failing to open.
        return {}


def _kind_payload(kind) -> dict:
    return {
        "id": kind.connection_id, "name": kind.name, "description": kind.description,
        "style": kind.integration_style, "protocols": list(kind.protocols),
        "authMethods": list(kind.auth_methods), "frequency": kind.frequency,
        "direction": kind.direction, "patterns": list(kind.patterns), "defaults": kind.defaults(),
        "datastore": kind.datastore, "library": kind.library, "replaced": kind.replaced,
    }


def _library_connections(model) -> dict:
    """The connection kinds for the Library panel, each with the interfaces
    its fields make it, and the ones of no kind: `library/connections.md`."""
    kinds = _connection_kinds()
    by_kind, none = sorted_by_kind(model.all_of("interfaces"), kinds)

    def ref(record) -> dict:
        return {"id": record["interface_id"], "name": record.get("name") or record["interface_id"],
                "protocol": record.get("protocol"), "style": record.get("integration_style")}

    return {
        "kinds": [dict(_kind_payload(k), interfaces=[ref(r) for r in by_kind[k.connection_id]])
                  for k in kinds.values()],
        "none": [ref(r) for r in none],
    }


def _library_adoption(model) -> dict:
    """Shapes and the estate, for the Library panel: who is on a shape and
    how far they have moved, and which hand-authored products a shape's
    parts would reproduce. The same picture as `library/adoption.md`."""
    try:
        modules = load_modules(REPO_ROOT)
    except ModuleError:
        return {"onShapes": [], "candidates": []}
    shapes = list(model.archetypes.values())
    return {
        "onShapes": [
            {
                "product": d.product_id, "name": d.name, "shape": d.archetype_id, "moves": d.moves,
                "answers": list(d.answered_defaults), "overrides": list(d.overrides),
                "extras": dict(d.extras), "added": list(d.added), "dropped": list(d.dropped),
                "renamed": list(d.renamed),
                "choices": [
                    {"slot": slot, "pick": pick, "default": default}
                    for slot, (pick, default) in d.choices.items()
                ],
            }
            for d in shape_drifts(model, shapes, modules)
        ],
        "candidates": [
            {
                "product": c.product_id, "name": c.name, "shape": c.archetype_id,
                "covered": [alias for alias, _cat in c.covered],
                "missing": [alias for alias, _cat in c.missing_optional],
                "spare": list(c.spare),
            }
            for c in shape_candidates(model, shapes, modules)
        ],
    }


def _library_modules(model) -> List[dict]:
    try:
        modules = load_modules(REPO_ROOT)
    except ModuleError as exc:
        return [{"id": "broken", "name": "The module library did not load", "error": str(exc)}]
    # Where each part is used: by shapes directly, through a slot, or inside
    # a kit. The library could not answer this before, which is how eight
    # parts came to be composed by nothing without anybody noticing.
    in_shapes = uses_of(modules, model.archetypes.values())
    try:
        uses_by_build_types(in_shapes, load_build_types(REPO_ROOT), modules)
    except BuildTypeError:
        pass
    return [
        {
            "id": m.module_id,
            "name": m.name,
            "category": m.category,
            "description": m.description,
            "optional": m.optional,
            "requires": list(m.requires),
            "patterns": list(m.patterns),
            "provides": {t: len(v) for t, v in m.provides.items()},
            "relations": sum(len(v) for v in m.relations.values()),
            "kit": m.is_kit,
            "members": members_of(m, modules) if m.is_kit else [],
            "needs": list(m.needs),
            "parameters": [
                {"name": p.name, "required": p.required, "default": p.default,
                 "description": p.description}
                for p in m.parameters
            ],
            "inShapes": sorted(set(in_shapes.get(m.module_id, []))),
            "library": m.library,
            "replaced": m.replaced,
        }
        for m in sorted(modules.values(), key=lambda m: (m.category, m.name.lower()))
    ]


def _library_landing_zones(model) -> List[dict]:
    """Each provider a shape lands on: what it answers for, by kind, and the
    kinds the parts name that it cannot. The same picture as
    `library/landing-zones.md`, read off the model for the Library panel."""
    try:
        modules = load_modules(REPO_ROOT)
    except ModuleError:
        return []
    shapes = list(model.archetypes.values())
    services = list(model.all_of("tech_services"))
    zone = landing_zone_index(services)
    names = {str(s["tech_service_id"]): str(s.get("name") or s["tech_service_id"]) for s in services}
    primary = {str(s["tech_service_id"]): str(s.get("component_type") or "") for s in services}
    asked: Dict[str, List[str]] = {}
    for module in sorted(modules.values(), key=lambda m: m.module_id):
        for p in module.parameters:
            if p.component and p.default is None:
                asked.setdefault(p.component, []).append("%s (%s)" % (module.module_id, p.name))
    gaps = {(g.provider, g.kind): g for g in landing_zone_gaps(modules, shapes, zone)}
    out = []
    for provider in landing_providers(shapes):
        own = {k for (p, k) in zone if p == provider}
        kinds = []
        for kind in sorted(own | set(asked)):
            _found, candidates = resolve_kind(kind, provider, zone)
            gap = gaps.get((provider, kind))
            kinds.append({
                "kind": kind,
                "services": [
                    {"id": i, "name": names.get(i, i),
                     # A service answering for a kind that is not its own says
                     # which it is: Key Vault, a secrets manager, for `kms`.
                     "alsoKind": primary.get(i) if primary.get(i) and primary.get(i) != kind else None}
                    for i in candidates
                ],
                "shared": bool(candidates) and kind not in own,
                "ambiguous": len(candidates) > 1,
                "askedBy": asked.get(kind, []),
                "gap": gap is not None,
                "boundBy": list(gap.bound_by) if gap is not None else [],
            })
        out.append({
            "provider": provider,
            "shapes": [a.archetype_id for a in shapes if str(a.provider) == provider],
            "kinds": kinds,
            "gaps": sum(1 for k in kinds if k["gap"]),
        })
    return out


def api_block_preview(_query, body) -> dict:
    """What a block would create, without writing anything."""
    components, blocks, _patterns = _library()
    block_id = str(body.get("block") or "")
    if block_id not in blocks:
        raise ApiError("unknown building block %r" % block_id, 404)
    name = str(body.get("name") or "").strip()
    if not name:
        raise ApiError("a block needs a name for the thing being built")
    provider = str(body.get("provider") or "").strip() or None

    out = block_expand(blocks[block_id], name, components, provider=provider)
    model, _views = _load_all()
    produced = []
    for type_name, records in sorted(out["entities"].items()):
        pk = ENTITY_TYPES[type_name].pk
        for record in records:
            produced.append({
                "type": type_name,
                "id": record[pk],
                "name": record.get("name"),
                "product": record.get("product") or "",
                "component": record.get("component_type"),
                # An id already in the model is the one thing that stops a
                # block being added, so it is reported before anything is written.
                "clash": model.find(str(record[pk])) is not None,
            })
    return {
        "block": block_id,
        "name": name,
        "provider": provider or "",
        "produces": produced,
        "relations": sum(len(rows) for rows in out["relations"].values()),
        "clashes": [p["id"] for p in produced if p["clash"]],
    }


def _block_written(made: List[Tuple[str, dict]], relations: Dict[str, List[dict]]):
    """A block's records and lines written, as the Library's Add and the
    canvas's Place write them. Returns what was touched, with what each
    file held before, for `_restore`, and the record files written."""
    touched: List[Tuple[Path, Optional[str]]] = []
    written: List[Path] = []
    try:
        for type_name, record in made:
            pk = ENTITY_TYPES[type_name].pk
            values = {k: v for k, v in record.items() if k != pk}
            path = _write_entity(type_name, str(record[pk]), values)
            touched.append((path, None))
            written.append(path)
        if relations:
            path = _held(REPO_ROOT / "10_MODEL" / "relations" / BLOCK_ADDITIONS)
            before = path.read_text(encoding="utf-8-sig") if path.exists() else None
            data = _load_app_relations(BLOCK_ADDITIONS)
            for relation, rows in relations.items():
                data.setdefault(relation, []).extend(rows)
            _write_app_relations(data, BLOCK_ADDITIONS)
            touched.append((path, before))
    except ApiError:
        _restore(touched)
        raise
    return touched, written


def api_block_add(_query, body) -> dict:
    """Write a block's entities and relations into the model."""
    preview = api_block_preview(None, body)
    if preview["clashes"]:
        raise ApiError(
            "already in the model: %s. Choose another name, or remove them first."
            % ", ".join(preview["clashes"]),
            409,
        )

    components, blocks, _patterns = _library()
    block = blocks[str(body["block"])]
    name = str(body["name"]).strip()
    provider = str(body.get("provider") or "").strip() or None
    out = block_expand(block, name, components, provider=provider)

    with _LOCK:
        made = [(t, r) for t, records in sorted(out["entities"].items()) for r in records]
        touched, written = _block_written(made, out["relations"])

        try:
            model, views = _load_all()
        except (ModelError, ArchetypeError, ViewError, ModelFileError) as exc:
            # Taken out again, as a save is: a name with a NUL in it was
            # written as a record the loader refuses, and left there, so
            # every request after it failed until the file was found by hand.
            _restore(touched)
            raise ApiError("adding that broke the model, so nothing was kept: %s" % exc, 409)
        report = _report(model, views)

    return {
        "block": block.building_block_id,
        "name": name,
        "created": [p["id"] for p in preview["produces"]],
        "files": len(written),
        "relations": preview["relations"],
        "errors": [f.format() for f in report.errors],
        "warnings": len(report.warnings),
    }


def api_list(query, _body) -> dict:
    """List entities of one type, or of every type when none is given.

    The app searches across everything, so the no-type form backs one client
    side index rather than a request per entity type.
    """
    type_name = (query.get("type") or [""])[0]
    if type_name and type_name not in ENTITY_TYPES:
        raise ApiError("unknown entity type %r" % type_name, 404)
    wanted = [type_name] if type_name else list(ENTITY_TYPES)

    model, _views = _load_all()
    items = []
    for name in wanted:
        entity_type = ENTITY_TYPES[name]
        for record in model.all_of(name):
            items.append(
                {
                    "id": record[entity_type.pk],
                    "type": name,
                    "label": entity_type.label,
                    "name": record.get("name"),
                    "status": record.get("status"),
                    "criticality": record.get("criticality"),
                    "domain": record.get("company_domain"),
                    "generated": bool(record.get("archetype_instance")),
                }
            )
    items.sort(key=lambda i: (i["type"], str(i.get("name") or i["id"]).lower()))
    return {"type": type_name or "all", "items": items}


def api_icons(_query, _body) -> dict:
    """The providers' and vendors' marks a shape of a diagram's own can
    carry as a tile, set by set, with the words that find each
    (`IconMap.listing`). A GET, so the hosted copy bakes it."""
    return {"marks": _icon_map().listing()}


def api_search_index(_query, _body) -> dict:
    """The estate's search index (`terrane.search`). The page scores a
    query against it with `search.js` as `terrane search` does in Python, so
    the hosted copy, which has no server to ask, searches as the app does."""
    model, _views = _load_all()
    return search_module.build(model, load_components(REPO_ROOT))


def _append_extra(path: Path, type_name: str, record: dict) -> str:
    """Add one record under `extra.<type>` in an instance file, by text.

    The file is a person's: it has comments, and an order. So this does not
    parse and rewrite it; it finds the `extra:` block, the type under it,
    and puts the new item at the top of that list, creating what is missing.
    Two-space indentation is what every instance file in the repository
    uses and what `terrane new` writes.
    """
    text = path.read_text(encoding="utf-8-sig")
    lines = text.rstrip("\n").split("\n")
    item = []
    first = True
    for key, value in record.items():
        if value in (None, "", []):
            continue
        prefix = "    - " if first else "      "
        if isinstance(value, list):
            item.append("%s%s: [%s]" % (prefix, key, ", ".join(_yaml_value(v, flow=True) for v in value)))
        else:
            item.append("%s%s: %s" % (prefix, key, _yaml_value(value)))
        first = False

    def find(prefix: str, start: int) -> int:
        for i in range(start, len(lines)):
            if lines[i].startswith(prefix):
                return i
            # Left the block: a line at a shallower indent that is not blank
            # or a comment.
            if start and lines[i].strip() and not lines[i].startswith(" ") and not lines[i].startswith("#"):
                return -1
        return -1

    at = find("extra:", 0)
    if at == -1:
        lines += ["", "# Added in the app, as part of this product.", "extra:", "  %s:" % type_name] + item
    else:
        under = find("  %s:" % type_name, at + 1)
        if under == -1:
            lines[at + 1:at + 1] = ["  %s:" % type_name] + item
        else:
            lines[under + 1:under + 1] = item
    new_text = "\n".join(lines) + "\n"
    path.write_text(new_text, encoding="utf-8")
    return text


def api_save(_query, body) -> dict:
    type_name = body.get("type")
    entity_id = str(body.get("id") or "").strip()
    values = body.get("values") or {}
    # An archetype instance to add the entity to, under its `extra`, instead
    # of writing a file of its own.
    instance_id = str(body.get("instance") or "").strip() or None
    # Only the fields given, the rest kept as they are. The form sends a whole
    # record, where a field left out is a field cleared; a gesture that sets
    # one owner sends one field.
    patch = bool(body.get("patch"))
    if type_name not in ENTITY_TYPES:
        raise ApiError("unknown entity type %r" % type_name)
    if not SAFE_ID.match(entity_id):
        raise ApiError("%r is not a usable identifier" % entity_id)

    with _LOCK:
        model, _views = _load_all()
        existing = model.find(entity_id)
        if existing and existing[0] != type_name:
            raise ApiError(
                "%s is already used by a %s; ids are unique across types"
                % (entity_id, existing[0])
            )
        if existing and existing[1].get("archetype_instance"):
            raise ApiError(
                "%s was generated by archetype instance %s. Edit the instance, or "
                "use an override on it, rather than the generated entity."
                % (entity_id, existing[1]["archetype_instance"]),
                409,
            )
        if instance_id:
            if existing:
                raise ApiError("%s already exists; only a new entity can be added to an instance" % entity_id, 409)
            found = model.find(instance_id)
            if found is None or not found[1].get("archetype"):
                raise ApiError("%s is not an archetype instance" % instance_id, 404)
            source = found[1].get("_source_file")
            if not source:
                raise ApiError("%s has no file to add to" % instance_id, 409)
            path = _held(Path(source))
            entity_type = ENTITY_TYPES[type_name]
            known = {f.name for f in entity_type.fields} | {entity_type.pk}
            unknown = sorted(k for k in values if k not in known and not k.startswith("_"))
            if unknown:
                raise ApiError("%s has no field(s): %s" % (entity_type.label, ", ".join(unknown)))
            record: Dict[str, Any] = {entity_type.pk: entity_id}
            for field in entity_type.fields:
                if field.name in values and field.name != entity_type.pk:
                    record[field.name] = values[field.name]
            previous = _append_extra(path, type_name, record)
            try:
                model, views = _load_all()
            except (ModelError, ArchetypeError, ViewError, ModelFileError) as exc:
                path.write_text(previous, encoding="utf-8")
                raise ApiError("adding that would break the instance: %s" % exc, 409)
            report = _report(model, views)
            return {
                "saved": entity_id,
                "path": str(path.relative_to(REPO_ROOT)),
                "instance": instance_id,
                "errors": [f.format() for f in report.errors],
                "warnings": len(report.warnings),
            }
        moved = None
        if patch:
            if not existing:
                raise ApiError("%s does not exist, so there is nothing to change on it" % entity_id, 404)
            fields = {f.name for f in ENTITY_TYPES[type_name].fields}
            whole = {k: v for k, v in existing[1].items() if k in fields and k != ENTITY_TYPES[type_name].pk}
            whole.update(values)
            values = whole
        if existing:
            touched, path, moved = _save_existing(type_name, entity_id, existing[1], values)
        else:
            path = _write_entity(type_name, entity_id, values)
            touched = [(path, None)]
        # Loaded again from disk before anything is reported saved: a file
        # that only parses in memory is a model the next start refuses.
        try:
            model, views = _load_all()
        except (ModelError, ArchetypeError, ViewError, ModelFileError) as exc:
            _restore(touched)
            raise ApiError("saving that would break the model: %s" % exc, 409)
        report = _report(model, views)
    return {
        "saved": entity_id,
        "path": str(path.relative_to(REPO_ROOT)),
        "moved": moved,
        "errors": [f.format() for f in report.errors],
        "warnings": len(report.warnings),
    }


def api_delete(_query, body) -> dict:
    entity_id = str(body.get("id") or "").strip()
    if not SAFE_ID.match(entity_id):
        raise ApiError("%r is not a usable identifier" % entity_id)
    with _LOCK:
        model, _views = _load_all()
        found = model.find(entity_id)
        if found is None:
            raise ApiError("unknown entity %r" % entity_id, 404)
        type_name, record = found
        if record.get("archetype_instance"):
            raise ApiError(
                "%s is generated by %s. Exclude it on the instance instead."
                % (entity_id, record["archetype_instance"]),
                409,
            )
        path = Path(record.get("_source_file", ""))
        if not path.exists():
            raise ApiError("no file backs %s" % entity_id, 409)
        try:
            path.relative_to(REPO_ROOT / "10_MODEL")
        except ValueError:
            raise ApiError("refusing to delete outside 10_MODEL", 403)
        # The check above reads the path as written; a folder of 10_MODEL
        # linked out of the estate passes it, and is caught here.
        _held(path)
        # A file holding a list is shared by several records, and deleting the
        # file would take the others with it; the record's own lines are taken
        # out instead. Whether it is a list is parsed rather than sniffed from
        # the text: an earlier version checked whether the file started with
        # "-", which a leading comment defeats, and deleting one org unit took
        # the whole set with it.
        home = records_module.home_of(type_name, record)
        if home.kind == "imported":
            raise ApiError(home.note, 409)
        kept = records_module.kept_by_backstage(type_name, record)
        if kept:
            raise ApiError(kept, 409)
        if home.kind == "harvested":
            raise ApiError(
                "%s was harvested from the business layer, and the next import would "
                "bring it back. Add it to `exclude` in 60_SOURCES/business_layer/aliases.yaml "
                "to strike it for good." % entity_id,
                409,
            )
        previous = path.read_text(encoding="utf-8-sig")
        if home.kind == "shared":
            _write_text(path, records_module.remove_item(previous, type_name, entity_id))
        else:
            path.unlink()
        try:
            model, views = _load_all()
        except (ModelError, ArchetypeError, ViewError, ModelFileError) as exc:
            _write_text(path, previous)
            raise ApiError("deleting that would break the model: %s" % exc, 409)
        report = _report(model, views)
    return {
        "deleted": entity_id,
        "errors": [f.format() for f in report.errors],
        "warnings": len(report.warnings),
    }


def api_instantiate(_query, body) -> dict:
    """Create a product from an archetype -- the small-change path."""
    archetype_id = body.get("archetype")
    entity_id = str(body.get("id") or "").strip()
    values = body.get("values") or {}
    params = body.get("parameters") or {}
    # The parts the instance does without, and the parameters it gives the
    # parts it keeps: {alias: {parameter: value}}.
    without = [str(x) for x in (body.get("without") or []) if str(x).strip()]
    module_params = body.get("moduleParams") or {}
    choose = {str(k): str(v) for k, v in (body.get("choose") or {}).items() if str(v).strip()}
    if not SAFE_ID.match(entity_id):
        raise ApiError("%r is not a usable identifier" % entity_id)

    with _LOCK:
        model, _views = _load_all()
        archetype = model.archetypes.get(archetype_id)
        if archetype is None:
            raise ApiError("unknown archetype %r" % archetype_id, 404)
        if model.find(entity_id) is not None:
            raise ApiError("%s already exists" % entity_id, 409)

        entity_type = ENTITY_TYPES[archetype.applies_to]
        lines = ["# Created in the app from archetype %s." % archetype_id]
        lines.append("%s: %s" % (entity_type.pk, _yaml_value(entity_id)))
        for field in entity_type.fields:
            value = values.get(field.name)
            if value not in (None, ""):
                lines.append("%s: %s" % (field.name, _yaml_value(value)))
        lines.append("")
        lines.append("archetype: %s" % archetype_id)
        lines.append("parameters:")
        for param in archetype.parameters:
            if param.name in params and str(params[param.name]).strip():
                lines.append("  %s: %s" % (param.name, _yaml_value(params[param.name])))
        if without:
            lines.append("")
            lines.append("# Parts of the shape this product does without.")
            lines.append("without: [%s]" % ", ".join(without))
        # Only the choices that differ from the shape's default are written,
        # so a product on the defaults says nothing and the file stays small.
        defaults = {s.name: (s.default or "none") for s in archetype.slots}
        differing = [(k, v) for k, v in choose.items() if k in defaults and v != defaults[k]]
        if differing:
            lines.append("")
            lines.append("# Where this product chooses differently from the shape's default.")
            lines.append("choose:")
            for key, value in differing:
                lines.append("  %s: %s" % (key, _yaml_value(value)))
        try:
            library_modules = load_modules(REPO_ROOT)
        except ModuleError:
            library_modules = {}
        # Every part the form showed a switch for, kit members included, and
        # every slot option the product actually chose: a parameter given for
        # an option it did not choose is not written, for the same reason one
        # given for a dropped part is not.
        aliases = {
            m["alias"]: m["id"]
            for m in _module_summaries(archetype, library_modules)
            if not m.get("missing") and not m.get("kit")
        }
        aliases.update({
            m["alias"]: m["id"]
            for m in _module_summaries(archetype, library_modules)
            if not m.get("missing") and m.get("kit")
        })
        chosen_now = {s.name: choose.get(s.name, s.default or "none") for s in archetype.slots}
        for slot in archetype.slots:
            for option in slot.options:
                if chosen_now.get(slot.name) == option:
                    aliases[option] = option
        given = []
        for alias, supplied in module_params.items():
            kept = {k: v for k, v in (supplied or {}).items() if str(v).strip()}
            if kept and alias in aliases and alias not in without:
                given.append((alias, aliases[alias], kept))
        if given:
            lines.append("")
            lines.append("# What this product tells the parts it keeps.")
            lines.append("modules:")
            for alias, module_id, kept in given:
                lines.append("  - module: %s" % module_id)
                if alias != module_id:
                    lines.append("    as: %s" % alias)
                lines.append("    with:")
                for key, value in kept.items():
                    lines.append("      %s: %s" % (key, _yaml_value(value)))
        path = _entity_path(archetype.applies_to, entity_id)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("\n".join(lines) + "\n", encoding="utf-8")

        try:
            model, views = _load_all()
        except (ModelError, ArchetypeError) as exc:
            path.unlink()
            raise ApiError("archetype expansion failed, nothing written: %s" % exc, 409)
        report = _report(model, views)
        created = [
            r[ENTITY_TYPES[t].pk]
            for t in ENTITY_TYPES
            for r in model.all_of(t)
            if r.get("archetype_instance") == entity_id
        ]
    return {
        "created": entity_id,
        "path": str(path.relative_to(REPO_ROOT)),
        "generated": sorted(created),
        "errors": [f.format() for f in report.errors],
        "warnings": len(report.warnings),
    }


#: What the Model page downloads: the estate in each form a person or a tool
#: takes whole, by `format`. The workbook is `terrane export excel`'s, a sheet
#: per type and one for the relations; the zip is `terrane export csv`'s
#: folder, the layout `terrane import csv` and the Sources page read back.
ESTATE_DOWNLOADS = {
    "xlsx": ("application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", "%s.xlsx"),
    "csv": ("application/zip", "%s-csv.zip"),
}


def estate_slug(name: str) -> str:
    """The estate's name as a file name: "Architecture Model" is
    architecture-model, and a name of nothing but punctuation is estate."""
    return re.sub(r"[^a-z0-9]+", "-", str(name or "").lower()).strip("-") or "estate"


def api_export_estate(query) -> Tuple[bytes, str, str]:
    """The estate as one file: (its bytes, its type, the name it is saved
    as). Not JSON, so `_handle` sends it as an attachment."""
    wanted = (query.get("format") or ["xlsx"])[0]
    if wanted not in ESTATE_DOWNLOADS:
        raise ApiError("format is %s, not %r" % (" or ".join(sorted(ESTATE_DOWNLOADS)), wanted))
    model, _views = _load_all()
    slug = estate_slug(model.config.get("name") or "Architecture Model")
    content_type, file_name = ESTATE_DOWNLOADS[wanted]
    if wanted == "xlsx":
        from terrane.render_excel import estate_workbook

        body = estate_workbook(model)
    else:
        # Under a folder named for the estate, so it unpacks beside the
        # other downloads rather than spilling forty-seven files into them.
        body = exports.csv_zip(model, folder=slug + "-csv")
    return body, content_type, file_name % slug


def api_validate(_query, _body) -> dict:
    model, views = _load_all()
    report = _report(model, views)
    return {
        "errors": [
            {"code": f.code, "message": f.message, "where": _rel(f.where)} for f in report.errors
        ],
        "warnings": [
            {"code": f.code, "message": f.message, "where": _rel(f.where)}
            for f in report.warnings
        ],
        "summary": validate.summarize(report),
    }


def api_checks_alike(_query, _body) -> dict:
    """Names that read alike (V15): records of one type the name matcher
    scores 0.85 or more against each other, grouped by why each pair is
    probably two things. Beside the rules and counted in neither box: as a
    warning (round F) it flagged only pairs that are two things. Nothing is
    changed."""
    model, _views = _load_all()
    groups = match_module.alike_groups(model)
    return {"floor": match_module.ALIKE, "pairs": sum(len(g["pairs"]) for g in groups), "groups": groups}


def _rel(where: str) -> str:
    if not where:
        return ""
    try:
        return str(Path(where).relative_to(REPO_ROOT))
    except ValueError:
        return where


def api_render(_query, _body) -> dict:
    """The same generation as `terrane render`, from the app.

    It used to be a second, shorter renderer, and the two disagreed: this one
    wrote a diagram for every report and never removed a stale subject file.
    Now it *is* the command, so what the button produces is what CI checks.
    """
    import argparse
    import contextlib
    import io

    from terrane import cli

    with _LOCK:
        model, views = _load_all()
        rendered, skipped = [], []
        for view in views:
            try:
                graph = resolve(model, bind(
                    view,
                    dict(render_targets(model, view)) if view.parameters else None,
                    model,
                ))
            except ViewError as exc:
                skipped.append({"viewId": view.view_id, "reason": str(exc)})
                continue
            rendered.append(
                {"viewId": view.view_id, "nodes": len(graph.nodes), "edges": len(graph.edges)}
            )
        log = io.StringIO()
        with contextlib.redirect_stdout(log):
            cli.cmd_render(argparse.Namespace(root=str(REPO_ROOT), view=None, format="all", out=None))
            cli.cmd_schema(argparse.Namespace(root=str(REPO_ROOT), out=None))
        out_dir = REPO_ROOT / "70_ARTIFACTS"
        exports.export_csv(model, out_dir / "export" / "csv")
        exports.export_backstage(model, out_dir / "export" / "backstage", {v.view_id for v in views})
        exports.export_json(model, out_dir / "export" / "model.json")
        written = 0
        for line in log.getvalue().splitlines():
            if "file(s) written" in line:
                try:
                    written += int(line.split()[0])
                except ValueError:
                    pass
    return {"filesWritten": written, "rendered": rendered, "skipped": skipped}


def _hold_model_folders() -> None:
    """Every folder the importer writes into, held before it is called.

    The importer joins its own paths under 10_MODEL and checks an id as
    written; a type's folder linked out of the estate passed that, and the
    import wrote through the link. Held first, so a refusal writes nothing."""
    model_dir = REPO_ROOT / "10_MODEL"
    _held(model_dir)
    for folder in {entity_type.folder for entity_type in ENTITY_TYPES.values()} | {"relations"}:
        _held(model_dir / folder)


def _hold_sources_folder() -> None:
    """60_SOURCES and every folder in it, held before a source is kept or
    noted: `sources.keep` writes into a folder of it named by a slug, which
    a link out of the estate would carry elsewhere."""
    base = sources_module.folder_of(REPO_ROOT)
    _held(base)
    if base.is_dir():
        for child in base.iterdir():
            _held(child)


def api_import(_query, body) -> dict:
    if PINNED:
        # Reads a folder the request names from the server's disk; an upload
        # through the Sources page carries its file instead.
        raise ApiError("this app serves one estate", 403)
    source = str(body.get("source") or "").strip()
    if not source:
        raise ApiError("no source directory given")
    path = Path(source)
    if not path.is_absolute():
        path = REPO_ROOT / path
    with _LOCK:
        _hold_model_folders()
        model, _views = _load_all()
        outcome = importer.import_csv(
            REPO_ROOT, path, model, overwrite=bool(body.get("overwrite"))
        )
        model, views = _load_all()
        report = _report(model, views)
    return {
        "imported": outcome.imported,
        "filesWritten": len(outcome.written),
        "conflicts": outcome.conflicts[:50],
        "conflictCount": len(outcome.conflicts),
        "errors": [f.format() for f in report.errors],
    }


# ---- sources ----------------------------------------------------------------
# An export from another tool, brought in through a mapping or held against
# the model (`terrane/sources.py`). An upload is staged in a folder of its own
# outside the repository until it is brought in, and written into the
# repository only when the person keeps it as a source.

_STAGED: Dict[str, Dict[str, Any]] = {}

#: How long a staged upload is kept, and how many at most. Each one holds
#: its bytes and its table in memory and a folder on disk until the page
#: discards it or brings it in, and nothing let go of one a page forgot: a
#: loop of uploads filled the memory and the temporary disk.
_STAGED_FOR = 60 * 60
_STAGED_MOST = 20

#: The clock a staged upload's age is read from; a test patches it.
_clock = time.monotonic

#: An upload larger than this is refused rather than read: an inventory is
#: thousands of rows, not hundreds of megabytes.
_UPLOAD_LIMIT = 25 * 1024 * 1024


def _source_kinds() -> dict:
    return {kind: {"label": ENTITY_TYPES[kind].label, "fields": sources_module.kind_fields(kind),
                   "prefix": None} for kind in sources_module.KINDS}


def api_sources(_query, _body) -> dict:
    """Every kept source, a comparing one with what differs now."""
    model, _views = _load_all()
    out = []
    for source in sources_module.list_sources(REPO_ROOT):
        if source["kind"] == "compares":
            try:
                source["compared"] = sources_module.compare_counts(model, REPO_ROOT, source)
            except Exception as exc:  # noqa: BLE001 -- a source that does not read says why
                source["problem"] = str(exc)
        out.append(source)
    return {"sources": out, "folder": sources_module.SOURCES}


def _staged(token: str) -> Dict[str, Any]:
    staged = _STAGED.get(str(token or ""))
    if staged is None:
        raise ApiError("that upload is no longer here; choose the file again", 410)
    return staged


def _upload_name(name: Any) -> str:
    """An uploaded file's name as the last part of what the browser sent,
    and nothing else: the staging folder is chosen here, never by the
    request. Both separators are cut, since `..\\x` is one name on a POSIX
    host, and a colon, which on Windows names a drive (`C:x` is a path on
    C:) or a stream; a name left empty, a dot, or one with a NUL is
    refused, the NUL a ValueError from the write that answered as a 500."""
    name = re.split(r"[\\/:]", str(name or ""))[-1]
    if name in ("", ".", "..") or "\x00" in name:
        raise ApiError("the file has no name a file can have; choose it again", 422)
    return name


def _stage(name: str, data: bytes, sheet: Optional[str] = None, token: Optional[str] = None) -> Dict[str, Any]:
    """The upload read, and written as the mapping engine reads it into a
    folder of its own outside the repository."""
    import secrets
    import tempfile

    name = _upload_name(name)
    try:
        table = sources_module.read_table(name, data, sheet)
    except sources_module.SourceError as exc:
        raise ApiError(str(exc), 422)
    if not table.rows:
        raise ApiError("%s has a header and no rows" % name, 422)
    staged = _STAGED.get(token or "") if token else None
    if staged is None:
        _let_go_of_old_uploads()
        token = secrets.token_hex(8)
        staged = {"dir": Path(tempfile.mkdtemp(prefix="terrane-source-")), "made": _clock()}
        _STAGED[token] = staged
    data_on_disk = sources_module.utf8_csv(data) if name.lower().endswith(".csv") else data
    (staged["dir"] / name).write_bytes(data_on_disk)
    staged.update({"token": token, "name": name, "data": data_on_disk, "table": table})
    return staged


def _unstage(token: str) -> None:
    import shutil
    import tempfile

    staged = _STAGED.pop(token, None)
    if staged is not None:
        # Exactly the folder mkdtemp made for this upload, and nothing above
        # it: one of the two prefixes, directly in the temporary folder.
        folder = Path(staged["dir"])
        if (folder.parent.resolve() == Path(tempfile.gettempdir()).resolve()
                and folder.name.startswith(("terrane-source-", "terrane-drawing-"))):
            shutil.rmtree(folder)


def _let_go_of_old_uploads() -> None:
    """Before another upload is staged: those older than `_STAGED_FOR`
    unstaged, then the oldest until there is room for one more within
    `_STAGED_MOST`. Each goes through `_unstage`, which removes only the
    folder mkdtemp made for it.

    Age counts from when the upload was staged, not from its last use: a
    person still mapping one after an hour loses it when anything else is
    staged, and chooses the file again. Under `_LOCK`, which a bring-in and
    an adoption hold while they use a staged folder, so one is not taken
    from under them; no caller of this holds the lock already."""
    with _LOCK:
        now = _clock()
        for token, staged in list(_STAGED.items()):
            if now - staged.get("made", now) > _STAGED_FOR:
                _unstage(token)
        while len(_STAGED) >= _STAGED_MOST:
            _unstage(min(list(_STAGED), key=lambda t: _STAGED[t].get("made", now)))


def _table_answer(staged: Dict[str, Any], model, kind: Optional[str] = None) -> dict:
    table = staged["table"]
    suggestion = sources_module.suggest(table, model, kind)
    return {
        "token": staged["token"], "file": table.file, "sheet": table.sheet, "sheets": table.sheets,
        "rows": len(table.rows), "columns": sources_module.columns_of(table),
        "suggestion": suggestion,
        "kinds": {k: dict(v, prefix=sources_module.id_prefix(model, k)) for k, v in _source_kinds().items()},
    }


def api_sources_read(_query, body) -> dict:
    """An upload, or another sheet of one, or a kept source opened again:
    its columns and what each looks like, and a suggestion of what each is
    for the person to confirm."""
    import base64

    model, _views = _load_all()
    if body.get("source"):
        folder, data = _kept(body["source"])
        choice = sources_module.choice_of(data)
        if choice is None:
            raise ApiError("this source's mapping is more than the steps show; edit %s/%s/%s"
                           % (sources_module.SOURCES, folder.name, sources_module.MAPPING), 422)
        # A mapping is often someone else's: its file is one of the source's
        # own folder, and `../x.csv` was joined on and opened. The engine
        # refuses the name when it reads the mapping; held here as well, for
        # a link the name does not show.
        path = _held(folder / str(choice["file"]).strip(), root=folder, reading=True)
        if not path.is_file():
            raise ApiError("%s is not in %s" % (choice["file"], folder.name), 404)
        staged = _stage(path.name, path.read_bytes(), choice.get("sheet"))
        staged["source"] = folder.name
        answer = _table_answer(staged, model)
        answer["saved"] = choice
        answer["name"] = next((s["name"] for s in sources_module.list_sources(REPO_ROOT) if s["id"] == folder.name),
                              folder.name)
        return answer
    if body.get("token") and not body.get("data"):
        staged = _staged(body["token"])
        if body.get("sheet") is not None:
            _stage(staged["name"], staged["data"], body.get("sheet") or None, token=staged["token"])
        return _table_answer(staged, model, body.get("kind") or None)
    try:
        data = base64.b64decode(str(body.get("data") or ""), validate=False)
    except ValueError:
        raise ApiError("the file did not arrive whole; choose it again", 400)
    if not data:
        raise ApiError("the file is empty", 422)
    if len(data) > _UPLOAD_LIMIT:
        raise ApiError("the file is %d MB; an export of more than %d MB is not read here"
                       % (len(data) // (1024 * 1024), _UPLOAD_LIMIT // (1024 * 1024)), 413)
    staged = _stage(str(body.get("name") or ""), data, body.get("sheet") or None)
    return _table_answer(staged, model)


def _choice_columns(choice: dict) -> Dict[str, List[str]]:
    return {str(c): [str(t) for t in (ts if isinstance(ts, list) else [ts]) if t]
            for c, ts in (choice.get("columns") or {}).items()}


def api_sources_words(_query, body) -> dict:
    """The export's words for each field with a fixed list, and the names a
    reference needs found."""
    staged = _staged(body.get("token"))
    choice = body.get("choice") or {}
    kind = str(choice.get("kind") or "")
    if kind not in sources_module.KINDS:
        raise ApiError("%s is not a kind of record a source brings in" % kind, 422)
    model, _views = _load_all()
    return sources_module.words_needed(staged["table"], kind, _choice_columns(choice), model)


def _mapping_from(staged: Dict[str, Any], choice: dict) -> dict:
    kind = str(choice.get("kind") or "")
    if kind not in sources_module.KINDS:
        raise ApiError("%s is not a kind of record a source brings in" % kind, 422)
    prefix = choice.get("prefix")
    if prefix and not SAFE_ID.match(str(prefix) + "X"):
        # The prefix is the front of every id the import makes, and an id is
        # a file's name: `/etc/x` made `10_MODEL/systems` / `/etc/xFOO.yaml`,
        # which is `/etc/xFOO.yaml`. The X stands in for the slug after it.
        raise ApiError("an id prefix is letters, digits, . _ -, such as SYS-", 422)
    return sources_module.build_mapping(
        staged["table"], kind, _choice_columns(choice), code=choice.get("code") or None,
        values=choice.get("values") or {}, defaults=choice.get("defaults") or {},
        prefix=choice.get("prefix") or None, units_from=choice.get("unitsFrom") or None,
        description=str(choice.get("description") or ""), source=str(choice.get("source") or ""))


def _kept(source_id: str):
    name = Path(str(source_id)).name
    if name in ("", ".", ".."):
        # `60_SOURCES/..` as written has 60_SOURCES as its parent, so `..`
        # passed the engine's check and named the folder above it.
        raise ApiError("no source %r with a mapping" % str(source_id), 422)
    try:
        return sources_module.mapping_of(REPO_ROOT, name)
    except (sources_module.SourceError, sources_module.MappingError) as exc:
        raise ApiError(str(exc), 422)


def api_sources_preview(_query, body) -> dict:
    """Everything bringing it in would write, and what the checks would
    newly say, with nothing written."""
    model, views = _load_all()
    if body.get("source") and not body.get("token"):
        folder, data = _kept(body["source"])
    else:
        staged = _staged(body.get("token"))
        folder = staged["dir"]
        try:
            data = _mapping_from(staged, body.get("choice") or {})
        except sources_module.SourceError as exc:
            raise ApiError(str(exc), 422)
    try:
        result = sources_module.preview(model, views, folder, data, before=_report(model, views))
    except sources_module.MappingError as exc:
        raise ApiError(str(exc), 422)
    answer = result.as_dict()
    answer["mapping"] = sources_module.render_mapping(data)
    return answer


def api_sources_bring_in(_query, body) -> dict:
    """The export brought in through its mapping, and kept as a source when
    asked: its file and mapping in a folder of 60_SOURCES, with a note of
    this run."""
    with _LOCK:
        # Held before the engine is called, so a refusal writes nothing: the
        # records go under 10_MODEL, and a kept source, new or brought in
        # again, is written or noted under 60_SOURCES.
        _hold_model_folders()
        if body.get("keep") or (body.get("source") and not body.get("token")):
            _hold_sources_folder()
        model, _views = _load_all()
        staged = None
        if body.get("source") and not body.get("token"):
            folder, data = _kept(body["source"])
            kept = folder
        else:
            staged = _staged(body.get("token"))
            try:
                data = _mapping_from(staged, body.get("choice") or {})
            except sources_module.SourceError as exc:
                raise ApiError(str(exc), 422)
            name = " ".join(str(body.get("keep") or "").split())
            if name:
                try:
                    kept = sources_module.keep(REPO_ROOT, name, {staged["name"]: staged["data"]}, data)
                except sources_module.SourceError as exc:
                    raise ApiError(str(exc), 422)
                folder = kept
            else:
                kept = None
                folder = staged["dir"]
                _write_text(folder / sources_module.MAPPING, sources_module.render_mapping(data))
        try:
            outcome = importer.import_csv(REPO_ROOT, folder, model, mapping=folder / sources_module.MAPPING)
        except (sources_module.MappingError, importer.ImportError_) as exc:
            # An id the export gives that cannot name a file: refused by the
            # importer before it writes anything.
            raise ApiError(str(exc), 422)
        if kept is not None:
            sources_module.note_run(kept, outcome.imported, len(outcome.held))
        if staged is not None:
            _unstage(staged["token"])
        model, views = _load_all()
        report = _report(model, views)
    return {
        "imported": outcome.imported, "filesWritten": len(outcome.written),
        "held": outcome.held, "conflicts": outcome.conflicts[:50], "conflictCount": len(outcome.conflicts),
        "skipped": outcome.skipped, "source": kept.name if kept is not None else None,
        "errors": [f.format() for f in report.errors],
    }


def _git(*args: str) -> str:
    import subprocess

    if PINNED:
        # Whatever asks: the repository found may not be the estate's.
        return ""
    try:
        done = subprocess.run(["git", "-C", str(REPO_ROOT)] + list(args), capture_output=True, text=True,
                              timeout=10)
    except (OSError, subprocess.SubprocessError):
        return ""
    return done.stdout.strip() if done.returncode == 0 else ""


def api_project(_query, _body) -> dict:
    """What the Project tab says about this estate: its name, where it
    lives, what it reads its library and views from, the governance it is
    pinned to, and whether its ignore file keeps credentials out."""
    from terrane.estate import SECRET_PATTERNS

    model, _views = _load_all()
    config = model.config or {}
    ignore = REPO_ROOT / ".gitignore"
    lines = {line.strip() for line in ignore.read_text(encoding="utf-8").splitlines()} if ignore.is_file() else set()
    governance = config.get("governance") if isinstance(config.get("governance"), dict) else None
    return {
        "name": config.get("name") or "Architecture Model",
        "description": str(config.get("description") or "").strip(),
        "folder": REPO_ROOT.name,
        "path": REPO_ROOT.name if PINNED else str(REPO_ROOT),
        "sample": bool(config.get("sample_estate")),
        "library": "package" if config.get("shipped_library") == "package" else "repository",
        "views": "package" if str(config.get("shipped_views") or "").startswith("package") else "repository",
        "libraryPaths": [_scrub(str(p)) for p in (config.get("library_paths") or [])],
        "governance": {"repository": str(governance.get("repository") or ""), "ref": str(governance.get("ref") or "")}
        if governance else None,
        "requires": str(config.get("requires_terrane") or ""),
        # Pinned, none: the nearest repository may not be the estate's, and
        # its remote can carry a token to everyone who opens the page.
        "git": None if PINNED else {"branch": _git("rev-parse", "--abbrev-ref", "HEAD"),
                                    "remote": _git("remote", "get-url", "origin")},
        "secretsKeptOut": all(p in lines for p in SECRET_PATTERNS),
        "secretsMissing": [p for p in SECRET_PATTERNS if p not in lines],
    }


def api_project_guard(_query, _body) -> dict:
    """The credential lines added to the estate's ignore file, under its own."""
    from terrane.estate import guard_secrets

    with _LOCK:
        changed = guard_secrets(_held(REPO_ROOT / ".gitignore"))
    return {"changed": changed}


def api_sources_discard(_query, body) -> dict:
    """An upload let go without bringing it in: its staging folder removed."""
    if body.get("token"):
        _unstage(str(body["token"]))
    return {"ok": True}


# ---- a drawing brought in ---------------------------------------------------
# A drawing a team already has, a Visio file or a draw.io one or any other
# the readers take, dropped into the app and adopted as records as `terrane
# adopt FILE` does (`terrane.join`). Staged as an inventory upload is, outside
# the repository, read with the estate's own connection kinds, and written
# only when the person adopts it.

#: What the app calls a file each reader reads, where it says what it read;
#: a reader added to the engine and missing here is "a drawing".
_READ_AS = {"visio": "a Visio drawing", "drawio": "a draw.io file", "archimate": "an ArchiMate model",
            "structurizr": "a Structurizr workspace", "plantuml": "a C4-PlantUML diagram",
            "mermaid": "a Mermaid diagram", "inventory": "a spreadsheet of systems", "excel": "an Excel workbook",
            "sketch": "a sketch"}

#: The exports Sources' columns and words read; every other file a reader
#: takes is a drawing, and the app sends it to the page that adopts it.
_EXPORT_SUFFIXES = (".csv", ".xlsx")
#: A sketch is read as itself.
_SKETCH_SUFFIXES = (".yaml", ".yml")


def _drawing_suffixes() -> Dict[str, str]:
    """Every suffix the app takes as a drawing, with what it calls the file:
    the engine's readers, so a reader added there is taken here and by the
    app's drop zones and file choosers with no change to either."""
    from terrane.quick import READERS

    out = {suffix: _READ_AS.get(kind, "a drawing") for suffix, kind in sorted(READERS.items())
           if suffix not in _EXPORT_SUFFIXES}
    out.update({suffix: _READ_AS["sketch"] for suffix in _SKETCH_SUFFIXES})
    return out


def api_adopt_readers(_query, _body) -> dict:
    """What the app's drop zones take: drawings to adopt, by suffix, and the
    exports that go through Sources' steps instead."""
    return {"drawings": _drawing_suffixes(), "exports": list(_EXPORT_SUFFIXES)}


def _read_drawing(staged: Dict[str, Any]) -> None:
    """The staged file read for the estate open now: an estate switched
    since the drop reads it again, since the connection kinds it is read
    with are that estate's."""
    from terrane.quick import read_any

    if staged.get("root") == REPO_ROOT and staged.get("doc") is not None:
        return
    try:
        doc, notes = read_any(staged["dir"] / staged["name"], REPO_ROOT)
    except Exception as exc:  # noqa: BLE001 -- a file that does not read says why, whatever the reader raised
        raise ApiError("%s could not be read: %s" % (staged["name"], exc), 422)
    staged.update({"doc": doc, "notes": notes, "root": REPO_ROOT, "pictures": {}})


def _stage_drawing(name: str, data: bytes) -> Dict[str, Any]:
    import secrets
    import shutil
    import tempfile

    from terrane.quick import READERS

    name = _upload_name(name)
    suffix = Path(name).suffix.lower()
    if suffix not in READERS and suffix not in _SKETCH_SUFFIXES:
        raise ApiError("%s is not a drawing terrane reads; it reads %s" % (
            name or "the file", ", ".join(sorted(_drawing_suffixes()))), 422)
    folder = Path(tempfile.mkdtemp(prefix="terrane-drawing-"))
    (folder / name).write_bytes(data)
    staged = {"dir": folder, "name": name, "kind": READERS.get(suffix, "sketch")}
    # A reader can take a while (one that reads a picture, tens of seconds)
    # and can fail for want of what it needs; either is said on the page.
    try:
        _read_drawing(staged)
    except ApiError:
        # Exactly the folder mkdtemp made for this upload, and nothing above it.
        shutil.rmtree(folder)
        raise
    _let_go_of_old_uploads()
    staged["token"] = secrets.token_hex(8)
    staged["made"] = _clock()
    _STAGED[staged["token"]] = staged
    return staged


def _staged_drawing(token: str) -> Dict[str, Any]:
    staged = _staged(token)
    if "kind" not in staged:
        raise ApiError("that upload is an inventory, not a drawing", 422)
    _read_drawing(staged)
    return staged


def _owner_asked(body: dict) -> Optional[str]:
    owner = str(body.get("owner") or "").strip()
    return owner or None


def _adopt_names(staged: Dict[str, Any]) -> Dict[str, str]:
    """Every id the file names, with the name it gives it."""
    names: Dict[str, str] = {}
    for type_name, entity_type in ENTITY_TYPES.items():
        for record in staged["doc"].get(type_name) or []:
            if isinstance(record, dict) and record.get(entity_type.pk):
                names[str(record[entity_type.pk])] = str(record.get("name") or record[entity_type.pk])
    # A connection the drawing left unnamed is said by its ends, as the
    # record will be named: an arrow's id is no name to read in a list.
    for record in staged["doc"].get("interfaces") or []:
        if isinstance(record, dict) and record.get("interface_id") and not record.get("name"):
            ends = [names.get(str(record.get(k) or ""), str(record.get(k) or "")) for k in
                    ("source_system_id", "target_system_id")]
            names[str(record["interface_id"])] = "%s to %s" % tuple(ends)
    return names


def _same_asked(asked: Any, likely: Dict[str, str]) -> Dict[str, str]:
    """The drawing's records a person took as the estate's (`same`): the
    likely ones when asked for, as the page does on its first read, those
    named, or none, which is what `terrane adopt` takes."""
    if asked == "likely":
        return dict(likely)
    if asked in (None, ""):
        return {}
    if not isinstance(asked, dict):
        raise ApiError("same is the drawing's id to the estate's, {new: old}", 422)
    return {str(k): str(v) for k, v in asked.items() if str(k).strip() and str(v).strip()}


def api_adopt_read(_query, body) -> dict:
    """A drawing dropped, or one staged read again for another owner or
    with its corrections: what it holds, what adopting it would write and
    what it would leave as it is, the reader's notes, and the change drawn
    against the estate (`terrane.join.change_picture`), the picture `terrane
    adopt FILE --dry-run --picture` writes without the title block the page
    says itself. What it adds that probably is a record the estate has is
    listed with its candidates (V15), and `same` reads it again with those
    a person took as the estate's. Nothing is written."""
    import base64

    from terrane.join import AdoptError, adopted_view, change_picture, join_estate, likely_same
    from terrane.quick import SKETCH_ORG, QuickError

    if body.get("token") and not body.get("data"):
        staged = _staged_drawing(body["token"])
    else:
        try:
            data = base64.b64decode(str(body.get("data") or ""), validate=False)
        except ValueError:
            raise ApiError("the file did not arrive whole; choose it again", 400)
        if not data:
            raise ApiError("the file is empty", 422)
        if len(data) > _UPLOAD_LIMIT:
            raise ApiError("the file is %d MB; a drawing of more than %d MB is not read here"
                           % (len(data) // (1024 * 1024), _UPLOAD_LIMIT // (1024 * 1024)), 413)
        staged = _stage_drawing(str(body.get("name") or ""), data)
    owner, correct = _owner_asked(body), bool(body.get("correct"))
    model, _views = _load_all()
    # Dry, with the corrections asked for whether or not they are wanted:
    # what the file says differently is shown either way, and taken only
    # when the person ticks it.
    try:
        dry = join_estate(staged["doc"], REPO_ROOT, owner=owner, source_name=staged["name"], dry_run=True,
                          correct=True)
    except (AdoptError, QuickError) as exc:
        raise ApiError(str(exc), 422)
    # What is probable is read before anything is taken as the estate's: a
    # record taken is renamed, and would be listed no more.
    probable = dry.probable
    likely = likely_same(staged["doc"], probable)
    same = _same_asked(body.get("same"), likely)
    if same:
        try:
            dry = join_estate(staged["doc"], REPO_ROOT, owner=owner, source_name=staged["name"], dry_run=True,
                              correct=True, same=same)
        except (AdoptError, QuickError) as exc:
            raise ApiError(str(exc), 422)
    names = _adopt_names(staged)
    type_of = {str(r.get(ENTITY_TYPES[t].pk)): t for t in ENTITY_TYPES for r in staged["doc"].get(t) or []
               if isinstance(r, dict)}

    def listed(by_type: Dict[str, List[str]], here: bool) -> Dict[str, List[dict]]:
        out: Dict[str, List[dict]] = {}
        for type_name in ENTITY_TYPES:
            ids = [i for i in by_type.get(type_name, []) if i != SKETCH_ORG]
            if ids:
                out[type_name] = [{"id": i, "name": str((model.get(type_name, i) or {}).get("name") or names.get(i, i))
                                   if here else names.get(i, i)} for i in ids]
        return out

    titles, things = {}, {}
    held = {t: [str(r[ENTITY_TYPES[t].pk]) for r in staged["doc"].get(t) or [] if isinstance(r, dict)
                and r.get(ENTITY_TYPES[t].pk)] for t in ENTITY_TYPES}
    for item in staged["doc"].get("views") or []:
        if isinstance(item, dict) and item.get("view_id"):
            kept = adopted_view(item, staged["name"], held)
            titles[str(kept["view_id"])] = str(kept.get("title") or kept["view_id"])
            pinned = (kept.get("scope") or {}).get("pin")
            things[str(kept["view_id"])] = len(pinned) if isinstance(pinned, list) else None
    # The picture is the slow part, a second or more: drawn once for each
    # owner and choice against this state of the estate.
    key = (owner or "", correct, tuple(sorted(same.items())), hash(_CACHE.get("fingerprint")),
           hash(_CACHE.get("views_mark")))
    pictures = staged.setdefault("pictures", {})
    if key not in pictures:
        try:
            drawn = change_picture(staged["doc"], REPO_ROOT, owner=owner, source_name=staged["name"], correct=correct,
                                   sheet=False, same=same or None)
            pictures[key] = {"svg": drawn.svg, "title": drawn.title, "why": None}
        except (AdoptError, QuickError) as exc:
            pictures[key] = {"svg": None, "title": None, "why": str(exc)}
    picture = pictures[key]
    # The page shows it as an image from here, which the page's policy
    # allows where a blob it made itself is not; the newest of each choice.
    drawn = staged.setdefault("drawn", {})
    if picture["svg"]:
        drawn[(owner or "", correct)] = picture["svg"]
    staged["version"] = staged.get("version", 0) + 1
    picture_url = "/api/adopt/picture?%s" % urlencode(
        {"token": staged["token"], "owner": owner or "", "correct": "1" if correct else "", "v": staged["version"]})
    owners = sorted(({"id": str(r.get("org_unit_id")), "name": str(r.get("name") or r.get("org_unit_id"))}
                     for r in model.all_of("org_units") if r.get("org_unit_id") != SKETCH_ORG),
                    key=lambda u: u["name"].lower())
    found: Dict[str, int] = {}
    for type_name in ENTITY_TYPES:
        records = staged["doc"].get(type_name) or []
        if records and type_name != "org_units":
            found[type_name] = len(records)
    return {
        "token": staged["token"], "file": staged["name"], "readAs": _READ_AS.get(staged["kind"], "a drawing"),
        "notes": list(staged["notes"]),
        # Who owns what is the picker's to say, so the placeholder's notes go.
        "adoptNotes": [n for n in dry.notes if SKETCH_ORG not in n and "owns what the sketch" not in n],
        "found": found,
        "adds": listed(dry.added, False), "same": listed(dry.skipped, True), "differs": listed(dry.changed, True),
        "changes": list(dry.changes),
        "rows": {"adds": dry.rows_added, "same": dry.rows_skipped, "differs": dry.rows_corrected,
                 "by": {relation: len(rows) for relation, rows in dry.rows_new.items()}},
        "views": {"adds": [{"id": v, "title": titles.get(v, v), "things": things.get(v)} for v in dry.views_added],
                  "same": [{"id": v, "title": titles.get(v, v), "things": things.get(v)} for v in dry.views_skipped]},
        "unowned": len(dry.unowned), "placeholder": SKETCH_ORG, "owner": owner, "owners": owners,
        "correct": correct,
        "picture": picture_url if picture["svg"] else None, "pictureTitle": picture["title"],
        "pictureWhy": picture["why"],
        "probable": [{"id": i, "type": type_of.get(i, ""), "name": names.get(i, i), "likely": likely.get(i),
                      "candidates": [{"id": c.id, "name": c.name, "score": c.score, "reasons": list(c.reasons)}
                                     for c in near]} for i, near in probable.items()],
        "taken": same,
    }


def api_adopt_picture(query) -> str:
    """The change picture last drawn for a staged drawing, its owner and
    its choice of corrections: what the page's image shows."""
    staged = _staged_drawing((query.get("token") or [""])[0])
    owner = (query.get("owner") or [""])[0]
    correct = (query.get("correct") or [""])[0] == "1"
    svg = staged.get("drawn", {}).get((owner, correct))
    if svg is None:
        raise ApiError("that picture has not been drawn; read the drawing again", 404)
    return svg


def api_adopt_write(_query, body) -> dict:
    """The staged drawing adopted: its records written into the estate as
    `terrane adopt FILE` writes them, with the owner named and, when asked,
    the corrections; the staging folder let go."""
    from terrane.join import AdoptError, describe, join_estate
    from terrane.quick import SKETCH_ORG, QuickError

    staged = _staged_drawing(body.get("token"))
    owner, correct = _owner_asked(body), bool(body.get("correct"))
    same = _same_asked(body.get("same"), {})
    with _LOCK:
        try:
            result = join_estate(staged["doc"], REPO_ROOT, owner=owner, source_name=staged["name"], correct=correct,
                                 same=same or None)
        except (AdoptError, QuickError) as exc:
            raise ApiError(str(exc), 422)
        _unstage(staged["token"])
        model, views = _load_all()
        report = _report(model, views)
    titles = {(v.own or v).view_id: (v.own or v).title for v in views}
    # The placeholder owner is said apart from the records: the page counted
    # what the drawing adds, and the toast after it counted one more.
    added = {t: [i for i in ids if i != SKETCH_ORG] for t, ids in result.added.items()}
    return {
        "added": {t: len(ids) for t, ids in added.items() if ids},
        "placeholder": SKETCH_ORG in result.added.get("org_units", []),
        "corrected": {t: len(ids) for t, ids in result.changed.items()},
        "rows": result.rows_added, "rowsCorrected": result.rows_corrected,
        "views": [{"id": v, "title": titles.get(v, v)} for v in result.views_added],
        "viewsHere": [{"id": v, "title": titles.get(v, v)} for v in result.views_skipped],
        "written": len(result.written), "lines": describe(result),
        "errors": [f.format() for f in report.errors], "warnings": len(report.warnings),
        "warningsBefore": result.warnings_before,
    }


def api_adopt_discard(_query, body) -> dict:
    """A drawing let go without adopting it: its staging folder removed."""
    if body.get("token"):
        _unstage(str(body["token"]))
    return {"ok": True}


# ---- sketches -------------------------------------------------------------
# A sketch is a set of ids an architect grows from the map. It lives in the
# browser until it is written back, and it is written back only in the forms
# the repository keeps: a view file, or a module in the library.


def _sketch_ids(body) -> List[str]:
    ids = [str(x).strip() for x in (body.get("ids") or []) if str(x).strip()]
    if not ids:
        raise ApiError("a sketch needs at least one entity", 422)
    if len(ids) > 240:
        raise ApiError("a sketch of more than 240 things is a landscape, not a sketch", 422)
    return ids


def api_sketch_view(query, body) -> dict:
    """The view text for a sketch, and the drawing it would make.

    Nothing is written. Saving goes through `/api/view/save` with this text,
    so a sketch is validated exactly like a view someone typed.
    """
    ids = _sketch_ids(body)
    view_id = str(body.get("id") or "sketch").strip() or "sketch"
    if not SAFE_ID.match(view_id):
        raise ApiError("a view id must be an identifier: letters, digits, . _ -", 422)
    model, _views = _load_all()
    try:
        text = view_text_from_sketch(
            model,
            ids=ids,
            view_id=view_id,
            title=str(body.get("title") or "Sketch"),
            description=str(body.get("description") or ""),
            category=str(body.get("category") or "Sketches"),
            group_by=[str(g) for g in (body.get("groupBy") or []) if str(g).strip()],
            color_by=str(body.get("colorBy") or "").strip() or None,
            layout=str(body.get("layout") or "LR"),
        )
    except SketchError as exc:
        raise ApiError(str(exc), 404)
    view = _view_from_text(text)
    try:
        payload = _graph_payload(model, view, _palette(model, query))
    except ViewError as exc:
        raise ApiError(str(exc), 409)
    payload["preview"] = True
    payload["sketch"] = True
    payload["text"] = text
    return payload


def api_sketch_module(_query, body) -> dict:
    """The module text a sketch would become, with the report of how."""
    ids = _sketch_ids(body)
    model, _views = _load_all()
    module_id = str(body.get("module_id") or "").strip()
    if module_id and not SAFE_ID.match(module_id):
        raise ApiError("a module id must be an identifier: letters, digits, . _ -", 422)
    try:
        text, report = module_text_from_sketch(
            model,
            ids=ids,
            module_id=module_id or "my-part",
            name=str(body.get("name") or "My part"),
            description=str(body.get("description") or "What this part is and why it exists."),
            category=str(body.get("category") or "Other"),
            slug=str(body.get("slug") or "").strip() or None,
            product_name=str(body.get("product_name") or "").strip() or None,
            optional=bool(body.get("optional", True)),
        )
    except SketchError as exc:
        raise ApiError(str(exc), 422)
    try:
        modules = load_modules(REPO_ROOT)
    except ModuleError:
        modules = {}
    report["exists"] = module_id in modules
    # The shape's own binding beats a guess from the ids: a sketch that
    # includes five AWS services would otherwise be told its slug is `aws`.
    report["guessedSlug"] = report.get("slug") or guess_slug(ids)
    return {"text": text, "report": report,
            "folder": _shown(REPO_ROOT, own_root(REPO_ROOT).path / MODULES_DIR) + "/"}


def api_module_save(_query, body) -> dict:
    """Write one module file into 28_MODULES/ from its text: the
    organization's when the model names a library of its own, so a save
    never edits the shipped one.

    The text is parsed and the library reloaded before the write counts. A
    module that only parses in memory would break the next start and every
    shape composed from it.
    """
    text = str(body.get("text") or "")
    editing = str(body.get("id") or "").strip() or None
    try:
        data = parse_data_text(text, "the module you are editing")
    except ModelFileError as exc:
        raise ApiError("that is not valid YAML: %s" % _yaml_complaint(exc.message), 422)
    listed = data if isinstance(data, list) else [data]
    if not listed or not all(isinstance(item, dict) for item in listed):
        raise ApiError("a module file is a mapping, or a list of them", 422)
    try:
        parsed = [parse_module(item) for item in listed]
    except ModuleError as exc:
        raise ApiError(str(exc), 422)
    module_id = parsed[0].module_id
    if not SAFE_ID.match(module_id):
        raise ApiError("a module id must be an identifier: letters, digits, . _ -", 422)
    if editing and editing != module_id:
        raise ApiError(
            "this file is %s; changing module_id to %r would leave two modules claiming "
            "one file." % (editing, module_id), 409,
        )

    with _LOCK:
        try:
            existing = load_modules(REPO_ROOT)
        except ModuleError as exc:
            raise ApiError("the module library does not load: %s" % exc, 409)
        home = own_root(REPO_ROOT)
        folder = home.path / MODULES_DIR
        # The shipped library is outside an estate with none of its own.
        _held_without_a_library(folder)
        path = _held(folder / ("%s.yaml" % module_id), home.path)
        for item in parsed:
            known = existing.get(item.module_id)
            if known is not None and known.source_file is not None:
                if Path(known.source_file).resolve() != path.resolve():
                    # A part from a library read before the organization's
                    # may be replaced from it, and only by saying so.
                    if home.name and known.library != home.name:
                        if _says_replaces(text, item.module_id):
                            continue
                        raise _not_ours("part", item.module_id, Path(known.source_file), home)
                    raise ApiError(
                        "a module called %r already exists in %s. Edit that file, or "
                        "choose another id."
                        % (item.module_id, _shown(REPO_ROOT, known.source_file)),
                        409,
                    )
        previous = path.read_text(encoding="utf-8-sig") if path.exists() else None
        folder.mkdir(parents=True, exist_ok=True)
        path.write_text(text if text.endswith("\n") else text + "\n", encoding="utf-8")
        try:
            load_modules(REPO_ROOT)
            model, views = _load_all()
        except (ModuleError, ModelError, ArchetypeError, ViewError, ModelFileError) as exc:
            if previous is None:
                path.unlink()
            else:
                path.write_text(previous, encoding="utf-8")
            raise ApiError("saving that would break the library: %s" % exc, 409)
        report = _report(model, views)

    return {
        "id": module_id,
        "path": _shown(REPO_ROOT, path),
        "library": home.name,
        "created": previous is None,
        "modules": [m.module_id for m in parsed],
        "errors": [f.format() for f in report.errors],
        "warnings": len(report.warnings),
    }


def api_archetype_compose(_query, body) -> dict:
    """The archetype text for a choice of parts. Nothing is written: the
    editor previews and saves it like a typed shape."""
    archetype_id = str(body.get("id") or "").strip()
    if archetype_id and not SAFE_ID.match(archetype_id):
        raise ApiError("an archetype id must be an identifier: letters, digits, . _ -", 422)
    try:
        text = archetype_text_from_parts(
            REPO_ROOT,
            archetype_id=archetype_id or "my-shape",
            title=str(body.get("title") or "My shape"),
            description=str(body.get("description") or "What this shape creates, and why."),
            parameters=[str(p) for p in (body.get("parameters") or [])],
            modules=list(body.get("modules") or []),
            blocks=list(body.get("blocks") or []),
            patterns=[str(p) for p in (body.get("patterns") or [])],
            provider=str(body.get("provider") or "").strip() or None,
            applies_to=str(body.get("appliesTo") or "products"),
            extra_parameters=list(body.get("extraParameters") or []),
            # The landing zone by kind, for the parts that name one and no
            # chosen block binds.
            bind={str(k): str(v) for k, v in (body.get("bind") or {}).items()},
        )
    except (ComposeError, ModuleError, LibraryError) as exc:
        raise ApiError(str(exc), 422)
    return {"text": text, "path": _shown(REPO_ROOT, _archetype_path(archetype_id or "my-shape"))}


def api_compose_options(_query, _body) -> dict:
    """What the composer offers: the vocabulary, the parts, the blocks with
    their components and the shared services that could stand for each."""
    components, blocks, patterns = _library()
    model, _views = _load_all()
    try:
        modules = load_modules(REPO_ROOT)
    except ModuleError:
        modules = {}
    vocabulary = [dict(p) for p in VOCABULARY]
    shared = [
        {"id": r["tech_service_id"], "name": r.get("name") or r["tech_service_id"],
         "component": r.get("component_type") or "", "provider": r.get("cloud_provider") or r.get("provider") or ""}
        for r in model.all_of("tech_services")
        if not r.get("archetype_instance")
    ]
    shared.sort(key=lambda s: s["name"].lower())
    return {
        "vocabulary": vocabulary,
        "providers": sorted({name for c in components.values() for name in c.providers}),
        "modules": [
            {"id": m.module_id, "name": m.name, "category": m.category, "description": m.description,
             "optional": m.optional, "requires": list(m.requires), "runsOn": blocks_needed(m),
             "parameters": [{"name": p.name, "required": p.required, "default": p.default,
                             "description": p.description} for p in m.parameters]}
            for m in sorted(modules.values(), key=lambda m: (m.category, m.name.lower()))
        ],
        "blocks": [
            {"id": b.building_block_id, "name": b.name, "category": b.category, "description": b.description,
             "components": [{"id": p.component, "name": components[p.component].name}
                            for p in b.provides]}
            for b in sorted(blocks.values(), key=lambda b: (b.category, b.name.lower()))
        ],
        "patterns": [
            {"id": p.pattern_id, "name": p.name, "status": p.status, "category": p.category}
            for p in sorted(patterns.values(), key=lambda p: p.name.lower())
        ],
        "shared": shared,
    }


# --------------------------------------------------------------------------
# Assembling a project from parts
# --------------------------------------------------------------------------
#
# The parts of the library are diagram chunks: a handful of entities with the
# relations between them, parameterized. A shape is a fixed choice of them;
# a project assembled here is a choice made once, for one product, with the
# small edits a product always needs -- a name, an answer, a part dropped, a
# field overridden -- and written as one file whose `compose` block is the
# whole architecture. The preview is the product's own architecture view,
# resolved against a scratch copy of the model with the assembly in it, so
# what is drawn before the file exists is what the file will draw.


#: How a template token reads on a chunk's thumbnail, before any product
#: has answered it.
_THUMB_TOKENS = {
    "product_name": "Product", "vendor": "Vendor", "slug": "product", "caller_system": "Caller",
    "consumer_system": "Consumer", "system": "System", "name": "Role", "item": "Spoke",
    "idp": "IdP", "bus": "Bus", "stream": "Stream", "vault": "Vault", "platform": "Platform",
    "front_door": "Gateway", "warehouse": "Warehouse", "hub": "Hub", "spokes": "Spokes",
}

_TOKEN_IN_TEXT = re.compile(r"\{([a-zA-Z_][a-zA-Z0-9_]*)(?:\|[a-z]+)?\}")


def _thumb_text(value: Any) -> str:
    text = str(value or "")

    def swap(match) -> str:
        name = match.group(1)
        return _THUMB_TOKENS.get(name, name.replace("_", " "))

    return _TOKEN_IN_TEXT.sub(swap, text)


def _chunk_shape(module, modules) -> dict:
    """What a chunk draws as, before any answers: its entities by type and
    the lines between them, tokens read as words. A kit draws its members.
    Enough for a thumbnail; the preview is the real expansion."""
    nodes: List[dict] = []
    edges: List[dict] = []
    seen: Dict[str, str] = {}
    for member_id in members_of(module, modules):
        member = modules[member_id]
        for type_name, templates in member.provides.items():
            pk = ENTITY_TYPES[type_name].pk if type_name in ENTITY_TYPES else "id"
            for template in templates:
                if type_name == "interfaces":
                    continue
                raw_id = str(template.get(pk) or "")
                key = _thumb_text(raw_id) or raw_id
                if key in seen:
                    continue
                seen[key] = type_name
                nodes.append({
                    "id": key,
                    "type": type_name,
                    "name": _thumb_text(template.get("name") or raw_id),
                    "each": bool(template.get("each")),
                })
        for template in member.provides.get("interfaces", []):
            edges.append({
                "from": _thumb_text(template.get("source_system_id")),
                "to": _thumb_text(template.get("target_system_id")),
                "label": _thumb_text(template.get("protocol") or ""),
            })
        for relation_name, rows in member.relations.items():
            spec = RELATION_TYPES.get(relation_name)
            if spec is None:
                continue
            for row in rows:
                edges.append({
                    "from": _thumb_text(row.get(spec.left_column)),
                    "to": _thumb_text(row.get(spec.right_column)),
                    "label": relation_name.replace("_", " "),
                    "soft": True,
                })
    # A line to something outside the chunk is drawn to a placeholder, so
    # the thumbnail shows that the chunk reaches out.
    for edge in edges:
        for end in ("from", "to"):
            if edge[end] and edge[end] not in seen:
                seen[edge[end]] = "outside"
                nodes.append({"id": edge[end], "type": "outside", "name": edge[end], "each": False})
    return {"nodes": nodes, "edges": edges}


def api_chunks(query, _body) -> dict:
    """Everything the Assemble panel needs: the parts as chunks with what
    each draws, the vocabulary, the providers and their landing zones, the
    shapes a project could start from, and the lists the project's own
    fields pick from."""
    model, _views = _load_all()
    palette = _palette(model, query)
    try:
        modules = load_modules(REPO_ROOT)
    except ModuleError as exc:
        raise ApiError("the module library did not load: %s" % exc, 409)
    components, blocks, patterns = _library()
    landing = landing_zone_index(model.all_of("tech_services"))
    try:
        build_types = load_build_types(REPO_ROOT)
    except BuildTypeError:
        build_types = {}
    # The standard service of each kind on each cloud, by name: what a part
    # runs on without anyone choosing it.
    service_pk = ENTITY_TYPES["tech_services"].pk
    service_names = {str(r.get(service_pk)): str(r.get("name") or r.get(service_pk)) for r in model.all_of("tech_services")}
    zone_services: Dict[str, Dict[str, dict]] = {}
    for (provider, kind), ids in landing.items():
        if provider and ids:
            zone_services.setdefault(provider, {})[kind] = {"id": ids[0], "name": service_names.get(ids[0], ids[0])}

    in_kits: Dict[str, List[str]] = {}
    for kit in modules.values():
        for member_id in members_of(kit, modules):
            if member_id != kit.module_id:
                in_kits.setdefault(member_id, []).append(kit.module_id)

    chunks = []
    for module in sorted(modules.values(), key=lambda m: (m.category, m.name.lower())):
        chunks.append({
            "id": module.module_id,
            "name": module.name,
            "category": module.category,
            "description": module.description,
            "optional": module.optional,
            "requires": list(module.requires),
            "needs": list(module.needs),
            "patterns": list(module.patterns),
            "kit": module.is_kit,
            "members": members_of(module, modules) if module.is_kit else [],
            "inKits": in_kits.get(module.module_id, []),
            "runsOn": blocks_needed(module),
            "provides": provided_count(module, modules),
            "parameters": [
                {"name": p.name, **_asked(p, estate_answers(model.config)), "component": p.component,
                 # The landing-zone service of that kind per provider, so the
                 # form can say what the chunk will get before it is asked.
                 "bound": {
                     provider: resolve_kind(p.component, provider, landing)[0]
                     for provider in landing_providers(model.archetypes.values())
                 } if p.component else None}
                for p in module.parameters
            ],
            "shape": _chunk_shape(module, modules),
        })

    shapes = [
        _shape_payload(archetype)
        for archetype in sorted(model.archetypes.values(), key=lambda a: a.archetype_id)
        if archetype.applies_to == "products"
    ]

    def distinct(type_names, field):
        values = set()
        for type_name in type_names:
            for record in model.all_of(type_name):
                value = record.get(field)
                if value:
                    values.add(str(value))
        return sorted(values)

    by_provider: Dict[str, Dict[str, List[str]]] = {}
    for type_name in ("systems", "tech_services"):
        for record in model.all_of(type_name):
            provider = str(record.get("cloud_provider") or "")
            if not provider:
                continue
            slot = by_provider.setdefault(provider, {"accounts": [], "regions": []})
            for key, field in (("accounts", "cloud_account"), ("regions", "region")):
                value = str(record.get(field) or "")
                if value and value not in slot[key]:
                    slot[key].append(value)
    for slot in by_provider.values():
        slot["accounts"].sort()
        slot["regions"].sort()

    # The products the panel can open again with their chunks picked and
    # their edits in place: the ones it assembled, and the ones on a shape.
    assembled = []
    for product in sorted(model.all_of("products"), key=lambda r: str(r.get("product_id"))):
        shape_id = str(product.get("archetype") or "")
        if not shape_id:
            continue
        if shape_id.startswith("compose:"):
            shape = (getattr(model, "composed", {}) or {}).get(shape_id)
            on_shape = ""
        else:
            shape = model.archetypes.get(shape_id)
            on_shape = shape_id
        if shape is None:
            continue
        assembled.append({
            "id": str(product.get("product_id")),
            "name": product.get("name") or product.get("product_id"),
            "status": product.get("status") or "",
            "provider": shape.provider or "",
            "shape": on_shape,
            "chunks": len(shape.modules) + len(shape.slots),
        })

    swatches = {}
    for type_name in ENTITY_TYPES:
        swatch = palette.type_swatch(type_name)
        swatches[type_name] = {"fill": swatch.fill, "stroke": swatch.stroke}

    return {
        "chunks": chunks,
        "vocabulary": [dict(p) for p in VOCABULARY],
        "providers": sorted({name for c in components.values() for name in c.providers}),
        "landingZones": by_provider,
        "shapes": shapes,
        "assembled": assembled,
        "patterns": [{"id": p.pattern_id, "name": p.name, "status": p.status} for p in
                     sorted(patterns.values(), key=lambda p: p.name.lower())],
        "orgs": sorted(
            ({"id": r["org_unit_id"], "name": r.get("name") or r["org_unit_id"]} for r in model.all_of("org_units")),
            key=lambda o: o["name"].lower()),
        "domains": distinct(("systems", "products", "capabilities"), "company_domain"),
        "categories": distinct(("products",), "product_category"),
        "types": [
            {"id": t.build_type_id, "name": t.name, "description": t.description,
             "requires": list(t.requires), "includes": list(t.includes), "offers": list(t.offers),
             "shapes": dict(t.shapes),
             "products": sum(1 for r in model.all_of("products") if str(r.get("build_type") or "") == t.build_type_id)}
            for t in build_types.values()
        ],
        "landing": zone_services,
        "swatches": swatches,
        "fields": {
            "systems": [f.name for f in ENTITY_TYPES["systems"].fields if f.name not in ("archetype", "archetype_instance")],
            "interfaces": [f.name for f in ENTITY_TYPES["interfaces"].fields if f.name not in ("archetype", "archetype_instance")],
            "tech_services": [f.name for f in ENTITY_TYPES["tech_services"].fields if f.name not in ("archetype", "archetype_instance")],
            "data_assets": [f.name for f in ENTITY_TYPES["data_assets"].fields if f.name not in ("archetype", "archetype_instance")],
            "actors": [f.name for f in ENTITY_TYPES["actors"].fields if f.name not in ("archetype", "archetype_instance")],
        },
    }


def _shape_payload(archetype) -> dict:
    """A shape as the panel holds it: its parts with what it binds for each,
    its slots, its blocks and binds and patterns, and what it asks."""
    parts = []
    for entry in archetype.modules:
        parts.append({"module": str(entry.get("module")), "as": str(entry.get("as") or entry.get("module")),
                      "with": dict(entry.get("with") or {})})
    return {
        "id": archetype.archetype_id, "title": archetype.title, "provider": archetype.provider,
        "modules": parts,
        "slots": [{"name": s.name, "options": list(s.options), "default": s.default, "optional": s.optional,
                   "with": {k: dict(v) for k, v in s.answers.items()}}
                  for s in archetype.slots],
        "blocks": [dict(b) for b in archetype.blocks],
        "bind": dict(archetype.bind),
        "patterns": list(archetype.patterns),
        "parameters": [{"name": p.name, "default": p.default, "required": p.required} for p in archetype.parameters],
    }


def _module_items(entries) -> List[dict]:
    """Module entries as the file writes them: the module, an alias when it
    differs, and the bindings that say something."""
    parts: List[dict] = []
    for entry in entries or []:
        if isinstance(entry, str):
            entry = {"module": entry}
        module_id = str((entry or {}).get("module") or "").strip()
        if not module_id:
            continue
        item: Dict[str, Any] = {"module": module_id}
        if entry.get("as") and str(entry["as"]) != module_id:
            item["as"] = str(entry["as"])
        bound = {str(k): v for k, v in (entry.get("with") or {}).items() if v not in (None, "", [])}
        if bound:
            item["with"] = bound
        parts.append(item)
    return parts


def _assembly(body) -> Tuple[str, dict]:
    """The instance record an assembly request describes, as the file would
    say it, checked for the things a bad request gets wrong. A request that
    names `archetype` describes a product on that shape: its answers, its
    choices, what it does without and what it tells the parts; one that
    names `compose` describes a product assembled from parts with no shape."""
    instance_id = str(body.get("id") or "").strip()
    if not SAFE_ID.match(instance_id):
        raise ApiError("%r is not a usable identifier" % instance_id, 422)
    values = {k: v for k, v in (body.get("values") or {}).items() if v not in (None, "", [])}
    archetype = str(body.get("archetype") or "").strip()
    compose = body.get("compose") or {}
    parts = _module_items(body.get("modules") if archetype else compose.get("modules"))
    if not archetype and not parts:
        raise ApiError("pick at least one part", 422)
    parameters = {str(k): v for k, v in (body.get("parameters") or {}).items() if v not in (None, "")}
    overrides = {}
    for entity_id, fields in (body.get("overrides") or {}).items():
        kept = {str(k): v for k, v in (fields or {}).items() if v not in (None, "")}
        if kept:
            overrides[str(entity_id)] = kept
    exclude = [str(x) for x in (body.get("exclude") or []) if str(x).strip()]
    extra = body.get("extra") or None
    record: Dict[str, Any] = {"product_id": instance_id}
    record.update(values)
    build_type = str(body.get("buildType") or "").strip()
    if build_type:
        record["build_type"] = build_type
    if archetype:
        record["archetype"] = archetype
        choose = {str(k): str(v) for k, v in (body.get("choose") or {}).items() if str(v).strip()}
        if choose:
            record["choose"] = choose
        without = [str(x) for x in (body.get("without") or []) if str(x).strip()]
        if without:
            record["without"] = without
        kept = {str(k): str(v).strip() for k, v in (body.get("ids") or {}).items() if str(v).strip()}
        if kept:
            record["ids"] = kept
        if parts:
            record["modules"] = parts
    else:
        block: Dict[str, Any] = {"modules": parts}
        provider = str(compose.get("provider") or "").strip()
        if provider:
            block["provider"] = provider
        for key in ("blocks", "bind", "patterns", "relations", "title"):
            if compose.get(key):
                block[key] = compose[key]
        record["compose"] = block
    record["parameters"] = parameters
    if overrides:
        record["overrides"] = overrides
    if exclude:
        record["exclude"] = exclude
    if extra:
        record["extra"] = extra
    return instance_id, record


def _scratch_model(model):
    """A copy of the loaded model that can take an expansion without the
    cache or the next request seeing it."""
    import copy

    twin = copy.copy(model)
    twin.entities = {t: dict(v) for t, v in model.entities.items()}
    twin.relations = {n: list(v) for n, v in model.relations.items()}
    twin.warnings = list(model.warnings)
    twin._adjacent = None
    return twin


def _expand_assembly(model, instance_id: str, record: dict):
    """The shape of one and its expansion, or the reason there is none, said
    in the panel's terms: a chunk and its answer, not a shape and its
    parameter."""
    try:
        if record.get("archetype"):
            shape = model.archetypes.get(str(record["archetype"]))
            if shape is None:
                raise ApiError("unknown shape %r" % record["archetype"], 404)
            if shape.applies_to != "products":
                raise ApiError("shape %s makes a %s, not a product" % (shape.archetype_id, shape.applies_to), 422)
        else:
            shape = inline_shape(REPO_ROOT, record, "products", model.archetypes.values())
        expansion = expand(record, shape, "products", _expansion_library())
    except (ComposeError, ArchetypeError, ModuleError, LibraryError) as exc:
        raise ApiError(_assembly_words(str(exc), record), 422)
    return shape, expansion


def _product_text(model, instance_id: str, record: dict, header=None) -> str:
    """The product file as the panel writes it: in its shape's terms when it
    is on one, as a `compose` block when it is not. A person's own note
    above the data survives; the house header is not repeated under
    itself."""
    values = {k: v for k, v in record.items() if k not in _ASSEMBLY_KEYS}
    shape_id = str(record.get("archetype") or "")
    if shape_id:
        shape = model.archetypes.get(shape_id)
        defaults = {s.name: (s.default or "none") for s in shape.slots} if shape else {}
        return shaped_text(
            "products", instance_id, values, shape_id, record.get("parameters") or {},
            choose=record.get("choose"), without=record.get("without") or (),
            modules=record.get("modules") or (), overrides=record.get("overrides"),
            exclude=record.get("exclude") or (), extra=record.get("extra"),
            header=header if header and list(header) != list(shaped_header(shape_id)) else None,
            slot_defaults=defaults, ids=record.get("ids"),
        )
    return assembled_text(
        "products", instance_id, values, record["compose"], record.get("parameters") or {},
        record.get("overrides"), record.get("exclude") or (), record.get("extra"),
        header=header if header and list(header) != list(ASSEMBLED_HEADER) else None,
    )


def _assembly_words(message: str, record: dict) -> str:
    """An expansion error names the shape of one and its parameter; the
    person reading it picked a chunk and left an answer blank."""
    match = re.search(r"requires parameter '([^']+)'", message)
    if match:
        name = match.group(1)
        try:
            modules = load_modules(REPO_ROOT)
        except ModuleError:
            modules = {}
        for entry in (record.get("compose") or {}).get("modules") or []:
            module = modules.get(str(entry.get("module")))
            if module and any(p.name == name for p in module.parameters):
                return "The %s chunk needs %s; fill it in on its card." % (module.name, name.replace("_", " "))
        return "The project needs %s before it can be drawn." % name.replace("_", " ")
    return message.replace("archetype compose:%s" % record.get("product_id", ""), "the assembly")


def api_assemble_preview(query, body) -> dict:
    """What a choice of chunks makes, before anything is written: the
    product's own architecture diagram over a scratch copy of the model,
    every entity it would create, the conflicts with what exists, and the
    file as it would be written."""
    instance_id, record = _assembly(body)
    model, views = _load_all()
    shape, expansion = _expand_assembly(model, instance_id, record)

    scratch = _scratch_model(model)
    # Saving over a product the panel made: it and what it generated come out
    # of the scratch first, so it is judged against the rest of the estate
    # and not against its own last expansion.
    replacing = str(body.get("replace") or "") == instance_id and model.find(instance_id) is not None
    if replacing:
        _drop_instance(scratch, instance_id)
    conflicts = []
    source = Path("10_MODEL/products/%s.yaml" % instance_id)
    if scratch.find(instance_id) is not None:
        conflicts.append(instance_id)
    else:
        scratch._add_entity(ENTITY_TYPES["products"], dict(expansion.instance), source)
    produced = []
    for type_name, records in expansion.entities.items():
        pk = ENTITY_TYPES[type_name].pk
        for produced_record in records:
            entity_id = str(produced_record.get(pk) or "")
            produced.append({
                "type": type_name,
                "id": entity_id,
                "name": str(produced_record.get("name") or ""),
                "description": str(produced_record.get("description") or ""),
                # The fields a small edit most often touches, with their
                # values, so the form can show what it would be changing.
                "fields": {k: v for k, v in produced_record.items()
                           if k in ("status", "criticality", "service_tier", "network_zone", "system_category",
                                    "protocol", "resilience", "data_classification", "data_classification_supported",
                                    "owner_org_id", "cloud_account", "region", "actor_kind", "interaction")},
                "fromChunk": _chunk_of(produced_record, shape),
            })
            if scratch.find(entity_id) is not None:
                conflicts.append(entity_id)
            else:
                scratch._add_entity(ENTITY_TYPES[type_name], dict(produced_record), source)
    for relation_name, rows in expansion.relations.items():
        for row in rows:
            try:
                scratch._add_relation(relation_name, dict(row), str(source))
            except ModelError:
                pass

    # No drawing while anything clashes: the view would pull the other
    # product's entities in under this one's name and draw a lie.
    graph = None
    graph_error = ""
    view, _from = _find_view(views, "product-architecture")
    if view is not None and not conflicts:
        try:
            bound = bind(view, {"product": instance_id}, scratch)
            graph = _graph_payload(scratch, bound, _palette(model, query))
            graph["viewId"] = "product-architecture"
            graph["title"] = "%s — Architecture, as assembled" % (record.get("name") or instance_id)
        except (ViewError, ApiError) as exc:
            graph_error = str(exc)

    text = _product_text(model, instance_id, record)
    if str(body.get("replace") or "") == instance_id:
        # The preview is the file that Save would write: the note above the
        # data and the comments beside it, as the save keeps them.
        found = model.find(instance_id)
        if found is not None:
            try:
                current_path, _current = _assembled_file(instance_id, found[1])
                current = current_path.read_text(encoding="utf-8")
                text = keep_comments(_product_text(model, instance_id, record, _leading_comment(current_path)), current)
            except (ApiError, OSError):
                pass
    shape_match = None if record.get("archetype") else _matching_shape(model, record["compose"])
    return {
        "id": instance_id,
        "archetype": str(record.get("archetype") or ""),
        "graph": graph,
        "graphError": graph_error,
        "produced": sorted(produced, key=lambda p: (_TYPE_ORDER.get(p["type"], 9), p["id"])),
        "relations": {name: len(rows) for name, rows in sorted(expansion.relations.items())},
        "counts": {
            "entities": len(produced),
            "relations": sum(len(r) for r in expansion.relations.values()),
            "byType": {t: len(r) for t, r in sorted(expansion.entities.items())},
        },
        "conflicts": sorted(set(conflicts)),
        "blocks": [dict(b) for b in shape.blocks],
        "patterns": list(expansion.instance.get("patterns") or []),
        "shapeMatch": shape_match,
        "replacing": replacing,
        "text": text,
        "path": str(source).replace("\\", "/"),
    }


_ASSEMBLY_KEYS = {
    "product_id", "compose", "parameters", "overrides", "exclude", "extra",
    "archetype", "choose", "without", "modules", "ids",
}
_TYPE_ORDER = {"systems": 0, "interfaces": 1, "data_assets": 2, "actors": 3, "tech_services": 4}


def _chunk_of(record: dict, shape) -> str:
    """Which part made a record, by the module alias the expansion noted,
    or blank for a block's own component."""
    return str(record.get("module") or "")


def _matching_shape(model, compose: dict) -> Optional[dict]:
    """The shipped shape whose parts, with its slots at their defaults, are
    exactly this choice: the assembly is that shape, and should say so."""
    try:
        modules = load_modules(REPO_ROOT)
    except ModuleError:
        return None
    chosen = set()
    for entry in compose.get("modules") or []:
        module = modules.get(str(entry.get("module")))
        if module is None:
            return None
        chosen.update(members_of(module, modules))
    provider = str(compose.get("provider") or "")
    for archetype in sorted(model.archetypes.values(), key=lambda a: a.archetype_id):
        if archetype.applies_to != "products" or str(archetype.provider or "") != provider:
            continue
        has = set()
        for entry in archetype.modules:
            module = modules.get(str(entry.get("module")))
            if module is not None:
                has.update(members_of(module, modules))
        for slot in archetype.slots:
            if slot.default and slot.default in modules:
                has.update(members_of(modules[slot.default], modules))
        if has and has == chosen:
            return {"id": archetype.archetype_id, "title": archetype.title}
    return None


def _leading_comment(path: Path) -> List[str]:
    """The comment a file opens with, without its `#`, so a rewrite can keep
    what a person wrote above the data."""
    lines: List[str] = []
    try:
        text = path.read_text(encoding="utf-8")
    except OSError:
        return lines
    for raw in text.splitlines():
        line = raw.rstrip()
        if line.startswith("#"):
            lines.append(line[1:].lstrip(" ") if line != "#" else "")
        elif not line.strip():
            if lines:
                lines.append("")
        else:
            break
    while lines and not lines[-1]:
        lines.pop()
    return lines


def _assembled_file(product_id: str, record: dict) -> Tuple[Path, dict]:
    """The file a product assembled from parts was written to, and the data
    in it. Refused, by name, for a product on a shape, one with no file of
    its own, or one that shares a file: the panel edits a `compose` block in
    a product's own file and nothing else."""
    source = record.get("_source_file")
    if not source:
        raise ApiError("%s has no file of its own" % product_id, 409)
    path = Path(str(source))
    if not path.is_absolute():
        path = REPO_ROOT / path
    if not path.exists():
        raise ApiError("%s is recorded in %s, which is not there" % (product_id, source), 404)
    data = read_data_file(path)
    shared = isinstance(data, list)
    if shared:
        data = next((d for d in data if isinstance(d, dict) and str(d.get("product_id")) == product_id), None)
    if not isinstance(data, dict) or not (data.get("compose") or data.get("archetype")):
        raise ApiError(
            "%s is not assembled from parts, nor on a shape; the panel opens a product whose file "
            "says `compose:` or `archetype:`" % product_id, 422)
    if shared:
        raise ApiError(
            "%s lives in %s with other records; the panel opens a product that has a file of its own"
            % (product_id, Path(str(source)).as_posix()), 409)
    return path, data


def _drop_instance(scratch, instance_id: str) -> List[str]:
    """Take an assembled product and everything it generated out of a scratch
    model, so a re-assembly is judged against the rest of the estate and not
    against its own last expansion. Returns what went."""
    gone = set()
    for records in scratch.entities.values():
        for entity_id, record in list(records.items()):
            if entity_id == instance_id or record.get("archetype_instance") == instance_id:
                del records[entity_id]
                gone.add(entity_id)
    for name, rows in list(scratch.relations.items()):
        scratch.relations[name] = [
            row for row in rows
            if row.get("archetype_instance") != instance_id
            and not any(isinstance(value, str) and value in gone for value in row.values())
        ]
    scratch._adjacent = None
    return sorted(gone)


def _generated_by(model, instance_id: str) -> List[str]:
    """Every entity id an instance made, across the types."""
    return sorted(
        r[ENTITY_TYPES[t].pk] for t in ENTITY_TYPES for r in model.all_of(t)
        if r.get("archetype_instance") == instance_id
    )


def api_assemble_open(query, _body) -> dict:
    """A product assembled from parts, as the panel holds it, read from its
    own file: the chunks with their answers, the project's fields, the
    overrides and exclusions, and the comment the file opens with."""
    product_id = str((query.get("id") or [""])[0]).strip()
    model, _views = _load_all()
    found = model.find(product_id)
    if found is None:
        raise ApiError("unknown product %r" % product_id, 404)
    type_name, record = found
    if type_name != "products":
        raise ApiError("%s is a %s, not a product" % (product_id, ENTITY_TYPES[type_name].label), 422)
    path, data = _assembled_file(product_id, record)
    try:
        shown = path.relative_to(REPO_ROOT).as_posix()
    except ValueError:
        shown = path.as_posix()
    shape_id = str(data.get("archetype") or "")
    shape = model.archetypes.get(shape_id) if shape_id else None
    if shape_id and shape is None:
        raise ApiError("%s is on shape %s, which the model does not have" % (product_id, shape_id), 409)
    return {
        "id": product_id,
        "path": shown,
        "values": {k: v for k, v in data.items() if k not in _ASSEMBLY_KEYS},
        "archetype": shape_id,
        "shape": _shape_payload(shape) if shape else None,
        "choose": {str(k): str(v) for k, v in (data.get("choose") or {}).items()},
        "without": [str(x) for x in (data.get("without") or [])],
        "ids": {str(k): str(v) for k, v in (data.get("ids") or {}).items()},
        "modules": _module_items(data.get("modules")),
        "compose": dict(data.get("compose") or {}),
        "parameters": dict(data.get("parameters") or {}),
        "overrides": dict(data.get("overrides") or {}),
        "exclude": [str(x) for x in (data.get("exclude") or [])],
        "extra": data.get("extra") or None,
        "note": _leading_comment(path),
        "generated": _generated_by(model, product_id),
    }


def api_assemble_create(_query, body) -> dict:
    """Write the assembled project: one product file whose `compose` block
    names the parts, or -- when asked to keep the choice as a shape -- the
    shape in 20_ARCHETYPES and the product on it. Reloads and validates;
    nothing stays written if the model will not load."""
    instance_id, record = _assembly(body)
    save_shape = body.get("saveShape") or None
    if save_shape and record.get("archetype"):
        raise ApiError("%s is on shape %s already; there is no second shape to keep" % (instance_id, record["archetype"]), 422)
    # `replace` names the product the panel opened: saving over it is
    # allowed, and only for a product with a file of its own, written as an
    # assembly. Anything else is refused by name.
    replacing = str(body.get("replace") or "") == instance_id
    with _LOCK:
        model, _views = _load_all()
        existing = model.find(instance_id)
        if existing is not None and not replacing:
            raise ApiError("%s already exists" % instance_id, 409)
        product_path = _entity_path("products", instance_id)
        before: List[str] = []
        header: List[str] = []
        if replacing:
            if existing is None:
                raise ApiError("%s is not in the model, so there is nothing to save over" % instance_id, 409)
            current_path, _data = _assembled_file(instance_id, existing[1])
            if current_path.resolve() != product_path.resolve():
                raise ApiError(
                    "%s lives in %s; the panel rewrites only a product's own file"
                    % (instance_id, current_path.as_posix()), 409)
            header = _leading_comment(current_path)
            before = _generated_by(model, instance_id)
        shape, expansion = _expand_assembly(model, instance_id, record)
        for type_name, records in expansion.entities.items():
            pk = ENTITY_TYPES[type_name].pk
            for produced_record in records:
                entity_id = str(produced_record.get(pk) or "")
                clash = model.find(entity_id)
                if clash is not None and not (replacing and clash[1].get("archetype_instance") == instance_id):
                    raise ApiError(
                        "%s already exists; change the slug, or drop the chunk that makes it" % entity_id, 409
                    )

        written: List[Path] = []
        product_path.parent.mkdir(parents=True, exist_ok=True)
        if save_shape:
            shape_id = str(save_shape.get("id") or "").strip()
            if not SAFE_ID.match(shape_id):
                raise ApiError("a shape id must be an identifier: letters, digits, . _ -", 422)
            _held_without_a_library(_archetype_path(shape_id))
            shape_path = _held(_archetype_path(shape_id), own_root(REPO_ROOT).path)
            if shape_path.exists() or shape_id in model.archetypes:
                raise ApiError("shape %s already exists" % shape_id, 409)
            compose = record["compose"]
            try:
                shape_text = archetype_text_from_parts(
                    REPO_ROOT,
                    archetype_id=shape_id,
                    title=str(save_shape.get("title") or shape_id),
                    description=str(save_shape.get("description") or
                                    "Kept from the assembly of %s: the parts and the landing zone it was built on."
                                    % instance_id),
                    parameters=[p.name for p in shape.parameters if p.name in {v["name"] for v in VOCABULARY}],
                    modules=compose.get("modules") or [],
                    blocks=[dict(b) for b in shape.blocks],
                    patterns=list(compose.get("patterns") or []),
                    provider=str(compose.get("provider") or "") or None,
                    bind=dict(compose.get("bind") or {}),
                )
            except (ComposeError, ModuleError, LibraryError) as exc:
                raise ApiError(str(exc), 422)
            # An estate's own library starts empty, with no 20_ARCHETYPES,
            # and the first shape kept answered 500. The path is held above.
            shape_path.parent.mkdir(parents=True, exist_ok=True)
            shape_path.write_text(shape_text, encoding="utf-8")
            written.append(shape_path)
            # The product sits on the shape it just made: the same answers,
            # and whatever the shape does not carry stays on the instance.
            lines = ["# Created in the app: assembled from parts, and kept as shape %s." % shape_id]
            data: Dict[str, Any] = {"product_id": instance_id}
            data.update({k: v for k, v in record.items() if k not in _ASSEMBLY_KEYS})
            data["archetype"] = shape_id
            data["parameters"] = record.get("parameters") or {}
            for key in ("overrides", "exclude", "extra"):
                if record.get(key):
                    data[key] = record[key]
            product_text = "\n".join(lines) + "\n\n" + "\n".join(dump_yaml(data)) + "\n"
        else:
            product_text = _product_text(model, instance_id, record, header)
        previous = product_path.read_text(encoding="utf-8") if replacing and product_path.exists() else None
        if previous is not None and not save_shape:
            # What a person wrote beside the data stays beside it.
            product_text = keep_comments(product_text, previous)
        product_path.write_text(product_text, encoding="utf-8")
        written.append(product_path)

        try:
            model, views = _load_all()
        except (ModelError, ArchetypeError) as exc:
            for path in written:
                if path == product_path and previous is not None:
                    path.write_text(previous, encoding="utf-8")
                else:
                    path.unlink(missing_ok=True)
            raise ApiError(
                "the assembly did not load, nothing %s: %s" % ("changed" if replacing else "written", exc), 409)
        report = _report(model, views)
        created = [
            r[ENTITY_TYPES[t].pk]
            for t in ENTITY_TYPES
            for r in model.all_of(t)
            if r.get("archetype_instance") == instance_id
        ]
        removed = sorted(set(before) - set(created))
    return {
        "created": instance_id,
        "replaced": replacing,
        "removed": removed,
        "path": str(product_path.relative_to(REPO_ROOT)).replace("\\", "/"),
        "shape": str(save_shape.get("id")) if save_shape else None,
        "generated": sorted(created),
        "errors": [f.format() for f in report.errors],
        "warnings": len(report.warnings),
    }


def api_svg(query) -> str:
    """The view as the sheet the PNG button exports, drawn in Python rather
    than by the browser (`terrane.draw`). The same query as `/api/graph`, plus
    `plain=1` for the drawing without its title block and legend,
    `labels=on|off` to force the connection labels, `sheet=WxH` for the
    sheet the layout fits (a tile map wraps to its width and is as tall as
    it needs to be), and `fonts=embed` to carry Geist inside the file
    rather than name it from `web/fonts/`. The tile maps, the packed maps
    and the layered diagrams are drawn; a view the app lays out organically
    is refused with the reason rather than drawn differently, and a view
    the app would hand to ELK is drawn on the dagre path the app itself
    falls back to, which the sheet's `data-layout` says."""
    payload = api_graph(query, None)
    try:
        drawing_mode(payload)
    except Undrawable as exc:
        raise ApiError(str(exc), 409)
    sheet = (query.get("sheet") or ["1240x871.4375"])[0]
    try:
        width, height = (float(v) for v in sheet.lower().split("x"))
    except ValueError:
        raise ApiError("sheet must be WxH, like 1240x871", 400)
    labels_asked = (query.get("labels") or [""])[0]
    labels = True if labels_asked == "on" else False if labels_asked == "off" else None
    embed = (query.get("fonts") or [""])[0] == "embed"

    def font_loader(name: str):
        target = WEB_DIR / "fonts" / name
        return target.read_bytes() if target.is_file() else None

    try:
        return render_svg(
            payload, sheet_width=width, sheet_height=height, icon_loader=_icon_map().read,
            font_loader=font_loader if embed else None, font_url_prefix="" if embed else "/fonts/",
            sheet=(query.get("plain") or [""])[0] != "1", labels=labels,
            model_name=str(_load_all()[0].config.get("name") or "Architecture Model"),
        )
    except Undrawable as exc:
        # A ribbon is only known once it is laid out.
        raise ApiError(str(exc), 409)


# ---------------------------------------------------------------------------
# The canvas: a diagram drawn by placing things, saved as it is drawn.
# ---------------------------------------------------------------------------

#: The record kinds a library part can be placed as. A part for anything else
#: (an org unit, a control) is not a box on an architecture diagram.
_CANVAS_KINDS = ("systems", "tech_services")

#: The view whose accounts and zones the picker offers as boundaries of their
#: own: an account placed is that view kept to the account.
_NETWORK_VIEW = "network-topology"

_CANVAS_CACHE: Dict[str, Any] = {"model": None, "views": None, "placeable": None}


def _canvas_network(views) -> Optional[Any]:
    """The view an account or a zone is placed from: Network Topology where
    the estate draws it, else the first view boxed by cloud account."""
    by_id = {v.view_id: v for v in views}
    found = by_id.get(_NETWORK_VIEW)
    if found is not None and "cloud_account" in found.group_by:
        return found
    for view in views:
        if "cloud_account" in view.group_by and not view.parameters and not view.places:
            return view
    return None


def _fold_of(view, graph) -> dict:
    """What a placed view can leave out, one checkbox each: its accounts where
    it is boxed by account, else the values of its outermost boundary."""
    field = "cloud_account" if "cloud_account" in view.group_by else view.group_by[0]
    seen: Dict[str, dict] = {}
    for node in graph.nodes:
        value = str(node.record.get(field) or "")
        if field == "cloud_account":
            provider = str(node.record.get("cloud_provider") or "")
            label = " · ".join(p for p in (provider, value) if p) or "None"
        else:
            label = value or "None"
        entry = seen.setdefault(value, {"value": value, "label": label, "count": 0})
        entry["count"] += 1
    values = sorted(seen.values(), key=lambda e: (e["value"] == "", -e["count"], e["label"].lower()))
    return {"field": field, "words": _canvas_field_word(field), "values": values}


def _canvas_field_word(field: str) -> str:
    return {"cloud_account": "accounts", "cloud_provider": "clouds", "region": "regions",
            "availability_zone": "zones", "network_zone": "network zones",
            "company_domain": "domains"}.get(field, field.replace("_", " ") + "s")


def _canvas_views(model, views) -> List[dict]:
    """Every view that can be placed as a boundary: one that boxes what it
    draws, about the whole estate, and not itself a drawing of placed views.
    Resolved once per model, since the picker shows how much each holds."""
    # Held by the objects, not their ids: a model loaded again can be given
    # the address of the one it replaced.
    if _CANVAS_CACHE["model"] is model and _CANVAS_CACHE["views"] is views:
        return _CANVAS_CACHE["placeable"]
    out = []
    for view in views:
        if not view.group_by or view.parameters or view.places or view.kind == "report":
            continue
        if "type" in view.group_by:
            continue
        try:
            graph = resolve(model, view)
        except ViewError:
            continue
        # A boundary is a box around systems or what they run on. The shelf
        # offered every boxed view, so the capability maps, the process
        # landscape and Value Streams (sixty stages) were on it as things to
        # drop on a system diagram, and a roadmap's bars with them.
        # A diagram that places one of those already keeps it, and the
        # canvas still has its title and what it folds: it is only not offered.
        offered = view.kind != "timeline" and any(n.entity_type in _CANVAS_KINDS for n in graph.nodes)
        fold = _fold_of(view, graph)
        out.append({
            "offered": offered,
            "id": view.view_id, "title": view.title, "category": view.category, "section": view.section,
            "kind": view.kind, "nodes": len(graph.nodes), "groupBy": list(view.group_by), "fold": fold,
            "types": sorted({n.entity_type for n in graph.nodes}),
        })
    _CANVAS_CACHE.update({"model": model, "views": views, "placeable": out})
    return out


#: Add's shelves for the library's kinds (V18), in the order it lists them.
_SHELVES = ("parts", "business", "cloud")


def _shelf_of(component) -> str:
    """Which of Add's shelves a kind is on: one for systems in the
    Application category is a part of an application we build, any other
    for systems a business system an organization runs, and one for
    technology services what the systems run on."""
    if component.applies_to == "systems":
        return "parts" if component.category == "Application" else "business"
    return "cloud"


def _shelved(parts: List[dict], at: Dict[str, int]) -> List[dict]:
    """The kinds in the order Add lists them: shelf by shelf, each shelf's
    headings where the library first names them, and a heading's kinds in
    the library's order. A heading is placed by the category most of its
    kinds are in: the one assistant under Work and collaboration is
    written with the AI kinds, whose file is read first, and put that
    heading ahead of Finance."""
    members: Dict[Tuple[str, str], List[dict]] = {}
    for part in parts:
        members.setdefault((part["shelf"], part["group"]), []).append(part)
    rank: Dict[Tuple[str, str], int] = {}
    for key, kinds in members.items():
        counted = Counter(k["category"] for k in kinds)
        first = {c: min(at[k["id"]] for k in kinds if k["category"] == c) for c in counted}
        most = max(counted, key=lambda c: (counted[c], -first[c]))
        rank[key] = first[most]
    return sorted(parts, key=lambda p: (_SHELVES.index(p["shelf"]), rank[(p["shelf"], p["group"])], at[p["id"]]))


def _kits_holding(kits: List[dict]) -> Dict[str, List[dict]]:
    """For each kind, the kits that make a system of it and the part of
    each that does: the background worker is the event-driven service's
    async worker, which Add says beside the kind."""
    out: Dict[str, List[dict]] = {}
    for kit in kits:
        for system in kit["systems"]:
            if not system.get("type"):
                continue
            entry = {"id": kit["id"], "name": kit["name"], "as": system["part"]}
            held = out.setdefault(system["type"], [])
            if entry not in held:
                held.append(entry)
    return out


def _canvas_estate_records(model) -> Dict[str, List[dict]]:
    """The estate's data, actors and teams as Add's shelves list them (V19),
    each in the order it is listed and with what a line on the diagram
    would join it to: the systems that write and read a data asset and the
    one that keeps its master, the systems an actor uses, and what a team
    owns. Placed, each is pinned, and the diagram draws those lines."""
    names = {str(r["system_id"]): str(r.get("name") or r["system_id"]) for r in model.all_of("systems")}
    writes: Dict[str, List[str]] = {}
    reads: Dict[str, List[str]] = {}
    for row in model.relation_rows("system_reads_writes"):
        asset, system = str(row.get("data_asset_id") or ""), str(row.get("system_id") or "")
        said = writes if "write" in str(row.get("operation") or "").lower() else reads
        said.setdefault(asset, []).append(names.get(system, system))
    # Most sensitive first, as the schema lists them least sensitive first.
    field = next((f for f in ENTITY_TYPES["data_assets"].fields if f.name == "classification"), None)
    ranked = list(reversed(field.enum)) if field is not None and field.enum else []

    def rank(value: str) -> int:
        return ranked.index(value) if value in ranked else len(ranked) + (0 if value else 1)

    data = [{
        "id": str(r["data_asset_id"]), "name": str(r.get("name") or r["data_asset_id"]),
        "classification": str(r.get("classification") or ""), "domain": str(r.get("company_domain") or ""),
        "description": str(r.get("description") or ""),
        "master": names.get(str(r.get("source_of_truth") or ""), str(r.get("source_of_truth") or "")),
        "writers": sorted(set(writes.get(str(r["data_asset_id"]), [])), key=str.lower),
        "readers": len(set(reads.get(str(r["data_asset_id"]), [])) - set(writes.get(str(r["data_asset_id"]), []))),
    } for r in model.all_of("data_assets")]
    data.sort(key=lambda d: (rank(d["classification"]), d["name"].lower()))

    uses: Dict[str, List[str]] = {}
    for row in model.relation_rows("actor_uses_system"):
        uses.setdefault(str(row.get("actor_id") or ""), []).append(
            names.get(str(row.get("system_id") or ""), str(row.get("system_id") or "")))
    actors = [{
        "id": str(r["actor_id"]), "name": str(r.get("name") or r["actor_id"]),
        "kind": str(r.get("actor_kind") or ""), "description": str(r.get("description") or ""),
        # Outside the company first: the cardholder before the agent.
        "internal": str(r.get("internal") or "").strip().lower() in ("yes", "true", "1"),
        "uses": sorted(set(uses.get(str(r["actor_id"]), [])), key=str.lower),
    } for r in model.all_of("actors")]
    actors.sort(key=lambda a: (a["internal"], a["name"].lower()))

    owned: Dict[str, Counter] = {}
    for type_name, entity_type in ENTITY_TYPES.items():
        for r in model.all_of(type_name):
            owner = str(r.get("owner_org_id") or "")
            if owner:
                owned.setdefault(owner, Counter())[entity_type.label] += 1
    units = {str(r["org_unit_id"]): str(r.get("name") or r["org_unit_id"]) for r in model.all_of("org_units")}
    teams = [{
        "id": str(r["org_unit_id"]), "name": str(r.get("name") or r["org_unit_id"]),
        "parent": units.get(str(r.get("parent_org_unit_id") or ""), ""), "description": str(r.get("description") or ""),
        "owns": sorted(owned.get(str(r["org_unit_id"]), Counter()).items(), key=lambda kv: (-kv[1], kv[0])),
    } for r in model.all_of("org_units")]
    # The units at the top first, then each unit's under it.
    teams.sort(key=lambda t: (bool(t["parent"]), t["parent"].lower(), t["name"].lower()))
    return {"data": data, "actors": actors, "teams": teams}


def _block_order(block) -> List[str]:
    """A block's components in the order its lines run, the one no line
    runs into first: a public web tier is DNS, the CDN, the firewall and
    the load balancer, the order a request meets them. Those no line
    orders keep the block's own order."""
    provided = [p.component for p in block.provides]
    into = {c: 0 for c in provided}
    after: Dict[str, List[str]] = {c: [] for c in provided}
    for source, target in block.relations:
        if source in after and target in into:
            after[source].append(target)
            into[target] += 1
    out: List[str] = []
    ready = [c for c in provided if not into[c]]
    while ready:
        here = ready.pop(0)
        out.append(here)
        for target in after[here]:
            into[target] -= 1
            if not into[target]:
                ready.append(target)
        ready.sort(key=provided.index)
    return out + [c for c in provided if c not in out]


def _canvas_blocks(components, blocks) -> List[dict]:
    """The library's blocks as Add lists them: each with the cloud services
    it makes, in the order their lines run, and the lines."""
    out = []
    for block in blocks.values():
        order = _block_order(block)
        out.append({
            "id": block.building_block_id, "name": block.name, "category": block.category,
            "description": block.description,
            "services": [{"type": c, "name": components[c].name} for c in order],
            "lines": [[components[a].name, components[b].name] for a, b in block.relations],
        })
    return out


#: The headings Add lists products under, by what the library calls the
#: place a product runs: the three clouds, and everything else a vendor's.
_PRODUCT_SETS = {"AWS": "AWS", "Azure": "Azure", "GCP": "Google Cloud"}

#: What a product's name loses on its tile, where its mark says whose it is.
_PRODUCT_PREFIX = re.compile(r"^(Amazon|AWS|Azure|Microsoft|Google Cloud|Google)\s+")

#: A name longer than this is a sentence about several products, not one.
_PRODUCT_NAME_MOST = 34


def _canvas_products(parts: List[dict]) -> List[dict]:
    """The products Add offers to sketch with: every product the library
    names that has a shipped mark, once per cloud, under its cloud and the
    category of the kind it is. Drawn as a shape of the diagram's own with
    that mark, and nothing is written to the model until one is promoted,
    which makes a record of `kind`."""
    icons = _icon_map()
    out, seen = [], set()
    for part in parts:
        if part.get("type") != "tech_services":
            continue
        for cloud, names in (part.get("products") or {}).items():
            for name in names:
                name = str(name)
                if len(name) > _PRODUCT_NAME_MOST or (cloud, name) in seen:
                    continue
                served = icons.for_node("tech_services", {"cloud_provider": cloud, "product": name})
                if not served:
                    continue
                seen.add((cloud, name))
                out.append({
                    "id": "%s/%s" % (cloud, name), "name": name,
                    "short": _PRODUCT_PREFIX.sub("", name) or name,
                    "cloud": cloud, "set": _PRODUCT_SETS.get(cloud, "Other vendors"),
                    "category": part.get("category") or "", "kind": part["id"],
                    "icon": served[len("icons/"):-len(".svg")],
                })
    # And every mark shipped that no product of the library names, by its
    # file's own name: Athena, IAM, a VPC endpoint. Sketched with like any
    # other; there is no kind to make a record of, so none is offered.
    used = {x["icon"] for x in out}
    for mark in icons.listing():
        name = mark["icon"]
        folder, slug = name.split("/", 1)
        if name in used or slug.startswith(("group-", "cat-")):
            continue
        said = mark.get("title") or " ".join(w.upper() if len(w) <= 3 else w.capitalize() for w in slug.split("-"))
        said = said if len(said) <= _PRODUCT_NAME_MOST else said[:_PRODUCT_NAME_MOST - 1].rstrip() + "\u2026"
        out.append({"id": "mark/" + name, "name": said, "short": _PRODUCT_PREFIX.sub("", said) or said, "cloud": "",
                    "set": mark["set"] if mark["set"] != "Vendors" else "Other vendors",
                    "category": "Tech logos" if folder == "brands" else "More marks", "kind": "", "icon": name})
    order = list(_PRODUCT_SETS.values()) + ["Other vendors"]
    out.sort(key=lambda x: (order.index(x["set"]), x["kind"] == "", x["category"], x["name"].lower()))
    return out


def api_canvas_parts(_query, _body) -> dict:
    """What the canvas's picker offers: the library's parts, each placed as a
    new record, and what the estate already has: views placed as boundaries,
    an account or a network zone as Network Topology kept to it, a system
    placed as it is. The parts come shelf by shelf, each with the heading
    it is listed under (V18)."""
    model, views = _load_all()
    components = load_components(REPO_ROOT)
    # A kit beside the part of the same name: "AI assistant" placed was one
    # box, and an assistant built is six systems with their lines.
    try:
        kits = _canvas_kits(load_modules(REPO_ROOT))
    except ModuleError:
        kits = []
    held = _kits_holding(kits)
    try:
        blocks = _canvas_blocks(components, load_blocks(REPO_ROOT, components))
    except LibraryError:
        blocks = []
    at = {cid: i for i, cid in enumerate(components)}
    parts = []
    for component in components.values():
        if component.applies_to not in _CANVAS_KINDS or component.replaced:
            continue
        parts.append({
            "id": component.component_type_id, "name": component.name, "category": component.category,
            "type": component.applies_to, "typeLabel": ENTITY_TYPES[component.applies_to].label,
            "description": component.description,
            # The shelf it is on and the heading it is listed under there:
            # its group, or its category where it has none.
            "shelf": _shelf_of(component), "group": component.group or component.category,
            "aliases": list(component.aliases),
            "kits": held.get(component.component_type_id, []),
            # What each provider calls it, the choices it offers first-usual,
            # for the picker to find "EC2" by and a part dropped into an
            # account of that cloud to be named for.
            "products": {provider: offered(answer) for provider, answer in sorted(component.providers.items())
                         if offered(answer)},
            # And each answer whole, so a product's former name finds it.
            "providers": dict(sorted(component.providers.items())),
        })
    parts = _shelved(parts, at)
    placeable = _canvas_views(model, views)
    network = _canvas_network(views)
    accounts: List[dict] = []
    zones: List[dict] = []
    if network is not None:
        listed = [v for v in placeable if v["id"] == network.view_id]
        if listed and listed[0]["fold"]["field"] == "cloud_account":
            accounts = [dict(v) for v in listed[0]["fold"]["values"] if v["value"]]
        counted: Dict[str, int] = {}
        try:
            for node in resolve(model, network).nodes:
                zone = str(node.record.get("network_zone") or "")
                if zone:
                    counted[zone] = counted.get(zone, 0) + 1
        except ViewError:
            pass
        zones = [{"value": z, "count": n} for z, n in sorted(counted.items(), key=lambda kv: (-kv[1], kv[0]))]
    systems = [
        {"id": str(r["system_id"]), "name": str(r.get("name") or r["system_id"]),
         "domain": str(r.get("company_domain") or ""), "status": str(r.get("status") or ""),
         "description": str(r.get("description") or "")}
        for r in sorted(model.all_of("systems"), key=lambda r: str(r.get("name") or "").lower())
    ]
    # The looks every diagram offers by name, kept in model.yaml.
    try:
        styles = list(estate_styles(model.config))
    except AnnotationError:
        styles = []
    estate = _canvas_estate_records(model)
    return {
        "parts": parts,
        "blocks": blocks,
        "data": estate["data"],
        "actors": estate["actors"],
        "teams": estate["teams"],
        "styles": styles,
        "views": placeable,
        "network": network.view_id if network is not None else None,
        "networkTitle": network.title if network is not None else None,
        "accounts": accounts,
        "zones": zones,
        "systems": systems,
        "kits": kits,
        "products": _canvas_products(parts),
        # The words each mark is found by, for the names in a text: "postgres"
        # and "blob" are nobody's title.
        "marks": {"providers": _icon_map().providers, "vendors": _icon_map().vendors},
        "counts": {"systems": len(systems), "views": sum(1 for v in placeable if v["offered"]), "parts": len(parts), "kits": len(kits),
                   "blocks": len(blocks), "data": len(estate["data"]), "actors": len(estate["actors"]),
                   "teams": len(estate["teams"])},
        "categories": [c for c in VIEW_CATEGORIES if c != "Other"],
        "statuses": list(VIEW_STATUSES),
    }


#: What model.yaml says over the estate's saved styles, written with them.
_STYLES_NOTE = ("# Looks every diagram on the canvas offers by name (V16's saved styles),\n"
                "# saved from a shape's Style tab for every diagram; a diagram's own are in\n"
                "# its file.\n")


def api_canvas_styles(_query, body) -> dict:
    """The estate's saved styles, all of them, written over what model.yaml
    had: checked first, and the rest of the file left as it was, comments
    and all, since the file is the estate's and mostly a person's."""
    styles = (body or {}).get("styles")
    try:
        kept = list(estate_styles({"saved_styles": styles}))
    except AnnotationError as error:
        raise ApiError(str(error), 422)
    with _LOCK:
        path = _held(REPO_ROOT / "10_MODEL" / "model.yaml")
        _write_text(path, _with_styles(path.read_text(encoding="utf-8"), kept))
    return {"styles": kept}


def _with_styles(text: str, styles: List[dict]) -> str:
    """model.yaml with its `saved_styles` block, note and all, put in the
    place of the old one, or at its end, or taken out when there are none."""
    lines = text.splitlines(keepends=True)
    note = _STYLES_NOTE.splitlines(keepends=True)
    block = (_STYLES_NOTE + yaml_text({"saved_styles": styles})).splitlines(keepends=True) if styles else []
    start = next((i for i, line in enumerate(lines) if re.match(r"saved_styles\s*:", line)), None)
    if start is None:
        if not block:
            return text
        body = text if text.endswith("\n") else text + "\n"
        return body + "\n" + "".join(block)
    end = start + 1
    while end < len(lines) and (lines[end][:1] in (" ", "\t", "-") or not lines[end].strip()):
        end += 1
    while end > start + 1 and not lines[end - 1].strip():
        end -= 1
    head = start - len(note) if lines[max(0, start - len(note)):start] == note else start
    if not block and head > 0 and not lines[head - 1].strip() and (end == len(lines) or not lines[end].strip()):
        head -= 1
    return "".join(lines[:head] + block + lines[end:])


#: A new diagram's file, in the order a person would write it.
_CANVAS_ORDER = ("view_id", "title", "page", "description", "category", "section", "status", "drawing", "from_text", "rev", "kind", "look",
                 "saved_styles", "layers", "groups",
                 "places",
                 "layout",
                 "node_label", "group_by", "scope", "edges", "style", "limits")


def _canvas_ordered(data: dict) -> dict:
    out = {k: data[k] for k in _CANVAS_ORDER if k in data and data[k] not in (None, "", [], {})}
    for key, value in data.items():
        if key not in out and key not in ("annotations", "positions", "pages") and value not in (None, "", [], {}):
            out[key] = value
    # What the diagram draws of its own, and then positions, after anything
    # the file had of its own: the longest parts, and the ones a reader of
    # the file looks at least. Positions in key order, so the lines of one
    # boundary sit together and a save moves none; the drawing's own in the
    # order it is drawn, under to over.
    if data.get("annotations"):
        out["annotations"] = data["annotations"]
    if data.get("positions"):
        out["positions"] = {k: data["positions"][k] for k in sorted(data["positions"])}
    # Its pages after the first, last of all, each as the first is written.
    if data.get("pages"):
        out["pages"] = [_page_ordered(page) for page in data["pages"]]
    return out


def _page_ordered(page: dict) -> dict:
    """A page after a diagram's first, written as the first is: its key
    and name, what it places, then what it draws, then where things sit."""
    out = {k: page[k] for k in ("key", "name", "places", "scope", "groups", "locked")
           if k in page and page[k] not in (None, "", [], {})}
    if page.get("annotations"):
        out["annotations"] = page["annotations"]
    if page.get("positions"):
        out["positions"] = {k: page["positions"][k] for k in sorted(page["positions"])}
    return out


def _canvas_id(title: str, views) -> str:
    """A new diagram's id from its title, unused by any view here or shipped."""
    from terrane.blocks import slug as block_slug

    base = block_slug(title or "") or "diagram"
    taken = {v.view_id for v in views}
    candidate, n = base, 2
    while candidate in taken or (REPO_ROOT / "30_VIEWS" / (candidate + VIEW_SUFFIX)).exists():
        candidate, n = "%s-%d" % (base, n), n + 1
    return candidate


def _diagram_file(path: Path) -> dict:
    """What a diagram's file holds. One that will not read is refused, not
    skipped: saving over it without its text and revision loses both. An empty
    one is such a file, and may be one being written this moment, so it is read
    once more first."""
    for last in (False, True):
        try:
            data = read_data_file(path)
        except Exception:
            data = None
        if isinstance(data, dict):
            return data
        if not last:
            time.sleep(0.1)
    raise ApiError("the diagram's file could not be read, so nothing was saved", 409)


#: The drafts whose text the headless page has drawn and saved, which the
#: assistant's tool has still to read and raise the revision of: the revision
#: then, and when. Here and not in the file: it is over in a moment, and the
#: page was this server's.
_LANDED: Dict[str, Tuple[int, float]] = {}


def _text_on(data: dict) -> dict:
    """The text a diagram is drawn from, and nothing where a file edited by
    hand holds something else there."""
    kept = data.get("from_text")
    return kept if isinstance(kept, dict) else {}


def _being_drawn(view_id: str, path: Path, on_file: dict) -> bool:
    """Whether the assistant is drawing this draft now: from the mark its tool
    writes before a draw to the revision it raises after. A person's save in
    between was lost under the drawing, or put the old shapes back over it.
    A mark older than any draw is one a killed server left, and holds nobody."""
    if _text_on(on_file).get("waiting"):
        return abs(time.time() - path.stat().st_mtime) < draw_text.LONGEST
    rev, when = _LANDED.get(view_id, (-1, 0.0))
    return rev == (on_file.get("rev") or 0) and time.monotonic() - when < draw_text.LONGEST


def _the_text_asked_for(data: dict, on_file: dict) -> bool:
    """Whether a save carries the very text the file waits to have drawn: the
    headless page's. A person's carries none, or one of their own."""
    waits, brought = _text_on(on_file), _text_on(data)
    if not waits.get("waiting"):
        return False
    return str(brought.get("text") or "").split() == str(waits.get("text") or "").split()


def _keep_what_the_file_has(on_file: dict, data: dict, drops_text: bool) -> None:
    """A person's save carries what the canvas holds, which is neither the
    text a diagram was drawn from nor the revision an assistant's write
    raised: left out of the body they would be dropped from the file, and
    the next read of the diagram would lose the text. So the file's revision
    always stands, and its text stands unless the body says `from_text: null`.
    Where the body brings a text of its own without the hashes of what was
    drawn, the file's stand only while the boxes are the same ones, and not
    for a text the file was still waiting to have drawn: a redraw may give the
    new boxes the old keys, and every one would read as changed by hand."""
    if on_file.get("rev"):
        data["rev"] = on_file["rev"]
    kept = on_file.get("from_text")
    if drops_text or not isinstance(kept, dict):
        return
    if "from_text" not in data:
        data["from_text"] = kept
    elif (isinstance(data["from_text"], dict) and "drawn" not in data["from_text"] and kept.get("drawn")
          and not kept.get("pending")):
        if data["from_text"].get("keys") == kept.get("keys"):
            data["from_text"] = dict(data["from_text"], drawn=kept["drawn"])


def api_canvas_rev(query, _body) -> dict:
    """The revision of a draft of this server's, for an open canvas to
    ask whether an assistant has changed the file since it was read, and
    whether one is drawing it now, which is when its own saves are held."""
    view_id = str((query.get("id") or [""])[0])
    path = _draft_file(view_id)
    if path is None:
        raise ApiError("unknown draft %r" % view_id, 404)
    # Asked every two seconds: a file broken by hand is no draft to follow, not
    # an error at each look. Read once more first, since a page told there is no
    # draft stops asking, and the assistant may be writing it this moment.
    try:
        data = read_data_file(path)
    except (OSError, ValueError):
        time.sleep(0.1)
        try:
            data = read_data_file(path)
        except (OSError, ValueError) as exc:
            raise ApiError("the draft %r does not read: %s" % (view_id, exc), 404)
    if not isinstance(data, dict):
        data = {}
    rev = data.get("rev")
    try:
        drawing = _being_drawn(view_id, path, data)
    except OSError:             # gone since it was read
        drawing = False
    return {"id": view_id, "rev": rev if isinstance(rev, int) and not isinstance(rev, bool) else 0,
            "drawing": drawing}


def api_canvas_save(_query, body) -> dict:
    """Write the diagram on the canvas: a new file the first time something
    is placed on it, and after that the same file rewritten by value, so a
    comment someone added to it by hand stays. Refused, and nothing kept,
    when it places a view that is not here."""
    data = body.get("data")
    view_id = str(body.get("id") or "").strip()
    if not isinstance(data, dict):
        raise ApiError("a diagram is a mapping of fields", 422)
    # `from_text: null` is a person saying the diagram is no longer drawn
    # from text; read before None is dropped below, and only where the
    # body names it at all.
    drops_text = "from_text" in data and data["from_text"] is None
    data = {k: v for k, v in data.items() if v not in (None,)}
    if not data.get("scope"):
        data.pop("scope", None)
    data.pop("rev", None)       # the file's own stands: only an assistant's write raises it
    with _LOCK:
        model, views = _load_all()
        created = not view_id
        # A draft is saved where it is, outside the estate: drawing on one is
        # not yet a decision to keep it.
        draft = None if created or _existing_view_file(view_id) is not None else _draft_file(view_id)
        if READ_ONLY and draft is None:
            raise ApiError(_READ_ONLY_SAYS, 403)
        file = None if created else draft or _existing_view_file(view_id)
        landed, old_mark = False, None      # `landed`: this is the assistant's page, saving what it drew
        if file is not None:
            on_file = _diagram_file(file)
            if draft is not None:
                rev, loaded = on_file.get("rev") or 0, body.get("rev")
                drawing = _being_drawn(view_id, draft, on_file)
                asked_for = _the_text_asked_for(data, on_file)
                # Only while a draw is going: the text of one that was killed
                # is drawn by the person, who was then held for a minute.
                landed = drawing and asked_for
                drawing = drawing and not asked_for
                # Being drawn, or written since the page loaded it: nothing is
                # written and the person is asked. Answered at once: the page's
                # own save comes in beside this one. A body that says no
                # revision is held only while the draft is being drawn.
                if drawing or isinstance(loaded, int) and rev > loaded:
                    return {"held": True, "rev": rev, "drawing": drawing}
                if _text_on(on_file).get("waiting") and not asked_for:
                    stat = draft.stat()
                    old_mark = (stat.st_atime_ns, stat.st_mtime_ns)
            _keep_what_the_file_has(on_file, data, drops_text)
        if created:
            view_id = _canvas_id(str(data.get("title") or ""), views)
        data["view_id"] = view_id
        try:
            view = parse_view(data)
        except ViewError as exc:
            raise ApiError(str(exc), 422)
        by_id = {(v.own or v).view_id: (v.own or v) for v in views}
        # Each page places views of its own, and each is checked.
        wrong = [w for v in (view,) + tuple(view.pages) for w in places_module.problems(v, by_id)]
        if wrong:
            raise ApiError("this diagram %s" % "; ".join(wrong), 422)
        if draft is not None:
            # Before the mark goes, so nobody finds the draft with neither.
            if landed:
                _LANDED[view_id] = (data.get("rev") or 0, time.monotonic())
            write_whole(draft, yaml_text(_canvas_ordered(data)).encode("utf-8"))
            if old_mark is not None and _text_on(data).get("waiting"):
                # The mark of a draw that was killed stays, for the assistant
                # to be told of, and must not look new for this save.
                os.utime(draft, ns=old_mark)
            return {"id": view_id, "path": "a draft, not in the estate yet", "created": False, "draft": True,
                    "data": data, "errors": []}
        path = (None if created else _existing_view_file(view_id)) or _view_path(view_id)
        _not_moved(body, path)
        if not path.exists():
            if not created:
                _shipped_only(view_id)
                if TEAM is None:
                    raise ApiError("unknown view %r" % view_id, 404)
                # Removed by someone else, and Keep mine pressed on that word:
                # the empty mark says the person knows there is no file.
                created = True
            old = None
            # An estate just started has no 30_VIEWS yet, and its first
            # diagram answered 500. Made after the path is held, so a folder
            # is never made outside the estate.
            path.parent.mkdir(parents=True, exist_ok=True)
            _write_text(path, yaml_text(_canvas_ordered(data)))
        else:
            old = path.read_text(encoding="utf-8-sig")
            _write_text(path, records_module.rewrite(old, _canvas_ordered(data)))
        try:
            model, views = _load_all()
        except (ModelError, ArchetypeError, ViewError, ModelFileError) as exc:
            if old is None:
                path.unlink()
            else:
                _write_text(path, old)
            raise ApiError("saving that would break the model: %s" % exc, 409)
        report = _report(model, views)
        marked = _marked(path)
    return {
        **marked,
        "id": view_id,
        "path": path.relative_to(REPO_ROOT).as_posix(),
        "created": created,
        "data": data,
        "errors": [f.format() for f in report.errors if view_id in f.message],
    }


def api_canvas_keep(_query, body) -> dict:
    """Keep a draft diagram in the estate: written as a diagram of the
    estate's own, under an id from its title, and the draft taken away, so
    there is one of it. This is the one way a draft becomes the estate's,
    and it is a person's, pressed on the canvas. Not while its text is still
    to be drawn: the view would have the new text and the old shapes, or no
    shapes, which does not validate."""
    view_id = str(body.get("id") or "").strip()
    draft = _draft_file(view_id)
    if draft is None:
        raise ApiError("there is no draft %r to keep" % view_id, 404)
    before = _bytes_of(draft)
    data = _diagram_file(draft)
    if _being_drawn(view_id, draft, data):
        raise ApiError("The assistant is drawing this diagram. Try again in a moment.", 409)
    text = _text_on(data)
    if text.get("pending"):
        raise ApiError("The text of this diagram has not been drawn yet. Draw it with From text, then keep it.", 409)
    if text.get("waiting"):
        if not any(data.get(part) for part in ("scope", "places", "annotations", "pages")):
            raise ApiError("The assistant did not finish drawing this diagram, so there is nothing to keep. Draw it "
                           "with From text, or ask the assistant to draw it again.", 409)
        # What is on it is the person's to keep; the mark was the draft's.
        data["from_text"] = {key: value for key, value in text.items() if key != "waiting"}
    data.pop("view_id", None)
    kept = api_canvas_save({}, {"id": None, "data": data})
    # The save takes most of a second, and a draw the assistant began in it
    # would lose its file: a draft that has changed since it was read is left.
    kept["draftLeft"] = before is None or _bytes_of(draft) != before
    if not kept["draftLeft"]:
        # The exact file `_draft_file` found by the id's own shape, and no other.
        draft.unlink()
    return kept


def _bytes_of(path: Path) -> Optional[bytes]:
    try:
        return path.read_bytes()
    except OSError:
        return None


def api_canvas_record(_query, body) -> dict:
    """A new record from a library part, placed where it was dropped: the
    part's defaults, the fields of every boundary it was dropped into, and
    nothing guessed. What the kind of record must have and the drop did not
    say (an owner, a criticality) is left empty and listed, so the person
    is asked rather than told a default they never chose."""
    part = str(body.get("part") or "").strip()
    into = body.get("into") or []
    asked = str(body.get("product") or "").strip()
    components = load_components(REPO_ROOT)
    component = components.get(part)
    if component is None:
        raise ApiError("unknown library part %r" % part, 404)
    type_name = component.applies_to
    if type_name not in _CANVAS_KINDS:
        raise ApiError("%s is a part for %s, which is not drawn as a box" % (component.name, type_name), 422)
    entity_type = ENTITY_TYPES[type_name]
    fields = {f.name: f for f in entity_type.fields}
    values: Dict[str, Any] = {}
    for key, value in (component.defaults or {}).items():
        if key in fields:
            values[key] = value
    if "component_type" in fields:
        values["component_type"] = component.component_type_id
    if "status" in fields:
        values["status"] = "Planned"
    for step in into if isinstance(into, list) else []:
        if not isinstance(step, dict):
            continue
        field, value = str(step.get("field") or ""), step.get("value")
        if field in fields and value not in (None, ""):
            values[field] = value
    # Dropped into an account of a cloud, it is that cloud's product, as a
    # block built for a provider says (`terrane.blocks.build`): the one the
    # person chose of those the cloud offers, else the usual one. Its name
    # is the product's unless they gave it one.
    product = ""
    choices = offered(component.providers.get(str(values.get("cloud_provider") or ""), ""))
    if choices and "product" in fields:
        product = asked if asked in choices else choices[0]
        values["product"] = product
    from terrane.inventory import slug as id_slug
    from terrane.sources import id_prefix

    with _LOCK:
        model, _views = _load_all()
        names = {str(r.get("name") or "").lower() for r in model.all_of(type_name)}
        name = str(body.get("name") or "").strip() or product or component.name
        stem, n = name, 2
        while name.lower() in names:
            name, n = "%s %d" % (stem, n), n + 1
        values["name"] = name
        prefix = id_prefix(model, type_name)
        entity_id, n = prefix + id_slug(name), 2
        while model.find(entity_id) is not None or _entity_path(type_name, entity_id).exists():
            entity_id, n = "%s%s-%d" % (prefix, id_slug(name), n), n + 1
        path = _write_entity(type_name, entity_id, values)
        try:
            model, views = _load_all()
        except (ModelError, ArchetypeError, ViewError, ModelFileError) as exc:
            path.unlink()
            raise ApiError("adding that would break the model: %s" % exc, 409)
        report = _report(model, views)
    missing = [f.name for f in entity_type.fields if f.required and values.get(f.name) in (None, "")]
    return {
        "id": entity_id,
        "type": type_name,
        "name": name,
        "part": component.name,
        "product": product,
        "path": path.relative_to(REPO_ROOT).as_posix(),
        "missing": missing,
        "errors": [f.format() for f in report.errors if entity_id in f.message],
    }


# ---- a kit on the canvas (V17) ------------------------------------------------
# The owner placed "AI assistant" and got one box: Add offered component
# types alone, and a kit only Assemble assembled. A kit is offered beside
# the part of the same name now, and dropped into an account it makes one
# product there, through the same assembly Assemble writes.


def _kit_part_name(template: dict, module, kit) -> str:
    """What a kit's part is called on its own: the system's name without the
    product's, in sentence case, a token left in it said by what it is
    asked as ("{partner} Adapter" is the partner adapter)."""
    name = str(template.get("name") or "").replace("{product_name}", " ")
    asks = {p.name: (p.ask or p.name.replace("_", " ")) for p in kit.parameters}
    name = re.sub(r"\{([a-z_]+)[^}]*\}", lambda m: asks.get(m.group(1), m.group(1).replace("_", " ")), name)
    return _sentence(name) or module.name


def _sentence(text: str) -> str:
    """Title Case as a sentence: Conversation History is the conversation
    history, and an abbreviation stays one."""
    words = text.split()
    if not words:
        return ""
    said = [words[0][:1].upper() + words[0][1:]]
    said += [w if (w.isupper() and len(w) > 1) else w.lower() for w in words[1:]]
    return " ".join(said)


def _kit_systems(kit, modules) -> List[dict]:
    """The systems a kit makes, as its parts' templates name them, in the
    order it composes them. One a part makes for each item of a list is the
    product's line to that item, not a part of it, and is left out."""
    out = []
    for member_id in members_of(kit, modules):
        member = modules[member_id]
        for template in member.provides.get("systems") or []:
            if template.get("each"):
                continue
            out.append({"name": _kit_part_name(template, member, kit), "part": member.name,
                        "zone": str(template.get("network_zone") or ""),
                        "type": str(template.get("component_type") or "")})
    return out


def _kit_asks(kit) -> List[dict]:
    """What a kit asks the person who places it: its own parameters, each
    with how it is asked and what kind of record it names."""
    return [{
        "name": p.name, "ask": p.ask or p.name.replace("_", " ").capitalize(), "hint": p.description,
        "names": p.names, "list": isinstance(p.default, list), "required": p.required,
        "default": p.default,
    } for p in kit.parameters]


def _canvas_kits(modules) -> List[dict]:
    """The kits the canvas offers: every kit of the library that makes a
    product, in the library's order, with the systems it places."""
    kits = []
    for module in modules.values():
        if not module.is_kit:
            continue
        systems = _kit_systems(module, modules)
        if not systems:
            continue
        kits.append({"id": module.module_id, "name": module.name, "category": module.category,
                     "description": module.description, "systems": systems, "asks": _kit_asks(module)})
    return kits


def _kit_lands(model) -> List[dict]:
    """Where a product can land: every cloud account with a network, in
    each region it has subnets in, since that is where its systems land.
    Every account a record names, where an estate has drawn no subnet at
    all; any record's region offered prod-lending in "global" and in its
    recovery region."""
    def pairs(records):
        return {(str(r.get("cloud_provider") or ""), str(r.get("cloud_account") or ""), str(r.get("region") or ""))
                for r in records}
    seen = pairs(r for r in model.all_of("tech_services") if r.get("component_type") == "subnet")
    if not {key for key in seen if all(key)}:
        seen = pairs(r for t in ("tech_services", "systems") for r in model.all_of(t))
    return [{"value": "|".join(key), "provider": key[0], "account": key[1], "region": key[2],
             "label": " · ".join(key)} for key in sorted(k for k in seen if all(k))]


def _zone_words(zone: str) -> str:
    """A network zone as a person says its subnets: Private-App is the app
    subnets, Shared-Services the shared services ones."""
    return re.sub(r"^private-", "", zone.lower()).replace("-", " ")


#: The parameters every shape asks, which a product answers.
_VOCABULARY_NAMES = {p["name"] for p in VOCABULARY}


def _kit_ids(name: str, model, n: int = 1) -> Tuple[str, str, int]:
    """A product's id and slug from its name, as Assemble makes an id: its
    first three words, numbered from n when the estate has the id. A slug
    of one word made SYS-LENDING-API for a Lending assistant, which
    Installment Lending has."""
    words = re.sub(r"[^a-z0-9]+", " ", name.lower()).split()[:3] or ["product"]
    while True:
        slug = "-".join(words) + ("-%d" % n if n > 1 else "")
        if model.find("PRD-" + slug.upper()) is None:
            return "PRD-" + slug.upper(), slug, n
        n += 1


def _dropped_land(lands: List[dict], body: dict) -> Tuple[str, bool, Optional[dict]]:
    """Where a kit or a block lands: the account it was dropped in, while
    the person keeps it, or the one they chose; whether it is the one it was
    dropped in; and that account, or None. An account in two regions,
    dropped into neither, is the person's to say."""
    by_value = {l["value"]: l for l in lands}
    into = {str(s.get("field") or ""): str(s.get("value") or "") for s in (body.get("into") or [])
            if isinstance(s, dict)}
    fits = [l for l in lands if into.get("cloud_account") and l["account"] == into["cloud_account"]
            and (not into.get("region") or l["region"] == into["region"])
            and (not into.get("cloud_provider") or l["provider"] == into["cloud_provider"])]
    fit = fits[0]["value"] if len(fits) == 1 else ""
    chosen = str(body.get("lands") or "") or fit
    land = by_value.get(chosen)
    if chosen and land is None:
        raise ApiError("%s is not an account of this estate" % chosen.replace("|", " · "), 422)
    return chosen, bool(fit) and chosen == fit, land


def api_canvas_block(_query, body) -> dict:
    """A building block dropped on the canvas (V19), before anything is
    written: where it lands (the account it was dropped in), who owns it
    (the owner most of the account's services have, said with how many),
    and what it makes there, each service with the cloud's usual product,
    in the order its lines run. With `place`, its services are written as
    the Library's Add a block writes them, given the account's fields and
    the owner, and their lines with them."""
    components, blocks, _patterns = _library()
    block = blocks.get(str(body.get("block") or ""))
    if block is None:
        raise ApiError("unknown building block %r" % body.get("block"), 404)
    model, _views = _load_all()
    lands = _kit_lands(model)
    chosen, dropped, land = _dropped_land(lands, body)
    name = str(body.get("name") or "").strip() or block.name
    owners = sorted(
        ({"id": str(r[ENTITY_TYPES["org_units"].pk]), "name": str(r.get("name") or "")}
         for r in model.all_of("org_units")), key=lambda o: o["name"].lower())
    suggested, owner_why = "", ""
    if land is not None:
        here = [r for r in model.all_of("tech_services") if str(r.get("cloud_account") or "") == land["account"]]
        counted = Counter(str(r.get("owner_org_id") or "") for r in here if r.get("owner_org_id"))
        ranked = sorted(counted.items(), key=lambda kv: (-kv[1], kv[0]))
        # Most of them, where one owner has more than any other; a tie is
        # the person's to break.
        if ranked and (len(ranked) == 1 or ranked[0][1] > ranked[1][1]):
            suggested, n = ranked[0]
            owner_why = ("As every service already in %s is." % land["account"] if n == len(here)
                         else "As %d of the %d services already in %s are." % (n, len(here), land["account"]))
    owner = str(body.get("owner") or "") if "owner" in body else suggested
    if owner and (model.find(owner) or ("",))[0] != "org_units":
        raise ApiError("%s is not an org unit of this estate" % owner, 422)

    out = block_expand(block, name, components, provider=land["provider"] if land else None)
    order = _block_order(block)
    made: List[Tuple[str, dict]] = []
    for type_name, records in out["entities"].items():
        for record in records:
            if land is not None:
                record.update({"cloud_provider": land["provider"], "cloud_account": land["account"],
                               "region": land["region"]})
            if owner:
                record["owner_org_id"] = owner
            made.append((type_name, record))
    made.sort(key=lambda m: order.index(m[1]["component_type"]) if m[1]["component_type"] in order else len(order))
    clashes = [str(r[ENTITY_TYPES[t].pk]) for t, r in made if model.find(str(r[ENTITY_TYPES[t].pk])) is not None]
    missing = (["where it lands"] if land is None else []) + ([] if owner else ["who owns it"])
    pairs = list(block.relations)
    result = {
        "block": block.building_block_id, "blockName": block.name, "name": name,
        "lands": chosen, "landsOptions": lands, "dropped": dropped,
        "owner": owner, "suggested": suggested, "ownerWhy": owner_why, "owners": owners,
        "makes": [{"id": str(r[ENTITY_TYPES[t].pk]), "name": str(r.get("name") or ""),
                   "kind": components[r["component_type"]].name, "component": r["component_type"],
                   "product": str(r.get("product") or "")} for t, r in made],
        "lines": [[components[a].name, components[b].name] for a, b in pairs],
        # The lines run once through the services in the order listed.
        "chain": bool(pairs) and pairs == list(zip(order, order[1:])),
        "missing": missing, "clashes": clashes, "placed": [],
    }
    if not body.get("place"):
        return result
    if missing or clashes:
        raise ApiError("not placed: " + ("; ".join(
            (["it waits for " + " and ".join(missing)] if missing else [])
            + (["the estate has %s already" % ", ".join(clashes)] if clashes else []))), 409)
    with _LOCK:
        touched, written = _block_written(made, out["relations"])
        paths = [path.relative_to(REPO_ROOT).as_posix() for path in written]
        try:
            _load_all()
        except (ModelError, ArchetypeError, ViewError, ModelFileError) as exc:
            _restore(touched)
            raise ApiError("placing that broke the model, so nothing was kept: %s" % exc, 409)
    result["placed"] = [m["id"] for m in result["makes"]]
    result["paths"] = paths
    return result


def api_canvas_kit(_query, body) -> dict:
    """A kit dropped on the canvas, before anything is written: where it
    lands (the account it was dropped in), who owns it, what it asks, and
    what each of its systems runs on there, from the real expansion over a
    scratch copy of the model as Assemble's preview has it. The assembly
    it returns is what Place sends to `/api/assemble/create`, so the canvas
    writes a product the one way the Assemble panel does. Nothing is
    guessed: an owner is offered only when every system already in the
    account that names one names the same, and the panel says so."""
    from terrane.model import PLACED, place_by_zone

    modules = load_modules(REPO_ROOT)
    kit = modules.get(str(body.get("kit") or ""))
    if kit is None or not kit.is_kit:
        raise ApiError("unknown kit %r" % body.get("kit"), 404)
    model, _views = _load_all()
    lands = _kit_lands(model)
    chosen, dropped, land = _dropped_land(lands, body)

    name = str(body.get("name") or "").strip() or kit.name
    owners = sorted(
        ({"id": str(r[ENTITY_TYPES["org_units"].pk]), "name": str(r.get("name") or "")}
         for r in model.all_of("org_units")), key=lambda o: o["name"].lower())
    owner = str(body.get("owner") or "")
    suggested, owner_why, domain = "", "", ""
    if land is not None:
        # The owner every system already there names, where they agree; one
        # that names none says nothing either way, and the hint says so.
        here = [r for r in model.all_of("systems") if str(r.get("cloud_account") or "") == land["account"]]
        held = {str(r.get("owner_org_id") or "") for r in here}
        named = held - {""}
        if len(named) == 1:
            suggested = named.pop()
            owner_why = "As every system already in %s%s." % (
                land["account"], " that has an owner" if "" in held else "")
        # The account's domain, where its records that name one agree.
        domains = {str(r.get("company_domain") or "") for t in ("systems", "tech_services")
                   for r in model.all_of(t) if str(r.get("cloud_account") or "") == land["account"]} - {""}
        if len(domains) == 1:
            domain = domains.pop()
    if not owner and "owner" not in body:
        owner = suggested
    if owner and (model.find(owner) or ("",))[0] != "org_units":
        raise ApiError("%s is not an org unit of this estate" % owner, 422)

    asks = _kit_asks(kit)
    given = body.get("with") or {}
    values: Dict[str, Any] = {}
    missing: List[str] = []
    for ask in asks:
        value = given.get(ask["name"], ask["default"])
        if ask["names"]:
            listed = value if isinstance(value, list) else [value] if value else []
            unknown = [v for v in listed if (model.find(str(v)) or ("",))[0] != ask["names"]]
            if unknown:
                raise ApiError("%s: %s is not in the estate" % (ask["ask"], ", ".join(map(str, unknown))), 422)
        ask["value"] = value
        if value in (None, "", []):
            if ask["required"]:
                missing.append(ask["ask"])
            continue
        values[ask["name"]] = value
    if land is None:
        missing.insert(0, "where it lands")
    if not owner:
        missing.insert(1 if land is None else 0, "who owns it")

    kit_types = [t.build_type_id for t in load_build_types(REPO_ROOT).values() if list(t.requires) == [kit.module_id]]
    product_id, slug, number = _kit_ids(name, model)
    # The id the name makes, when the estate has it and this one is numbered.
    first = product_id[:-len("-%d" % number)] if number > 1 else ""
    out = {
        "kit": kit.module_id, "kitName": kit.name, "name": name, "id": product_id,
        "lands": chosen, "landsOptions": lands, "dropped": dropped,
        "owner": owner, "suggested": suggested, "ownerWhy": owner_why, "owners": owners,
        "domain": domain, "asks": asks, "missing": missing, "systems": _kit_systems(kit, modules),
        "makes": [], "lines": 0, "assembly": None, "taken": first,
    }
    if land is None:
        return out

    # A kit's parameter the shapes' vocabulary has (the vendor kit's vendor
    # and caller) is the product's to answer; the rest the kit is told.
    told = {k: v for k, v in values.items() if k not in _VOCABULARY_NAMES}
    answered = {k: v for k, v in values.items() if k in _VOCABULARY_NAMES}

    def assembly(pid, slug_, owner_, told_=None, answered_=None):
        told_ = told if told_ is None else told_
        parameters = dict(answered if answered_ is None else answered_)
        parameters.update({"slug": slug_, "product_name": name, "owner_org": owner_,
                           "account": land["account"], "region": land["region"]})
        record_values = {"name": name, "status": "Planned", "owner_org_id": owner_}
        if domain:
            parameters["domain"] = domain
            record_values["company_domain"] = domain
        made = {"id": pid, "values": record_values, "parameters": parameters,
                "compose": {"provider": land["provider"],
                            "modules": [{"module": kit.module_id, "with": told_} if told_
                                        else {"module": kit.module_id}]}}
        if len(kit_types) == 1:
            made["buildType"] = kit_types[0]
        return made

    # What it makes is the same whoever owns it: the expansion is asked
    # with a stand-in owner and stand-ins for what is not answered yet, and
    # only the assembly that Place sends waits for the real answers.
    stand_in = dict(values)
    for ask in asks:
        if ask["name"] not in stand_in and ask["required"]:
            stand_in[ask["name"]] = "SYS-" + ask["name"].upper().replace("_", "-") if ask["names"] else ask["ask"]
    trial = assembly(product_id, slug, owner or "ORG-OWNER",
                     {k: v for k, v in stand_in.items() if k not in _VOCABULARY_NAMES},
                     {k: v for k, v in stand_in.items() if k in _VOCABULARY_NAMES})
    taken = out["taken"]
    for _attempt in range(20):
        instance_id, record = _assembly(trial)
        shape, expansion = _expand_assembly(model, instance_id, record)
        clash = [str(r.get(ENTITY_TYPES[t].pk) or "") for t, rows in expansion.entities.items() for r in rows
                 if model.find(str(r.get(ENTITY_TYPES[t].pk) or "")) is not None]
        if not clash:
            break
        taken = taken or clash[0]
        product_id, slug, number = _kit_ids(name, model, number + 1)
        trial = dict(trial, id=product_id, parameters=dict(trial["parameters"], slug=slug))
    out["id"], out["taken"] = product_id, taken

    scratch = _scratch_model(model)
    source = Path("10_MODEL/products/%s.yaml" % product_id)
    for type_name, records in expansion.entities.items():
        for produced in records:
            scratch._add_entity(ENTITY_TYPES[type_name], dict(produced), source)
    for relation_name, rows in expansion.relations.items():
        for row in rows:
            try:
                scratch._add_relation(relation_name, dict(row), str(source))
            except ModelError:
                pass
    place_by_zone(scratch, load_components(REPO_ROOT))
    own = {str(r["tech_service_id"]) for r in expansion.entities.get("tech_services", [])}
    made_systems = expansion.entities.get("systems", [])
    mine = {str(s["system_id"]) for s in made_systems}
    uses: Dict[str, List[dict]] = {sid: [] for sid in mine}
    subnets: Dict[str, List[str]] = {sid: [] for sid in mine}
    for row in scratch.relation_rows("system_uses_tech_service"):
        sid, tid = str(row.get("system_id")), str(row.get("tech_service_id"))
        if sid not in mine:
            continue
        found = scratch.find(tid)
        service = found[1] if found else {}
        if row.get("_source") == PLACED or service.get("component_type") == "subnet":
            subnets[sid].append(str(service.get("name") or tid))
        else:
            # A service the product makes for itself is said by what it
            # is, "its own Amazon ElastiCache", not by the product's name.
            said = str((service.get("product") if tid in own else "") or service.get("name") or tid)
            uses[sid].append({"id": tid, "name": said, "own": tid in own})
    # The zones the account has subnets for in the region: a system of a
    # zone it has none for is said so, not shown as outside the subnets.
    zoned = {str(r.get("network_zone") or "") for r in model.all_of("tech_services")
             if r.get("component_type") == "subnet" and str(r.get("cloud_account") or "") == land["account"]
             and str(r.get("region") or land["region"]) == land["region"]}
    by_zone: Dict[str, dict] = {}
    for system in made_systems:
        sid = str(system["system_id"])
        zone = str(system.get("network_zone") or "")
        placed = bool(subnets[sid])
        key = zone if placed else ("" if not zone else "unplaced:" + zone)
        group = by_zone.setdefault(key, {"zone": zone, "words": _zone_words(zone) if zone else "",
                                         "placed": placed, "none": bool(zone) and zone not in zoned,
                                         "subnets": [], "systems": []})
        for s in subnets[sid]:
            if s not in group["subnets"]:
                group["subnets"].append(s)
        part = str(system.get("name") or sid)
        if part.lower().startswith(name.lower()):
            part = part[len(name):].strip() or part
        group["systems"].append({"id": sid, "name": str(system.get("name") or sid),
                                 "part": _sentence(part), "uses": uses[sid]})
    makes = []
    for group in by_zone.values():
        # What every system in the group uses is said once, for the group.
        common = None
        for s in group["systems"]:
            names = [u["name"] for u in s["uses"] if not u["own"]]
            common = names if common is None else [n for n in common if n in names]
        group["shared"] = common if len(group["systems"]) > 1 else []
        for s in group["systems"]:
            s["adds"] = [u for u in s["uses"] if u["own"] or u["name"] not in group["shared"]]
        makes.append(group)
    out["makes"] = makes
    out["lines"] = len(expansion.entities.get("interfaces", []))
    if not missing:
        out["assembly"] = assembly(product_id, slug, owner)
    return out


# ---- what the diagrams need ---------------------------------------------------
# Each view reads fields: the ones its scope selects by, boxes by, draws its
# lines along and shades by (`terrane/needs.py`). A diagram that draws nothing or
# draws thin says which, and how many records lack each; the one list says
# it across every diagram, and a field is set on many records at once
# through the same save that changes one, each where it lives.

#: What the bulk editor shows beside a record's name, per kind of record:
#: the fields a person decides a value from.
_NEED_CONTEXT = {
    "systems": ("hosting", "owner_org_id", "system_category", "criticality", "status"),
    "tech_services": ("cloud_provider", "cloud_account", "service_category", "status"),
    "data_assets": ("classification", "source_of_truth", "status"),
    "org_units": ("parent_org_id", "status"),
    "capabilities": ("capability_level", "strategic_importance", "status"),
    "processes": ("value_stream_id", "criticality", "status"),
    "interfaces": ("source_system_id", "target_system_id", "status"),
}


def _need_json(need) -> dict:
    return {
        "type": need.type, "field": need.field, "kind": need.kind, "roles": list(need.roles),
        "asked": need.asked, "lacking": len(need.lacking), "byRole": dict(need.by_role),
        "settable": need.settable, "values": [{"value": v, "label": l} for v, l in need.values],
        "has": ENTITY_TYPES[need.type].label if need.type in ENTITY_TYPES else need.type,
    }


def _view_needs(model, view, subject: str = "") -> dict:
    result = needs_module.needs_of(model, view, subject=subject)
    return {
        "viewId": result.view_id, "title": result.title, "category": result.category, "kind": result.kind,
        "subject": result.subject, "state": result.state, "drawn": result.drawn,
        "keptOff": len(result.kept_off), "problem": result.problem,
        "needs": [_need_json(n) for n in result.needs],
    }


def _bound(model, views, view_id: str, query) -> Tuple[Any, str]:
    """A view by id, bound to the subject asked for (`p_<name>`) or the one
    `render_for` picks first, as `api_graph` binds it."""
    view, supplied = _find_view(views, view_id)
    if view is None:
        raise ApiError("unknown view %r" % view_id, 404)
    if not view.parameters:
        return view, ""
    supplied = dict(supplied)
    for p in view.parameters:
        asked = (query.get("p_" + p.name) or [""])[0]
        if asked:
            supplied[p.name] = asked
    for parameter, value in render_targets(model, view):
        supplied.setdefault(parameter, "")
        if not supplied[parameter]:
            supplied[parameter] = value
    subject = supplied.get(view.parameters[0].name, "")
    if not subject:
        return view, ""
    try:
        return bind(view, supplied, model), subject
    except ViewError as exc:
        raise ApiError(str(exc), 400)


def api_needs_view(query, _body) -> dict:
    """What one diagram needs, as drawn: for the brief beside it, and for
    the empty sheet of one that draws nothing."""
    model, views = _load_all()
    view, subject = _bound(model, views, (query.get("view") or [""])[0], query)
    return _view_needs(model, view, subject)


def api_needs(_query, _body) -> dict:
    """The one list: every field the diagrams read and how many records lack
    it, the kinds of record the estate has none of, and the lines."""
    model, views = _load_all()
    results = needs_module.estate_needs(model, views)
    listed = needs_module.by_field(model, results, views)
    none: Dict[str, List[dict]] = {}
    fields, lines = [], []
    for need in listed:
        row = {
            "type": need.type, "field": need.field, "kind": need.kind,
            "lacking": len(need.lacking), "asked": need.asked, "settable": need.settable,
            "values": [{"value": v, "label": l} for v, l in need.values],
            "views": [{"viewId": v, "title": t, "roles": list(r), "lacking": n} for v, t, r, n in need.views],
        }
        if not model.all_of(need.type):
            seen = none.setdefault(need.type, [])
            for v in row["views"]:
                if v["viewId"] not in [s["viewId"] for s in seen]:
                    seen.append({"viewId": v["viewId"], "title": v["title"]})
        elif need.kind == "relation":
            if need.lacking:
                lines.append(row)
        elif need.lacking:
            fields.append(row)
    return {
        "states": needs_module.states(results),
        "views": [{"viewId": r.view_id, "title": r.title, "category": r.category, "state": r.state,
                   "drawn": r.drawn, "keptOff": len(r.kept_off)} for r in results],
        "fields": fields,
        "none": [{"type": t, "label": ENTITY_TYPES[t].label, "views": v}
                 for t, v in sorted(none.items(), key=lambda kv: (-len(kv[1]), kv[0]))],
        "lines": lines,
    }


def _said_value(model, type_name: str, field: str, value) -> str:
    if value in (None, ""):
        return ""
    if isinstance(value, (list, tuple)):
        return ", ".join(str(v) for v in value)
    spec = next((f for f in ENTITY_TYPES[type_name].fields if f.name == field), None)
    if spec is not None and spec.ref:
        found = model.get(spec.ref, str(value))
        if found and found.get("name"):
            return str(found["name"])
    return str(value)


def api_needs_records(query, _body) -> dict:
    """The records lacking one field, for setting it on many at once: on one
    diagram when a view is named, across every diagram otherwise; each with
    the fields a person decides the value from, and whether it can be
    changed here."""
    model, views = _load_all()
    type_name = (query.get("type") or [""])[0]
    field = (query.get("field") or [""])[0]
    if type_name not in ENTITY_TYPES:
        raise ApiError("unknown entity type %r" % type_name)
    view_id = (query.get("view") or [""])[0]
    lanes = None
    if view_id:
        view, subject = _bound(model, views, view_id, query)
        result = needs_module.needs_of(model, view, subject=subject)
        found = [n for n in result.needs if n.type == type_name and n.field == field]
        lanes = rollup_module.lanes(model, view).get(field)
        reading = [{"viewId": result.view_id, "title": result.title, "roles": list(found[0].roles)}] if found else []
    else:
        results = needs_module.estate_needs(model, views)
        found = [n for n in needs_module.by_field(model, results, views) if n.type == type_name and n.field == field]
        reading = [{"viewId": v, "title": t, "roles": list(r)} for v, t, r, _n in found[0].views] if found else []
        lanes = next((rollup_module.lanes(model, v).get(field) for v in views
                      if rollup_module.lanes(model, v).get(field)), None)
    if not found:
        raise ApiError("no diagram reads %s on %s" % (field, ENTITY_TYPES[type_name].label), 404)
    need = found[0]
    if not need.settable and need.kind == "field":
        # A rating, refused in the words the write path refuses it in.
        try:
            records_module.settable_value(model, type_name, field, "0")
        except records_module.Refused as refused:
            raise ApiError(str(refused), 422)
    if not need.settable:
        raise ApiError("%s is a relation, drawn by connecting two records rather than set on one" % field, 422)
    context = [c for c in _NEED_CONTEXT.get(type_name, ("status",)) if c != field
               and any(f.name == c for f in ENTITY_TYPES[type_name].fields)]
    rows = []
    for entity_id in need.lacking:
        record = model.get(type_name, entity_id)
        if record is None:
            continue
        home = records_module.home_of(type_name, record)
        rows.append({
            "id": entity_id, "name": str(record.get("name") or entity_id),
            "context": {c: _said_value(model, type_name, c, record.get(c)) for c in context},
            "has": _said_value(model, type_name, field, record.get(field)),
            "editable": home.kind not in ("generated", "imported"),
            "why": home.note if home.kind in ("generated", "imported") else "",
            "moves": home.kind == "harvested",
        })
    spec = next((f for f in ENTITY_TYPES[type_name].fields if f.name == field), None)
    values = needs_module.values_of(model, type_name, field, lanes) if need.kind == "field" else need.values
    return {
        "type": type_name, "label": ENTITY_TYPES[type_name].label, "field": field, "kind": need.kind,
        "values": [{"value": v, "label": l} for v, l in values],
        "free": bool(spec is not None and not spec.enum and not spec.ref and need.kind == "field"),
        "context": context, "records": rows, "asked": need.asked, "reading": reading,
    }


def api_needs_kinds(_query, _body) -> dict:
    """What kind each record with no component_type probably is, by the
    library's own words, grouped by the likeliest (`terrane needs --types`):
    each with the words that matched and the next kinds, ticked where the
    match is sure and the record is a person's to change. Nothing is set
    until a person sets it, through /api/records/set and its Undo."""
    model, _views = _load_all()
    library = load_components(REPO_ROOT)
    types, groups, nothing = [], [], []
    for type_name, by_kind in match_module.kind_groups(model, library):
        pk = ENTITY_TYPES[type_name].pk
        types.append({"type": type_name, "lacking": sum(len(rows) for rows in by_kind.values())})
        for kind, rows in by_kind.items():
            listed = []
            for record, got in sorted(rows, key=lambda rg: str(rg[0].get(pk) or "")):
                home = records_module.home_of(type_name, record)
                fixed = home.kind in ("generated", "imported")
                entry = {"id": str(record.get(pk)), "name": str(record.get("name") or record.get(pk)),
                         "editable": not fixed, "why": home.note if fixed else ""}
                if got:
                    entry.update(words=list(got[0].words), score=got[0].score,
                                 sure=match_module.sure(got[0]) and not fixed,
                                 also=[{"kind": s.component_type_id, "name": s.name} for s in got[1:]])
                listed.append(entry)
            if not kind:
                nothing.extend(dict(e, type=type_name) for e in listed)
                continue
            # The words the group shares most, and whether every one of it
            # was matched on a single word: a group read on "domain" alone.
            said = Counter(w for _r, got in rows for w in got[0].words)
            top = sorted(said, key=lambda w: (-said[w], w))
            single = all(len(got[0].words) == 1 for _r, got in rows)
            groups.append({"type": type_name, "kind": kind, "name": library[kind].name, "records": listed,
                           "words": sorted(top[:3]), "more": len(top) > 3,
                           "oneWord": (top[0] if len(top) == 1 else "") if single else None})
    groups.sort(key=lambda g: (-len(g["records"]), -sum(1 for r in g["records"] if r.get("sure")), g["name"], g["type"]))
    return {"kinds": len(library), "types": types, "groups": groups, "nothing": nothing}


#: The last batch of records set on many at once, so it can be put back:
#: each file's text before and after, keyed by a token the app holds.
_BATCHES: Dict[str, Dict[str, Any]] = {}


def api_records_set(_query, body) -> dict:
    """One field set on many records, each changed where it lives, written
    together and put back together if the model does not load after."""
    import secrets

    type_name = str(body.get("type") or "")
    field = str(body.get("field") or "")
    ids = [str(i) for i in (body.get("ids") or []) if str(i).strip()]
    if not ids:
        raise ApiError("no records chosen")
    with _LOCK:
        model, _views = _load_all()
        try:
            batch = records_module.set_many(model, REPO_ROOT, type_name, ids, field, body.get("value"))
        except records_module.Refused as exc:
            raise ApiError(str(exc), 422)
        # The bytes as they were, so Undo puts back a file's line endings
        # too: an import on Windows writes CRLF, and the app writes LF.
        raw = {str(p): (p.read_bytes() if old is not None else None) for p, (old, _new) in batch.files.items()}
        touched = _write_planned(batch.files)
        try:
            model, views = _load_all()
        except (ModelError, ArchetypeError, ViewError, ModelFileError) as exc:
            _restore(touched)
            raise ApiError("setting that would break the model: %s" % exc, 409)
        report = _report(model, views)
        token = secrets.token_hex(8)
        _BATCHES.clear()
        _BATCHES[token] = {"files": {str(p): (raw[str(p)], new) for p, (_old, new) in batch.files.items()}}
    return {
        "changed": batch.changed, "moved": batch.moved, "unchanged": batch.unchanged,
        "refused": [{"id": i, "why": w} for i, w in batch.refused],
        "files": len(batch.files), "undo": token if batch.files else None,
        "errors": [f.format() for f in report.errors],
    }


def api_records_undo(_query, body) -> dict:
    """The last batch put back, file by file, as long as nothing has changed
    the files since; one that has is named and left as it is."""
    with _LOCK:
        batch = _BATCHES.get(str(body.get("token") or ""))
        if batch is None:
            raise ApiError("there is nothing to undo now", 410)
        changed_since = []
        for name, (_old, new) in batch["files"].items():
            path = Path(name)
            now = path.read_text(encoding="utf-8-sig") if path.exists() else None
            if now != new:
                changed_since.append(path.name)
        if changed_since:
            raise ApiError("%s changed since; nothing was put back" % ", ".join(sorted(changed_since)), 409)
        # All held before any is put back: a batch set in an estate since
        # closed is that estate's, not the open one's.
        for name in batch["files"]:
            _held(Path(name))
        for name, (old, _new) in batch["files"].items():
            path = Path(name)
            if old is None:
                path.unlink()
            else:
                path.write_bytes(old)
        _BATCHES.clear()
        model, views = _load_all()
        report = _report(model, views)
    return {"restored": len(batch["files"]), "errors": [f.format() for f in report.errors]}


# ---- estates ----------------------------------------------------------------
# The app opens one estate at a time and can open another without a restart:
# everything here reads REPO_ROOT when it is called, so opening one is
# setting it. Starting one is `terrane init` and joining one `terrane
# connect`, the engine's own functions, not a copy of them.

#: The checkout the app runs from, whatever estate it has open.
CHECKOUT_ROOT = REPO_ROOT


def _estate_card(root: Path) -> dict:
    config = read_data_file(root / "10_MODEL" / "model.yaml") or {}
    config = config if isinstance(config, dict) else {}
    return {
        # Pinned, the folder's name: a whole path says where the server
        # keeps the folder, which is not for everyone who opens the app.
        "path": root.name if PINNED else str(root), "folder": root.name,
        "name": str(config.get("name") or root.name),
        "sample": bool(config.get("sample_estate")),
        "current": root.resolve() == REPO_ROOT.resolve(),
    }


def _is_estate(root: Path) -> bool:
    return (root / "10_MODEL" / "model.yaml").is_file()


def api_estates(_query, _body) -> dict:
    """This estate and the ones that ship with the checkout; the app adds
    those this browser has opened before."""
    if PINNED:
        return {"estates": [_estate_card(REPO_ROOT)]}
    known = [REPO_ROOT, CHECKOUT_ROOT, CHECKOUT_ROOT / "90_EXAMPLE" / "thurman-health"]
    out, seen = [], set()
    for root in known:
        key = str(root.resolve()).lower()
        if key in seen or not _is_estate(root):
            continue
        seen.add(key)
        out.append(_estate_card(root))
    return {"estates": out, "suggest": str(CHECKOUT_ROOT.parent)}


def _open(root: Path) -> dict:
    """Open an estate in place of this one, or refuse with why and keep the
    one that is open."""
    global REPO_ROOT
    root = Path(root).expanduser()
    if not root.is_absolute():
        raise ApiError("an estate's folder is a whole path, such as C:\\dev\\estates\\northwind", 422)
    if not _is_estate(root):
        raise ApiError("%s holds no estate (no 10_MODEL/model.yaml)" % root, 404)
    previous = REPO_ROOT
    REPO_ROOT = root.resolve()
    try:
        model, views = _load_all()
    except Exception as exc:  # noqa: BLE001 -- an estate that does not load is not opened
        REPO_ROOT = previous
        raise ApiError("%s does not load: %s" % (root, exc), 409)
    entities = sum(len(v) for v in model.entities.values())
    return dict(_estate_card(REPO_ROOT), records=entities, views=len(views))


def _one_estate() -> None:
    if PINNED:
        raise ApiError("this app serves one estate", 403)


def api_estate_open(_query, body) -> dict:
    _one_estate()
    with _LOCK:
        return _open(Path(str(body.get("path") or "").strip()))


def api_estate_start(_query, body) -> dict:
    """An empty estate in a folder of its own, as `terrane init` makes it,
    opened."""
    _one_estate()
    from terrane import __version__
    from terrane.estate import InitError, init_estate

    name = " ".join(str(body.get("name") or "").split())
    folder = Path(str(body.get("folder") or "").strip()).expanduser()
    if not name:
        raise ApiError("an estate has a name", 422)
    if not str(folder) or not folder.is_absolute():
        raise ApiError("the folder is a whole path, such as C:\\dev\\estates\\northwind", 422)
    if folder.exists() and any(folder.iterdir()) and not (folder / ".git").exists():
        raise ApiError("%s already holds files; an estate starts in an empty folder or a fresh clone" % folder, 409)
    with _LOCK:
        try:
            written, kept = init_estate(folder, name, __version__)
        except InitError as exc:
            raise ApiError(str(exc), 409)
        opened = _open(folder)
    opened["written"] = [p.relative_to(folder).as_posix() for p in written]
    opened["kept"] = [p.relative_to(folder).as_posix() for p in kept]
    return opened


def api_estate_join(_query, body) -> dict:
    """A clone of an estate's repository and the governance it pins, as
    `terrane connect` makes them, opened. Git signs in, through its own
    credential manager; nothing here holds a password."""
    _one_estate()
    from terrane.workspace import WorkspaceError, _name_of, connect

    url = str(body.get("url") or "").strip()
    into = Path(str(body.get("into") or "").strip()).expanduser()
    if not url:
        raise ApiError("the repository's address, as its page gives it for cloning", 422)
    if not str(into) or not into.is_absolute():
        raise ApiError("the folder to clone into is a whole path, such as C:\\dev\\estates", 422)
    with _LOCK:
        try:
            done = connect(url, into=into / _name_of(url))
        except WorkspaceError as exc:
            raise ApiError(str(exc), 409)
        opened = _open(done.root)
    opened["notes"] = list(done.notes)
    opened["cloned"] = bool(done.cloned)
    return opened


def _team() -> team_module.Working:
    if TEAM is None:
        raise ApiError("no such endpoint", 404)
    return TEAM


def api_team(_query, _body) -> dict:
    """Who is asking, how far the working branch and the base branch are
    apart, and what was pushed to the working one by hand. Every open page
    asks this again and again, so the remote is asked once in
    `TEAM_FETCH_SECONDS`, whether or not it answered; between, the last
    counts stand.

    The one GET that takes no side of `_GATE`. It reads no file of the
    estate, only git's commits, and everything that moves those holds
    `_TEAM_LOCK`, as this does; on the shared side while it waited for that
    lock, it would wait for a save that waits for it."""
    with _TEAM_LOCK:
        working = _team()
        if _TEAM_COUNTS["of"] is not working or time.monotonic() - _TEAM_COUNTS["at"] >= TEAM_FETCH_SECONDS:
            try:
                counts = working.status()
            except team_module.TeamError as exc:
                _LOG.warning("the counts are of the last fetch: %s", exc)
                counts = working.counts()
            _TEAM_COUNTS.update({"of": working, "at": time.monotonic(), "counts": counts})
        return dict(_TEAM_COUNTS["counts"], user=current_user())


def api_team_latest(_query, _body) -> dict:
    """What others pushed and what review merged, taken into the clone."""
    global _TEAM_LIBRARY
    with _TEAM_LOCK:
        working = _team()
        try:
            with _changing_the_files():
                _settled("not taken in")
            # Not around the fetch: it changes no file, and a remote that
            # hangs would stop every page for the minute it is given.
            taken = working.latest(_changing_the_files)
        except team_module.Conflict as exc:
            raise ApiError(str(exc), 409, {"files": exc.files})
        # `latest` has just fetched, and the counts kept are of before it.
        try:
            _TEAM_COUNTS.update({"of": working, "at": time.monotonic(), "counts": working.counts()})
        except team_module.TeamError:
            _TEAM_COUNTS["of"] = None
        # Looked at when the server started, and what came in can change it.
        _TEAM_LIBRARY = _library_not_committed()
        if _TEAM_LIBRARY:
            raise ApiError(_TEAM_LIBRARY, 409)
        return {"taken": taken}


#: How many of the estate's errors a refused Propose names.
_PROPOSE_ERRORS = 50


def api_team_propose(_query, _body) -> dict:
    """What the working branch would bring to review, and the page to ask for
    it on. Nothing is pushed: every save already was. Nothing is opened: the
    person does that, under their own account."""
    import tempfile

    with tempfile.TemporaryDirectory(prefix="aac-proposal-") as scratch:
        # The lock alone is enough to read the copy by: whatever writes to it
        # holds that. Only a put-back still owed changes a file here.
        with _TEAM_LOCK:
            working = _team()
            with _changing_the_files():
                _settled("not proposed")
            try:
                # First, since it fetches. The request is for the remote's
                # branch and all that follows looks at this copy: with commits
                # there that are not here, errors in them passed unseen.
                changes, counts = working.changes(), working.counts()
            except team_module.TeamError as exc:
                raise team_module.TeamError("not proposed: %s" % exc) from None
            _TEAM_COUNTS.update({"of": working, "at": time.monotonic(), "counts": counts})
            if counts["unseen"]:
                raise ApiError("not proposed: the working branch has changes that are not here yet; "
                               "press Get latest", 409)
            try:
                errors = ["%s (%s)" % (f.message, _rel(f.where)) if f.where else f.message
                          for f in _report(*_load_all()).errors]
            except ValueError as exc:  # it does not load, which each reader says with its own kind of this
                errors = [str(exc)]
            if errors:
                raise ApiError("the estate has %d error%s" % (len(errors), "" if len(errors) == 1 else "s"), 409,
                               {"errors": errors[:_PROPOSE_ERRORS]})
            answer = {"working": working.settings.working, "base": working.settings.base,
                      "changes": changes, "link": working.link()}
            copies = None
            try:
                copies = working.copies(Path(scratch))
            except Exception as exc:  # noqa: BLE001 -- a full disk costs the picture, not the proposal
                _LOG.warning("no picture of the changes proposed: %s", _scrub(str(exc)))
        # Drawn from copies, after the lock: on a large estate it takes
        # seconds, and every save would have waited for it.
        picture = _change_picture(*copies, answer["base"], answer["working"]) if copies else ""
    if picture:
        answer["picture"] = picture
    return answer


def _change_picture(before: Path, after: Path, since: str, until: str) -> str:
    """What changed, drawn as SVG, or "" when there is nothing to draw or it
    cannot be drawn. The engine draws it: with no browser on the server it
    lays the picture out itself. The list of changes stands without it, so
    nothing that goes wrong here refuses the proposal."""
    from terrane import diff_picture

    try:
        return diff_picture.changes_between(before, after, since=since, until=until).svg
    except (diff_picture.DiffError, ViewError):  # only views changed, or more boxes than a picture holds
        return ""
    except Exception:  # noqa: BLE001
        traceback.print_exc()
        return ""


ROUTES: Dict[Tuple[str, str], Callable] = {
    ("GET", "/api/team"): api_team,
    ("POST", "/api/team/latest"): api_team_latest,
    ("POST", "/api/team/propose"): api_team_propose,
    ("POST", "/api/archetype/compose"): api_archetype_compose,
    ("GET", "/api/canvas/parts"): api_canvas_parts,
    ("GET", "/api/canvas/rev"): api_canvas_rev,
    ("POST", "/api/canvas/save"): api_canvas_save,
    ("POST", "/api/canvas/keep"): api_canvas_keep,
    ("POST", "/api/canvas/styles"): api_canvas_styles,
    ("POST", "/api/canvas/record"): api_canvas_record,
    ("POST", "/api/canvas/kit"): api_canvas_kit,
    ("POST", "/api/canvas/block"): api_canvas_block,
    ("GET", "/api/compose/options"): api_compose_options,
    ("GET", "/api/chunks"): api_chunks,
    ("POST", "/api/assemble/preview"): api_assemble_preview,
    ("POST", "/api/assemble/create"): api_assemble_create,
    ("GET", "/api/assemble/open"): api_assemble_open,
    ("POST", "/api/sketch/view"): api_sketch_view,
    ("POST", "/api/sketch/module"): api_sketch_module,
    ("POST", "/api/module/save"): api_module_save,
    ("GET", "/api/overview"): api_overview,
    ("GET", "/api/needs"): api_needs,
    ("GET", "/api/needs/view"): api_needs_view,
    ("GET", "/api/needs/records"): api_needs_records,
    ("GET", "/api/needs/kinds"): api_needs_kinds,
    ("POST", "/api/records/set"): api_records_set,
    ("POST", "/api/records/undo"): api_records_undo,
    ("GET", "/api/estates"): api_estates,
    ("POST", "/api/estate/open"): api_estate_open,
    ("POST", "/api/estate/start"): api_estate_start,
    ("POST", "/api/estate/join"): api_estate_join,
    ("GET", "/api/sources"): api_sources,
    ("GET", "/api/project"): api_project,
    ("POST", "/api/project/guard"): api_project_guard,
    ("POST", "/api/sources/read"): api_sources_read,
    ("POST", "/api/sources/words"): api_sources_words,
    ("POST", "/api/sources/preview"): api_sources_preview,
    ("POST", "/api/sources/bring-in"): api_sources_bring_in,
    ("POST", "/api/sources/discard"): api_sources_discard,
    ("GET", "/api/adopt/readers"): api_adopt_readers,
    ("POST", "/api/adopt/read"): api_adopt_read,
    ("POST", "/api/adopt/write"): api_adopt_write,
    ("POST", "/api/adopt/discard"): api_adopt_discard,
    ("GET", "/api/schema"): api_schema,
    ("GET", "/api/graph"): api_graph,
    ("GET", "/api/entity"): api_entity,
    ("GET", "/api/focus"): api_focus,
    ("GET", "/api/source"): api_source,
    ("GET", "/api/view"): api_view,
    ("GET", "/api/connect/options"): api_connect_options,
    ("POST", "/api/regroup/options"): api_regroup_options,
    ("POST", "/api/view/preview"): api_view_preview,
    ("POST", "/api/view/save"): api_view_save,
    ("POST", "/api/view/delete"): api_view_delete,
    ("POST", "/api/view/membership"): api_view_membership,
    ("POST", "/api/view/compose"): api_view_compose,
    ("GET", "/api/archetype"): api_archetype,
    ("POST", "/api/archetype/preview"): api_archetype_preview,
    ("POST", "/api/archetype/save"): api_archetype_save,
    ("POST", "/api/archetype/delete"): api_archetype_delete,
    ("GET", "/api/entity/source"): api_entity_source,
    ("GET", "/api/table"): api_table,
    ("GET", "/api/coverage"): api_coverage,
    ("GET", "/api/diff"): api_diff,
    ("GET", "/api/log"): api_log,
    ("GET", "/api/cmdb/drift"): api_cmdb_drift,
    ("GET", "/api/library"): api_library,
    ("POST", "/api/block/preview"): api_block_preview,
    ("POST", "/api/block/add"): api_block_add,
    ("POST", "/api/entity/source/save"): api_entity_source_save,
    ("GET", "/api/impact"): api_impact,
    ("GET", "/api/flows"): api_flows,
    ("GET", "/api/relations"): api_relations,
    ("POST", "/api/relate"): api_relate,
    ("POST", "/api/unrelate"): api_unrelate,
    ("GET", "/api/list"): api_list,
    ("GET", "/api/outline"): api_outline,
    ("GET", "/api/search/index"): api_search_index,
    ("GET", "/api/icons"): api_icons,
    ("GET", "/api/validate"): api_validate,
    ("GET", "/api/checks/alike"): api_checks_alike,
    ("POST", "/api/save"): api_save,
    ("POST", "/api/delete"): api_delete,
    ("POST", "/api/instantiate"): api_instantiate,
    ("POST", "/api/render"): api_render,
    ("POST", "/api/import"): api_import,
}


# ---- a team server -----------------------------------------------------------
# One copy of the app a few people share, on a clone of their repository.
# "Saved" there means the change is on the remote, so a write is answered
# only once it is committed and pushed, and one that cannot be is undone.

#: The clone a team server writes to; None for the app as one person runs it.
TEAM: Optional[team_module.Working] = None

#: Held around the whole of a POST on a team server: `_LOCK` is let go before
#: a route returns, and a second person's write between that and the commit
#: would go out under the first one's name.
_TEAM_LOCK = threading.RLock()


class _Gate:
    """Many read at once, or one changes the files alone. The standard
    library has no such lock. One who waits to write goes before those who
    come to read after, or a few open pages could keep a save waiting for
    good. Neither side can be taken again by a thread that has one."""

    def __init__(self) -> None:
        self._changed = threading.Condition()
        self._readers = 0
        self._writing = False
        self._waiting = 0  # to write

    @contextlib.contextmanager
    def shared(self):
        with self._changed:
            self._changed.wait_for(lambda: not self._writing and not self._waiting)
            self._readers += 1
        try:
            yield
        finally:
            with self._changed:
                self._readers -= 1
                self._changed.notify_all()

    @contextlib.contextmanager
    def alone(self):
        with self._changed:
            self._waiting += 1
            try:
                self._changed.wait_for(lambda: not self._writing and not self._readers)
                self._writing = True
            finally:
                # Also when the wait was cut short: readers wait on this count.
                self._waiting -= 1
                self._changed.notify_all()
        try:
            yield
        finally:
            with self._changed:
                self._writing = False
                self._changed.notify_all()


#: Between a team server's reads and what changes its files. A change is on
#: the disk for the second or more its push takes, and is put back when that
#: fails: a page opened then showed what its author was told is not saved,
#: and saving the whole record from it committed that under another name.
#:
#: The one order these are taken in is `_TEAM_LOCK`, then this, then `_LOCK`.
#: So nothing waits for `_TEAM_LOCK` while on either side of this, and a read
#: on the shared side waits for nothing a writer holds.
_GATE = _Gate()


def _reading(path: str):
    """Around the answer to a GET of `path`: on a team server, never while the
    files hold a change not yet pushed. Let go of before the answer is sent,
    which lasts as long as the slowest browser takes."""
    return contextlib.nullcontext() if TEAM is None or path == "/api/team" else _GATE.shared()


@contextlib.contextmanager
def _changing_the_files():
    """Around git changing the files other than for a person's save. What was
    read from them is dropped before anyone reads again."""
    with _GATE.alone():
        try:
            yield
        finally:
            _forget_the_model()

#: POST routes a team server refuses, because what they write is in none of
#: the folders it commits: generated output, the ignore file at the estate's
#: top, drafts outside the estate, another estate. And the import from a
#: folder named by its path, which a pinned app refuses anyway.
TEAM_OFF = frozenset({
    "/api/render", "/api/project/guard", "/api/canvas/keep",
    "/api/estate/open", "/api/estate/start", "/api/estate/join", "/api/import",
})

#: What a commit says was done, for each route that writes.
TEAM_SENTENCES: Dict[str, str] = {
    "/api/canvas/save": "Saved a diagram",
    "/api/canvas/styles": "Changed the saved styles",
    "/api/canvas/record": "Added a record from the canvas",
    "/api/canvas/block": "Placed a building block",
    "/api/assemble/create": "Assembled a product",
    "/api/module/save": "Saved a part",
    "/api/records/set": "Set a field on several records",
    "/api/records/undo": "Undid a change to several records",
    "/api/sources/bring-in": "Brought in a source",
    "/api/adopt/write": "Adopted a drawing",
    "/api/view/save": "Saved a view",
    "/api/view/delete": "Deleted a view",
    "/api/view/membership": "Changed what a view shows",
    "/api/view/compose": "Saved a view",
    "/api/archetype/save": "Saved a shape",
    "/api/archetype/delete": "Deleted a shape",
    "/api/block/add": "Added a building block",
    "/api/entity/source/save": "Edited a record's file",
    "/api/relate": "Added a connection",
    "/api/unrelate": "Removed a connection",
    "/api/save": "Saved a record",
    "/api/delete": "Deleted a record",
    "/api/instantiate": "Created a product from a shape",
}

#: The team's own POST routes. They take `_TEAM_LOCK` themselves and are not
#: a person's save, so they do not go through `_saved_for_the_team`.
TEAM_OWN = frozenset({"/api/team/latest", "/api/team/propose"})

#: The least time between two fetches made only to count commits.
TEAM_FETCH_SECONDS = 60

#: The last counts, when they were taken, and the clone they are of.
_TEAM_COUNTS: Dict[str, Any] = {"of": None, "at": 0.0, "counts": None}

#: Why no save is taken, or "": what `_library_not_committed` said after the
#: last Get latest. The merge is on the remote by then and is not undone.
_TEAM_LIBRARY = ""

#: How many of the changed files a commit's message names.
_TEAM_FILES = 20


def _team_message(path: str, changed: List[str]) -> str:
    """The commit's message for what the route at `path` changed."""
    lines = [TEAM_SENTENCES.get(path, "Changed the estate"), ""] + changed[:_TEAM_FILES]
    if len(changed) > _TEAM_FILES:
        lines.append("and %d more" % (len(changed) - _TEAM_FILES))
    return "\n".join(lines)


def _forget_the_model() -> None:
    """Drop what was read from files that have since been put back."""
    _CACHE.update({"fingerprint": None, "model": None, "views": None, "root": None, "views_mark": None})
    _CANVAS_CACHE.update({"model": None, "views": None, "placeable": None})


def _settled(refused: str) -> None:
    """`TEAM.settle()`, its refusal beginning with what did not happen."""
    try:
        if TEAM.settle():
            _forget_the_model()
    except team_module.TeamError as exc:
        _forget_the_model()
        raise team_module.TeamError("%s: %s" % (refused, exc)) from None


def _saved_for_the_team(path: str, write: Callable[[], Any]) -> Any:
    """What `write` answers, once what it changed is on the remote. Under
    `_TEAM_LOCK` and, from before the first write until the files are pushed
    or put back, alone at `_GATE`: a preview too, since any request may find
    files to put back first. Raises `TeamError` when it could not be sent, and whatever
    `write` raised, with the files back as they were either way.

    Every git call after `write` is inside something that puts the files
    back: one that was not left a person's change on the disk, and it went
    out in the next person's commit."""
    if _TEAM_LIBRARY and path in TEAM_SENTENCES:
        raise ApiError(_TEAM_LIBRARY, 409, {"saved": False})
    with _GATE.alone():
        _settled("not saved")
        try:
            since = TEAM.begin()
        except team_module.TeamError as exc:
            _forget_the_model()
            raise team_module.TeamError("not saved: %s" % exc) from None
        try:
            answer = write()
        except Exception:
            # Most routes put back their own files; asked first, since reading
            # the whole model again after every refusal is slow.
            try:
                left = bool(TEAM.changed() or TEAM.begin() - since)
            except team_module.TeamError:
                left = True
            if left:
                TEAM.put_back(since)
                _forget_the_model()
            raise
        try:
            TEAM.save(current_user(), lambda changed: _team_message(path, changed), since)
        except team_module.TeamError:
            _forget_the_model()
            raise
        return answer


def _library_not_committed() -> str:
    """Why a team server cannot serve this estate's library, or "". A shape or
    a part is saved into the library the model names; in any folder but
    those the team server commits it would be called saved and never sent."""
    root = REPO_ROOT.resolve()
    try:
        # Not `_roots`, which takes a setting it cannot read for none at all.
        bases = library_roots(REPO_ROOT)
    except (LibraryError, ModelFileError) as exc:
        return str(exc)
    except (ValueError, OSError) as exc:
        # A file that is not UTF-8 fails before the reader puts its name to
        # it. Raised here, it was a 500 with the merge already pushed, and
        # the saves after it were not held.
        return "10_MODEL/model.yaml could not be read: %s" % exc
    for base in bases:
        try:
            inside = base.path.resolve().relative_to(root).parts
        except ValueError:
            continue  # the installed library, which a pinned app never writes
        if inside and inside[0] in team_module.STORED:
            continue
        what = ("library_paths names %r" % base.name if base.name
                else "with no `shipped_library: package`, the library is the estate's own top folder")
        return ("10_MODEL/model.yaml: %s, and a team server commits only %s. Keep the estate's library in "
                "`library/`." % (what, ", ".join(team_module.STORED)))
    return ""


class Server(ThreadingHTTPServer):
    """The app's server. The standard library keeps only five connections
    waiting, and every file of the page is a connection of its own: on a busy
    machine the ones past five were refused, and the page came up with scripts
    missing and no canvas."""

    request_queue_size = 128

    def handle_error(self, request, client_address) -> None:
        """A browser that closed while it was being answered is no fault of
        the server's, and each one wrote a page of traceback to the log."""
        if not isinstance(sys.exc_info()[1], ConnectionError):
            super().handle_error(request, client_address)


#: The most a POST body may be. Every route reads its whole body into memory.
MAX_BODY = 64 * 1024 * 1024

#: The most of a refused request's body read, and thrown away, before the
#: answer. A body left unread when the connection closes turns the close
#: into a reset, and the client, a browser too, can lose the answer: the
#: suite's refused POST failed with WinError 10053 some of the time. A body
#: declared larger is not read at all; the answer says the connection closes.
DRAIN_LIMIT = 1024 * 1024

#: How long each receive of a refused body may wait. It bounds a client
#: that declares a body and sends none; it is per receive, not a total, so
#: one that trickles a byte every few seconds holds the thread until its
#: megabyte is in. Behind a proxy that buffers the request, neither happens.
DRAIN_SECONDS = 10

#: A length of more digits than this is larger than MAX_BODY whatever it
#: says, and is not turned into a number: Python 3.12 refuses more than
#: 4300 digits with a ValueError, which went uncaught and dropped the
#: connection unanswered.
_LENGTH_DIGITS = 18

#: The names the app answers on, lower-case and without a port. A browser on
#: another site can reach a local app through a name that resolves to
#: loopback (DNS rebinding); refusing every other Host closes that. Set here
#: and not only in `main`, so it is right when the module is imported and
#: `main` never runs, as the tests do.
ALLOWED_HOSTS = {"127.0.0.1", "localhost", "::1"}


#: The header a sign-in proxy puts the person's name in; empty when the app
#: runs without one. Only to be trusted when the app is reached through that
#: proxy alone, which is why `main` takes it only with `--pinned`.
USER_HEADER = ""

def current_user() -> str:
    """The signed-in person's name from the proxy's header, for the request
    this thread is answering; "" when no header is configured."""
    return getattr(_REQUEST, "user", "") if USER_HEADER else ""


def _host_of(header: str) -> str:
    """The name in a Host or Origin value: lower-case, no scheme, port or brackets."""
    value = header.strip().lower()
    if "://" in value:
        value = value.split("://", 1)[1]
    value = value.split("/", 1)[0]
    if value.startswith("["):
        return value[1:].split("]", 1)[0]
    return value.rsplit(":", 1)[0] if value.count(":") == 1 else value


class Handler(BaseHTTPRequestHandler):
    server_version = "terrane-app"

    #: Seconds a receive on the connection may wait. With none, a client
    #: that opened a connection and sent nothing, or claimed a body and sent
    #: a byte a minute, held a thread for good, and threads are not bounded.
    timeout = 60

    #: Set when a refused request's body was left unread, so the answer
    #: says the connection closes.
    _closing = False

    def log_message(self, fmt, *args):  # noqa: A003
        sys.stderr.write("[terrane-app] %s\n" % (fmt % args))

    def _send(self, status: int, payload: bytes, content_type: str, attachment: str = "") -> None:
        self.send_response(status)
        if self._closing:
            self.send_header("Connection", "close")
        self.send_header("Content-Type", content_type)
        if attachment:
            self.send_header("Content-Disposition", 'attachment; filename="%s"' % attachment)
        self.send_header("Content-Length", str(len(payload)))
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Referrer-Policy", "no-referrer")
        # Never cache. This is a local tool whose files change under the user's
        # hands; a cached app.js means an edit appears to do nothing, which is
        # far more expensive than re-reading a few hundred kilobytes.
        self.send_header("Cache-Control", "no-store, must-revalidate")
        # Everything the page needs is served from here. No outbound anything.
        # Pinned, only the app's own origin may frame it: behind a sign-in
        # proxy's cookie, a page elsewhere could frame it and steer someone
        # signed in into a delete. Unpinned it may yet be shown in an
        # agent's panel.
        #
        # A picture in a tab of its own is a page of this origin, where what it
        # ran could save as whoever opened it. So it runs nothing and fetches
        # nothing; its marks and faces are data inside it. An `<img>` of it is
        # shown the same either way.
        self.send_header(
            "Content-Security-Policy",
            "sandbox; default-src 'none'; style-src 'unsafe-inline'; img-src data:; font-src data:"
            if content_type.startswith("image/svg+xml") else
            "default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; "
            "img-src 'self' data:; connect-src 'self'; base-uri 'none'; form-action 'none'"
            + ("; frame-ancestors 'self'" if PINNED else ""),
        )
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(payload)

    def _json(self, status: int, data: Any) -> None:
        self._send(status, json.dumps(_scrub_answer(data)).encode("utf-8"), "application/json; charset=utf-8")

    def _user(self) -> str:
        """The person the proxy's header names, trimmed; "" when it is
        missing, blank or sent more than once. The proxy sets it once, so a
        second copy is one someone else added, and the first of two won."""
        get_all = getattr(self.headers, "get_all", None)
        values = (get_all(USER_HEADER) or []) if get_all is not None else [self.headers.get(USER_HEADER)]
        values = [v for v in values if v is not None]
        if len(values) != 1:
            return ""
        return values[0].strip()

    def _declared_length(self) -> Optional[int]:
        """The body's length as the request declares it, when that is one
        plain number of at most `_LENGTH_DIGITS` digits and no chunked body
        says otherwise; None for anything else."""
        if self.headers.get("Transfer-Encoding") is not None:
            return None
        raw = (self.headers.get("Content-Length") or "").strip()
        if not (raw.isascii() and raw.isdigit()) or len(raw) > _LENGTH_DIGITS:
            return None
        return int(raw)

    def _let_go_of_the_body(self) -> None:
        """Before a refusal is answered: a declared body of at most
        `DRAIN_LIMIT` bytes read and thrown away, so the close that follows
        is not a reset that loses the answer; any other is not read, and the
        answer says the connection closes. Never more than `DRAIN_LIMIT`."""
        length = self._declared_length()
        if length is None or length > DRAIN_LIMIT:
            self._closing = True
            self.close_connection = True
            return
        if not length:
            return
        connection = getattr(self, "connection", None)
        try:
            if connection is not None:
                connection.settimeout(DRAIN_SECONDS)
            self.rfile.read(length)
        except OSError:
            self._closing = True
            self.close_connection = True

    def _refuse(self, status: int, message: str) -> None:
        """A refusal, the body it came with let go of first."""
        self._let_go_of_the_body()
        self._json(status, {"error": message})

    def _refuse_request(self, method: str) -> bool:
        """Answer a request the checks refuse, and say so; False when it passes.

        In this order: the address first (nothing else is read from a request
        that is not for this app), then where a change came from, then how
        its body is framed."""
        host = _host_of(self.headers.get("Host") or "")
        if host not in ALLOWED_HOSTS:
            self._refuse(403, "this address is not one the app answers on")
            return True
        if method == "POST":
            origin = self.headers.get("Origin")
            if origin is not None and _host_of(origin) != host:
                self._refuse(403, "a change comes from the app's own page")
                return True
        if USER_HEADER and urlparse(self.path).path.startswith("/api/") and not _REQUEST.user:
            # Before the body's checks, and read only to be thrown away: a
            # person who is not signed in is not read from. Static files stay
            # open so the proxy's own page and the app's shell load.
            self._refuse(401, "sign in")
            return True
        if method != "POST":
            return False
        if READ_ONLY and urlparse(self.path).path not in READ_ONLY_POSTS:
            self._refuse(403, _READ_ONLY_SAYS)
            return True
        if not (self.headers.get("Content-Type") or "").lower().startswith("application/json"):
            self._refuse(415, "a change is sent as JSON")
            return True
        if self.headers.get("Transfer-Encoding") is not None or self.headers.get("Content-Length") is None:
            # A chunked body has no length to hold to the limit.
            self._refuse(411, "a change is sent with its length")
            return True
        raw = self.headers.get("Content-Length").strip()
        if not (raw.isascii() and raw.isdigit()):
            self._refuse(400, "the length of the change is not a number")
            return True
        if len(raw) > _LENGTH_DIGITS or int(raw) > MAX_BODY:
            self._refuse(413, "larger than the app reads (64 MB)")
            return True
        return False

    def _handle(self, method: str) -> None:
        # Cleared in a finally: a request that raised must not leave its
        # person's name for the next one this thread answers.
        try:
            _REQUEST.user = self._user() if USER_HEADER else ""
            self._answer(method)
        finally:
            _REQUEST.user = ""

    def _answer(self, method: str) -> None:
        if TEAM is not None and method == "GET" and urlparse(self.path).path == "/healthz":
            # Before the checks: a platform's probe comes with the replica's
            # own address and no one's name. It says nothing of the estate.
            self._send(200, b"ok", "text/plain; charset=utf-8")
            return
        if self._refuse_request(method):
            return
        parsed = urlparse(self.path)
        # The answers that are not JSON: a picture.
        if method == "GET" and parsed.path in ("/api/svg", "/api/adopt/picture"):
            try:
                with _reading(parsed.path):
                    svg = (api_svg if parsed.path == "/api/svg" else api_adopt_picture)(parse_qs(parsed.query))
            except ApiError as exc:
                self._json(exc.status, {"error": _scrub(exc.message)})
                return
            except (ModelError, ViewError) as exc:
                self._json(409, {"error": _scrub(str(exc))})
                return
            self._send(200, svg.encode("utf-8"), "image/svg+xml; charset=utf-8")
            return
        # The other: the estate as a file to save.
        if method == "GET" and parsed.path == "/api/export/estate":
            try:
                with _reading(parsed.path):
                    body, content_type, file_name = api_export_estate(parse_qs(parsed.query))
            except ApiError as exc:
                self._json(exc.status, {"error": _scrub(exc.message)})
                return
            except ModelError as exc:
                self._json(409, {"error": _scrub(str(exc))})
                return
            self._send(200, body, content_type, attachment=file_name)
            return
        route = ROUTES.get((method, parsed.path))
        if TEAM is not None and method == "POST" and parsed.path in TEAM_OFF:
            self._refuse(409, "not available on a team server")
            return
        if route is not None:
            try:
                body = {}
                if method == "POST":
                    length = int(self.headers.get("Content-Length"))
                    if length:
                        try:
                            body = json.loads(self.rfile.read(length).decode("utf-8"))
                        except ValueError:  # not UTF-8, or not JSON
                            raise ApiError("the change is not JSON") from None
                        if not isinstance(body, dict):
                            raise ApiError("the change is a JSON object")
                if method == "GET":
                    with _reading(parsed.path), _held_still():
                        answer = route(parse_qs(parsed.query), body)
                elif TEAM is not None and parsed.path not in TEAM_OWN:
                    # The body is read by now, so a slow sender holds up no one.
                    with _TEAM_LOCK:
                        self._json(200, _saved_for_the_team(
                            parsed.path, lambda: route(parse_qs(parsed.query), body)))
                    return
                else:
                    answer = route(parse_qs(parsed.query), body)
                self._json(200, answer)
            except ApiError as exc:
                self._json(exc.status, dict(exc.more, error=_scrub(exc.message)))
            except team_module.TeamError as exc:
                # An ignored name is the person's to change; the rest is not.
                said = {"error": _scrub(str(exc))}
                if method == "POST" and parsed.path not in TEAM_OWN:
                    said["saved"] = False
                if isinstance(exc, team_module.Ignored):
                    self._json(409, said)
                    return
                # The person's page was the only place that said why, and it is
                # whoever runs the server who can do something about it.
                _LOG.warning("%s", said["error"])
                self._json(503, said)
            except (ModelError, ArchetypeError, ViewError, importer.ImportError_) as exc:
                self._json(409, {"error": _scrub(str(exc))})
            except Exception as exc:  # noqa: BLE001
                traceback.print_exc()
                # Pinned, the exception's text stays in the log: it names
                # paths and modules of the server, not of the person asking.
                self._json(500, {"error": "the app could not do that; the reason is in its log"
                                 if PINNED else "%s: %s" % (type(exc).__name__, exc)})
            return
        if method == "POST":
            self._refuse(404, "no such endpoint")
            return
        self._serve_static(parsed.path)

    def _serve_static(self, path: str) -> None:
        rel = unquote(path).lstrip("/") or "index.html"
        target = (WEB_DIR / rel).resolve()
        try:
            target.relative_to(WEB_DIR.resolve())
        except ValueError:
            self._json(403, {"error": "forbidden"})
            return
        if target.is_dir() or not target.exists():
            self._json(404, {"error": "not found"})
            return
        ctype = mimetypes.guess_type(str(target))[0] or "application/octet-stream"
        if ctype.startswith("text/") or ctype in ("application/javascript", "application/json"):
            ctype += "; charset=utf-8"
        body = target.read_bytes()
        if target.suffix == ".svg" and "icons" in target.relative_to(WEB_DIR.resolve()).parts:
            body = icons_module.sized(body)
        self._send(200, body, ctype)

    def do_GET(self):  # noqa: N802
        self._handle("GET")

    def do_HEAD(self):  # noqa: N802
        self._handle("GET")

    def do_POST(self):  # noqa: N802
        self._handle("POST")


def main(argv: Optional[List[str]] = None) -> int:
    global REPO_ROOT, PINNED, USER_HEADER, DRAFTS, READ_ONLY, TEAM
    parser = argparse.ArgumentParser(description="Architecture model app (local).")
    parser.add_argument("--port", type=int, default=8020)
    parser.add_argument(
        "--host",
        default="127.0.0.1",
        help="loopback by default; there is no authentication here. A name other than "
        "loopback is answered on, and any other name the app is reached by needs --allow-host",
    )
    parser.add_argument(
        "--allow-host",
        action="append",
        default=[],
        metavar="NAME",
        help="another host name the app answers on (repeatable); requests with any other "
        "Host header are refused",
    )
    parser.add_argument(
        "--pinned",
        action="store_true",
        help="serve only the estate opened at start: no opening, starting or joining another, "
        "no folder read by name, no save into the shared library, no git (so no history, log or "
        "changes between revisions), and errors' text kept in the log",
    )
    parser.add_argument(
        "--catalog-read-only",
        action="store_true",
        help="save drafts of diagrams and refuse every other change (403), where the catalog changes by an "
        "approved proposal and not from the app",
    )
    parser.add_argument(
        "--user-header",
        default=None,
        metavar="NAME",
        help="the request header a sign-in proxy puts the person's name in; /api requests "
        "without it are refused (401). Needs --pinned: trust it only behind that proxy",
    )
    parser.add_argument(
        "--root",
        help="the model to open, as `terrane --root` takes it (defaults to this checkout); "
        "90_EXAMPLE/thurman-health is the second example estate",
    )
    parser.add_argument("--drafts", help="a folder of draft diagrams outside the estate, which the canvas opens "
                                         "by id and keeps in the estate only when asked")
    parser.add_argument(
        "--team-base",
        default=None,
        metavar="BRANCH",
        help="serve a team: --root is a clone, and each save is a commit in the person's name, pushed "
        "before it is answered. This is the branch their work is reviewed into (default main). "
        "Needs --pinned and --user-header",
    )
    parser.add_argument(
        "--team-working",
        default=None,
        metavar="BRANCH",
        help="serve a team, as --team-base does: the branch the saves are pushed to (default terrane/working)",
    )
    args = parser.parse_args(argv)
    if args.user_header is not None and not args.user_header.strip():
        # Given and blank, as `--user-header "$HEADER"` is with the variable
        # unset: taken as no header, the app started with no sign-in gate
        # at all, and said nothing.
        print("--user-header names no header: give the header the sign-in proxy sets, or leave "
              "the option out.", file=sys.stderr)
        return 2
    if args.user_header is not None and not args.pinned:
        # An app that can open any folder is not one reached through the
        # proxy alone, so its header would be anyone's to forge.
        print("--user-header needs --pinned: the header is trusted only when the app serves "
              "one estate behind the proxy.", file=sys.stderr)
        return 2
    for_a_team = args.team_base is not None or args.team_working is not None
    if for_a_team and not (args.pinned and args.user_header):
        print("--team-base and --team-working need --pinned and --user-header: a team server serves one "
              "estate, and each save is a commit in the name the sign-in proxy gives.", file=sys.stderr)
        return 2
    if for_a_team and args.drafts:
        print("--drafts is not for a team server: a draft is kept outside the repository, and a team "
              "server keeps nothing there.", file=sys.stderr)
        return 2
    if for_a_team and args.catalog_read_only:
        # Get latest and Propose are changes too, so the page offered both
        # and the server refused them, with every save.
        print("--catalog-read-only is not for a team server: people save into the estate there, and it "
              "would refuse every save, Get latest and Propose.", file=sys.stderr)
        return 2
    if any(name is not None and not name.strip() for name in (args.team_base, args.team_working)):
        print("--team-base and --team-working each name a branch: give the name, or leave the option "
              "out.", file=sys.stderr)
        return 2
    ALLOWED_HOSTS.update(_host_of(name) for name in [args.host] + args.allow_host)
    PINNED = args.pinned
    READ_ONLY = args.catalog_read_only
    USER_HEADER = (args.user_header or "").strip()
    if args.drafts:
        DRAFTS = Path(args.drafts).resolve()
    if args.root:
        # An estate kept inside the repository is a root of its own -- its
        # model and its views -- served by this checkout's engine and app.
        # Everything the server reads or writes is found from REPO_ROOT at
        # call time, so naming the root here is the whole of it.
        REPO_ROOT = Path(args.root).resolve()

    # The hints below name the installed command and no folder of the
    # repository's: this file ships inside the package and is started by
    # `terrane app`, and the note for an empty model once sent a pip user
    # to `../90_EXAMPLE/csv`, which only a clone has.
    try:
        model, views = _load_all()
    except Exception as exc:  # noqa: BLE001
        print("The model did not load: %s" % exc, file=sys.stderr)
        print("Run `terrane validate` in %s for what to fix, then start the app again." % REPO_ROOT,
              file=sys.stderr)
        return 1

    if for_a_team:
        why = _library_not_committed()
        if why:
            print(why, file=sys.stderr)
            return 1
        usual = team_module.Settings()
        try:
            working = team_module.Working(REPO_ROOT, team_module.Settings(
                base=(args.team_base or usual.base).strip(), working=(args.team_working or usual.working).strip()))
            working.check()
            TEAM = working
        except team_module.TeamError as exc:
            print("The team server did not start: %s" % exc, file=sys.stderr)
            return 1

    entities = sum(len(v) for v in model.entities.values())
    print("Architecture model app")
    print("  estate  %s" % REPO_ROOT)
    print("  model   %d entities, %d views" % (entities, len(views)))
    if not entities:
        print("  note    the model is empty. Bring in an inventory with Import in the app, or in")
        print("          the estate's folder with `terrane adopt <a spreadsheet>` or")
        print("          `terrane import csv --from <a folder of CSVs>`.")
        print("  sample  an inventory to try it with:")
        print("          %s" % sample_inventory())
    print("")
    print("  http://%s:%d" % (args.host, args.port))
    if TEAM is not None:
        # The address it listens on is no name people type, when it is all of them.
        names = ["127.0.0.1", "localhost", "::1"]
        for name in map(_host_of, [args.host] + args.allow_host):
            if name not in names + ["0.0.0.0", "::", ""]:
                names.append(name)
        print("  answers on %s; a request for any other name is refused (403)" % ", ".join(names))
        if len(names) == 3:
            print("  note    nobody can reach it by another name: give the one people type to --allow-host "
                  "(TERRANE_ALLOW_HOST).")
    elif _host_of(args.host) not in ("127.0.0.1", "localhost", "::1"):
        print("  note    other names the app is reached by need --allow-host NAME.")
    print("")
    server = Server((args.host, args.port), Handler)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nstopped")
    finally:
        server.server_close()
        # An upload staged and never brought in or adopted, its tab closed
        # mid-review, was left in the temporary folder for good.
        for token in list(_STAGED):
            _unstage(token)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
