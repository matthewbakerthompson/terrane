"""The model written out as a Backstage catalog: `terrane export backstage`.

A projection of the model, never a second home for it. What it must get
right is what a Backstage refuses without much of a word: an entity with a
name or a tag outside its rules, or a Group with no `children`, is dropped
at ingestion, and an owner naming no Group is a relation to nothing.

One thing is one entity. A record a pull linked to an entity of another
name than the export would give it came from Backstage, or was there first:
it is not written out again under a second name, and whatever points at it
points at the entity it is linked to.
"""

from __future__ import annotations

import hashlib
import json
import re
import unicodedata
from pathlib import Path
from typing import Dict, List, NamedTuple, Optional, Set, Tuple
from urllib.parse import quote

from ..model import Model
from ..schema import ENTITY_TYPES
from .matching import _reference_key
from .settings import ID_ANNOTATION, SOURCE_FOLDER, Settings, load_settings

#: The longest a Backstage name or tag may be.
NAME_LIMIT = 63
#: What owns a record the model gives no owner. Backstage refuses an entity
#: with none, and a name that is plainly not a team's says why it is there.
UNOWNED = "unowned"

_KIND_OF = {"org_units": "Group", "products": "Domain", "systems": "System", "offered_interfaces": "API",
            "interfaces": "API"}


def _held(text: str, separators: str, allowed: str) -> str:
    """`text` in lower case ASCII, every run of anything outside `allowed`
    and `separators` one dash, with no separator doubled or at an end."""
    plain = unicodedata.normalize("NFKD", str(text)).encode("ascii", "ignore").decode("ascii").lower()
    plain = re.sub("[^%s%s]+" % (allowed, separators), "-", plain)
    plain = re.sub("([%s])[%s]+" % (separators, separators), r"\1", plain)
    return plain.strip(separators.replace("\\", ""))


def _cut(name: str, whole: str) -> str:
    """A name past the limit cut, with a mark of what it was: two long ids
    that differ at the end would otherwise be one entity."""
    if len(name) <= NAME_LIMIT:
        return name
    mark = hashlib.sha256(whole.encode("utf-8")).hexdigest()[:8]
    return "%s-%s" % (name[:NAME_LIMIT - 9].rstrip("-_."), mark)


def entity_name(value: str) -> str:
    """`value` as a Backstage name: letters, digits, and `-`, `_` or `.`
    one at a time between them, 63 characters at most."""
    return _cut(_held(value, r"\-_.", "a-z0-9"), str(value)) or "unnamed"


def tag(value: str) -> str:
    """`value` as a Backstage tag, or "" when nothing of it can be one."""
    return _held(value, r"\-", "a-z0-9:+#")[:NAME_LIMIT].strip("-")


def quoted(value) -> str:
    """`value` as a quoted scalar YAML reads back. As JSON writes it, but
    with its characters as themselves: JSON's escape of an emoji is two
    halves, which PyYAML, and so MkDocs, reads as two broken characters."""
    text = json.dumps(str(value), ensure_ascii=False)
    text = re.sub("[\ud800-\udfff]", "\ufffd", text)
    return re.sub("[\x7f-\x9f\u2028\u2029\ufeff\ufffe\uffff]", lambda m: "\\u%04x" % ord(m.group()), text)


def entity_yaml(entity: dict) -> str:
    """An entity as YAML. Every scalar is written as JSON writes it, which
    YAML reads back whatever is in it. A value that is nothing is left out,
    but for an empty list the caller asked for: a Group's `children` is
    required, and leaving it out had every Group refused."""
    lines: List[str] = []

    scalar = quoted

    def emit(data: dict, indent: str) -> None:
        for key, value in data.items():
            if value == [] and key == "children":
                lines.append("%s%s: []" % (indent, key))
            elif value in (None, "", [], {}):
                continue
            elif isinstance(value, dict):
                if any(v not in (None, "", [], {}) for v in value.values()):
                    lines.append("%s%s:" % (indent, key))
                    emit(value, indent + "  ")
            elif isinstance(value, list):
                lines.append("%s%s:" % (indent, key))
                for item in value:
                    if isinstance(item, dict):
                        pairs = [(k, v) for k, v in item.items() if v not in (None, "")]
                        for i, (k, v) in enumerate(pairs):
                            lines.append("%s  %s %s: %s" % (indent, " " if i else "-", k, scalar(v)))
                    else:
                        lines.append("%s  - %s" % (indent, scalar(item)))
            else:
                lines.append("%s%s: %s" % (indent, key, scalar(value)))

    emit(entity, "")
    return "\n".join(lines)


class Exported(NamedTuple):
    entities: List[dict]
    #: What a reader of the export has to know, a sentence each.
    notes: List[str]


