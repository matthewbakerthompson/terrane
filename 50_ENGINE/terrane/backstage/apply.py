"""A pull's plan applied: the file texts it makes, said, drawn and written.

Three steps kept apart, so the dry run, the picture and the real run show
one set of texts. `apply_plan` builds every text and writes nothing;
`describe` says the plan in words, each record that cannot be changed here
with the reason; `write` puts the texts on the disk, new files first, and
`picture` draws them against the estate from a scratch copy of it.

A new record is a file of its own. A change to a record already in the
model goes through `records.change`, so a record in a shared file has its
own lines replaced and no other, two changes to one file are one text, and
a record an import rewrites or a shape makes is refused with the reason
rather than changed where the next import would undo it. A field Backstage
dropped is taken off the record, never written empty. And each record is
read back from the text made for it before the text is kept: a value the
YAML writer cannot carry (a title with ` #` in it reads back cut short) is
refused and said, not written wrong and planned again on every pull.
"""

from __future__ import annotations

import tempfile
from pathlib import Path
from typing import Any, Dict, List, NamedTuple, Optional, Set, Tuple

from .. import records
from ..loader import ModelFileError, parse_data_text
from ..model import Model
from ..schema import ENTITY_TYPES
from .dependencies import DEPENDS_ON, RELATIONS_FILE, USES, changed, not_ours, relations_text
from .pull import PullPlan, Retire, _flat
from .settings import ID_ANNOTATION

#: The scratch copy `picture` draws from is a folder made with this prefix,
#: and the one folder `picture` removes.
_SCRATCH = "aac-pull-"


class Written(NamedTuple):
    #: Each file the plan changes: its text before (None for a new file)
    #: and after. Only files whose text changes are here.
    files: Dict[Path, Tuple[Optional[str], str]]
    #: The records the plan cannot change here, by id, with why.
    refused: List[Tuple[str, str]]
    #: The harvested records a change moves into a file of their own, by id,
    #: with the shared file they leave.
    moved: Tuple[Tuple[str, str], ...] = ()
    #: How many dependencies the pull's relations file gains and loses.
    dependencies: Tuple[int, int] = (0, 0)


class WriteFailed(Exception):
    """Writing stopped at one file. What was written stays written: a pull
    that put files back would itself be a second write that can fail."""

    def __init__(self, written: List[Path], unwritten: List[Path], why: str) -> None:
        super().__init__(why)
        self.written = written
        self.unwritten = unwritten
        self.why = why


def _unparsed_field(text: str, fields: List[str]) -> str:
    """The first of `fields` whose own line in `text` does not parse alone,
    or "" when none can be told."""
    for line in text.splitlines():
        key = line.lstrip(" -").partition(":")[0].strip()
        if key in fields:
            try:
                parse_data_text(line.lstrip(" -"), key)
            except ModelFileError:
                return key
    return ""


def _read_back(text: str, type_name: str, record_id: str, wanted: Dict[str, Any], dropped: Set[str]) -> str:
    """Why the record in `text` would not read back saying `wanted`, without
    the fields `dropped`; "" when it would."""
    pk = ENTITY_TYPES[type_name].pk
    try:
        data = parse_data_text(text, record_id)
    except ModelFileError:
        # One line, naming the field where it can be told: the parser's own
        # message ran to several lines, under the record's, and named none.
        field = _unparsed_field(text, sorted(wanted))
        if not field:
            return "its file would not parse once written, so it is not written."
        return "its %s would not read back from its file, which would not parse, so it is not written." % field
    if isinstance(data, list):
        data = next((d for d in data if isinstance(d, dict) and str(d.get(pk)) == record_id), None)
    if not isinstance(data, dict):
        return "it would not read back from its file."
    for field, value in wanted.items():
        got = _flat(data.get(field))
        if got != _flat(value):
            return 'its %s, "%s", would read back as "%s", so it is not written.' % (field, _flat(value), got)
    for field in sorted(dropped):
        if _flat(data.get(field)):
            return "its %s would still be there after it was taken off, so it is not written." % field
    return ""


