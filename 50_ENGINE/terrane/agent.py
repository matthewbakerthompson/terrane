"""What an agent may do with a catalog: read it, draw from it, and propose
to it. Never write to it.

The catalog is the asset. A model that draws a box nobody recorded, or
adds a second ledger beside the first because it was named a little
differently, spoils every picture drawn after. So each tool here returns
ids and takes ids: a drawing is of records that are there, and a new
record is a proposal a person approves somewhere else. Nothing in this
module writes under the estate's root.

The functions return plain dicts and know nothing of MCP
(`terrane.mcp_server` serves them), so they are tested, and usable from
Python, without the SDK.
"""

from __future__ import annotations

import datetime
import hashlib
import inspect
import json
import re
import tempfile
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence

from . import impact as impact_module
from . import search as search_module
from .diagram_kinds import KINDS
from .estate import CONFIG, views_of
from .jsonschema import ID_PATTERN
from .loader import read_data_file
from .model import load
from .schema import ENTITY_TYPES, RELATION_TYPES

#: How far a walk of what depends on a record goes. Past four hops nearly
#: everything depends on everything, and the answer stops being one.
DEPTH_MAX = 4

#: What an id is, as the schema has it.
_ID = re.compile(ID_PATTERN)

#: The org unit a sketch's unowned records are given. A drawing may have
#: one; a proposal to the catalog never does.
_PLACEHOLDER = "ORG-SKETCH"

#: The most hits one search returns. A model that asks for five thousand
#: is told it was capped, and the reply still fits in what it can read.
LIMIT_MAX = 50


class AgentError(ValueError):
    """A refusal: a plain sentence that names the fix. It is read by a
    model first and by a person after."""


def _first_sentence(text: str) -> str:
    text = " ".join(str(text or "").split())
    end = text.find(". ")
    return text if end < 0 else text[:end + 1]


def _subject(view) -> str:
    """The record type a view is about (`products`), `field:<name>` for a
    view about one value of a field, or "" for a view of the whole estate."""
    for parameter in view.parameters:
        if parameter.type:
            return parameter.type
        if parameter.field:
            return "field:%s" % parameter.field
    return ""


def describe_catalog(root: Path) -> dict:
    """The catalog's own terms: its record types with their fields and how
    many of each there are, and the views it can be drawn with."""
    root = Path(root)
    model = load(root)
    config = read_data_file(root / CONFIG) or {}
    # A field every type has, the same way, is said once. Said under each of
    # the twenty-one types, with `required: false` on every optional one,
    # the fields were two thirds of a reply of 44,000 characters that a
    # model reads at the start of every conversation.
    shared = [f for f in next(iter(ENTITY_TYPES.values())).fields
              if all(_as_said(f) in [_as_said(g) for g in e.fields] for e in ENTITY_TYPES.values())]
    everywhere = {_as_said(f) for f in shared}
    types = []
    for name, entity_type in ENTITY_TYPES.items():
        own = [f for f in entity_type.fields if _as_said(f) not in everywhere]
        types.append({"type": name, "label": entity_type.label, "id_field": entity_type.pk,
                      "count": len(model.all_of(name)), **_fields_said(own)})
    views = [{"view": v.view_id, "kind": v.kind, "subject": _subject(v), "title": v.title,
              "shows": _first_sentence(v.description)} for v in views_of(root)]
    return {"name": str(config.get("name") or ""), "every_type": _fields_said(shared), "types": types,
            "views": views}


def _as_said(field: Any) -> tuple:
    return (field.name, bool(field.required), tuple(field.enum or ()))


def _fields_said(fields: list) -> dict:
    """Fields as a model is told them: the names that must be given, the
    names that may be, and for a field that takes one of a list, the list."""
    said: Dict[str, Any] = {"required": [f.name for f in fields if f.required],
                            "optional": [f.name for f in fields if not f.required]}
    values = {f.name: list(f.enum) for f in fields if f.enum}
    if values:
        said["values"] = values
    return said


def _capped(asked: Any, most: int, default: int) -> tuple:
    """`asked` as a whole number from 1 to `most`, and whether it was cut."""
    try:
        n = int(asked)
    except (TypeError, ValueError, OverflowError):
        n = default
    if n < 1:
        n = default
    return min(n, most), n > most


