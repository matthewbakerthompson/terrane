"""Re-draws the README's pictures that the engine makes, not the app.

`screenshots.py` takes the app's; three of the README's pictures were drawn
by the engine from samples by hand, and their commands were never written
down, so they went on showing boxes sized each from its own name long after
the drawings changed (HANDOVER section 8, the diagrams' item 4). These are
those commands:

    python 80_APP/tools/engine_shots.py [name ...]

- `quick-payments-by-hosting`: the example sketch's hosting view, drawn
  with no repository (`90_EXAMPLE/quick/payments.yaml`).
- `quick-from-visio`: the Visio sample's applications page, read and drawn
  (`90_EXAMPLE/quick/sample.vsdx`).
- `diff-picture`: a change marked on the application landscape. A clone of
  this repository in a temp folder takes three edits, a fraud scoring
  service added in Payments, the authorization switch renamed and the
  Experian credit bureau removed, and `terrane.since` draws them against
  the clone's HEAD. Nothing is changed in this repository.

The PNGs land in `docs/screenshots/`, through the engine's own export (a
Chrome or Edge on the machine), at the scale `Drawing.save` uses.
"""

from __future__ import annotations

import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
sys.path.insert(0, str(REPO / "50_ENGINE"))

import terrane  # noqa: E402

OUT = REPO / "docs" / "screenshots"
QUICK = REPO / "90_EXAMPLE" / "quick"
PREFIX = "aac-shots-"


def payments_by_hosting() -> None:
    terrane.diagrams(str(QUICK / "payments.yaml"))["payments-by-hosting"].save(str(OUT / "quick-payments-by-hosting.png"))


def from_visio() -> None:
    terrane.diagrams(str(QUICK / "sample.vsdx"))["applications"].save(str(OUT / "quick-from-visio.png"))


NEW_SYSTEM = """system_id: SYS-FRAUD-SCORING
name: Fraud Scoring Service
description: Scores each authorization for fraud in the switch's time budget.
status: Planned
togaf_layer: Application
architecture_domain: Application
abstraction_level: Logical
company_domain: Payments
owner_org_id: ORG-FRAUD
criticality: High
"""


def _remove(folder: Path) -> None:
    """The clone's folder, and only that: made by `mkdtemp` under PREFIX,
    directly in the temp folder (CLAUDE.md; a computed path once emptied
    AppData\\Local). Checked before it goes; a file Windows holds a moment
    longer costs a stray temp folder and nothing more."""
    if not (folder.parent == Path(tempfile.gettempdir()) and folder.name.startswith(PREFIX)
            and folder.name != PREFIX and not folder.is_symlink()):
        raise RuntimeError("refusing to remove %s: not a %s* folder made in %s"
                           % (folder, PREFIX, tempfile.gettempdir()))
    shutil.rmtree(folder, ignore_errors=True)


def diff_picture() -> None:
    scratch = Path(tempfile.mkdtemp(prefix=PREFIX))
    try:
        clone = scratch / "repo"
        subprocess.run(["git", "-c", "core.longpaths=true", "clone", "-q", "--no-hardlinks", str(REPO), str(clone)],
                       check=True)
        subprocess.run(["git", "-C", str(clone), "config", "core.longpaths", "true"], check=True)
        systems = clone / "10_MODEL" / "systems"
        (systems / "SYS-FRAUD-SCORING.yaml").write_text(NEW_SYSTEM, encoding="utf-8")
        switch = systems / "SYS-AUTH-SWITCH.yaml"
        text = switch.read_text(encoding="utf-8")
        assert text.count("name: Authorization Switch\n") == 1
        switch.write_text(text.replace("name: Authorization Switch\n", "name: Card Authorization Switch\n"),
                          encoding="utf-8")
        (systems / "SYS-CREDIT-BUREAU.yaml").unlink()
        terrane.since(str(clone), "HEAD", view="application-landscape").save(str(OUT / "diff-picture.png"))
    finally:
        _remove(scratch)


SHOTS = {
    "quick-payments-by-hosting": payments_by_hosting,
    "quick-from-visio": from_visio,
    "diff-picture": diff_picture,
}


def main(argv=None) -> int:
    names = list(argv if argv is not None else sys.argv[1:]) or list(SHOTS)
    unknown = [n for n in names if n not in SHOTS]
    if unknown:
        print("no such picture: %s; these are %s" % (", ".join(unknown), ", ".join(SHOTS)))
        return 2
    OUT.mkdir(parents=True, exist_ok=True)
    for name in names:
        SHOTS[name]()
        print("drew", name)
    return 0


if __name__ == "__main__":
    sys.exit(main())
