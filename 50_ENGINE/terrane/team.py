"""The one working copy a team's server writes to, and the git it takes.

A few people share one clone, so each save is a commit under the person's own
name, pushed at once to one working branch, and that branch goes to review.
Nothing is forced: a save the remote will not take is put back, so the copy
never holds something the team cannot see. Signing in is git's own, as in
`terrane connect`.

This is the only module that runs git for a team server, so the rules for it
are kept in one place: an argument list and no shell, no prompt that nobody is
there to answer, a time limit, and the remote's address (which can carry a
token) cut from anything git says before it is raised.
"""

from __future__ import annotations

import contextlib
import logging
import os
import re
import shutil
import subprocess
import tempfile
import unicodedata
import zipfile
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable, ContextManager, FrozenSet, List, Optional, Tuple, Union
from urllib.parse import quote, urlsplit

#: The folders the app writes. Nothing else is committed, and nothing else is cleaned.
STORED = ("10_MODEL", "30_VIEWS", "60_SOURCES", "library")
GIT_TIMEOUT = 60
#: The clone's own limit. It brings the whole history, once, before anyone is
#: waiting on a save; held to the other calls' minute, a large repository
#: could never start, and a platform restarted it for good.
CLONE_TIMEOUT = 600
#: A push's own limit, and that of the fetch after it that asks whether it
#: arrived. Everyone who opens a page waits while a save is out, so a remote
#: that hangs is given half a minute for each and not a whole one.
PUSH_TIMEOUT = 30
#: How much of what a remote said to a refused push is passed on: lines, and
#: characters in all. Some answer with a page.
_REMOTE_LINES = 5
_REMOTE_LENGTH = 500
#: How many paths a line of the log names.
_NAMED = 20

_LOG = logging.getLogger(__name__)

_COMMITTER = ("Terrane", "terrane@localhost.invalid")
#: Set by whatever started the server (a git hook sets the first three), these
#: would point git at another repository or sign the commits as someone else.
_INHERITED = ("GIT_DIR", "GIT_WORK_TREE", "GIT_INDEX_FILE", "GIT_AUTHOR_NAME", "GIT_AUTHOR_EMAIL",
              "GIT_COMMITTER_NAME", "GIT_COMMITTER_EMAIL")


class TeamError(Exception):
    """What went wrong, as a sentence a person can read."""


class Refused(TeamError):
    """The folder is not one to write to: not a clone's top, or on another
    branch, or with work in it that no save made."""


class Moved(TeamError):
    """The working branch moved on the remote."""


class Ignored(TeamError):
    """The repository ignores a file the save made; `files` names each."""

    def __init__(self, files: List[str]) -> None:
        super().__init__("not saved: the repository ignores the name %s, so it cannot be saved here"
                         % ", ".join(files))
        self.files = files


class Conflict(TeamError):
    """The same files were changed on both sides; `files` names them."""

    def __init__(self, files: List[str]) -> None:
        super().__init__("not taken in: the same files were changed on both sides: %s" % ", ".join(files))
        self.files = files


@dataclass(frozen=True)
class Settings:
    # Kept out of repr, so that logging the settings does not log a token.
    url: str = field(default="", repr=False)
    base: str = "main"
    working: str = "terrane/working"

    def __post_init__(self) -> None:
        if self.working == self.base:
            raise TeamError("the working branch and the base branch are both %s: every save would go straight to "
                            "the base branch, with no review" % self.base)


def _without_user(text: str) -> str:
    return re.sub(r"(?<=://)[^/\s'\"]*@", "", text)


def _without_secrets(text: str, url: str = "") -> str:
    """`text` with the remote's address, and anyone's user part, taken out."""
    text = _without_user(text)
    # git prints the address without its user part, and a folder's with
    # whichever slashes it likes.
    address = _without_user(url).rstrip("/\\")
    # A host writes its own pages' addresses without the .git.
    for whole in (address, address[:-4] if address.endswith(".git") else address):
        for form in (whole, whole.replace("\\", "/")):
            if len(form) > 3:
                text = text.replace(form, "the repository")
    return text