def search_catalog(root: Path, query: str, type: str = "", limit: int = 10) -> dict:
    """The records `query` finds, best first, each with the id a later
    call takes.

    The engine's search is loose on purpose: a person typing two of three
    words wants the record. A model reads the first hit as the answer, and
    "Quantum Settlement Engine" finds Quality Engineering on one shared
    word. So each hit says whether it matched every word, and the result
    says so in a sentence when none did."""
    if type and type not in ENTITY_TYPES:
        raise AgentError("the catalog has no record type %r; its types are %s" % (type, ", ".join(ENTITY_TYPES)))
    limit, capped = _capped(limit, LIMIT_MAX, 10)
    index = search_module.index_of(Path(root))
    asked = len(search_module._words(index, str(query))[0])
    found = search_module.search(index, str(query), limit=limit, type_name=type or None)
    hits: List[dict] = [{"id": h.id, "type": h.type, "name": h.name, "words": list(h.words),
                         "all_words": bool(asked) and h.matched >= asked} for h in found]
    if not hits:
        said = "nothing recorded matches %r" % str(query)
    elif not any(h["all_words"] for h in hits):
        said = "nothing recorded matches every word of %r; the closest are listed" % str(query)
    else:
        said = ""
    return {"query": str(query), "hits": hits, "capped": capped, "said": said}


def _view(root: Path, view_id: str):
    views = {v.view_id: v for v in views_of(root)}
    if view_id not in views:
        raise AgentError("the catalog has no view %r; its views are %s" % (view_id, ", ".join(sorted(views))))
    return views[view_id]


def _checked_subject(model, view, subject: str) -> Dict[str, str]:
    """The view's parameter answered with `subject`, once the catalog has
    been seen to hold it. The check is made here and not left to the
    engine, so the refusal names the tool that finds the right id."""
    wanted = [p for p in view.parameters if p.type or p.field]
    if not wanted:
        if subject:
            raise AgentError("%s is a view of the whole estate and takes no subject; call it without one, or "
                             "choose a view about one record from describe_catalog" % view.view_id)
        return {}
    parameter = wanted[0]
    if parameter.field:
        values = sorted({str(r.get(parameter.field)) for t in ENTITY_TYPES for r in model.all_of(t)
                         if r.get(parameter.field) not in (None, "")})
        if subject not in values:
            raise AgentError("%s is drawn for one %s, and %r is not one recorded; they are %s"
                             % (view.view_id, parameter.field, subject, ", ".join(values) or "none"))
        return {parameter.name: subject}
    if not subject:
        raise AgentError("%s is drawn for one of the catalog's %s; find its id with search_catalog and pass it "
                         "as subject" % (view.view_id, parameter.type))
    found = model.find(subject)
    if found is None:
        raise AgentError("the catalog has no record %r; find the id with search_catalog, and if nothing recorded "
                         "matches, say so rather than draw" % subject)
    if found[0] != parameter.type:
        raise AgentError("%s is drawn for one of the catalog's %s, and %s is one of its %s"
                         % (view.view_id, parameter.type, subject, found[0]))
    return {parameter.name: subject}


def draw_view(root: Path, out_dir: Path, view: str, subject: str = "") -> dict:
    """One of the catalog's views drawn to an SVG under `out_dir`: a view
    id, and for a view about one record that record's id. Nothing else is
    taken, so nothing else can become a box, a line or a label."""
    from .quick import QuickError, render_repository

    root, out_dir = Path(root), Path(out_dir)
    found = _view(root, str(view))
    values = _checked_subject(load(root), found, str(subject or ""))
    try:
        drawings = render_repository(root, [{"use": found.view_id, "with": values} if values else found.view_id])
    except QuickError as exc:
        raise AgentError(str(exc)) from exc
    notes = [n for n in drawings.notes if not n.startswith("validate:")]
    # The engine draws every flow beside what was asked for; only the one
    # asked for is saved, under the name the engine gave it.
    name = "%s%s" % (found.view_id, "".join("--" + v for v in values.values()))
    drawing = drawings.get(name)
    if drawing is None or any(n.startswith("%s: nothing in" % found.view_id) for n in drawings.notes):
        return {"state": "empty", "notes": notes,
                "said": "%s has nothing to draw%s: no record in the catalog matches what it shows"
                        % (found.view_id, " for %s" % subject if subject else "")}
    out_dir.mkdir(parents=True, exist_ok=True)
    # Named from the engine's name for the drawing, never from the caller's
    # strings, and a field's value ("Card Servicing") made safe for a file.
    path = out_dir / (re.sub(r"[^A-Za-z0-9._-]+", "-", drawing.name) + ".svg")
    path.write_text(drawing.svg, encoding="utf-8")
    return {"state": "drawn", "name": drawing.name, "title": drawing.title, "kind": drawing.kind,
            "file": str(path), "notes": notes}


