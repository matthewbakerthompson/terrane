"""The architecture as TechDocs pages, beside the exported catalog:
`terrane export backstage --docs`.

A System's page in Backstage says who owns it and lists what is in it, and
nothing of what it talks to. These pages put its architecture diagram and
its connections there with no plugin installed: TechDocs, which nearly every
Backstage has, shows Markdown and pictures from the folder an entity names.

One Component holds all of the pages and every System and Domain points at
its own page in it, so Backstage builds one site and not one per system.
"""

from __future__ import annotations

import re
from pathlib import Path
from typing import Callable, Dict, List, NamedTuple, Optional, Sequence, Tuple

from ..model import Model
from .export import UNOWNED, _app_links, _Names, entity_name, quoted
from .settings import ID_ANNOTATION, MADE_ANNOTATION, Settings

#: The Component that holds the pages.
SITE_NAME = "terrane-architecture"

#: The view that draws each kind of page, and its parameter.
_VIEW = {"systems": ("system-architecture", "system"), "products": ("product-architecture", "product")}
#: The second picture of a system that has software components.
_SOFTWARE_VIEW = "system-software-components"
_FOLDER = {"systems": "systems", "products": "products"}
#: Its folder: beside the first, `x-software` was also the picture of a
#: system whose id is `X-SOFTWARE`.
_SOFTWARE_FOLDER = "software"
#: The page with the lines to add to an entity Backstage keeps itself.
_ADD_PAGE = "annotations.md"


class Docs(NamedTuple):
    #: Each file, by its path in the export's folder.
    files: Dict[str, str]
    #: (record type, id) to the page's path in the site, for the annotation.
    pages: Dict[Tuple[str, str], str]
    notes: List[str]


def _text(value) -> str:
    """Free text as Markdown shows it: nothing in it is markup, and no line
    of it starts a heading or a list."""
    flat = " ".join(str(value or "").split())
    flat = re.sub(r"([\\`*_{}\[\]|#~])", r"\\\1", flat).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
    return re.sub(r"^(\d+)([.)])", r"\1\\\2", re.sub(r"^([-+])", r"\\\1", flat))


def _address(value) -> str:
    """An address safe to be a link, or "": only a web address, and nothing
    that would end the Markdown link it is put in."""
    url = str(value or "").strip()
    return re.sub(r"[()<>|\"\s]", lambda m: "%%%02X" % ord(m.group()), url) if re.match(r"https?://\S", url) else ""


def _table(head: Sequence[str], rows: Sequence[Sequence[str]]) -> List[str]:
    return ["| %s |" % " | ".join(head), "|%s" % ("---|" * len(head))] + ["| %s |" % " | ".join(r) for r in rows] + [""]


def _draw(model: Model, subjects: Sequence[Tuple[str, str]], views: Sequence[str]
          ) -> Tuple[Dict[Tuple[str, str], str], List[str]]:
    """The picture of each (record type, id) that has a view to draw it."""
    from ..quick import render_repository

    wanted = {}
    for record_type, record_id in subjects:
        view, parameter = _VIEW[record_type]
        if view in views:
            wanted["%s--%s" % (view, record_id)] = (record_type, record_id, view, parameter)
    if _SOFTWARE_VIEW in views:
        for record_id in sorted({str(r.get("system_id") or "") for r in model.all_of("software_components")}):
            if ("systems", record_id) in subjects:
                wanted["%s--%s" % (_SOFTWARE_VIEW, record_id)] = ("software", record_id, _SOFTWARE_VIEW, "system")
    if not wanted:
        return {}, []
    drawn = render_repository(Path(model.root), [{"use": v, "with": {p: i}} for _t, i, v, p in wanted.values()])
    svgs = {(t, i): drawn[name].svg for name, (t, i, _v, _p) in wanted.items() if name in drawn}
    return svgs, [n for n in drawn.notes if ": not drawn: " in n]


