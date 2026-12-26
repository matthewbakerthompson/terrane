"""A service's own `catalog-info.yaml` held against the model:
`terrane backstage check FILE...`.

It runs in the service's pipeline, where a Component under a system nobody
has heard of is one line to put right. A pull finds the same thing weeks
later, holds the Component back, and tells the architects rather than the
team. It says what a pull would say, before there is a catalog to pull from:
with the one file and the model alone, a system it cannot place is a
problem, since the model is where systems are kept, and a team it cannot
place is a warning, since Backstage is where teams are.
"""

from __future__ import annotations

import re
from pathlib import Path
from typing import Dict, List, NamedTuple, Optional, Tuple

from ..loader import ModelFileError, parse_data_text
from ..match import Matcher, normalize
from ..model import Model
from ..schema import ENTITY_TYPES
from .catalog import _normalized, _well_formed, entity_ref
from .dependencies import _listed, needs
from .export import _KIND_OF, NAME_LIMIT, _Names
from .matching import _annotation, _meta, _reference_key, _spec, _text
from .settings import ID_ANNOTATION, MADE_ANNOTATION, CatalogError, Settings

#: Backstage's own rule for a name.
_NAME = re.compile(r"[A-Za-z0-9]+([-_.][A-Za-z0-9]+)*$")


class Said(NamedTuple):
    level: str                  # "error" or "warn"
    file: str
    entity_ref: str
    message: str


def read_entities(path: Path) -> List[dict]:
    """Every entity of a `catalog-info.yaml`, which may hold several
    documents; `CatalogError` when one cannot be read."""
    try:
        text = Path(path).read_text(encoding="utf-8-sig")
    except (OSError, UnicodeDecodeError) as exc:
        raise CatalogError("%s could not be read: %s" % (path, getattr(exc, "strerror", None) or exc)) from None
    out = []
    for i, document in enumerate(re.split(r"(?m)^---[ \t]*(?:#.*)?$", text), 1):
        if not re.sub(r"(?m)^\s*#.*$", "", document).strip():
            continue
        try:
            data = parse_data_text(document, "%s, document %d" % (Path(path).name, i))
        except ModelFileError as exc:
            raise CatalogError(str(exc)) from None
        if not _well_formed(data):
            raise CatalogError("%s, document %d is no Backstage entity: it needs a kind and a metadata.name"
                               % (path, i))
        out.append(data)
    if not out:
        raise CatalogError("%s holds no entity" % path)
    return out


class _Places:
    """The model's records by what Backstage calls them."""

    def __init__(self, model: Model, settings: Settings) -> None:
        self.model = model
        names = _Names(model, settings)
        self._by_ref: Dict[str, Tuple[str, str]] = {}
        self._by_name: Dict[Tuple[str, str], List[str]] = {}
        for record_type, kind in list(_KIND_OF.items()) + [("software_components", "Component")]:
            pk = ENTITY_TYPES[record_type].pk
            for record in model.all_of(record_type):
                record_id = str(record[pk])
                # A record Backstage holds under another name is not there
                # under the export's: that name is a reference to nothing.
                if record_type != "software_components" and not names.elsewhere(record_type, record):
                    ref = "%s:%s/%s" % (kind.lower(), names.namespace, names.own(record_type, record))
                    self._by_ref.setdefault(ref, (record_type, record_id))
                written = _text(record.get("backstage_ref"))
                if written:
                    # Read as the export reads it: `cards` alone is
                    # `system:default/cards`.
                    key = _reference_key(written, kind.lower(), {"metadata": {"namespace": names.namespace}})[1]
                    self._by_ref[key] = (record_type, record_id)
                self._by_name.setdefault((kind.lower(), normalize(record.get("name") or "")), []).append(record_id)

    def find(self, ref: str, record_type: str) -> Optional[dict]:
        hit = self._by_ref.get(ref)
        if hit and hit[0] == record_type:
            return self.model.get(*hit)
        # As a pull does by its third pass: the one record of that name.
        kind, _, rest = ref.partition(":")
        ids = self._by_name.get((kind, normalize(rest.rpartition("/")[2])), [])
        return self.model.get(record_type, ids[0]) if len(ids) == 1 else None

    def nearest_system(self, name: str) -> str:
        """The system a person most likely meant, as Backstage names it."""
        matcher = Matcher((str(r["system_id"]), str(r.get("name") or "")) for r in self.model.all_of("systems"))
        close = [c for c in matcher.rank(re.sub(r"[-_.]", " ", name), limit=1) if c.score >= 0.5]
        if not close:
            return ""
        record = self.model.get("systems", close[0].id) or {}
        ref = next((r for r, hit in self._by_ref.items() if hit == ("systems", close[0].id)), "")
        return "; did you mean %s (%s)?" % (ref.rpartition("/")[2], record.get("name"))