def impact_of(root: Path, record_id: str, depth: int = 2) -> dict:
    """What depends on a record and what it depends on, out to `depth`
    hops, as the app's impact page has it."""
    depth, capped = _capped(depth, DEPTH_MAX, 2)
    try:
        found = impact_module.analyze(load(Path(root)), str(record_id), max_distance=depth)
    except KeyError:
        raise AgentError("the catalog has no record %r; find the id with search_catalog" % str(record_id)) from None
    payload = impact_module.to_payload(found)
    payload["capped"] = capped
    return payload


def _outside_the_metamodel(model, records: Any, owner: str) -> List[str]:
    """Why `records` cannot be proposed as they stand, each a sentence; none
    when they are records of the catalog's own types, in its own fields,
    pointing at things that are recorded or proposed beside them.

    The engine's own reader passes over a record type it does not know
    without a word, and takes a connection's missing end as a sketch's to
    fill. That is right for a drawing and wrong here: a model that invents
    a type or an end must be told, by name."""
    if not isinstance(records, dict) or not records:
        return ["nothing proposed: records is a mapping of record type to a list of records, as "
                "describe_catalog names the types"]
    problems: List[str] = []
    proposed: Dict[str, set] = {}
    for key, rows in records.items():
        if key in ("views", "model", "landing_zone"):
            problems.append("%s is not a record: a proposal adds records and connections, and the catalog's views "
                            "and settings are its owner's" % key)
        elif key == "relations":
            if not isinstance(rows, dict):
                problems.append("relations is a mapping of relation name to rows")
        elif key not in ENTITY_TYPES:
            problems.append("the catalog has no record type %r, and a proposal cannot add one; its types are %s"
                            % (key, ", ".join(ENTITY_TYPES)))
        elif not isinstance(rows, list) or not all(isinstance(r, dict) for r in rows):
            problems.append("%s is a list of records, each a mapping of field to value" % key)
        else:
            pk = ENTITY_TYPES[key].pk
            for record in rows:
                entity_id = record.get(pk)
                if not entity_id:
                    problems.append("a record of %s needs its id, %s" % (key, pk))
                elif not isinstance(entity_id, str) or not _ID.match(entity_id):
                    # A file named for `.SYS-X` is one the loader passes
                    # over: the record was never validated and came back ready.
                    problems.append("%r is not an id: an id is capitals, digits and hyphens, as SYS-CORE-LEDGER"
                                    % (entity_id,))
                elif entity_id == _PLACEHOLDER:
                    problems.append("the id %s is the engine's placeholder for an owner nobody named, and is not "
                                    "proposed; name the org unit that owns the records" % _PLACEHOLDER)
                else:
                    proposed.setdefault(key, set()).add(str(record[pk]))
    if problems:
        return problems

    def there(type_name: str, entity_id: str) -> bool:
        return entity_id in proposed.get(type_name, ()) or model.get(type_name, entity_id) is not None

    for key, rows in records.items():
        if key == "relations":
            for name, relation_rows in rows.items():
                relation = RELATION_TYPES.get(name)
                if relation is None:
                    problems.append("the catalog has no relation %r; its relations are %s"
                                    % (name, ", ".join(RELATION_TYPES)))
                    continue
                columns = {relation.left_column: relation.left, relation.right_column: relation.right}
                allowed = set(columns) | ({relation.qualifier} if relation.qualifier else set())
                for row in relation_rows if isinstance(relation_rows, list) else [None]:
                    if not isinstance(row, dict):
                        problems.append("relations.%s is a list of rows, each a mapping" % name)
                        continue
                    for column in sorted(set(row) - allowed):
                        problems.append("relations.%s has no column %r; it has %s"
                                        % (name, column, ", ".join(sorted(allowed))))
                    for column, type_name in columns.items():
                        if not row.get(column):
                            problems.append("a row of relations.%s needs %s" % (name, column))
                        elif not there(type_name, str(row[column])):
                            problems.append("relations.%s names %s, which is neither recorded nor proposed here; "
                                            "find the id with search_catalog" % (name, row[column]))
            continue
        entity_type = ENTITY_TYPES[key]
        fields = {f.name: f for f in entity_type.fields}
        for record in rows:
            entity_id = str(record[entity_type.pk])
            existing = model.get(key, entity_id)
            if existing is not None:
                # Named so a connection may point at it. A proposal adds
                # records; one sent again with another name was dropped
                # without a word, and the person told nothing differed.
                differs = sorted(name for name, value in record.items() if name != entity_type.pk
                                 and name in fields and str(existing.get(name) or "") != str(value or ""))
                if differs:
                    problems.append("%s is recorded already, and a proposal adds records and does not change them; "
                                    "what was sent differs from the record in %s. Leave the record's fields out, or "
                                    "tell the person the change is the catalog owner's to make"
                                    % (entity_id, ", ".join(differs)))
                    continue
            for name, value in record.items():
                if name == entity_type.pk:
                    continue
                field = fields.get(name)
                plain = value is None or isinstance(value, (str, int, float, bool))
                if field is None:
                    problems.append("%s: %s has no field %r, and a proposal cannot add one; describe_catalog lists "
                                    "its fields" % (entity_id, key, name))
                elif not plain and not (isinstance(value, list) and not field.enum and not field.ref
                                        and all(isinstance(v, (str, int, float, bool)) for v in value)):
                    # Only a string was looked at, so a list holding an
                    # owner nobody recorded went past the checks below.
                    problems.append("%s: %s takes %s, not %s" % (
                        entity_id, name, "one of %s" % ", ".join(field.enum) if field.enum
                        else "the id of one of the catalog's %s" % field.ref if field.ref
                        else "a value or a list of values", type(value).__name__))
                elif (field.enum or field.ref) and value not in (None, "") and not isinstance(value, str):
                    problems.append("%s: %s takes %s, not %r" % (
                        entity_id, name, "one of %s" % ", ".join(field.enum) if field.enum
                        else "the id of one of the catalog's %s" % field.ref, value))
                elif field.enum and isinstance(value, str) and value and value not in field.enum:
                    problems.append("%s: %s is %r, which is not one of %s"
                                    % (entity_id, name, value, ", ".join(field.enum)))
                elif field.ref and isinstance(value, str) and value and not there(field.ref, value):
                    problems.append("%s: %s names %s, which is neither recorded nor proposed here; find the id "
                                    "with search_catalog" % (entity_id, name, value))
    if owner and not there("org_units", owner):
        problems.append("the catalog has no org unit %s to own what is proposed; find the owner with search_catalog"
                        % owner)
    return problems


