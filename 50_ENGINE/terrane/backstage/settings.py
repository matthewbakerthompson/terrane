"""The settings an estate keeps for Backstage and the errors a read raises."""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any, Dict, NamedTuple, Optional, Tuple

from ..loader import read_data_file
from ..schema import STATUS

#: The annotation that carries a record's Terrane id on a Backstage entity.
ID_ANNOTATION = "architecture-as-code/id"
#: Marks an entity the export made for itself (the Component that holds its
#: pages), which is no software component of anyone's.
MADE_ANNOTATION = "architecture-as-code/made-by-export"
#: The environment variable the URL reader takes a bearer token from.
TOKEN_ENV = "BACKSTAGE_TOKEN"

#: The folder under `60_SOURCES/` an estate keeps its Backstage settings in.
SOURCE_FOLDER = "backstage"

#: Backstage's `spec.lifecycle` is free text; these are the usual values and
#: the model status each reads as. A `lifecycles` block in `source.yaml`
#: replaces the whole map, so an estate's own words never meet ours halfway.
DEFAULT_LIFECYCLES: Dict[str, str] = {
    "experimental": "Proposed",
    "production": "Active",
    "deprecated": "Deprecated",
    "proposed": "Proposed",
    "planned": "Planned",
    "active": "Active",
    "retired": "Retired",
}

_DEFAULT_PUBLISH = ("Group", "Domain", "System", "API")


class CatalogError(Exception):
    """A catalog could not be read; the message is one sentence fit to print."""


class SettingsError(CatalogError):
    """A settings file holds a word nothing can use; the message names it and what is allowed."""


class Settings(NamedTuple):
    namespace: str
    lifecycles: Dict[str, str]
    publish: Tuple[str, ...]
    app_url: str
    #: The org unit or Group that owns the pages `--docs` writes.
    docs_owner: str = ""


def load_settings(folder: Path) -> Settings:
    """Settings from `<folder>/source.yaml`; a missing folder or file gives the defaults."""
    path = Path(folder) / "source.yaml"
    data: Any = read_data_file(path) if path.exists() else None
    if not isinstance(data, dict):
        data = {}
    lifecycles = data.get("lifecycles")
    if isinstance(lifecycles, dict) and lifecycles:
        lifecycles = {str(k).strip().lower(): str(v) for k, v in lifecycles.items()}
        # A status no record can hold would be written into the model by a
        # pull and fail its validation there, far from the file that said it.
        for word, status in lifecycles.items():
            if status not in STATUS:
                raise SettingsError("%s: lifecycle \"%s\" maps to \"%s\", which is not a status; use one of %s"
                                    % (path, word, status, ", ".join(STATUS)))
    else:
        lifecycles = dict(DEFAULT_LIFECYCLES)
    publish = data.get("publish")
    if isinstance(publish, list) and publish:
        publish = tuple(str(k) for k in publish)
        for kind in publish:
            if kind not in _DEFAULT_PUBLISH:
                raise SettingsError("%s: publish names \"%s\", which the export does not write; use any of %s"
                                    % (path, kind, ", ".join(_DEFAULT_PUBLISH)))
    else:
        publish = _DEFAULT_PUBLISH
    app_url = str(data.get("app_url") or "").strip()
    # A link that is no address has Backstage refuse the whole entity, for
    # every entity the export writes.
    if app_url and not re.match(r"https?://[^/\s]+\S*$", app_url):
        raise SettingsError("%s: app_url \"%s\" is not an address; write it whole, as https://terrane.example.com/"
                            % (path, app_url))
    return Settings(
        namespace=str(data.get("namespace") or "default"),
        lifecycles=lifecycles,
        publish=publish,
        app_url=app_url,
        docs_owner=str(data.get("docs_owner") or "").strip(),
    )


def load_field_sot(path: Path) -> Dict[str, Dict[str, str]]:
    """Per-field owner by record type: `model` or `backstage`. A missing file means the model owns all."""
    if not Path(path).exists():
        return {}
    data = read_data_file(Path(path)) or {}
    if not isinstance(data, dict):
        return {}
    sot = {
        str(record_type): {str(f): str(owner).strip().lower() for f, owner in fields.items()}
        for record_type, fields in data.items()
        if isinstance(fields, dict)
    }
    # An owner word the reconciliation does not know was read as the model's
    # side by default, so a typo quietly handed a field to the wrong system.
    for record_type, fields in sot.items():
        for field, owner in fields.items():
            if owner not in ("model", "backstage"):
                raise SettingsError("%s: %s.%s names \"%s\" as its owner; use model or backstage"
                                    % (path, record_type, field, owner))
    return sot


def sample_catalog(root: Path) -> Optional[Path]:
    """The sample catalog in `60_SOURCES/backstage/`, when the estate keeps one."""
    path = Path(root) / "60_SOURCES" / SOURCE_FOLDER / "sample_catalog.json"
    return path if path.is_file() else None