def _run(args: List[str], cwd: Optional[Path] = None, url: str = "",
         limit: int = GIT_TIMEOUT) -> subprocess.CompletedProcess:
    if shutil.which("git") is None:
        raise TeamError("git is not on the path")
    env = {name: value for name, value in os.environ.items() if name not in _INHERITED}
    # A missing credential fails rather than waits, and LC_ALL keeps the words
    # a refused push is recognized by.
    env.update(GIT_TERMINAL_PROMPT="0", GCM_INTERACTIVE="never", LC_ALL="C")
    command = ["git", "--literal-pathspecs", "-c", "core.longpaths=true",
               "-c", "user.name=" + _COMMITTER[0], "-c", "user.email=" + _COMMITTER[1], *args]
    try:
        # Files and not pipes: past the limit git is killed, but on Windows
        # the helper it started goes on, and a pipe that helper still held was
        # waited for with no limit.
        with tempfile.TemporaryFile() as out, tempfile.TemporaryFile() as err:
            ran = subprocess.run(command, cwd=str(cwd) if cwd else None, env=env, stdout=out, stderr=err,
                                 timeout=limit)
            said = []
            for held in (out, err):
                held.seek(0)
                said.append(held.read().decode("utf-8", "replace").replace("\r\n", "\n").replace("\r", "\n"))
            return subprocess.CompletedProcess(command, ran.returncode, *said)
    except subprocess.TimeoutExpired:
        failed = "git %s took longer than %d seconds" % (args[0], limit)
    except (OSError, ValueError) as error:
        failed = "git %s could not be run: %s" % (args[0], _without_secrets(str(error), url))
    # Raised out here: the exception caught above holds the whole command,
    # address and all, and would travel with this one.
    raise TeamError(failed)


def _reason(ran: subprocess.CompletedProcess, url: str) -> str:
    said = _without_secrets((ran.stderr or ran.stdout).strip(), url).splitlines()
    # git's last line is often advice ("and the repository exists."); its
    # reason is the line it marks.
    marked = [line for line in said if line.startswith(("fatal:", "error:"))]
    return marked[0] if marked else said[-1] if said else "exit %d" % ran.returncode


def _failed(command: str, ran: subprocess.CompletedProcess, url: str) -> TeamError:
    return TeamError("git %s failed: %s" % (command, _reason(ran, url)))


def _why_refused(ran: subprocess.CompletedProcess, url: str) -> str:
    """Why a push did not go, in the remote's words where it gave any. git's
    own line for a rule of the remote's is "failed to push some refs", which
    tells nobody what to change."""

    def plain(line: str) -> str:
        # Whatever a rule links to, no address goes to a page or a log.
        line = re.sub(r"[\w+.\-]+://\S+|\S+@\S+:\S+", "(an address)", _without_secrets(line, url))
        return "".join(c for c in line if c.isprintable()).strip()

    why = ""
    for line in ran.stdout.splitlines():
        if line.startswith("!"):
            given = re.search(r"\((.*)\)\s*$", line.split("\t")[-1])
            why = plain(given.group(1)) if given else ""
    remote = [plain(line[len("remote:"):]) for line in ran.stderr.splitlines() if line.startswith("remote:")]
    # Not the remote's progress, which it says in the same way.
    remote = [line for line in remote if line and not re.search(r"\(\d+/\d+\)|\.\.\. ?done", line)]
    return "; ".join([why or _reason(ran, url)] + remote[:_REMOTE_LINES])[:_REMOTE_LENGTH]


def _git(args: List[str], cwd: Optional[Path] = None, url: str = "", limit: int = GIT_TIMEOUT) -> str:
    ran = _run(args, cwd, url, limit)
    if ran.returncode != 0:
        raise _failed(args[0], ran, url)
    return ran.stdout


def _has(root: Path, branch: str) -> bool:
    return _run(["rev-parse", "--verify", "--quiet", "refs/remotes/origin/" + branch], root).returncode == 0


def _push(root: Path, branch: str, url: str) -> None:
    ran = _run(["push", "--porcelain", "origin", "refs/heads/%s:refs/heads/%s" % (branch, branch)], root, url,
               PUSH_TIMEOUT)
    if ran.returncode == 0:
        return
    for line in ran.stdout.splitlines():
        if line.startswith("!") and ("(fetch first)" in line or "(non-fast-forward)" in line):
            raise Moved("the working branch has changes that are not here yet")
    raise TeamError("git push failed: %s" % _why_refused(ran, url))