def _errors(root: Path) -> List[str]:
    from . import validate

    return ["%s: %s" % (f.code, f.message) for f in validate.run(load(root), views_of(root)).errors]


def _plain(text: str) -> str:
    """An engine's message without the scratch folder it happened in, which
    is no use to a model and says where the server keeps its files."""
    text = re.sub(r"\S*aac-(?:propose|change)-[^\s\\/]*[\\/]", "", str(text))
    return text.replace(tempfile.gettempdir(), "").replace("--same ", "same ")


def propose_change(root: Path, out_dir: Path, records: dict, same: Optional[Dict[str, str]] = None,
                   new: Sequence[str] = (), owner: str = "", requester: str = "") -> dict:
    """New records for the catalog, checked and pictured, with nothing
    written to it. The proposal is tried on a scratch copy of the estate,
    and what comes back is one of four states: `refused` (outside the
    metamodel, or it would break the catalog), `needs_decision` (a record
    that is probably one already there, or one with no owner: a person's
    call, not the caller's), `nothing_new`, or `ready`, with a picture of
    the change and a proposal file under `out_dir` for a person to approve."""
    from .join import PROBABLY, AdoptError, change_picture, estate_copy, join_estate
    from .match import Matcher

    root, out_dir = Path(root), Path(out_dir)
    if same is not None and not isinstance(same, dict):
        return {"state": "refused", "problems": ["same is a mapping of a proposed id to the recorded id it is"]}
    if isinstance(new, (str, bytes)) or not isinstance(new or [], (list, tuple)):
        return {"state": "refused", "problems": ["new is a list of the proposed ids the person said are new"]}
    same = {str(k): str(v) for k, v in (same or {}).items()}
    new = [str(n) for n in (new or ())]
    owner = str(owner or "")
    model = load(root)
    problems = _outside_the_metamodel(model, records, owner)
    if problems:
        return {"state": "refused", "problems": problems}
    # What is recorded already is left out of what is tried: it is there to
    # be pointed at. Sent in with no owner, it made the engine's placeholder
    # org unit, and the proposal came back ready with that as all it added.
    doc: Dict[str, Any] = {}
    already: Dict[str, List[str]] = {}
    for key, rows in records.items():
        if key == "relations":
            if any(rows.values()):
                doc[key] = rows
            continue
        pk = ENTITY_TYPES[key].pk
        kept = [r for r in rows if model.get(key, str(r[pk])) is None]
        already[key] = [str(r[pk]) for r in rows if model.get(key, str(r[pk])) is not None]
        if kept:
            doc[key] = kept
    already = {t: ids for t, ids in already.items() if ids}
    if not doc:
        return {"state": "nothing_new", "already_here": already,
                "said": "everything proposed is in the catalog already; draw it with draw_view"}
    # Who owns each new record is asked of the records themselves. Left to
    # the engine, the first org unit proposed beside them took them all.
    owner_needed = [] if owner else [
        str(r[ENTITY_TYPES[t].pk]) for t, rows in doc.items() if t != "relations"
        and any(f.name == "owner_org_id" and f.required for f in ENTITY_TYPES[t].fields)
        for r in rows if not r.get("owner_org_id")]
    try:
        with tempfile.TemporaryDirectory(prefix="aac-propose-") as tmp:
            scratch = estate_copy(root, Path(tmp))
            result = join_estate(doc, scratch, owner=owner or None, source_name="the proposal", same=same or None)
            # The engine counted the errors after; they are read by name only
            # when there are some, since each reading loads the estate again.
            after = _errors(scratch) if result.errors else []
    except ValueError as exc:  # the engine's refusals are all of this kind
        return {"state": "refused", "problems": [_plain(exc)]}
    name_of = {str(r[ENTITY_TYPES[t].pk]): str(r.get("name") or r[ENTITY_TYPES[t].pk])
               for t in ENTITY_TYPES for r in doc.get(t) or []}
    probable = {entity_id: [(c.id, c.name) for c in near] for entity_id, near in result.probable.items()}
    # The engine looks for a near match among every type but org units,
    # which a sketch makes up as it goes. Proposed, a second Fraud
    # Operations is as much a duplicate as a second ledger.
    theirs = model.all_of("org_units")
    if doc.get("org_units") and theirs:
        matcher = Matcher((str(r.get("org_unit_id")), str(r.get("name") or "")) for r in theirs)
        for record in doc["org_units"]:
            entity_id = str(record["org_unit_id"])
            near = [(c.id, c.name) for c in matcher.rank(name_of[entity_id], limit=3) if c.score >= PROBABLY]
            if near:
                probable[entity_id] = near
    decide = [{"id": entity_id, "name": name_of.get(entity_id, entity_id),
               "candidates": [{"id": i, "name": n} for i, n in near]}
              for entity_id, near in probable.items() if entity_id not in same and entity_id not in new]
    if decide or owner_needed:
        return {"state": "needs_decision", "decide": decide, "owner_needed": owner_needed,
                "said": "put this to the person who asked and wait for their answer: for each record under decide, "
                        "whether it is one of the candidates (pass same) or really new (pass new); for each under "
                        "owner_needed, which org unit owns it (pass owner)"}
    # Judged on what the proposal adds: an estate with faults of its own is
    # not a reason to refuse a sound record.
    before = _errors(root) if after else []
    added_errors = [_plain(e) for e in after if e not in before]
    if added_errors:
        return {"state": "refused", "problems": added_errors}
    adds = {t: list(ids) for t, ids in result.added.items() if ids}
    if _PLACEHOLDER in adds.get("org_units", ()):
        # Every way to it found so far is closed above. Should there be
        # another, the proposal is refused rather than made ready.
        return {"state": "refused", "problems": ["the proposal leaves a record with no owner; name the org unit "
                                                 "that owns it as owner"]}
    for type_name, ids in result.skipped.items():
        already.setdefault(type_name, []).extend(i for i in ids if i not in already.get(type_name, ()))
    rows = sum(len(r) for r in result.rows_new.values())
    if not adds and not rows:
        return {"state": "nothing_new", "already_here": already,
                "said": "everything proposed is in the catalog already; draw it with draw_view"}
    # With who asked: two people proposing one thing were one proposal, in
    # the name of whoever came second.
    canonical = json.dumps(dict({"records": doc, "same": same, "owner": owner},
                                **({"requester": str(requester)} if requester else {})), sort_keys=True, default=str)
    proposal = "P-" + hashlib.sha256(canonical.encode("utf-8")).hexdigest()[:10]
    folder = out_dir / "proposals"
    folder.mkdir(parents=True, exist_ok=True)
    notes = [_plain(n) for n in result.notes]
    picture = ""
    try:
        drawing = change_picture(doc, root, owner=owner or None, source_name="the proposal", same=same or None)
    except ValueError as exc:
        notes.append("no picture: %s" % _plain(exc))
    else:
        path = folder / ("%s.svg" % proposal)
        path.write_text(drawing.svg, encoding="utf-8")
        picture = str(path)
    file = folder / ("%s.json" % proposal)
    file.write_text(json.dumps({"proposal": proposal, "records": doc, "same": same, "new": new, "owner": owner,
                                "requester": str(requester or ""), "adds": adds}, indent=2, default=str),
                    encoding="utf-8")
    return {"state": "ready", "proposal": proposal, "adds": adds, "already_here": already,
            "connections": len(adds.get("interfaces", [])) + rows, "picture": picture, "file": str(file),
            "notes": notes,
            "said": "nothing is written to the catalog: show the person the picture, and the proposal waits for "
                    "the catalog's owner to approve it"}


