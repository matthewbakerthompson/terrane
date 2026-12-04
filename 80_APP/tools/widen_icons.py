"""Widen the marks the app ships to the providers' whole sets.

Usage:

    python 80_APP/tools/widen_icons.py --source <dir>

`<dir>` holds the official packages unpacked side by side, as
`curate_icons.py` reads them, with these more: `gcp-legacy/` (Google
Cloud's product icons, one folder a product), `brands/package/` (the
Simple Icons npm package, its `icons/` and `data/simple-icons.json`),
`k8s/svg/` (the Kubernetes community's icons, unlabeled),
`lucide/package/icons/` (the lucide-static npm package) and
`oci-drawio.zip` (Oracle's OCI Style Guide for Drawio, as downloaded),
and `network/svg/` (the Affinity network symbols, its square blue set).

Oracle publishes its icons as a draw.io library and a Visio stencil and
not as pictures, so each is redrawn from the library: an entry is a group
of stencils, every one a path of moves, lines and curves in a square of a
hundred, with a fill and an edge, and that is an SVG said another way.

The general icons, Lucide's, are not marks: a shape carries one in white on
its tile, as it does the twenty-five the canvas began with, so they go into
`canvas/own-icons.js`, the one file both painters read, the first
twenty-five kept as they are.

`curate_icons.py` picks the marks the component library's kinds are drawn
with and writes `map.json`, which says what points at each. This adds the
rest beside them, so anything a provider publishes a mark for can be
sketched with: every AWS service and resource icon, every Azure service
icon, Google Cloud's product icons and the Simple Icons collection, each
vendor mark in its brand color. Nothing an earlier run or the curation
wrote is changed or removed; a file whose picture is already shipped under
another name is left out; and `titles.json` says what each added mark is
called, since a file's name is not always how a product is written.

A mark is a picture and is only ever drawn as one, but a file that carries
a script or reaches for another address is left out all the same.

The packages are the providers' to distribute, so they are not in this
repository; the sources and their terms are in CREDITS.md.
"""

from __future__ import annotations

import argparse
import base64
import hashlib
import html
import json
import pathlib
import re
import sys
import urllib.parse
import xml.etree.ElementTree as ET
import zipfile
import zlib

HERE = pathlib.Path(__file__).resolve()
OUT = HERE.parents[1] / "web" / "icons"

#: The ink a vendor mark is given when the collection records no color.
INK = "#3f4a5c"

_UNSAFE = re.compile(r"<script|javascript:|\son[a-z]+\s*=|<foreignObject|href\s*=\s*[\"']https?:", re.I)