def _relative(root: Path, path: Path) -> str:
    try:
        return path.relative_to(root).as_posix()
    except ValueError:
        return str(path)


def _as_written(record_type: str, record: dict, files: Dict[Path, Tuple[Optional[str], str]]
                ) -> Tuple[Optional[dict], str]:
    """The record as its file says it, not as the model loaded it, or None
    and why it cannot be had. Loading fills in what a file leaves to
    defaults and folds a product's shape into it, and a link written from
    the loaded record wrote all of that back: the sample's Card Servicing
    gained its shape's pattern in its own `patterns` line and three layer
    fields, from one `backstage_ref`. So a file that no longer reads, or no
    longer holds the record, refuses the change rather than fall back on the
    loaded record, the very path that wrote those fields."""
    home = records.home_of(record_type, record)
    if home.path is None:
        # No file to read: `records.change` refuses it, with its reason.
        return record, ""
    try:
        text = files[home.path][1] if home.path in files else home.path.read_text(encoding="utf-8-sig")
        data = parse_data_text(text, home.path.name)
    except (OSError, UnicodeDecodeError, ModelFileError):
        return None, "%s could not be read since the model was loaded, so it is not written." % home.path.name
    pk = ENTITY_TYPES[record_type].pk
    if isinstance(data, list):
        data = next((d for d in data if isinstance(d, dict) and str(d.get(pk)) == str(record.get(pk))), None)
    if not isinstance(data, dict) or str(data.get(pk)) != str(record.get(pk)):
        return None, "%s no longer holds it; run the pull again." % home.path.name
    return data, ""


class _Change(NamedTuple):
    wanted: Dict[str, Any]
    dropped: Set[str]


def _changes(plan: PullPlan) -> Dict[Tuple[str, str], _Change]:
    """Every field the plan sets or takes off, by record, so a record linked
    and updated in one pull is changed once."""
    out: Dict[Tuple[str, str], _Change] = {}

    def at(record_type: str, record_id: str) -> _Change:
        return out.setdefault((record_type, record_id), _Change({}, set()))

    for link in plan.links:
        at(link.record_type, link.record_id).wanted["backstage_ref"] = link.entity_ref
    for update in plan.updates:
        change = at(update.record_type, update.record_id)
        if update.after:
            change.wanted[update.field] = update.after
        else:
            change.dropped.add(update.field)
    for retire in plan.retires:
        at("software_components", retire.record_id).wanted["status"] = "Retired"
    return out