class _Names:
    """What each record is called in Backstage, and whether the export is
    the one to write it."""

    def __init__(self, model: Model, settings: Settings) -> None:
        self.model, self.settings = model, settings
        self.namespace = settings.namespace.strip().lower() or "default"
        self._ours: Dict[Tuple[str, str], str] = {}
        taken: Set[Tuple[str, str]] = set()
        for record_type, kind in _KIND_OF.items():
            pk = ENTITY_TYPES[record_type].pk
            for record in model.all_of(record_type):
                record_id = str(record[pk])
                name = entity_name(record_id)
                if (kind, name) in taken:
                    # "A--B" and "A-B" are two ids and one Backstage name.
                    name = _cut(name + "-" * NAME_LIMIT, record_id)
                taken.add((kind, name))
                self._ours[(record_type, record_id)] = name

    def _linked(self, record_type: str, record: dict) -> str:
        """The `namespace/name` a record's `backstage_ref` names, "" when it
        has none or one of another kind than the export writes it as."""
        written = str(record.get("backstage_ref") or "").strip()
        if not written:
            return ""
        kind, key = _reference_key(written, _KIND_OF[record_type].lower(), {"metadata": {"namespace": self.namespace}})
        return key.partition(":")[2] if kind == _KIND_OF[record_type].lower() else ""

    def own(self, record_type: str, record: dict) -> str:
        return self._ours[(record_type, str(record[ENTITY_TYPES[record_type].pk]))]

    def elsewhere(self, record_type: str, record: dict) -> bool:
        """Whether Backstage already holds this record as an entity of its
        own, under a name the export would not have given it."""
        linked = self._linked(record_type, record)
        return bool(linked) and linked != "%s/%s" % (self.namespace, self.own(record_type, record))

    def ref(self, record_type: str, record_id: str) -> str:
        """The reference another entity makes to a record, "" when the
        model has no such record."""
        record = self.model.get(record_type, record_id) if record_id else None
        if record is None:
            return ""
        linked = self._linked(record_type, record) or "%s/%s" % (self.namespace, self.own(record_type, record))
        namespace, _, name = linked.rpartition("/")
        return name if namespace == self.namespace else linked


def _app_links(settings: Settings, record_type: str, record_id: str, views: Set[str]) -> List[dict]:
    """Where the app shows this record: its diagram where there is one, and
    the record itself."""
    if not settings.app_url:
        return []
    base = settings.app_url.split("#")[0]
    out = []
    view, parameter = {"systems": ("system-architecture", "system"),
                       "products": ("product-architecture", "product")}.get(record_type, ("", ""))
    if view in views:
        out.append({"url": "%s#view=%s&p_%s=%s" % (base, view, parameter, quote(record_id, safe="")),
                    "title": "Architecture diagram in Terrane", "icon": "dashboard"})
    # The record with what it touches and its details open. The model's
    # table takes no record: an address naming one opened a list of 111.
    out.append({"url": "%s#focus=%s&depth=1&id=%s" % ((base,) + (quote(record_id, safe=""),) * 2),
                "title": "Record in Terrane", "icon": "catalog"})
    return out