#: What a model reads of each tool: what comes back, when to use it, and
#: what to call first. The rules a model must keep are said here as well as
#: enforced above, since a refusal costs a turn and a sentence costs none.
TOOLS: Dict[str, str] = {
    "describe_catalog": (
        "Returns the architecture catalog's own terms: its record types with their fields and how many records "
        "of each there are, and the views it can be drawn with, each with the record type it is about (subject) "
        "or none for a view of the whole estate. A type's fields are its own, required and optional, with the "
        "values a field is limited to; the fields under every_type belong to every type as well and are not "
        "repeated. Call this first, once, to learn which views and types exist. "
        "Never name a view or a record type that is not in this list."),
    "search_catalog": (
        "Returns the records a query finds, best first, each with its id, type and name. Use it to turn what a "
        "person called something into the id every other tool takes; never guess an id. A hit with all_words "
        "false matched only some of the words and is probably not what was asked for: when `said` is not empty, "
        "tell the person nothing recorded matches and offer the closest, rather than drawing one of them as the "
        "answer."),
    "draw_view": (
        "Draws one of the catalog's views to an SVG file and returns its path and title. It draws only what is "
        "recorded: it takes a view id from describe_catalog and, for a view about one record, that record's id "
        "from search_catalog, and nothing else. It cannot add a box, a line or a label. If the person asks for "
        "something that is not recorded, say so; draw_diagram draws it as drawing, and propose_change proposes it "
        "as records. A result with state empty "
        "means the catalog holds nothing for that view. The picture is finished as it is: when the person wants "
        "to change what it shows, or to go on editing it themselves, use make_diagram from the same view."),
    "impact_of": (
        "Returns what depends on a record (downstream) and what it depends on (upstream), out to a number of "
        "hops (depth, 2 by default, 4 at most). Use it for questions such as what breaks if this goes down or "
        "what this relies on. Find the record's id with search_catalog first."),
    "propose_change": (
        "Checks new records and connections against the catalog and returns a picture of the change. It writes "
        "nothing to the catalog: a person approves every change through a pull request, so tell them it is a "
        "proposal awaiting approval and never that it was added. `records` maps a record type to a list of "
        "records in the catalog's own fields (see describe_catalog); each record carries its id, and a "
        "connection is a record of type interfaces. Search first and reuse the ids of records that exist. A "
        "result with state needs_decision is a question for the person, not for you: put each record under "
        "decide to them (is it one of the candidates, or new?) and each under owner_needed (which org unit owns "
        "it?), wait for their answer, then call again with `same`, `new` or `owner`. Never pass `same`, `new` "
        "or `owner` the person did not give. A result with state refused says why; do not rename a type or a "
        "field to get past it."),
    "make_diagram": (
        "Makes a diagram the person can go on editing, and returns its id, its picture and, as `edit`, a link "
        "that opens it on the canvas in their browser. Start it from one of the catalog's views (view, and "
        "subject where the view is about one record) or from records named by id (records, from "
        "search_catalog). Use it instead of draw_view when the person wants their own diagram, wants to change "
        "what is on one, or wants to edit it by hand. Give them the link. It is a draft kept for them, not a "
        "change to the catalog."),
    "draw_diagram": (
        "Draws a diagram from text you write, and returns its id, its picture and, as `edit`, a link that opens "
        "it on the canvas in the person's browser. Use it when the person asks for a kind of diagram, or for a "
        "picture of more than one box of things that are not recorded; what is recorded is drawn with draw_view or "
        "make_diagram. The diagram is drawing and not the catalog: nothing on it is recorded, and you must say "
        "so whenever you describe it. Give the person the link. 6 to 15 boxes read well. Always "
        "pass kind, which settles how the text is read: one of these, each with its own text. "
        + " ".join("%s (%s): %s." % (k.title, k.name, k.short) for k in KINDS.values())
        + " The skill, where you have it, holds each format in full with an example. A result with state refused "
        "says why no diagram was made. drawn false means the text is kept and the person's browser draws it from "
        "the link."),
    "change_diagram": (
        "Changes a diagram made with make_diagram or draw_diagram and draws it again. A diagram can have records "
        "on it, a text, or both. A diagram with a text (draw_diagram) is changed by sending its whole new text "
        "(text), which replaces what the old text drew. Where its shapes are not as you last drew them, because "
        "the person changed them or their browser drew them, that is refused, and you pass replace_edited true "
        "only after asking them. A diagram with records on it: put records on it (add) or take them off (remove) "
        "by id, or draw on it. A thing the catalog does not hold can be drawn as a sketch box (sketch, each with "
        "a label, and a key of your own if you want to name it) and joined to what is on the diagram with a "
        "sketch line (connect, each with from and to: a record id, or a sketch box's key or label), in the same "
        "call if you like. A diagram with a text and no records takes none of those, and text does not go in the "
        "same call as them. Any diagram can be given a new title. A sketch box or line, and whatever a text drew, "
        "is only drawing: it is not in the catalog and no other diagram shows it, and you must say so whenever "
        "you describe the diagram. When the person asks to put one thing that is not recorded on a diagram of "
        "records, ask whether they want it sketched there or proposed for the catalog, and do not choose for them; "
        "a whole diagram of things not recorded is draw_diagram's."),
    "read_diagram": (
        "Returns a diagram as it is now, with its picture: the records on it and what is only drawing; for "
        "a diagram with a text, also its text and kind, and edited true when its shapes are not as you last drew "
        "them, because the person changed them or their browser drew them. The person may have changed it on the "
        "canvas since you last saw it, so call this before you describe it or change it again after they say "
        "they edited it."),
    "promote_sketch": (
        "Proposes a sketch box on a diagram as a record of the catalog, with the sketch lines between it and "
        "systems as the connections they stand for. It is propose_change for that box, and comes back the same "
        "way: needs_decision is a question for the person (a likely duplicate, or who owns it), refused says "
        "why, ready is a proposal awaiting approval. Call it when the person says a sketch should be in the "
        "catalog. The box stays a sketch on the diagram until the proposal is approved, and then becomes the "
        "record by itself."),
    "submit_proposal": (
        "Sends a proposal that came back ready to the catalog's owner for approval, as a pull request in the "
        "catalog's repository, and returns where it is. Call it only after you have shown the person the "
        "proposal's picture and what it adds, and they have said in their own words to send it: ask them to "
        "confirm, and do not take silence or an earlier request to propose as a yes. It takes the proposal's id "
        "from propose_change and nothing else. It merges nothing: tell the person the change waits for approval. "
        "A result with state not_submitted means the catalog changed meanwhile; propose again and show them."),
}