def apply_plan(model: Model, root: Path, plan: PullPlan) -> Written:
    """The files `plan` changes, with their texts before and after, and the
    records it cannot change here. Reads the estate; writes nothing."""
    root = Path(root)
    files: Dict[Path, Tuple[Optional[str], str]] = {}
    refused: List[Tuple[str, str]] = []
    moved: List[Tuple[str, str]] = []
    not_added: Set[str] = set()
    # An org unit before the software components it owns, so one whose
    # owner cannot be written is not written either.
    for add in sorted(plan.adds, key=lambda a: (a.record_type != "org_units", a.record_id)):
        owner = str(add.values.get("owner_org_id") or "")
        if owner in not_added:
            refused.append((add.record_id, "its owner, %s, is not added, so neither is it." % owner))
            not_added.add(add.record_id)
            continue
        path = records.own_file(root, add.record_type, add.record_id)
        if path.exists() or path in files:
            refused.append((add.record_id, "%s is already a file, and a pull never overwrites one."
                            % _relative(root, path)))
            not_added.add(add.record_id)
            continue
        text = "\n".join(records.record_lines(add.record_type, add.record_id, add.values)) + "\n"
        why = _read_back(text, add.record_type, add.record_id, add.values, set())
        if why:
            refused.append((add.record_id, why))
            not_added.add(add.record_id)
            continue
        files[path] = (None, text)
    for (record_type, record_id), change in sorted(_changes(plan).items()):
        record = model.get(record_type, record_id)
        if record is None:
            refused.append((record_id, "it is no longer in the model."))
            continue
        entity_type = ENTITY_TYPES[record_type]
        declared = {f.name for f in entity_type.fields}
        written, why = _as_written(record_type, record, files)
        if written is None:
            refused.append((record_id, why))
            continue
        values ={k: v for k, v in written.items() if k in declared and k != entity_type.pk}
        values.update(change.wanted)
        for field in change.dropped:
            values.pop(field, None)
        # Tried on a copy, as `records.set_many` does, so a record refused
        # halfway through a shared file leaves the file's other changes.
        trial = dict(files)
        try:
            path, note = records.change(root, record_type, record_id, record, values, trial)
        except records.Refused as exc:
            refused.append((record_id, str(exc)))
            continue
        except KeyError:
            refused.append((record_id, "it is no longer where the model read it from; run the pull again."))
            continue
        why = _read_back(trial[path][1], record_type, record_id, change.wanted, change.dropped)
        if why:
            refused.append((record_id, why))
            continue
        files = trial
        if note:
            moved.append((record_id, records.home_of(record_type, record).path.name))
    dependencies = (0, 0)
    if plan.relations is not None:
        # A software component refused above is in no file, and a row naming
        # it would be a reference to nothing.
        rows = {name: [r for r in plan.relations.get(name, []) if not not_added & set(r.values())]
                for name in (DEPENDS_ON, USES)}
        dependencies = changed(model, rows)
        path = root / RELATIONS_FILE
        if any(dependencies):
            before = path.read_text(encoding="utf-8-sig") if path.exists() else None
            why = not_ours(before) if before is not None else ""
            if why:
                dependencies = (0, 0)
                refused.append((RELATIONS_FILE, "it is where a pull keeps the dependencies, and %s; move what is in "
                                                "it to another file of that folder and pull again." % why))
            else:
                files[path] = (before, relations_text(rows))
    # A change the file already says (a value written the way it reads) is
    # no file to write: the second pull of a catalog writes none.
    files = {path: texts for path, texts in files.items() if texts[0] != texts[1]}
    return Written(files, refused, tuple(moved), dependencies)


def write(written: Written) -> int:
    """Write the texts, new files first so a record that moves is never in
    neither place; returns how many. A new file is never written over one
    that appeared since the plan, nor a changed file over one that changed
    since it was read: `WriteFailed` says so, and which files were written."""
    order = sorted(written.files, key=lambda p: (written.files[p][0] is not None, str(p)))
    done: List[Path] = []
    for path in order:
        before, after = written.files[path]
        try:
            if before is None:
                path.parent.mkdir(parents=True, exist_ok=True)
                with open(path, "x", encoding="utf-8", newline="\n") as handle:
                    handle.write(after)
            else:
                if path.read_text(encoding="utf-8-sig") != before:
                    raise WriteFailed(done, order[len(done):], "%s changed since the pull read it" % path.name)
                path.write_text(after, encoding="utf-8", newline="\n")
        except OSError as exc:
            raise WriteFailed(done, order[len(done):], "%s could not be written: %s"
                              % (path.name, exc.strerror or exc)) from None
        done.append(path)
    return len(done)


_DONE = {"add": "added", "link": "linked", "update": "updated", "move": "moved"}

#: How a link the file refuses was matched, for its line.
_MATCHED_BY = {"annotation": "by the %s annotation" % ID_ANNOTATION, "name": "by its name",
               "ref": "by its backstage_ref"}


def _shown(value: str) -> str:
    return value if value else "nothing"


def _retire_line(retire: Retire, dry_run: bool) -> str:
    return "%s %s (%s is no longer in the catalog)" % ("would retire" if dry_run else "retired", retire.record_id,
                                                       retire.backstage_ref)