def build(model: Model, settings: Settings, views: Sequence[str],
          draw: Optional[Callable] = None) -> Docs:
    """Every page and picture, written nowhere. `draw` stands in for the
    drawing, for a test of the words."""
    names = _Names(model, settings)
    systems, products = model.all_of("systems"), model.all_of("products")
    subjects = [("products", str(r["product_id"])) for r in products] + [("systems", str(r["system_id"]))
                                                                        for r in systems]
    pictures, notes = (draw or _draw)(model, subjects, views)
    page: Dict[Tuple[str, str], str] = {}
    for record_type, record_id in subjects:
        page[(record_type, record_id)] = "%s/%s" % (_FOLDER[record_type],
                                                   names.own(record_type, model.get(record_type, record_id)))
    files: Dict[str, str] = {}

    def name_of(record_type: str, record_id: str) -> str:
        record = model.get(record_type, record_id) or {}
        return _text(record.get("name") or record_id)

    def link(record_type: str, record_id: str, prefix: str = "../") -> str:
        """A link to a record's page from a page one folder down."""
        path = page.get((record_type, record_id))
        text = name_of(record_type, record_id)
        return "[%s](%s%s.md)" % (text, prefix, path) if path else text

    in_product: Dict[str, List[str]] = {}
    product_of: Dict[str, List[str]] = {}
    for row in model.relation_rows("product_includes_system"):
        product, system = str(row["product_id"]), str(row["system_id"])
        if system not in in_product.setdefault(product, []):
            in_product[product].append(system)
            product_of.setdefault(system, []).append(product)
    out_of: Dict[str, List[dict]] = {}
    into: Dict[str, List[dict]] = {}
    for record in model.all_of("interfaces"):
        out_of.setdefault(str(record.get("source_system_id") or ""), []).append(record)
        into.setdefault(str(record.get("target_system_id") or ""), []).append(record)
    data: Dict[str, List[dict]] = {}
    for row in model.relation_rows("system_reads_writes"):
        data.setdefault(str(row["system_id"]), []).append(row)
    software: Dict[str, List[dict]] = {}
    for record in model.all_of("software_components"):
        software.setdefault(str(record.get("system_id") or ""), []).append(record)

    def opening(record_type: str, record: dict, facts: Sequence[Tuple[str, str]]) -> List[str]:
        record_id = str(record.get("system_id") if record_type == "systems" else record.get("product_id"))
        lines = ["# %s" % _text(record.get("name") or record_id), ""]
        if record.get("description"):
            lines += [_text(record["description"]), ""]
        if (record_type, record_id) in pictures:
            stem = page[(record_type, record_id)]
            files["docs/%s.svg" % stem] = pictures[(record_type, record_id)]
            lines += ["![Architecture of %s](%s.svg)" % (_text(record.get("name") or record_id),
                                                         stem.rpartition("/")[2]), ""]
        for entry in _app_links(settings, record_type, record_id, set(views))[:1]:
            lines += ["[Open it in Terrane](%s)" % entry["url"], ""]
        # The id is the head: a table with an empty one draws an empty row.
        lines += _table(facts[0], [("**%s**" % k, v) for k, v in facts[1:] if v])
        return lines

    for record in systems:
        system_id = str(record["system_id"])
        lines = opening("systems", record, (
            ("Id", "`%s`" % system_id), ("Status", _text(record.get("status"))),
            ("Owner", name_of("org_units", str(record["owner_org_id"])) if record.get("owner_org_id") else ""),
            ("Criticality", _text(record.get("criticality"))), ("Hosting", _text(record.get("hosting"))),
            ("Product", ", ".join(link("products", p) for p in product_of.get(system_id, [])))))
        for title, records, end in (("What it calls", out_of.get(system_id, []), "target_system_id"),
                                    ("What calls it", into.get(system_id, []), "source_system_id")):
            lines += ["## %s" % title, ""]
            if records:
                lines += _table(("System", "How", "What for", "Status"), [
                    (link("systems", str(r.get(end) or "")), _text(r.get("protocol")),
                     _text(r.get("description") or r.get("name")), _text(r.get("status")))
                    for r in sorted(records, key=lambda r: (name_of("systems", str(r.get(end) or "")),
                                                            str(r["interface_id"])))])
            else:
                lines += ["No connection is recorded.", ""]
        if system_id in data:
            lines += ["## Data", ""]
            lines += _table(("Data", "Use"), [(name_of("data_assets", str(r["data_asset_id"])),
                                               _text(r.get("operation"))) for r in data[system_id]])
        if system_id in software:
            lines += ["## Software components", ""]
            if ("software", system_id) in pictures:
                picture = "%s/%s.svg" % (_SOFTWARE_FOLDER, names.own("systems", record))
                files["docs/%s" % picture] = pictures[("software", system_id)]
                lines += ["![Software components of %s](../%s)" % (_text(record.get("name") or system_id), picture),
                          ""]
            rows = []
            for r in software[system_id]:
                text, home, code = _text(r.get("name")), _address(r.get("catalog_url")), _address(r.get("repository_url"))
                rows.append(("[%s](%s)" % (text, home) if home else text, _text(r.get("software_type")),
                             "[code](%s)" % code if code else ""))
            lines += _table(("Component", "Type", "Repository"), rows)
        files["docs/%s.md" % page[("systems", system_id)]] = "\n".join(lines)

    for record in products:
        product_id = str(record["product_id"])
        lines = opening("products", record, (
            ("Id", "`%s`" % product_id), ("Status", _text(record.get("status"))),
            ("Owner", name_of("org_units", str(record["owner_org_id"])) if record.get("owner_org_id") else ""),
            ("Criticality", _text(record.get("criticality")))))
        lines += ["## Systems", ""]
        members = in_product.get(product_id, [])
        lines += (_table(("System", "What it is"), [
            (link("systems", s), _text((model.get("systems", s) or {}).get("description"))) for s in members])
            if members else ["No system is recorded in it.", ""])
        files["docs/%s.md" % page[("products", product_id)]] = "\n".join(lines)

    title = _title(model)
    lines = ["# %s" % _text(title), "",
             "Generated from the architecture model by `terrane export backstage --docs`: %d products and %d systems, "
             "each with its diagram and its connections." % (len(products), len(systems)), ""]
    for heading, record_type, records, pk in (("Products", "products", products, "product_id"),
                                              ("Systems", "systems", systems, "system_id")):
        if records:
            lines += ["## %s" % heading, ""]
            lines += _table(("Name", "Status", "Owner"), [
                (link(record_type, str(r[pk]), ""), _text(r.get("status")),
                 name_of("org_units", str(r["owner_org_id"])) if r.get("owner_org_id") else "")
                for r in sorted(records, key=lambda r: str(r.get("name") or "").lower())])
    files["docs/index.md"] = "\n".join(lines)

    # An entity Backstage holds under a name of its own is not the export's
    # to write, so the lines that give it its page are its team's to add.
    kept = [(t, r) for t, records in (("products", products), ("systems", systems)) for r in records
            if names.elsewhere(t, r)]
    if kept:
        lines = ["# Pages to turn on", "",
                 "Backstage keeps these under names of its own, so the export does not write them. Add the two lines "
                 "to the entity's `catalog-info.yaml`, under `metadata.annotations`, and its TechDocs tab opens on its "
                 "page here.", ""]
        for record_type, record in kept:
            pk = "product_id" if record_type == "products" else "system_id"
            lines += ["## %s" % _text(record.get("name") or record[pk]), "", "```yaml"]
            lines += ["%s: %s" % (k, quoted(v)) for k, v in
                      _annotations(settings, page[(record_type, str(record[pk]))]).items()] + ["```", ""]
        files["docs/%s" % _ADD_PAGE] = "\n".join(lines)
        notes = list(notes) + ["%d of the pages belong to entities Backstage keeps under names of its own, which need "
                               "two lines added to open on them; docs/%s has them" % (len(kept), _ADD_PAGE)]

    # Every scalar quoted, so no name can be read as YAML.
    nav = ["site_name: %s" % quoted(title), "docs_dir: docs", "plugins:", "  - techdocs-core", "nav:",
           "  - Overview: index.md"] + (["  - Pages to turn on: %s" % _ADD_PAGE] if kept else [])
    for heading, record_type, records, pk in (("Products", "products", products, "product_id"),
                                              ("Systems", "systems", systems, "system_id")):
        if records:
            nav.append("  - %s:" % heading)
            for r in sorted(records, key=lambda r: str(r.get("name") or "").lower()):
                nav.append("      - %s: %s.md" % (quoted(r.get("name") or r[pk]),
                                                  page[(record_type, str(r[pk]))]))
    files["mkdocs.yml"] = "\n".join(["# Generated by `terrane export backstage --docs`. Do not edit by hand."] + nav) + "\n"
    return Docs(files, page, notes)