_FUNCTIONS = {"describe_catalog": describe_catalog, "search_catalog": search_catalog, "draw_view": draw_view,
              "impact_of": impact_of, "propose_change": propose_change}


def _submit(root: Path, out_dir: Path, proposal: str, provider: str = "", sender: str = "") -> dict:
    from .submit import submit_proposal

    return submit_proposal(root, out_dir, proposal, provider=provider, sender=sender)


_FUNCTIONS["submit_proposal"] = _submit


def _diagram(name: str):
    """A diagram tool by name, found when it is called: `agent_diagram`
    imports this module, so it cannot be imported above."""
    def run(**given: Any) -> dict:
        from . import agent_diagram

        return getattr(agent_diagram, name)(**given)

    return run


_DIAGRAM_TAKES = {
    "make_diagram": ("title", "records", "view", "subject"),
    "draw_diagram": ("title", "text", "kind"),
    "change_diagram": ("diagram", "add", "remove", "title", "sketch", "connect", "remove_sketch", "text",
                       "replace_edited"),
    "read_diagram": ("diagram",),
    "diagram_panel": ("diagram",),
    "promote_sketch": ("diagram", "key", "type", "id", "fields", "owner", "requester", "same", "new"),
}
_DIAGRAM_NEEDS = {"make_diagram": ("title",), "draw_diagram": ("title", "text"), "change_diagram": ("diagram",),
                  "read_diagram": ("diagram",), "diagram_panel": ("diagram",),
                  "promote_sketch": ("diagram", "key")}