def entities(model: Model, settings: Settings, views: Optional[Set[str]] = None) -> Exported:
    """The entities the model publishes, in the order Backstage would want
    to meet them: teams, domains, systems, APIs. `views` are the ids of the
    views the estate has, for the links to them."""
    names, views = _Names(model, settings), set(views or ())
    publish = set(settings.publish)
    out: List[dict] = []
    elsewhere: Dict[str, int] = {}
    # Every owner written, and those that are no Group the export writes or
    # a pull has linked: a relation to nothing, which Backstage only shows
    # as a warning on each page.
    unheld: Set[str] = set()

    def owner(record: dict) -> str:
        org_id = str(record.get("owner_org_id") or "")
        org = model.get("org_units", org_id) if org_id else None
        ref = names.ref("org_units", org_id)
        if org is None:
            unheld.add(UNOWNED if not org_id else entity_name(org_id))
            return UNOWNED if not org_id else entity_name(org_id)
        if "Group" not in publish and not names._linked("org_units", org):
            unheld.add(ref)
        return ref

    def add(record_type: str, record: dict, spec: dict, tags=(), annotations: Optional[dict] = None) -> None:
        kind, record_id = _KIND_OF[record_type], str(record[ENTITY_TYPES[record_type].pk])
        if names.elsewhere(record_type, record):
            elsewhere[kind] = elsewhere.get(kind, 0) + 1
            return
        out.append({
            "apiVersion": "backstage.io/v1alpha1",
            "kind": kind,
            "metadata": {
                "name": names.own(record_type, record),
                "namespace": names.namespace if names.namespace != "default" else "",
                "title": record.get("name"),
                "description": record.get("description"),
                "tags": sorted({t for t in map(tag, tags) if t}),
                "annotations": dict({ID_ANNOTATION: record_id}, **(annotations or {})),
                "links": _app_links(settings, record_type, record_id, views),
            },
            "spec": spec,
        })

    if "Group" in publish:
        for record in model.all_of("org_units"):
            add("org_units", record, {
                "type": "team", "parent": names.ref("org_units", str(record.get("parent_org_unit_id") or "")),
                "children": []})
    if "Domain" in publish:
        for record in model.all_of("products"):
            add("products", record, {"owner": owner(record)})

    product_of: Dict[str, str] = {}
    for row in model.relation_rows("product_includes_system"):
        product_of.setdefault(str(row["system_id"]), str(row["product_id"]))

    def domain(system_id: str) -> str:
        product = model.get("products", product_of.get(system_id, ""))
        if product is None or ("Domain" not in publish and not names._linked("products", product)):
            return ""
        return names.ref("products", product_of[system_id])

    def system(system_id: str) -> str:
        record = model.get("systems", system_id) if system_id else None
        if record is None or ("System" not in publish and not names._linked("systems", record)):
            return ""
        return names.ref("systems", system_id)

    if "System" in publish:
        for record in model.all_of("systems"):
            tags = list(model.tags(record))
            if record.get("criticality"):
                tags.append("criticality-%s" % record["criticality"])
            # `lifecycle` is not in Backstage's System, which keeps it and
            # shows it nowhere; the drift report reads a status by it.
            add("systems", record,
                {"owner": owner(record), "lifecycle": entity_name(record.get("status") or "unknown"),
                 "domain": domain(str(record["system_id"]))},
                tags, {"architecture-as-code/archetype": record.get("archetype"),
                       "servicenow.com/cmdb-ci-sys-id": record.get("cmdb_ci_sys_id")})
    if "API" in publish:
        # What a system offers is Backstage's API, as it is ArchiMate's
        # application interface: one entity, in its system, whatever number
        # of connections go through it.
        for record in model.all_of("offered_interfaces"):
            add("offered_interfaces", record, {
                "type": _api_type(record), "owner": owner(record),
                "lifecycle": entity_name(record.get("status") or "unknown"),
                "system": system(str(record.get("system_id") or "")),
                "definition": record.get("specification") or record.get("description") or "See the model."})
        # A connection through an offered interface is a use of that API,
        # not an API of its own. One through none is still written as one,
        # its caller's, until it says which door it opens.
        for record in model.all_of("interfaces"):
            if model.get("offered_interfaces", str(record.get("offered_interface_id") or "")):
                continue
            add("interfaces", record, {
                "type": entity_name(record.get("protocol") or "other"), "owner": owner(record),
                "lifecycle": entity_name(record.get("status") or "unknown"),
                "system": system(str(record.get("source_system_id") or "")),
                "definition": record.get("description") or "See the model."})

    notes = []
    for kind, count in elsewhere.items():
        notes.append("%d %s%s left out: Backstage has %s already, under the name the record is linked to"
                     % (count, kind, "" if count == 1 else "s", "it" if count == 1 else "them"))
    if unheld:
        shown = sorted(unheld)
        notes.append("%d owner%s Backstage may not have a Group for: %s%s"
                     % (len(shown), "" if len(shown) == 1 else "s", ", ".join(shown[:6]),
                        ", and others" if len(shown) > 6 else ""))
    return Exported(out, notes)


def _api_type(record: dict) -> str:
    """Backstage's word for what kind of API this is: its specification
    formats where the protocol and style say one, else the protocol."""
    protocol = str(record.get("protocol") or "").lower()
    style = str(record.get("integration_style") or "")
    if protocol == "grpc":
        return "grpc"
    if protocol == "graphql":
        return "graphql"
    if style == "Event":
        return "asyncapi"
    if protocol in ("https", "http") and style in ("", "Request-response"):
        return "openapi"
    return entity_name(protocol or "other")


HEADER = ("# Generated from the model by `terrane export backstage`. Do not edit by hand.\n"
          "# The model in 10_MODEL/ is the source; this catalog is a projection of it.\n")


def settings_of(model: Model) -> Settings:
    return load_settings(Path(model.root) / "60_SOURCES" / SOURCE_FOLDER)


def write_catalog(found: List[dict], out_dir: Path) -> Path:
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    path = out_dir / "catalog-info.yaml"
    path.write_text(HEADER + "\n---\n".join(entity_yaml(e) for e in found) + "\n", encoding="utf-8")
    return path


def export_catalog(model: Model, out_dir: Path, settings: Optional[Settings] = None,
                   views: Optional[Set[str]] = None) -> Tuple[Path, List[str]]:
    """`catalog-info.yaml` in `out_dir`, by the estate's own settings unless
    given others, and what is worth saying of it."""
    found = entities(model, settings or settings_of(model), views)
    return write_catalog(found.entities, out_dir), found.notes