def describe(plan: PullPlan, written: Written, dry_run: bool) -> List[str]:
    """The plan in the voice `terrane adopt --dry-run` has: each add, link,
    update and retirement; each record that cannot be changed here, with
    why; each Component held back, with why; then the count of files."""
    refused = dict(written.refused)

    def would(verb: str) -> str:
        return "would " + verb if dry_run else _DONE[verb]

    lines: List[str] = []
    for add in plan.adds:
        if add.record_id in refused:
            lines.append("cannot add %s: %s" % (add.record_id, refused[add.record_id]))
            continue
        where = ("under %s" % add.values["system_id"] if add.record_type == "software_components"
                 else "from %s" % add.entity_ref)
        lines.append("%s %s (%s) %s" % (would("add"), add.record_id, add.values.get("name", ""), where))
    for link in plan.links:
        if link.record_id in refused:
            # Said whole on one line: under "would add ... under" that same
            # record, a bare refusal read as the record not being matched.
            why = refused[link.record_id].rstrip(".") + "."
            lines.append("cannot link %s to %s in its file: %s For this pull it is matched all the same, %s."
                         % (link.record_id, link.entity_ref, why, _MATCHED_BY.get(link.how, "by name or annotation")))
        else:
            lines.append("%s %s to %s" % (would("link"), link.record_id, link.entity_ref))
    for update in plan.updates:
        if update.record_id in refused:
            lines.append("cannot update %s %s: %s" % (update.record_id, update.field, refused[update.record_id]))
        else:
            lines.append("%s %s %s from %s to %s" % (would("update"), update.record_id, update.field,
                                                     _shown(update.before), _shown(update.after)))
    for retire in plan.retires:
        if retire.record_id in refused:
            lines.append("cannot retire %s: %s" % (retire.record_id, refused[retire.record_id]))
        else:
            lines.append(_retire_line(retire, dry_run))
    if dry_run and plan.needs_confirm:
        lines.append("This would retire %d of %d software components; the pull will need --confirm-retire."
                     % plan.retire_of)
    for record_id, shared in written.moved:
        lines.append("%s %s out of %s into a file of its own, which the next import leaves alone"
                     % (would("move"), record_id, shared))
    if RELATIONS_FILE in refused:
        lines.append("cannot write %s: %s" % (RELATIONS_FILE, refused[RELATIONS_FILE]))
    for count, verb in zip(written.dependencies, ("add", "remove")):
        if count:
            said = "would %s" % verb if dry_run else {"add": "added", "remove": "removed"}[verb]
            lines.append("%s %d dependenc%s of the software components in %s"
                         % (said, count, "y" if count == 1 else "ies", RELATIONS_FILE))
    for held in plan.held:
        lines.append("held back %s: %s" % (held.entity_ref, held.reason))
    lines.extend(plan.notes)
    count = len(written.files)
    lines.append("%d file(s) %s" % (count, "would be written" if dry_run else "written"))
    if not dry_run and count:
        lines.append("Run terrane validate, then terrane diff to see the change.")
    return lines


def stopped(plan: PullPlan, written: Written) -> List[str]:
    """What a pull that needs `--confirm-retire` and was not given it says:
    the whole plan as the dry run says it, then, last, the sentence that
    nothing was written. The retirements alone once hid what else
    `--confirm-retire` would let through."""
    return describe(plan, written, True) + [
        "Nothing was written: this would retire %d of %d software components. Run again with --confirm-retire "
        "if the catalog is whole." % plan.retire_of]


def picture(root: Path, written: Written, out: Path) -> Path:
    """The change drawn against the estate, saved at `out`: the texts are
    written into a scratch copy of the estate, and `changes_between` draws
    the difference. The estate itself is not touched; the copy is removed
    by the exact path `mkdtemp` gave it."""
    from ..diff_picture import changes_between
    from ..draw.browser import _remove_own
    from ..join import estate_copy

    root = Path(root)
    scratch = Path(tempfile.mkdtemp(prefix=_SCRATCH))
    try:
        place = estate_copy(root, scratch)
        for path, (_before, after) in written.files.items():
            target = place / path.relative_to(root)
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(after, encoding="utf-8", newline="\n")
        drawing = changes_between(root, place, since="before the pull", until="after it")
        return drawing.save(out)
    finally:
        _remove_own(scratch, _SCRATCH)