def _title(model: Model) -> str:
    name = str(model.config.get("name") or "").strip() or "Terrane"
    return name if "architecture" in name.lower() else "%s architecture" % name


def _annotations(settings: Settings, path: str) -> Dict[str, str]:
    """What an entity carries for its TechDocs tab to open on its page."""
    return {"backstage.io/techdocs-entity": "component:%s/%s" % (settings.namespace.strip().lower() or "default",
                                                                 SITE_NAME),
            "backstage.io/techdocs-entity-path": "/%s/" % path}


def with_docs(found: List[dict], docs: Docs, model: Model, settings: Settings) -> List[dict]:
    """The exported entities, each System and Domain pointing at its page,
    and the Component that holds the pages."""
    namespace = settings.namespace.strip().lower() or "default"
    by_id = {record_id: path for (_type, record_id), path in docs.pages.items()}
    out = []
    for entity in found:
        annotations = entity["metadata"]["annotations"]
        path = by_id.get(annotations.get(ID_ANNOTATION)) if entity["kind"] in ("System", "Domain") else None
        if path:
            entity = dict(entity, metadata=dict(entity["metadata"], annotations=dict(annotations,
                                                                              **_annotations(settings, path))))
        out.append(entity)
    out.append({
        "apiVersion": "backstage.io/v1alpha1", "kind": "Component",
        "metadata": {"name": SITE_NAME, "namespace": namespace if namespace != "default" else "",
                     "title": _title(model),
                     "description": "The architecture of every product and system, with its diagram, from Terrane.",
                     "annotations": {"backstage.io/techdocs-ref": "dir:.", MADE_ANNOTATION: "docs"}},
        "spec": {"type": "documentation", "lifecycle": "production", "owner": docs_owner(model, settings)}})
    return out


def docs_owner(model: Model, settings: Settings) -> str:
    """Who owns the pages: the org unit or the Group `docs_owner` names."""
    if not settings.docs_owner:
        return UNOWNED
    if model.get("org_units", settings.docs_owner):
        return _Names(model, settings).ref("org_units", settings.docs_owner)
    return settings.docs_owner if re.match(r"[A-Za-z0-9:/._-]+$", settings.docs_owner) else entity_name(settings.docs_owner)


def write_docs(docs: Docs, out_dir: Path) -> Tuple[List[Path], List[Path]]:
    """The pages written under `out_dir`, and the pages found there of
    records the model no longer has, which are left for a person to remove."""
    out_dir = Path(out_dir)
    written = []
    for relative, text in docs.files.items():
        path = out_dir / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8", newline="\n")
        written.append(path)
    keep = set(written)
    stale = [p for folder in [*_FOLDER.values(), _SOFTWARE_FOLDER] for p in sorted((out_dir / "docs" / folder).glob("*")) if p not in keep]
    return written, stale