for _name in _DIAGRAM_TAKES:
    _FUNCTIONS[_name] = _diagram(_name)

#: The tools that have the canvas draw a text, and so are handed the drawer.
_DRAWS = ("draw_diagram", "change_diagram")


def call(root: Path, out_dir: Path, tool: str, arguments: Any, log: Optional[Path] = None,
         submit: Optional[str] = None, drawer: Any = None, sender: str = "") -> dict:
    """Run one tool by name, for a server. A refusal, a wrong argument or
    an unknown tool comes back as `{"state": "refused", "said": ...}` and
    never as an exception. `submit` is the provider pull requests are opened
    through, and the tool that sends a proposal is refused without it: it
    is the one tool that reaches outside the machine, so whoever starts the
    server turns it on. A model handed a stack trace retries the call,
    and handed a sentence it reads it. Where the estate and the output
    folder are is the server's to say, so neither is an argument a caller
    may pass. With `log`, every call is appended to it as a line of JSON,
    which is what the evaluation scores. `drawer` is how a diagram's text
    is drawn (`terrane.agent_text.Drawer`), the server's to give: without
    one a text is kept and drawn by the person's browser. `sender` is who
    the server knows to be calling, for the request a proposal is sent as."""
    function = _FUNCTIONS.get(str(tool))
    if function is None:
        result = {"state": "refused", "said": "there is no tool %r; the tools are %s" % (tool, ", ".join(TOOLS))}
    elif tool == "diagram_panel" and log is not None:
        # The page's own call for the drawing: run, and left out of the log,
        # where a hundred kilobytes of SVG a line would bury what a model did.
        return call(root, out_dir, tool, arguments, log=None, submit=submit)
    elif not isinstance(arguments, dict):
        result = {"state": "refused", "said": "%s takes its arguments as a mapping of name to value" % tool}
    else:
        if tool in _DIAGRAM_TAKES:
            # Found by name when called, so what each takes is said here.
            parameters = {"root": None, "out_dir": None}
            takes = list(_DIAGRAM_TAKES[tool])
            missing = [name for name in _DIAGRAM_NEEDS[tool] if name not in arguments]
        else:
            parameters = inspect.signature(function).parameters
            takes = [name for name in parameters if name not in ("root", "out_dir", "provider", "sender")]
            missing = [name for name in takes if parameters[name].default is inspect.Parameter.empty
                       and name not in arguments]
        unknown = sorted(set(arguments) - set(takes))
        if tool == "submit_proposal" and submit is None:
            result = {"state": "refused", "said": "sending a proposal is not turned on for this server (it is "
                                                  "started with --submit to allow it); the proposal is saved, "
                                                  "so tell the person it is ready and has not been sent"}
        elif unknown or missing:
            result = {"state": "refused", "said": "%s takes %s%s%s" % (
                tool, ", ".join(takes) or "no arguments",
                "; it does not take %s" % ", ".join(unknown) if unknown else "",
                "; it needs %s" % ", ".join(missing) if missing else "")}
        else:
            given = dict(arguments, root=Path(root))
            if "out_dir" in parameters:
                given["out_dir"] = Path(out_dir)
            if "provider" in parameters:
                given["provider"] = submit
            if "sender" in parameters:
                given["sender"] = sender
            if tool in _DRAWS:
                given["drawer"] = drawer
            try:
                result = function(**given)
            except AgentError as exc:
                result = {"state": "refused", "said": str(exc)}
            except (ValueError, TypeError, KeyError, AttributeError, OverflowError, OSError) as exc:
                # The engine's own refusals (a shape nobody shipped, a view
                # that selects nothing) and an argument of the wrong kind.
                # Raised, the call was never logged, and a model was shown
                # the SDK's error with a scratch path in it.
                result = {"state": "refused", "said": "%s could not do that with what it was given: %s"
                                                      % (tool, _plain(exc) or type(exc).__name__)}
    if log is not None:
        entry = {"at": datetime.datetime.now().isoformat(timespec="seconds"), "tool": str(tool),
                 "arguments": arguments, "result": result}
        log = Path(log)
        log.parent.mkdir(parents=True, exist_ok=True)
        with log.open("a", encoding="utf-8") as handle:
            handle.write(json.dumps(entry, default=str) + "\n")
    return result
