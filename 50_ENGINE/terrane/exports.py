"""Exports out of the model.

The model here is the source; everything downstream is generated. That is what
keeps Backstage from quietly becoming a second place where the truth lives.

Two targets:

* `csv` writes the metamodel v2 layout (entity tables plus a `relations/`
  folder), which is what the Collibra import path and the existing
  `scripts/validate_csvs.py` already expect. The same files zipped are what
  the app's Model page downloads (`csv_zip`).
* `backstage` writes the catalog a Backstage reads
  (`terrane.backstage.export`).
"""

from __future__ import annotations

import csv
import io
import json
import zipfile
from pathlib import Path
from typing import Dict, List, Tuple

from .model import Model
from .schema import ENTITY_TYPES, RELATION_TYPES

#: Internal bookkeeping that must not reach an export.
_INTERNAL = ("_type", "_source_file", "_source")


def _clean(record: dict) -> dict:
    return {k: v for k, v in record.items() if k not in _INTERNAL}


def _flatten(value) -> str:
    if value is None:
        return ""
    if isinstance(value, (list, tuple)):
        return ";".join(str(v) for v in value)
    if isinstance(value, bool):
        return "Yes" if value else "No"
    return str(value)


def _table(columns: List[str], rows) -> str:
    handle = io.StringIO()
    writer = csv.DictWriter(handle, fieldnames=columns, extrasaction="ignore", lineterminator="\n")
    writer.writeheader()
    for row in rows:
        writer.writerow({c: _flatten(row.get(c)) for c in columns})
    return handle.getvalue()


def csv_files(model: Model) -> List[Tuple[str, str]]:
    """The CSV export as (path, text) pairs: one file per entity type that
    has records, one per relation that has rows under `relations/`, in the
    schema's order. Written once here, so the folder `terrane export csv`
    writes and the zip the app downloads are the same files."""
    files: List[Tuple[str, str]] = []
    for type_name, entity_type in ENTITY_TYPES.items():
        records = model.all_of(type_name)
        if not records:
            continue
        columns = [entity_type.pk] + [f.name for f in entity_type.fields if f.name != entity_type.pk]
        ordered = sorted(records, key=lambda r: str(r[entity_type.pk]))
        files.append(("%s.csv" % type_name, _table(columns, (_clean(r) for r in ordered))))
    for name, spec in RELATION_TYPES.items():
        rows = model.relation_rows(name)
        if not rows:
            continue
        columns = [spec.left_column, spec.right_column] + ([spec.qualifier] if spec.qualifier else [])
        ordered = sorted(rows, key=lambda r: (str(r[spec.left_column]), str(r[spec.right_column])))
        files.append(("relations/%s.csv" % name, _table(columns, ordered)))
    return files


def export_csv(model: Model, out_dir: Path) -> List[Path]:
    """Write metamodel v2 CSVs: one file per entity, relations in `relations/`."""
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "relations").mkdir(exist_ok=True)
    written: List[Path] = []
    for rel, body in csv_files(model):
        path = out_dir / rel
        # Bytes, not text: the text mode's newline translation would turn
        # each row's end into CRLF on Windows, and the folder is committed.
        path.write_bytes(body.encode("utf-8"))
        written.append(path)
    return written


#: One timestamp for every file in the zip, as the workbook has, so the same
#: estate downloads as the same bytes.
_STAMP = (1980, 1, 1, 0, 0, 0)


def csv_zip(model: Model, folder: str = "") -> bytes:
    """The CSV export as one zip, each file under `folder/` when one is
    given, so it unpacks into a folder of its own rather than over whatever
    sits beside it."""
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as archive:
        for rel, body in csv_files(model):
            info = zipfile.ZipInfo("%s/%s" % (folder, rel) if folder else rel, date_time=_STAMP)
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = 0o644 << 16
            archive.writestr(info, body.encode("utf-8"))
    return buffer.getvalue()


def export_backstage(model: Model, out_dir: Path, views=None) -> List[Path]:
    """Write Backstage catalog entities derived from the model, by the
    estate's own settings for Backstage (`terrane.backstage.export`).
    `views` are the ids of the estate's views, for the links to them."""
    from .backstage.export import export_catalog

    return [export_catalog(model, out_dir, views=set(views or ()))[0]]


def export_json(model: Model, out_path: Path) -> Path:
    """One JSON document holding the resolved model, for downstream tooling."""
    payload = {
        "meta": dict(model.config),
        "entities": {
            name: [_clean(r) for r in model.all_of(name)]
            for name in ENTITY_TYPES
            if model.all_of(name)
        },
        "relations": {
            name: [_clean(r) for r in rows]
            for name, rows in model.relations.items()
            if rows
        },
    }
    out_path = Path(out_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(payload, indent=2, sort_keys=True), encoding="utf-8")
    return out_path