def clone(settings: Settings, into: Path) -> Path:
    """Clone the repository into `into`, on the working branch; make and push
    that branch from the base branch when the remote has none. Removes nothing
    on failure: the folder is the caller's."""
    into = Path(into)
    if into.exists() and (not into.is_dir() or any(into.iterdir())):
        raise TeamError("%s is already there and not empty" % into)
    _git(["clone", "--quiet", "--", settings.url, str(into)], url=settings.url, limit=CLONE_TIMEOUT)
    if not _has(into, settings.base):
        raise TeamError("the repository has no branch %s" % settings.base)
    there = _has(into, settings.working)
    start = "origin/" + (settings.working if there else settings.base)
    _git(["checkout", "--quiet", "-B", settings.working, start], into, settings.url)
    # Before the push, so that a repository that is refused is left as it was.
    if not (into / "10_MODEL" / "model.yaml").is_file():
        raise TeamError("the estate is not at the top of the repository")
    if not there:
        _push(into, settings.working, settings.url)
    return into


def author_of(name: str) -> Tuple[str, str]:
    """The name and email a person's commits carry, from the name their
    sign-in gave."""
    kept = "".join(c for c in name if c not in "<>" and unicodedata.category(c) not in ("Cc", "Cs", "Zl", "Zp"))
    kept = kept.strip()[:120].strip()
    # git refuses a name made of nothing but these.
    if not kept.strip(" .,:;\"'\\"):
        kept = "someone"
    if re.fullmatch(r"[^\s@]+@[^\s@]+\.[^\s@]+", kept):
        return kept, kept
    slug = re.sub(r"[\W_]+", "-", kept.lower()).strip("-")
    return kept, "%s@users.invalid" % (slug or "someone")


def request_link(url: str, working: str, base: str) -> Optional[str]:
    """The page that opens a pull request from `working` into `base`, or None
    for a host whose page is not known. Built from the host and the path
    alone, so a user part in the address cannot reach it."""
    working, base = quote(working, safe=""), quote(base, safe="")
    azure = re.fullmatch(r"git@ssh\.dev\.azure\.com:v3/([^/]+)/([^/]+)/([^/]+?)/?", url)
    hub = re.fullmatch(r"git@github\.com:([^/]+)/([^/]+?)/?", url)
    page = old = None
    host, parts = "", []
    if url.startswith("https://"):
        try:
            split = urlsplit(url)
            host = split.hostname or ""
        except ValueError:
            return None
        parts = [part for part in split.path.split("/") if part]
        if host.endswith(".visualstudio.com") and len(parts) == 3 and parts[1] == "_git":
            old = "https://%s/%s/_git/%s" % (split.netloc.rsplit("@", 1)[-1], parts[0], parts[2])
    if azure:
        page = "https://dev.azure.com/%s/%s/_git/%s" % azure.groups()
    elif host == "dev.azure.com" and len(parts) == 4 and parts[2] == "_git":
        page = "https://dev.azure.com/%s/%s/_git/%s" % (parts[0], parts[1], parts[3])
    page = page or old
    if page:
        page = page[:-4] if page.endswith(".git") else page
        return "%s/pullrequestcreate?sourceRef=%s&targetRef=%s" % (page, working, base)
    if host == "github.com" and len(parts) == 2:
        owner, repository = parts
    elif hub:
        owner, repository = hub.groups()
    else:
        return None
    repository = repository[:-4] if repository.endswith(".git") else repository
    return "https://github.com/%s/%s/compare/%s...%s?expand=1" % (owner, repository, base, working)