def check(model: Model, settings: Settings, files: Dict[str, List[dict]]) -> List[Said]:
    """What is wrong or doubtful in each file's entities, in the order they
    are written."""
    places = _Places(model, settings)
    joined = {frozenset((str(r.get("source_system_id") or ""), str(r.get("target_system_id") or "")))
              for r in model.all_of("interfaces") if str(r.get("status") or "") != "Retired"}
    out: List[Said] = []
    for file, entities in files.items():
        for entity in entities:
            kind = str(entity["kind"])
            if _normalized(entity)["kind"] != kind:
                out.append(Said("error", file, entity_ref(entity), "Its kind is written %s, which Backstage refuses; "
                                                                   "write %s." % (kind, _normalized(entity)["kind"])))
    files = {file: [_normalized(e) for e in entities] for file, entities in files.items()}
    here = {entity_ref(e): e for entities in files.values() for e in entities}

    def place(key: str, record_type: str) -> Optional[dict]:
        """The record a reference is to, by the entity itself where the
        files hold it: its annotation, or its title, as a pull reads it."""
        entity = here.get(key)
        if entity is not None:
            claimed = model.get(record_type, _annotation(entity, ID_ANNOTATION))
            if claimed is not None:
                return claimed
        found = places.find(key, record_type)
        title = _text(_meta(entity).get("title")) if entity is not None else ""
        if found is None and title:
            found = places.find("%s:default/%s" % (key.partition(":")[0], title), record_type)
        return found

    def system_named(entity: dict) -> Optional[dict]:
        written = _text(_spec(entity).get("system"))
        if not written:
            return None
        kind, key = _reference_key(written, "system", entity)
        return place(key, "systems") if kind == "system" else None

    def system_of(ref: str) -> str:
        if ref in here:
            return str((system_named(here[ref]) or {}).get("system_id") or "")
        record_type = "offered_interfaces" if ref.startswith("api:") else "software_components"
        return str((places.find(ref, record_type) or {}).get("system_id") or "")

    for file, entities in files.items():
        for entity in entities:
            ref, kind, spec = entity_ref(entity), str(entity["kind"]), _spec(entity)
            if _annotation(entity, MADE_ANNOTATION):
                continue

            def say(level: str, message: str) -> None:
                out.append(Said(level, file, ref, message))

            name = str(_meta(entity).get("name"))
            if len(name) > NAME_LIMIT or not _NAME.match(name):
                say("error", "Backstage takes no such name: letters and digits, with a single -, _ or . between "
                             "them, %d characters at most." % NAME_LIMIT)
            if kind == "System":
                if place(ref, "systems") is None:
                    say("warn", "The model has no such system, and a pull never creates one%s"
                        % (places.nearest_system(str(_meta(entity).get("title") or name)) or "."))
            if kind not in ("Component", "API"):
                continue
            written = _text(spec.get("system"))
            if not written:
                say("error" if kind == "Component" else "warn",
                    "It names no system (spec.system), so nobody can tell what it is part of.")
            else:
                ref_kind, key = _reference_key(written, "system", entity)
                record = place(key, "systems") if ref_kind == "system" else None
                if record is None:
                    say("error", "Its system, %s, is not in the model%s"
                        % (written, places.nearest_system(key.rpartition("/")[2]) or "."))
                elif str(record.get("status") or "") in ("Retired", "Deprecated"):
                    say("warn", "Its system, %s, is %s." % (record.get("name"), str(record["status"]).lower()))
            owner = _text(spec.get("owner"))
            if not owner:
                say("error", "It names no owner (spec.owner).")
            else:
                ref_kind, key = _reference_key(owner, "group", entity)
                if ref_kind == "user":
                    say("error" if kind == "Component" else "warn", "It is owned by a User, and a team should own it.")
                elif ref_kind != "group":
                    say("error" if kind == "Component" else "warn",
                        "Its owner, %s, is a %s, and a Group should own it." % (owner, ref_kind))
                elif place(key, "org_units") is None:
                    say("warn", "Its owner, %s, is no org unit of the model yet; a pull brings the Group in." % owner)
            lifecycle = _text(spec.get("lifecycle"))
            if not lifecycle:
                say("error", "It has no lifecycle (spec.lifecycle).")
            elif lifecycle.lower() not in settings.lifecycles:
                say("error", 'Its lifecycle, "%s", is none the estate reads; use one of %s.'
                    % (lifecycle, ", ".join(settings.lifecycles)))
            if kind != "Component":
                continue
            for field in ("dependsOn", "dependencyOf"):
                for value in _listed(entity, field):
                    if ":" not in str(value):
                        # A stock Backstage drops every relation of an
                        # entity over one of these, with a line in its log.
                        say("error", "%s names %s without its kind, which Backstage refuses; write component:%s."
                            % (field, value, value))
            said = set()
            for need in needs(entity):
                if need.how == "Provides":
                    continue
                source, target = system_of(need.source), system_of(need.target)
                pair = frozenset((source, target))
                if source and target and source != target and pair not in joined and pair not in said:
                    said.add(pair)
                    say("warn", "It joins %s to %s, and the model records no connection between them; tell the "
                                "architects what it is." % tuple(
                                    (model.get("systems", s) or {}).get("name") or s for s in (source, target)))
    return out