def slug_of(words: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", words.lower()).strip("-")


def title_of(words: str) -> str:
    return re.sub(r"\s+", " ", re.sub(r"[_\-]+", " ", words)).strip()


def gathered(source: pathlib.Path):
    """(set, slug, title, text) for every mark the packages hold."""
    aws = source / "aws"
    for path in sorted(aws.rglob("*_48.svg")):
        parts = set(path.parts)
        if "__MACOSX" in parts or any("Dark" in p for p in path.parts):
            continue
        name = path.stem
        if name.startswith("Arch-Category_"):
            words = "category " + name[len("Arch-Category_"):-len("_48")]
        elif name.startswith("Arch_"):
            words = name[len("Arch_"):-len("_48")]
        elif name.startswith("Res_"):
            words = name[len("Res_"):-len("_48")]
        else:
            continue
        yield "aws", slug_of(words), title_of(words), path.read_text(encoding="utf-8", errors="replace")
    azure = source / "azure"
    for path in sorted(azure.rglob("*.svg")):
        if "__MACOSX" in path.parts:
            continue
        words = re.sub(r"^\d+-icon-service-", "", path.stem)
        yield "azure", slug_of(words), title_of(words), path.read_text(encoding="utf-8", errors="replace")
    for folder in ("gcp-core", "gcp-legacy"):
        for path in sorted((source / folder).rglob("*.svg")):
            if "__MACOSX" in path.parts:
                continue
            words = re.sub(r"[-_ ]?\d+(px|dp)?[-_ ]?(color|rgb)?$", "", path.stem, flags=re.I)
            yield "gcp", slug_of(words), title_of(words).title(), path.read_text(encoding="utf-8", errors="replace")
    for path in sorted((source / "gcp-category").rglob("*.svg")):
        if "__MACOSX" in path.parts:
            continue
        words = re.sub(r"[-_ ]?\d+(px|dp)?[-_ ]?(color|rgb)?$", "", path.stem, flags=re.I)
        words = re.sub(r"(?<=[a-z])(?=[A-Z])", " ", words)
        yield "gcp", "category-" + slug_of(words), title_of(words) + " (category)", path.read_text(encoding="utf-8", errors="replace")
    # Kubernetes' own, filed with the vendors' marks under its name.
    for path in sorted((source / "k8s" / "svg").glob("*.svg")):
        said = K8S.get(path.stem, path.stem)
        text = path.read_text(encoding="utf-8", errors="replace")
        # Its blue is in the drawing; the root says it too, as every vendor mark's does.
        if not re.search(r"<svg[^>]*\sfill=", text):
            text = re.sub(r"<svg(?=\s)", '<svg fill="#326CE5"', text, count=1)
        yield "brands", "k8s-" + slug_of(path.stem), "Kubernetes " + said, text
    # A network's own things, a router, a switch, a firewall: the Affinity
    # symbols, in the public domain, since Cisco publishes its icons as
    # pictures and slides and not as SVG.
    for path in sorted((source / "network" / "svg").glob("*.svg")):
        words = re.sub(r"^sq_|_blue$", "", path.stem)
        text = path.read_text(encoding="utf-8", errors="replace")
        if not re.search(r"<svg[^>]*\sfill=", text):
            text = re.sub(r"<svg(?=\s)", '<svg fill="#1565C0"', text, count=1)
        yield "brands", "net-" + slug_of(words), "Network " + title_of(words).lower(), text
    yield from oracle(source / "oci-drawio.zip")
    package = source / "brands" / "package"
    data = json.loads((package / "data" / "simple-icons.json").read_text(encoding="utf-8"))
    entries = data.get("icons", data) if isinstance(data, dict) else data
    by_slug = {}
    for entry in entries:
        slug = entry.get("slug") or re.sub(r"[^a-z0-9]", "", str(entry.get("title", "")).lower())
        by_slug[slug] = entry
    for path in sorted((package / "icons").glob("*.svg")):
        entry = by_slug.get(path.stem)
        if entry is None or not re.fullmatch(r"[a-z0-9]+", path.stem):
            continue  # not listed: withdrawn, or renamed since the data was written
        text = path.read_text(encoding="utf-8", errors="replace")
        if not re.search(r"<svg[^>]*\sfill=", text):
            text = re.sub(r"<svg\b", '<svg fill="#%s"' % (entry.get("hex") or INK.lstrip("#")), text, count=1)
        yield "brands", path.stem, str(entry.get("title") or path.stem), text


def _inflate(packed: str) -> str:
    """What draw.io deflates and base64s: a library's entry, a stencil."""
    return urllib.parse.unquote(zlib.decompress(base64.b64decode(packed), -15).decode("utf-8"))


def _number(value) -> float:
    try:
        return float(value)
    except (TypeError, ValueError):
        return 0.0


def oracle(package: pathlib.Path):
    """Oracle Cloud's icons out of its draw.io library, each drawn as an
    SVG: its stencils' paths, scaled from their square of a hundred to the
    box each sits in, in the fill and edge the library gives them. The
    words under an icon are the library's label and are left out."""
    if not package.is_file():
        return
    with zipfile.ZipFile(package) as archive:
        name = next((n for n in archive.namelist() if n.endswith("OCI Library.xml")), None)
        if name is None:
            return
        text = archive.read(name).decode("utf-8", "replace")
    found = re.search(r"<mxlibrary>(.*)</mxlibrary>", text, re.S)
    if not found:
        return
    seen = set()
    for entry in json.loads(found.group(1)):
        # The library writes a hard space as its entity, twice over.
        title = html.unescape(html.unescape(str(entry.get("title") or ""))).replace(" ", " ")
        title = re.sub(r"\s+", " ", title).strip()
        if not title:
            continue
        try:
            root = ET.fromstring(_inflate(entry["xml"]))
        except (ET.ParseError, ValueError, KeyError, zlib.error):
            continue
        cells = {c.get("id"): c for c in root.iter("mxCell")}

        def corner(cell):
            x = y = 0.0
            walked = set()
            # Up through what it sits in; a cell met twice ends the walk (a
            # cell with no id was its own parent, for ever).
            while cell is not None and id(cell) not in walked:
                walked.add(id(cell))
                geometry = cell.find("mxGeometry")
                if geometry is not None:
                    x += _number(geometry.get("x"))
                    y += _number(geometry.get("y"))
                parent = cell.get("parent")
                cell = cells.get(parent) if parent is not None else None
            return x, y

        parts, boxes = [], []
        for cell in cells.values():
            style = cell.get("style") or ""
            stencil = re.search(r"shape=stencil\(([^)]+)\)", style)
            geometry = cell.find("mxGeometry")
            if stencil is None or geometry is None:
                continue
            w, h = _number(geometry.get("width")), _number(geometry.get("height"))
            if w <= 0 or h <= 0:
                continue
            x, y = corner(cell)
            try:
                shape = ET.fromstring(_inflate(stencil.group(1)))
            except (ET.ParseError, ValueError, zlib.error):
                continue
            sw, sh = _number(shape.get("w")) or 100.0, _number(shape.get("h")) or 100.0
            look = dict(pair.split("=", 1) for pair in style.split(";") if "=" in pair)
            fill, edge = look.get("fillColor", "none"), look.get("strokeColor", "none")
            if not re.fullmatch(r"#[0-9A-Fa-f]{3,8}|none", fill) or not re.fullmatch(r"#[0-9A-Fa-f]{3,8}|none", edge):
                continue
            for path in shape.iter("path"):
                d = []
                for op in path:
                    px = lambda key: "%.2f" % (x + _number(op.get(key)) * w / sw)  # noqa: E731
                    py = lambda key: "%.2f" % (y + _number(op.get(key)) * h / sh)  # noqa: E731
                    if op.tag == "move":
                        d.append("M%s %s" % (px("x"), py("y")))
                    elif op.tag == "line":
                        d.append("L%s %s" % (px("x"), py("y")))
                    elif op.tag == "curve":
                        d.append("C%s %s %s %s %s %s" % (px("x1"), py("y1"), px("x2"), py("y2"), px("x3"), py("y3")))
                    elif op.tag == "close":
                        d.append("Z")
                if d:
                    parts.append('<path d="%s" fill="%s" stroke="%s"/>' % (" ".join(d), fill, edge))
            boxes.append((x, y, x + w, y + h))
        if not parts:
            continue
        x1, y1 = min(b[0] for b in boxes), min(b[1] for b in boxes)
        x2, y2 = max(b[2] for b in boxes), max(b[3] for b in boxes)
        said = title.split(" - ", 1)[-1].strip()
        slug = "oci-" + slug_of(said)
        if slug in seen or slug == "oci-":
            slug = "oci-" + slug_of(title)
        if slug in seen:
            continue
        seen.add(slug)
        yield ("brands", slug, "Oracle Cloud " + said,
               '<svg fill="#C74634" xmlns="http://www.w3.org/2000/svg" viewBox="%.2f %.2f %.2f %.2f">%s</svg>\n'
               % (x1, y1, x2 - x1, y2 - y1, "".join(parts)))


#: What each of Kubernetes' icons is, by its file's short name.
K8S = {
    "pod": "Pod", "deploy": "Deployment", "svc": "Service", "ing": "Ingress", "cm": "ConfigMap", "secret": "Secret",
    "ns": "Namespace", "pv": "Persistent Volume", "pvc": "Persistent Volume Claim", "sts": "StatefulSet",
    "ds": "DaemonSet", "rs": "ReplicaSet", "job": "Job", "cronjob": "CronJob", "hpa": "Horizontal Pod Autoscaler",
    "vpa": "Vertical Pod Autoscaler", "node": "Node", "sa": "Service Account", "role": "Role", "rb": "Role Binding",
    "c-role": "Cluster Role", "crb": "Cluster Role Binding", "crd": "Custom Resource Definition", "ep": "Endpoints",
    "netpol": "Network Policy", "quota": "Resource Quota", "limits": "Limit Range", "psp": "Pod Security Policy",
    "sc": "Storage Class", "vol": "Volume", "etcd": "etcd", "api": "API Server", "c-c-m": "Cloud Controller Manager",
    "c-m": "Controller Manager", "k-proxy": "kube-proxy", "kubelet": "kubelet", "sched": "Scheduler",
    "control-plane": "Control Plane", "group": "Group", "user": "User", "ca": "Cluster Autoscaler",
}

OWN = HERE.parents[1] / "web" / "canvas" / "own-icons.js"


def general(source: pathlib.Path) -> int:
    """Lucide's icons into `own-icons.js`, each the inside of its drawing
    on one line; what the file already names stays as it is written."""
    folder = source / "lucide" / "package" / "icons"
    if not folder.is_dir():
        return 0
    text = OWN.read_text(encoding="utf-8")
    start, end = text.index("{"), text.rindex("}")
    have = json.loads(text[start:end + 1])
    added = 0
    for path in sorted(folder.glob("*.svg")):
        if path.stem in have or not re.fullmatch(r"[a-z0-9-]+", path.stem):
            continue
        raw = path.read_text(encoding="utf-8")
        if _UNSAFE.search(raw):
            continue
        inner = re.search(r"<svg\b[^>]*>(.*)</svg>", raw, re.S)
        if not inner:
            continue
        body = re.sub(r"\s+", " ", inner.group(1)).strip()
        body = re.sub(r"\s*/>", "/>", re.sub(r">\s+<", "><", body))
        have[path.stem] = body
        added += 1
    lines = ["  %s: %s" % (json.dumps(k), json.dumps(v)) for k, v in have.items()]
    OWN.write_text(text[:start] + "{\n" + ",\n".join(lines) + "\n}" + text[end + 1:], encoding="utf-8", newline="")
    return added


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--source", required=True, help="folder with aws/, azure/, gcp-core/, gcp-legacy/, brands/package/")
    args = parser.parse_args(argv)
    source = pathlib.Path(args.source)
    if not (OUT / "map.json").is_file():
        raise SystemExit("%s has no map.json: run curate_icons.py first" % OUT)

    def picture(text: str) -> str:
        return hashlib.sha256(re.sub(r"\s+", " ", text).strip().encode("utf-8")).hexdigest()

    shipped = {}
    for folder in ("aws", "azure", "gcp", "brands"):
        for path in (OUT / folder).glob("*.svg"):
            shipped[picture(path.read_text(encoding="utf-8", errors="replace"))] = folder + "/" + path.stem
    titles_path = OUT / "titles.json"
    titles = json.loads(titles_path.read_text(encoding="utf-8")) if titles_path.is_file() else {}
    added = {"aws": 0, "azure": 0, "gcp": 0, "brands": 0}
    left = {"unsafe": 0, "shipped already": 0, "name taken": 0}
    for folder, slug, title, text in gathered(source):
        if not slug:
            continue
        if _UNSAFE.search(text):
            left["unsafe"] += 1
            continue
        key = picture(text)
        target = OUT / folder / (slug + ".svg")
        # A mark the curation ships under the collection's own name is
        # called what the collection calls it.
        if folder == "brands" and target.exists():
            titles[folder + "/" + slug] = title
        if key in shipped:
            left["shipped already"] += 1
            continue
        if target.exists():
            # Another picture under the name: the curation's, or a set that
            # says one name twice. The first stays.
            left["name taken"] += 1
            continue
        target.write_text(text, encoding="utf-8", newline="")
        shipped[key] = folder + "/" + slug
        titles[folder + "/" + slug] = title
        added[folder] += 1
    titles_path.write_text(json.dumps(dict(sorted(titles.items())), indent=0, ensure_ascii=False) + "\n",
                           encoding="utf-8", newline="")
    counts = {folder: len(list((OUT / folder).glob("*.svg"))) for folder in added}
    size = sum(p.stat().st_size for p in OUT.rglob("*.svg"))
    print("general icons added:", general(source))
    print("added:", added, "left out:", left)
    print("shipped now:", counts, "total", sum(counts.values()), "in %.1f MB" % (size / 1048576))
    return 0


if __name__ == "__main__":
    sys.exit(main())