class Working:
    """The clone a team server writes to. The caller holds one write at a
    time: nothing here locks.

    Putting files back is `git reset --hard`, which takes the whole
    repository and not the four folders alone, so every method that can come
    to one refuses first, by `_check_the_branch`, a root that is not the
    clone's own top on the working branch."""

    def __init__(self, root: Path, settings: Settings) -> None:
        self.root = Path(root)
        self.settings = settings
        self._url = settings.url or _run(["config", "--get", "remote.origin.url"], self.root).stdout.strip()
        #: What a put-back that failed still owes: the commit to go back to,
        #: when it is known, and what `begin` gave.
        self._owed: Optional[Tuple[Optional[str], Optional[FrozenSet[str]]]] = None

    def link(self) -> Optional[str]:
        return request_link(self._url, self.settings.working, self.settings.base)

    def _git(self, *args: str) -> str:
        return _git(list(args), self.root, self._url)

    def _head(self) -> str:
        return self._git("rev-parse", "HEAD").strip()

    def _count(self, *revisions: str) -> int:
        return int(self._git("rev-list", "--count", *revisions).strip())

    def check(self) -> None:
        """Raise unless this is the top of a clone with the working branch
        checked out, every commit here is on the remote's too, and nothing
        waits to be committed. A checkout somebody works in passed without
        the last, and lost that work at the first request."""
        self._check_the_clone()
        if self._git("status", "--porcelain=v1", "-z", "--untracked-files=normal"):
            raise Refused("the clone has changes that were never committed; clone it afresh")

    def _check_the_clone(self) -> None:
        self._check_the_branch()
        self._check_all_is_sent()

    def _check_all_is_sent(self) -> None:
        """What a put-back still owes is not kept on the disk: a server that
        stopped before paying it left its commit here, and the next person's
        push would have sent it."""
        if not _has(self.root, self.settings.working) or self._count("HEAD", "^origin/" + self.settings.working):
            raise Refused("the clone has work on %s that was never sent; clone it afresh" % self.settings.working)

    def _check_the_branch(self) -> None:
        """A commit goes to the branch that is out and a push sends the
        working one: with another out, git pushes nothing and calls it done."""
        said = self._git("rev-parse", "--show-prefix", "--symbolic-full-name", "HEAD").split("\n")
        if said[0]:
            raise Refused("the estate's folder is not the top of its clone")
        if said[1] != "refs/heads/" + self.settings.working:
            raise Refused("the clone is on %s, not %s" % (
                said[1].replace("refs/heads/", "", 1) if said[1] != "HEAD" else "no branch", self.settings.working))

    def _fetch(self, limit: int = GIT_TIMEOUT) -> None:
        _git(["fetch", "--quiet", "origin"], self.root, self._url, limit)

    def _send(self) -> None:
        """Push the working branch. A push can reach the remote and still be
        reported as failed, by the time limit or a connection lost at the
        end, so the remote is asked before the work is given up: put back
        then, it was called not saved while everyone else could see it."""
        try:
            _push(self.root, self.settings.working, self._url)
        except Moved:
            raise
        except TeamError:
            try:
                self._fetch(PUSH_TIMEOUT)
                arrived = not self._count("HEAD", "^origin/" + self.settings.working)
            except TeamError:
                arrived = False
            if not arrived:
                raise

    def _recased(self) -> List[Tuple[str, str]]:
        """(committed name, name on disk) of the files whose names differ only
        by letter case. On a disk that ignores case git does not see such a
        rename: status is clean and `add -A` keeps the old name."""
        disk = set()
        for stored in STORED:
            for folder, _, files in os.walk(self.root / stored):
                inside = Path(folder).relative_to(self.root).as_posix()
                disk.update("%s/%s" % (inside, name) for name in files)
        folded = {path.casefold(): path for path in disk}
        committed = self._git("ls-files", "-z", "--", *STORED).split("\0")
        return [(path, folded[path.casefold()]) for path in committed
                if path and path not in disk and path.casefold() in folded]

    def changed(self) -> List[str]:
        """The paths under `STORED` that differ from the last commit."""
        said = self._git("status", "--porcelain=v1", "-z", "--no-renames", "--untracked-files=all", "--", *STORED)
        paths = {entry[3:] for entry in said.split("\0") if entry}
        for pair in self._recased():
            paths.update(pair)
        return sorted(paths)

    def _outside(self) -> List[str]:
        """The committed files outside `STORED` that are not as committed.
        `reset --hard` takes these back too. A new file there it leaves."""
        said = self._git("diff", "--name-only", "--no-renames", "--diff-filter=a", "-z", "HEAD")
        return sorted(path for path in said.split("\0") if path and path.split("/", 1)[0] not in STORED)

    def _say_discarded(self, paths: List[str]) -> None:
        """Someone's work goes with these, and only the log can say whose."""
        if paths:
            more = " and %d more" % (len(paths) - _NAMED) if len(paths) > _NAMED else ""
            _LOG.warning("changes in the clone that no save made were discarded: %s%s",
                         _without_secrets(", ".join(paths[:_NAMED]), self._url), more)

    def settle(self) -> bool:
        """Before a write: finish a put-back that failed, and put back
        anything else no save accounts for, which would go out in the next
        person's commit. True when files were put back."""
        self._check_the_branch()
        # Before the check that all is sent: what is owed can be a commit.
        owed = self._owed is not None
        if owed:
            self._restore(*self._owed)
            self._owed = None
        # And before anything is discarded: a commit made by hand means
        # someone is at work here, and the files beside it are theirs.
        self._check_all_is_sent()
        left = [] if owed else self.changed()
        if left:
            self._say_discarded(left + self._outside())
            self.undo()
        return owed or bool(left)

    def begin(self) -> FrozenSet[str]:
        """The files under `STORED` that the repository ignores, as they are
        before a write, for `save` and `undo` to tell what the write added."""
        return self._ignored()

    def _ignored(self) -> FrozenSet[str]:
        said = self._git("ls-files", "-z", "--others", "--ignored", "--exclude-standard", "--", *STORED)
        return frozenset(path for path in said.split("\0") if path)

    def _stage(self, changed: List[str]) -> None:
        """Put the index at exactly what is on disk under `STORED`."""
        # Something staged by hand outside the folders must not ride along.
        self._git("reset", "--quiet")
        old = [was for was, _ in self._recased()]
        for at in range(0, len(old), 100):  # Windows limits a command's length
            self._git("rm", "--cached", "--quiet", "--", *old[at:at + 100])
        # Only the folders with a change: `add` fails on one that matches nothing.
        self._git("add", "-A", "--", *sorted({path.split("/", 1)[0] for path in changed}))

    def save(self, author: str, message: Union[str, Callable[[List[str]], str]],
             since: Optional[FrozenSet[str]] = None) -> Optional[str]:
        """Commit what changed under the person's name and push it: the new
        commit's id, or None when nothing changed. A save that cannot reach
        the remote leaves no trace here. `message` may be made from the paths
        that changed: asked for by the caller first, a git that failed then
        was outside this method, and left the write for the next commit.

        With `since`, what `begin` gave before the write, a file the write
        made under a name the repository ignores refuses the save: a commit
        leaves it out without a word, and it would have been called saved.
        One that was there before and was written over is not noticed, since
        git keeps nothing to compare it with."""
        before = None
        try:
            self._check_the_clone()
        except Refused as error:
            # Nothing is put back: that would reset what was just refused.
            raise TeamError("not saved: %s" % error) from None
        except TeamError as error:
            # A git that gave no answer refused nothing, and the write is not
            # left for others to read as saved. `put_back` asks once more.
            self.put_back(since)
            raise TeamError("not saved: %s" % error) from None
        try:
            before = self._head()
            new = sorted(self._ignored() - since) if since is not None else []
            if new:
                raise Ignored(new)
            changed = self.changed()
            if not changed:
                return None
            self._stage(changed)
            self._git("commit", "--quiet", "--author=%s <%s>" % author_of(author),
                      "--message=" + (message if isinstance(message, str) else message(changed)).replace("\0", ""))
            # Read before the push: once that is done nothing here may fail.
            saved = self._head()
            self._send()
            return saved
        except Exception as error:
            self.put_back(since, before)
            if isinstance(error, Ignored):
                raise
            if isinstance(error, Moved):
                raise Moved("not saved: %s; press Get latest" % error) from None
            raise TeamError("not saved: %s" % _without_secrets(str(error), self._url)) from None

    def _restore(self, before: Optional[str], since: Optional[FrozenSet[str]]) -> None:
        self._check_the_branch()
        self._say_discarded(self._outside())
        if before is not None:
            self._git("reset", "--quiet", "--hard", before)
        self.undo(since)

    def put_back(self, since: Optional[FrozenSet[str]] = None, before: Optional[str] = None) -> None:
        """Undo a write that failed, and any commit after `before`. It does
        not raise: the person is owed the reason the write failed, not this
        one. A failure here is logged, and `settle` tries again."""
        try:
            self._restore(before, since)
        except Exception as error:
            self._owed = (before, since)
            _LOG.error("a change that was not saved could not be put back yet: %s",
                       _without_secrets(str(error), self._url))

    def undo(self, since: Optional[FrozenSet[str]] = None) -> None:
        """Put the four folders back to the last commit. With `since`, what
        `begin` gave, the ignored files made after it go as well."""
        # The branch alone: this also runs when a push has failed and the
        # remote's branch was rewound meanwhile, with a commit here that is
        # not on it any more.
        self._check_the_branch()
        new = sorted(self._ignored() - since) if since is not None else []
        if self._recased():
            # Staged, so that the reset sees the rename and writes the old name.
            self._stage(self.changed())
        else:
            # Unstaged first, so that the reset leaves a file staged by hand.
            self._git("reset", "--quiet")
        self._git("reset", "--quiet", "--hard", "HEAD")
        try:
            for at in range(0, len(new), 100):
                self._git("clean", "--quiet", "-fX", "--", *new[at:at + 100])
        finally:
            # Last, for the folders the files above leave empty. Never -x: an
            # ignored file that was there before is not ours to remove.
            self._git("clean", "--quiet", "-fd", "--", *STORED)

    def status(self) -> dict:
        self._fetch()
        return self.counts()

    def counts(self) -> dict:
        """`status` as of the last fetch: the remote is not asked. `unseen`
        is what the remote's working branch has and this copy does not, after
        a push by hand; `behind` counts the base branch alone."""
        # With the branch deleted on the remote and a git that prunes, there
        # is nothing to count it by, and nothing on it to see.
        there = _has(self.root, self.settings.working)
        base = "origin/" + self.settings.base
        return {"working": self.settings.working, "base": self.settings.base,
                "ahead": self._count("%s..HEAD" % base), "behind": self._count("HEAD..%s" % base),
                "unseen": self._count("HEAD..origin/" + self.settings.working) if there else 0}

    def latest(self, hold: Callable[[], ContextManager[Any]] = contextlib.nullcontext) -> int:
        """Take in what was pushed to the working branch and what review has
        put on the base branch, and push the result: how many commits came
        in. All of it, or none.

        `hold` is entered around what changes the files, until they are as
        they will stay. The fetch comes before it: that changes none, and
        can wait a minute on a remote that hangs."""
        try:
            self._check_the_clone()
            self._fetch()
            with hold():
                return self._take_in()
        except Conflict:
            raise
        except Moved:
            raise Moved("not taken in: the working branch changed again meanwhile; press Get latest again") from None
        except TeamError as error:
            raise TeamError("not taken in: %s" % error) from None

    def _take_in(self) -> int:
        before = self._head()
        sources = ["origin/" + self.settings.base]
        if _has(self.root, self.settings.working):
            sources.insert(0, "origin/" + self.settings.working)
        taken = self._count(*sources, "^" + before)
        try:
            for source in sources:
                ran = _run(["merge", "--ff", "--no-edit", "--quiet", source], self.root, self._url)
                if ran.returncode != 0:
                    unmerged = self._git("diff", "--name-only", "-z", "--diff-filter=U")
                    _run(["merge", "--abort"], self.root, self._url)
                    files = [path for path in unmerged.split("\0") if path]
                    raise Conflict(files) if files else _failed("merge", ran, self._url)
            self._send()
        except TeamError:
            # A merge the remote never got would part the two branches for good.
            self.put_back(None, before)
            raise
        return taken

    def changes(self) -> List[dict]:
        """What the working branch would bring to review."""
        self._fetch()
        said = self._git("diff", "--name-status", "--no-renames", "-z",
                         "origin/%s...HEAD" % self.settings.base, "--", *STORED).split("\0")
        kinds = {"A": "added", "D": "removed"}
        return [{"path": path, "change": kinds.get(status, "changed")}
                for status, path in zip(said[0::2], said[1::2])]

    def copies(self, into: Path) -> Tuple[Path, Path]:
        """The estate before the working branch's changes and with them,
        written into two folders in `into`, an empty folder of the caller's.
        Before is where the branch left the base one, as in `changes`: what
        review has added there since would read as removed by this branch."""
        base = self._git("merge-base", "HEAD", "origin/" + self.settings.base).strip()
        made = []
        for name, revision in (("before", base), ("after", "HEAD")):
            there = self._git("ls-tree", "--name-only", "-z", revision).split("\0")
            folders = [stored for stored in STORED if stored in there]
            made.append(Path(into) / name)
            if not folders:
                # With no folder named, git packs the whole repository.
                made[-1].mkdir()
                continue
            packed = Path(into) / (name + ".zip")
            self._git("archive", "--format=zip", "--output=" + str(packed), revision, "--", *folders)
            with zipfile.ZipFile(packed) as held:
                held.extractall(made[-1])
        return made[0], made[1]
