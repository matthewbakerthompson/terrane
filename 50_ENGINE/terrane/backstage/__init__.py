"""Backstage as a source Terrane reads.

Backstage's catalog is not the model, so nothing here writes to Backstage, and
only a pull changes the model. This module holds what the drift report starts
from: the settings in `60_SOURCES/backstage/`, the per-field owner file, a
catalog read from a file or from Backstage itself, and the reconciliation of
that catalog against the
model, four passes weakest last as `terrane.cmdb` matches, a weak match
shown and never applied; the plan a pull makes from the same matching,
which decides what would be written and writes nothing itself; and the
plan applied (`apply`), its texts built, said, drawn and written.

Three choices keep the read honest:

* a file that is no catalog at all (empty, a bare entity, a list of numbers)
  is an error with one sentence to print, because reading it as an empty
  catalog would report every record as missing from Backstage;
* an entity with no name is skipped and counted, never guessed at, so a
  half-broken export shows how much of it was lost;
* every well-formed entity of every kind is kept: which kinds and which
  namespace count is the matcher's decision, not the reader's.
"""

from __future__ import annotations

from .catalog import (ENTITIES_PATH, MAX_PAGE_BYTES, MAX_PAGES, Catalog, _base, _is_loopback, _normalized,
                      _opener, _origin, _page, _read_body, _SameOrigin, _several_documents, _well_formed,
                      fetch_catalog, left_out, read_catalog_file)
from .drift import (INTERFACES_NOT_COMPARED, DriftResult, DriftRow, _ACTIONS, _cell, _kind_of_row,
                    _rows_for, reconcile, set_aside_sentence, write_drift_csv, write_drift_markdown)
from .check import Said, check, read_entities
from .docs import MADE_ANNOTATION, SITE_NAME, build as build_docs, with_docs, write_docs
from .export import entities, entity_name, export_catalog, settings_of, write_catalog
from .matching import (KINDS, Kind, Linked, Links, _compared, _Context, _Match, _links, _match_kind, _matches, _name_match,
                       _partition, _Reference, _resolve, entity_ref, field_owner, link, links)
from .pull import (PRODUCT_NOT_PULLED, RETIRE_FRACTION, Add, Components, Held, Link, PullPlan, Retire, Update,
                   org_unit_id, plan_pull, repository_url, software_component_id)
from .apply import WriteFailed, Written, apply_plan, describe, picture, stopped, write
from .settings import (DEFAULT_LIFECYCLES, ID_ANNOTATION, SOURCE_FOLDER, TOKEN_ENV, CatalogError, Settings,
                       SettingsError, load_field_sot, load_settings, sample_catalog)
