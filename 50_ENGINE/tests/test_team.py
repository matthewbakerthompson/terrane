"""`terrane/team.py`: the one working copy a team server writes to.

A bare repository in the test's own scratch folder stands in for the
organization's remote, so every push, fetch and refusal here is git's own.
Nothing reaches a network: the one address that is not a folder is a closed
port on this machine. The person's and the machine's git settings are shut
out, so a pass cannot come from an identity that a server does not have.
"""

from __future__ import annotations

import contextlib
import os
import shutil
import socket
import stat
import subprocess
import sys
import tempfile
import threading
import unittest
from pathlib import Path
from unittest import mock

HERE = Path(__file__).resolve()
sys.path.insert(0, str(HERE.parents[1]))
sys.path.insert(0, str(HERE.parent))

from _fixture import remove_scratch  # noqa: E402
from terrane import team  # noqa: E402

IDENTITY = ["-c", "user.name=a-colleague", "-c", "user.email=colleague@example.com"]
PREFIX = "aac-team-"
RECORD = "10_MODEL/systems/SYS-ONE.yaml"
OUTSIDE = "notes.txt"


def git(*args: str, cwd: Path) -> str:
    ran = subprocess.run(["git", *IDENTITY, *args], cwd=str(cwd), capture_output=True,
                         text=True, encoding="utf-8", check=True)
    return ran.stdout.strip()


def put(root: Path, path: str, text: str) -> None:
    target = root / path
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(text, encoding="utf-8", newline="\n")


def read(root: Path, path: str) -> str:
    return (root / path).read_text(encoding="utf-8")


@unittest.skipIf(shutil.which("git") is None, "git is not installed")
class _Remote(unittest.TestCase):
    """`remote.git` with `main`, a minimal estate and a file outside it."""

    FILES = {
        "10_MODEL/model.yaml": "name: Contoso\n",
        RECORD: "id: SYS-ONE\nname: One\n",
        OUTSIDE: "kept by hand\n",
    }

    def setUp(self) -> None:
        self.tmp = Path(tempfile.mkdtemp(prefix=PREFIX))
        self.addCleanup(self._remove)
        config = self.tmp / "gitconfig"
        config.write_text("[core]\n\tautocrlf = false\n[init]\n\tdefaultBranch = main\n", encoding="utf-8")
        env = mock.patch.dict(os.environ, {"GIT_CONFIG_GLOBAL": str(config), "GIT_CONFIG_NOSYSTEM": "1",
                                           "NO_PROXY": "127.0.0.1", "no_proxy": "127.0.0.1"})
        env.start()
        self.addCleanup(env.stop)
        self.remote = self._bare("remote.git", self.FILES)
        self.settings = team.Settings(str(self.remote))

    def _remove(self) -> None:
        # git marks its objects read-only, and Windows keeps those, so the
        # scratch folder would stay behind.
        for folder, _, files in os.walk(self.tmp):
            for name in files:
                os.chmod(os.path.join(folder, name), stat.S_IREAD | stat.S_IWRITE)
        remove_scratch(self.tmp, PREFIX)

    def _bare(self, name: str, files: dict) -> Path:
        work = self.tmp / (name + "-seed")
        work.mkdir()
        git("init", "-q", cwd=work)
        for path, text in files.items():
            put(work, path, text)
        git("add", "-A", cwd=work)
        git("commit", "-qm", "the estate", cwd=work)
        remote = self.tmp / name
        git("clone", "-q", "--bare", str(work), str(remote), cwd=self.tmp)
        return remote

    def working(self) -> team.Working:
        return team.Working(team.clone(self.settings, self.tmp / "server"), self.settings)

    def colleague(self, branch: str, name: str = "colleague") -> Path:
        """Another person's clone, on `branch`."""
        theirs = self.tmp / name
        git("clone", "-q", str(self.remote), str(theirs), cwd=self.tmp)
        git("checkout", "-q", branch, cwd=theirs)
        return theirs

    def push(self, theirs: Path, path: str, text: str) -> str:
        put(theirs, path, text)
        git("add", "-A", cwd=theirs)
        git("commit", "-qm", "by hand: " + path, cwd=theirs)
        git("push", "-q", "origin", "HEAD", cwd=theirs)
        return git("rev-parse", "HEAD", cwd=theirs)

    def on_remote(self, branch: str = "terrane/working") -> str:
        return git("rev-parse", "refs/heads/" + branch, cwd=self.remote)

    def remote_files(self) -> list:
        return git("ls-tree", "-r", "--name-only", "terrane/working", cwd=self.remote).splitlines()


class TestClone(_Remote):
    def test_clone_makes_the_working_branch_and_pushes_it(self) -> None:
        into = self.tmp / "server"
        self.assertEqual(team.clone(self.settings, into), into)
        self.assertEqual(git("rev-parse", "--abbrev-ref", "HEAD", cwd=into), "terrane/working")
        self.assertEqual(self.on_remote(), self.on_remote("main"))

    def test_the_clone_has_a_limit_of_its_own(self) -> None:
        """A repository that took more than the other calls' minute to clone
        could never start."""
        asked = []
        run = subprocess.run

        def noted(command, **options):
            asked.append(("clone" in command, options["timeout"]))
            return run(command, **options)

        with mock.patch.object(team.subprocess, "run", noted):
            self.working().status()
        self.assertEqual([limit for clone, limit in asked if clone], [600])
        # The first push of the working branch is a push like any other.
        self.assertEqual({limit for clone, limit in asked if not clone}, {60, 30})

        with mock.patch.object(team.subprocess, "run", side_effect=subprocess.TimeoutExpired("git", 600)):
            with self.assertRaises(team.TeamError) as caught:
                team.clone(self.settings, self.tmp / "slow")
        self.assertEqual(str(caught.exception), "git clone took longer than 600 seconds")

    def test_clone_takes_a_working_branch_that_is_there(self) -> None:
        git("branch", "terrane/working", "main", cwd=self.remote)
        there = self.push(self.colleague("terrane/working"), "10_MODEL/theirs.yaml", "theirs\n")
        into = team.clone(self.settings, self.tmp / "server")
        self.assertEqual(git("rev-parse", "HEAD", cwd=into), there)
        self.assertEqual(self.on_remote(), there)

    def test_clone_refuses_a_folder_with_something_in_it(self) -> None:
        put(self.tmp / "server", "mine.txt", "mine\n")
        with self.assertRaises(team.TeamError):
            team.clone(self.settings, self.tmp / "server")
        self.assertEqual(read(self.tmp / "server", "mine.txt"), "mine\n")

    def test_clone_refuses_a_repository_without_the_base_branch(self) -> None:
        with self.assertRaises(team.TeamError) as caught:
            team.clone(team.Settings(str(self.remote), base="release"), self.tmp / "server")
        self.assertEqual(str(caught.exception), "the repository has no branch release")

    def test_clone_refuses_an_estate_that_is_not_at_the_top(self) -> None:
        nested = self._bare("nested.git", {"architecture/10_MODEL/model.yaml": "name: Contoso\n"})
        with self.assertRaises(team.TeamError) as caught:
            team.clone(team.Settings(str(nested)), self.tmp / "server")
        self.assertEqual(str(caught.exception), "the estate is not at the top of the repository")
        # A repository that is refused is left as it was.
        self.assertEqual(git("branch", "--list", "terrane/working", cwd=nested), "")


class TestThePushsOwnLimit(_Remote):
    """Everyone's reads wait for a push, so one that hangs is given half a
    minute, and so is the fetch that asks whether it arrived."""

    def test_a_push_and_the_question_after_it_have_thirty_seconds_each(self) -> None:
        self.assertEqual(team.PUSH_TIMEOUT, 30)
        working = self.working()
        put(working.root, RECORD, "id: SYS-ONE\nname: Uno\n")
        asked, run = [], subprocess.run

        def noted(command, **options):
            verb = next((word for word in command if word in ("push", "fetch")), None)
            if verb is None:
                self.assertEqual(options["timeout"], 60)
                return run(command, **options)
            asked.append((verb, options["timeout"]))
            raise subprocess.TimeoutExpired("git", options["timeout"])

        with mock.patch.object(team.subprocess, "run", noted), self.assertRaises(team.TeamError) as caught:
            working.save("Ada", "Hangs")
        self.assertEqual(asked, [("push", 30), ("fetch", 30)])
        self.assertEqual(str(caught.exception), "not saved: git push took longer than 30 seconds")
        with mock.patch.object(team.subprocess, "run", noted), self.assertRaises(team.TeamError):
            working.latest()
        self.assertEqual(asked[2:], [("fetch", 60)])

    def test_a_remote_that_takes_the_call_and_says_nothing_is_given_up_on(self) -> None:
        """The limit ends git, and on Windows the helper git had started went
        on holding its output, which was waited for with no limit at all."""
        working = self.working()
        ended = []

        def push() -> None:
            with self.assertRaises(team.TeamError) as caught:
                team._push(working.root, "terrane/working", "")
            ended.append(str(caught.exception))

        with socket.socket() as silent, mock.patch.object(team, "PUSH_TIMEOUT", 2):
            silent.bind(("127.0.0.1", 0))
            silent.listen(5)
            git("remote", "set-url", "origin", "http://127.0.0.1:%d/estate.git" % silent.getsockname()[1],
                cwd=working.root)
            pushing = threading.Thread(target=push, daemon=True)
            pushing.start()
            pushing.join(40)
            self.assertEqual(ended, ["git push took longer than 2 seconds"])

    def test_the_wait_to_take_in_is_not_the_wait_to_fetch(self) -> None:
        """`hold` is entered once the fetch is back and left when the files
        are as they will stay: readers need not wait for a remote that hangs."""
        working = self.working()
        self.push(self.colleague("main"), "30_VIEWS/reviewed.yaml", "reviewed\n")
        steps, run = [], team._run

        def noted(args, *rest):
            if args[0] in ("fetch", "merge", "push", "reset"):
                steps.append(args[0])
            return run(args, *rest)

        @contextlib.contextmanager
        def hold():
            steps.append("held")
            yield
            steps.append("let go")

        with mock.patch.object(team, "_run", noted):
            self.assertEqual(working.latest(hold), 1)
        self.assertEqual([step for at, step in enumerate(steps) if step not in steps[:at]],
                         ["fetch", "held", "merge", "push", "let go"])


class TestSave(_Remote):
    def test_a_save_is_a_commit_with_the_persons_name_on_the_remote(self) -> None:
        working = self.working()
        put(working.root, RECORD, "id: SYS-ONE\nname: Uno\n")
        self.assertEqual(working.changed(), [RECORD])
        saved = working.save("Ada Lovelace", "Rename One")
        self.assertEqual(self.on_remote(), saved)
        said = git("log", "-1", "--format=%an|%ae|%cn|%ce|%s", saved, cwd=self.remote)
        self.assertEqual(said, "Ada Lovelace|ada-lovelace@users.invalid|Terrane|terrane@localhost.invalid|Rename One")
        self.assertEqual(working.changed(), [])

    def test_a_save_of_nothing_is_no_commit(self) -> None:
        working = self.working()
        before = self.on_remote()
        self.assertIsNone(working.save("Ada Lovelace", "Nothing"))
        self.assertEqual(self.on_remote(), before)

    def test_a_save_takes_any_name_as_the_author(self) -> None:
        working = self.working()
        names = ['Ada\n<Love>\r"lace"', "--upload-pack=x", "Zoë Ångström", "n" * 500, "", '"', " . ", "a@b.com"]
        for number, name in enumerate(names):
            put(working.root, RECORD, "id: SYS-ONE\nname: %d\n" % number)
            saved = working.save(name, "--amend")
            said = git("log", "-1", "--format=%an%n%ae%n%cn%n%s", saved, cwd=self.remote).split("\n")
            self.assertEqual(len(said), 4, name)
            self.assertTrue(said[0] and said[1], name)
            self.assertEqual(said[2:], ["Terrane", "--amend"], name)

    def test_a_save_records_a_removed_file_and_a_renamed_one(self) -> None:
        working = self.working()
        put(working.root, "30_VIEWS/gone.yaml", "gone\n")
        put(working.root, "library/old-name.yaml", "moved\n")
        working.save("Ada", "Add two")
        (working.root / "30_VIEWS" / "gone.yaml").unlink()
        (working.root / "library" / "old-name.yaml").rename(working.root / "library" / "new-name.yaml")
        (working.root / RECORD).rename(working.root / "10_MODEL" / "systems" / "sys-one.yaml")
        self.assertIn(RECORD, working.changed())
        self.assertIn("10_MODEL/systems/sys-one.yaml", working.changed())
        saved = working.save("Ada", "Remove and rename")
        self.assertEqual(self.on_remote(), saved)
        self.assertEqual(sorted(self.remote_files()),
                         ["10_MODEL/model.yaml", "10_MODEL/systems/sys-one.yaml", "library/new-name.yaml", OUTSIDE])
        self.assertEqual(working.changed(), [])

    def test_a_case_only_rename_is_saved_on_its_own(self) -> None:
        working = self.working()
        (working.root / RECORD).rename(working.root / "10_MODEL" / "systems" / "sys-one.yaml")
        self.assertIsNotNone(working.save("Ada", "Case"))
        self.assertIn("10_MODEL/systems/sys-one.yaml", self.remote_files())
        self.assertNotIn(RECORD, self.remote_files())

    def test_undo_puts_back_a_rename_that_changes_only_letter_case(self) -> None:
        working = self.working()
        (working.root / RECORD).rename(working.root / "10_MODEL" / "systems" / "sys-one.yaml")
        working.undo()
        self.assertEqual(os.listdir(working.root / "10_MODEL" / "systems"), ["SYS-ONE.yaml"])
        self.assertEqual(working.changed(), [])

    def test_a_file_outside_the_four_folders_is_never_committed_or_cleaned(self) -> None:
        working = self.working()
        put(working.root, "scratch/untracked.txt", "not ours\n")
        put(working.root, "staged.txt", "staged by hand\n")
        git("add", "staged.txt", cwd=working.root)
        put(working.root, OUTSIDE, "edited by hand\n")
        put(working.root, "60_SOURCES/inventory.csv", "id\n")
        self.assertEqual(working.changed(), ["60_SOURCES/inventory.csv"])
        saved = working.save("Ada", "A source")
        said = git("show", "--name-only", "--format=", saved, cwd=self.remote)
        self.assertEqual(said, "60_SOURCES/inventory.csv")
        self.assertEqual(read(working.root, OUTSIDE), "edited by hand\n")
        working.undo()
        self.assertEqual(read(working.root, "scratch/untracked.txt"), "not ours\n")
        self.assertEqual(read(working.root, "staged.txt"), "staged by hand\n")

    def test_a_push_that_fails_puts_the_files_back(self) -> None:
        working = self.working()
        before = git("rev-parse", "HEAD", cwd=working.root)
        put(working.root, RECORD, "id: SYS-ONE\nname: Uno\n")
        put(working.root, "30_VIEWS/new.yaml", "new\n")
        away = self.tmp / "away.git"
        self.remote.rename(away)
        with self.assertRaises(team.TeamError) as caught:
            working.save("Ada", "Lost")
        self.assertTrue(str(caught.exception).startswith("not saved: "), str(caught.exception))
        self.assertNotIsInstance(caught.exception, team.Moved)
        self.assertNotIn("remote.git", str(caught.exception))
        self.assertEqual(read(working.root, RECORD), "id: SYS-ONE\nname: One\n")
        self.assertFalse((working.root / "30_VIEWS" / "new.yaml").exists())
        self.assertEqual(git("rev-parse", "HEAD", cwd=working.root), before)
        away.rename(self.remote)
        put(working.root, RECORD, "id: SYS-ONE\nname: Eins\n")
        self.assertEqual(working.save("Ada", "Found"), self.on_remote())

    def _said_to_fail(self, then=lambda: None):
        """git's push doing its work and reported as failed, as one that the
        time limit cuts off after the remote took it."""
        real = team._run

        def run(args, *rest):
            ran = real(args, *rest)
            if args[0] == "push":
                then()
                raise team.TeamError("git push took longer than 60 seconds")
            return ran

        return mock.patch.object(team, "_run", run)

    def test_a_push_that_arrived_but_was_said_to_fail_is_saved(self) -> None:
        working = self.working()
        put(working.root, RECORD, "id: SYS-ONE\nname: Uno\n")
        with self._said_to_fail():
            saved = working.save("Ada", "Arrived")
        self.assertEqual(self.on_remote(), saved)
        self.assertEqual(git("rev-parse", "HEAD", cwd=working.root), saved)
        self.assertEqual(read(working.root, RECORD), "id: SYS-ONE\nname: Uno\n")

    def test_a_push_that_arrived_is_saved_though_another_came_after_it(self) -> None:
        working = self.working()
        put(working.root, RECORD, "id: SYS-ONE\nname: Uno\n")
        with self._said_to_fail(lambda: self.push(self.colleague("terrane/working"), "10_MODEL/theirs.yaml", "t\n")):
            saved = working.save("Ada", "Arrived")
        self.assertEqual(git("rev-parse", "terrane/working~1", cwd=self.remote), saved)

    def test_a_push_that_nobody_can_ask_about_is_put_back(self) -> None:
        working = self.working()
        before = git("rev-parse", "HEAD", cwd=working.root)
        put(working.root, RECORD, "id: SYS-ONE\nname: Uno\n")
        away = self.tmp / "away.git"
        with self._said_to_fail(lambda: self.remote.rename(away)), self.assertRaises(team.TeamError) as caught:
            # git's own push notes where the remote is; one cut off does not.
            real = working._fetch

            def fetch(*limit: int) -> None:
                git("update-ref", "refs/remotes/origin/terrane/working", before, cwd=working.root)
                real(*limit)

            with mock.patch.object(working, "_fetch", fetch):
                working.save("Ada", "Unknown")
        self.assertEqual(str(caught.exception), "not saved: git push took longer than 60 seconds")
        self.assertEqual(git("rev-parse", "HEAD", cwd=working.root), before)
        self.assertEqual(read(working.root, RECORD), "id: SYS-ONE\nname: One\n")

    def test_a_branch_moved_by_hand_is_not_forced(self) -> None:
        working = self.working()
        theirs = self.push(self.colleague("terrane/working"), "10_MODEL/theirs.yaml", "theirs\n")
        put(working.root, RECORD, "id: SYS-ONE\nname: Uno\n")
        with self.assertRaises(team.Moved) as caught:
            working.save("Ada", "Too late")
        self.assertIn("Get latest", str(caught.exception))
        self.assertEqual(self.on_remote(), theirs)
        self.assertEqual(read(working.root, RECORD), "id: SYS-ONE\nname: One\n")
        self.assertEqual(working.changed(), [])


class TestIgnored(_Remote):
    """A name the repository ignores is one a commit would leave out in silence."""

    FILES = dict(_Remote.FILES, **{".gitignore": "secrets.*\n*.log\n.private/\n"})

    def setUp(self) -> None:
        super().setUp()
        self.here = self.working()
        put(self.here.root, "10_MODEL/old.log", "there before\n")

    def test_begin_lists_what_is_ignored_in_the_four_folders(self) -> None:
        put(self.here.root, "library/.private/a/b.yaml", "deep\n")
        put(self.here.root, "outside.log", "not ours\n")
        put(self.here.root, "10_MODEL/new.yaml", "not ignored\n")
        self.assertEqual(self.here.begin(), frozenset({"10_MODEL/old.log", "library/.private/a/b.yaml"}))

    def test_a_new_ignored_file_refuses_the_save_and_is_removed(self) -> None:
        before, since = self.on_remote(), self.here.begin()
        new = ["10_MODEL/systems/secrets.yaml", "60_SOURCES/kept/.private/a.csv", "library/secrets.yaml"]
        for path in new:
            put(self.here.root, path, "new\n")
        put(self.here.root, "60_SOURCES/kept/mapping.yaml", "beside it\n")
        put(self.here.root, RECORD, "id: SYS-ONE\nname: Uno\n")
        put(self.here.root, "outside.log", "not ours\n")
        with self.assertRaises(team.Ignored) as caught:
            self.here.save("Ada", "Secrets", since)
        self.assertEqual(caught.exception.files, new)
        self.assertIn(new[0], str(caught.exception))
        for path in new:
            self.assertFalse((self.here.root / path).exists(), path)
        # An empty folder left behind would read as a source with no mapping.
        self.assertFalse((self.here.root / "60_SOURCES").exists())
        self.assertEqual(read(self.here.root, "10_MODEL/old.log"), "there before\n")
        self.assertEqual(read(self.here.root, "outside.log"), "not ours\n")
        self.assertEqual(read(self.here.root, RECORD), "id: SYS-ONE\nname: One\n")
        self.assertEqual(self.here.changed(), [])
        self.assertEqual(self.on_remote(), before)

    def test_an_ignored_file_alone_is_refused_too(self) -> None:
        since = self.here.begin()
        put(self.here.root, "10_MODEL/secrets.yaml", "new\n")
        self.assertEqual(self.here.changed(), [])
        with self.assertRaises(team.Ignored):
            self.here.save("Ada", "Secrets", since)
        self.assertEqual(self.here.begin(), since)

    def test_an_ignored_file_that_was_there_does_not_stop_a_save(self) -> None:
        since = self.here.begin()
        put(self.here.root, RECORD, "id: SYS-ONE\nname: Uno\n")
        self.assertEqual(self.here.save("Ada", "Rename One", since), self.on_remote())
        self.assertEqual(read(self.here.root, "10_MODEL/old.log"), "there before\n")


class TestTheCloneItself(_Remote):
    """What must hold of the clone for a save to be one, and what is left to
    do when a save could not be put back."""

    FILES = dict(_Remote.FILES, **{".gitignore": "secrets.*\n"})

    def test_check_wants_the_top_of_a_clone_on_the_working_branch(self) -> None:
        working = self.working()
        working.check()
        with self.assertRaises(team.TeamError) as caught:
            team.Working(working.root / "10_MODEL", self.settings).check()
        self.assertIn("top", str(caught.exception))
        git("checkout", "-q", "main", cwd=working.root)
        with self.assertRaises(team.TeamError) as caught:
            working.check()
        self.assertIn("main, not terrane/working", str(caught.exception))
        git("checkout", "-q", "--detach", cwd=working.root)
        with self.assertRaises(team.TeamError):
            working.check()
        plain = self.tmp / "plain"
        plain.mkdir()
        with self.assertRaises(team.TeamError):
            team.Working(plain, self.settings).check()

    def test_a_save_on_another_branch_is_not_saved(self) -> None:
        working = self.working()
        git("checkout", "-q", "main", cwd=working.root)
        before = git("rev-parse", "main", cwd=working.root)
        put(working.root, RECORD, "id: SYS-ONE\nname: Uno\n")
        with self.assertRaises(team.TeamError) as caught:
            working.save("Ada", "Astray")
        self.assertTrue(str(caught.exception).startswith("not saved: "), str(caught.exception))
        self.assertEqual(git("rev-parse", "main", cwd=working.root), before)
        self.assertEqual(self.on_remote(), before)
        # Left alone: whoever checked that branch out may be at work on it.
        self.assertEqual(read(working.root, RECORD), "id: SYS-ONE\nname: Uno\n")

    def test_the_message_can_be_made_from_what_changed(self) -> None:
        working = self.working()
        put(working.root, RECORD, "id: SYS-ONE\nname: Uno\n")
        saved = working.save("Ada", lambda changed: "Changed " + " ".join(changed))
        self.assertEqual(git("log", "-1", "--format=%s", saved, cwd=self.remote), "Changed " + RECORD)

    def test_settle_clears_what_no_save_accounts_for(self) -> None:
        working = self.working()
        self.assertFalse(working.settle())
        put(working.root, RECORD, "id: SYS-ONE\nname: Uno\n")
        put(working.root, "30_VIEWS/by-hand.yaml", "by hand\n")
        with self.assertLogs("terrane.team", "WARNING") as logged:
            self.assertTrue(working.settle())
        self.assertEqual(len(logged.output), 1)
        # Someone's work is gone with this, so the log says whose files.
        for path in (RECORD, "30_VIEWS/by-hand.yaml"):
            self.assertIn(path, logged.output[0])
        self.assertEqual(read(working.root, RECORD), "id: SYS-ONE\nname: One\n")

    def test_the_log_counts_the_files_past_twenty(self) -> None:
        working = self.working()
        for number in range(23):
            put(working.root, "30_VIEWS/v-%02d.yaml" % number, "by hand\n")
        with self.assertLogs("terrane.team", "WARNING") as logged:
            working.settle()
        self.assertIn("v-19.yaml and 3 more", logged.output[0])
        self.assertNotIn("v-20.yaml", logged.output[0])

    def test_check_refuses_a_clone_with_a_commit_that_was_never_sent(self) -> None:
        working = self.working()
        put(working.root, RECORD, "id: SYS-ONE\nname: Uno\n")
        git("commit", "-qam", "never sent", cwd=working.root)
        put(working.root, RECORD, "id: SYS-ONE\nname: At work\n")
        # A server started again on the folder knows nothing of what it owed.
        for ask in (team.Working(working.root, self.settings).check, working.settle):
            with self.assertRaises(team.TeamError) as caught:
                ask()
            self.assertIn("never sent", str(caught.exception))
            self.assertIn("clone it afresh", str(caught.exception))
        self.assertEqual(read(working.root, RECORD), "id: SYS-ONE\nname: At work\n")
        git("push", "-q", "origin", "HEAD", cwd=working.root)
        git("checkout", "-q", "--", RECORD, cwd=working.root)
        working.check()
        git("update-ref", "-d", "refs/remotes/origin/terrane/working", cwd=working.root)
        with self.assertRaises(team.TeamError) as caught:
            working.check()
        self.assertIn("never sent", str(caught.exception))

    def test_the_working_branch_is_not_the_base_branch(self) -> None:
        with self.assertRaises(team.TeamError) as caught:
            team.Settings(str(self.remote), base="trunk", working="trunk")
        self.assertIn("trunk", str(caught.exception))
        self.assertIn("review", str(caught.exception))
        self.assertNotIn("remote.git", str(caught.exception))

    def test_a_save_that_cannot_be_put_back_says_why_it_failed_and_is_put_back_later(self) -> None:
        working = self.working()
        before, since = self.on_remote(), working.begin()
        put(working.root, RECORD, "id: SYS-ONE\nname: Uno\n")
        away = self.tmp / "away.git"
        self.remote.rename(away)
        real = working._git

        def no_reset(*args: str) -> str:
            if args[0] == "reset" and "--hard" in args:
                raise team.TeamError("git reset failed: a file is held")
            return real(*args)

        with mock.patch.object(working, "_git", no_reset), self.assertLogs("terrane.team", "ERROR") as logged, \
                self.assertRaises(team.TeamError) as caught:
            working.save("Ada", "Lost", since)
        self.assertIn("git push failed", str(caught.exception))
        self.assertNotIn("reset", str(caught.exception))
        self.assertIn("a file is held", logged.output[0])
        # The commit is still here, so the copy looks clean; an ignored file
        # beside it would look as if it had always been there.
        self.assertNotEqual(git("rev-parse", "HEAD", cwd=working.root), before)
        put(working.root, "10_MODEL/secrets.yaml", "left behind\n")
        away.rename(self.remote)
        self.assertTrue(working.settle())
        self.assertEqual(git("rev-parse", "HEAD", cwd=working.root), before)
        self.assertEqual(read(working.root, RECORD), "id: SYS-ONE\nname: One\n")
        self.assertEqual(working.begin(), since)
        self.assertFalse(working.settle())


    def test_check_refuses_a_clone_with_changes_that_were_never_committed(self) -> None:
        working = self.working()

        def edited(path: str) -> None:
            put(working.root, path, "at work\n")

        def staged() -> None:
            edited("staged.txt")
            git("add", "staged.txt", cwd=working.root)

        for name, change in (("a record", lambda: edited(RECORD)), ("outside the folders", lambda: edited(OUTSIDE)),
                             ("a new file", lambda: edited("scratch/new.txt")), ("a staged one", staged)):
            with self.subTest(change=name):
                change()
                with self.assertRaises(team.TeamError) as caught:
                    working.check()
                self.assertEqual(str(caught.exception),
                                 "the clone has changes that were never committed; clone it afresh")
                git("reset", "-q", "--hard", cwd=working.root)
                git("clean", "-qfd", cwd=working.root)
        # A file git ignores is one it says nothing of.
        edited("10_MODEL/secrets.yaml")
        working.check()

    def test_the_log_names_what_is_discarded_outside_the_folders_too(self) -> None:
        working = self.working()
        put(working.root, RECORD, "id: SYS-ONE\nname: Uno\n")
        put(working.root, OUTSIDE, "edited while it ran\n")
        put(working.root, "scratch/untracked.txt", "kept\n")
        with self.assertLogs("terrane.team", "WARNING") as logged:
            self.assertTrue(working.settle())
        self.assertEqual(len(logged.output), 1)
        for path in (RECORD, OUTSIDE):
            self.assertIn(path, logged.output[0])
        self.assertEqual(read(working.root, OUTSIDE), "kept by hand\n")
        # Not discarded, and not said to be.
        self.assertNotIn("untracked.txt", logged.output[0])
        self.assertEqual(read(working.root, "scratch/untracked.txt"), "kept\n")

    def test_a_put_back_names_what_it_discards_outside_the_folders(self) -> None:
        working = self.working()
        put(working.root, RECORD, "id: SYS-ONE\nname: Uno\n")
        put(working.root, OUTSIDE, "edited while it ran\n")
        self.remote.rename(self.tmp / "away.git")
        with self.assertLogs("terrane.team", "WARNING") as logged, self.assertRaises(team.TeamError):
            working.save("Ada", "Lost")
        self.assertEqual(len(logged.output), 1)
        self.assertIn(OUTSIDE, logged.output[0])
        self.assertNotIn(RECORD, logged.output[0])

    def test_git_failing_as_a_save_begins_still_puts_the_write_back(self) -> None:
        """A git that could not answer is no refusal: left on the disk, the
        write was read by everyone though its author was told it is not saved."""
        working = self.working()
        put(working.root, RECORD, "id: SYS-ONE\nname: Uno\n")
        real, failed = working._git, []

        def once(*args: str) -> str:
            if not failed:
                failed.append(args)
                raise team.TeamError("git rev-parse took longer than 60 seconds")
            return real(*args)

        with mock.patch.object(working, "_git", once), self.assertRaises(team.TeamError) as caught:
            working.save("Ada", "Slow")
        self.assertEqual(str(caught.exception), "not saved: git rev-parse took longer than 60 seconds")
        self.assertEqual(read(working.root, RECORD), "id: SYS-ONE\nname: One\n")


class TestARootThatIsRefused(_Remote):
    """What puts files back runs `git reset --hard`, over the whole
    repository the folder is in. On a root the check refuses that is somebody
    else's work: `save` once refused an estate in a larger repository, and
    reset the larger repository on its way out."""

    def refused(self, root: Path, outside: Path, before: str) -> None:
        """No method of a `Working` on `root` changes a byte there or beside it."""
        for path in (RECORD, OUTSIDE, "30_VIEWS/new.yaml"):
            put(root, path, "at work\n")
        outside.write_text("at work\n", encoding="utf-8")

        def seen() -> dict:
            top = outside.parent
            return {path: path.read_bytes() for path in sorted(top.rglob("*"))
                    if path.is_file() and ".git" not in path.relative_to(top).parts}

        was = seen()
        for name, ask in (("save", lambda w: w.save("Ada", "x")), ("save", lambda w: w.save("Ada", "x", frozenset())),
                          ("latest", lambda w: w.latest()), ("undo", lambda w: w.undo()),
                          ("undo", lambda w: w.undo(frozenset())), ("settle", lambda w: w.settle())):
            with self.subTest(method=name):
                with self.assertRaises(team.TeamError):
                    ask(team.Working(root, self.settings))
                self.assertEqual(seen(), was)
        for since, back_to in ((None, None), (frozenset(), None), (None, before)):
            with self.subTest(method="put_back", before=back_to):
                working = team.Working(root, self.settings)
                with self.assertLogs("terrane.team", "ERROR"):
                    working.put_back(since, back_to)
                self.assertEqual(seen(), was)
                # What it still owes is not paid on a refused root either.
                with self.assertRaises(team.TeamError):
                    working.settle()
                self.assertEqual(seen(), was)

    def test_an_estate_in_a_folder_of_a_larger_repository(self) -> None:
        larger = self.tmp / "larger" / "repository"
        for path, text in self.FILES.items():
            put(larger, "estate/" + path, text)
        put(larger, OUTSIDE, "committed\n")
        git("init", "-q", "-b", "terrane/working", cwd=larger)
        git("add", "-A", cwd=larger)
        git("commit", "-qm", "all of it", cwd=larger)
        git("remote", "add", "origin", str(self.remote), cwd=larger)
        git("update-ref", "refs/remotes/origin/terrane/working", "HEAD", cwd=larger)
        head = git("rev-parse", "HEAD", cwd=larger)
        self.refused(larger / "estate", larger / OUTSIDE, head)
        self.assertEqual(git("rev-parse", "HEAD", cwd=larger), head)

    def test_a_clone_on_another_branch(self) -> None:
        root = team.clone(self.settings, self.tmp / "beside" / "server")
        git("checkout", "-q", "main", cwd=root)
        head = git("rev-parse", "HEAD", cwd=root)
        self.refused(root, self.tmp / "beside" / "mine.txt", head)
        self.assertEqual(git("rev-parse", "HEAD", cwd=root), head)

    def test_a_plain_folder(self) -> None:
        self.refused(self.tmp / "beside" / "plain", self.tmp / "beside" / "mine.txt", "HEAD")


class TestAPushTheRemoteRefuses(_Remote):
    """The remote's own words are the only ones that say what to change."""

    RULE = "Policy 7: commits here need a work item"

    def hook(self, *lines: str) -> None:
        hook = self.remote / "hooks" / "pre-receive"
        hook.parent.mkdir(exist_ok=True)
        said = "".join("echo '%s' >&2\n" % line for line in lines)
        hook.write_text("#!/bin/sh\n%sexit 1\n" % said, encoding="utf-8", newline="\n")
        hook.chmod(0o755)

    def test_the_reason_is_the_remotes(self) -> None:
        working = self.working()
        self.hook(self.RULE, "", "see https://ada:s3cret@host.invalid/contoso/estate/rules")
        put(working.root, RECORD, "id: SYS-ONE\nname: Uno\n")
        with self.assertRaises(team.TeamError) as caught:
            working.save("Ada", "Refused")
        self.assertEqual(str(caught.exception),
                         "not saved: git push failed: pre-receive hook declined; %s; see (an address)" % self.RULE)
        self.assertEqual(read(working.root, RECORD), "id: SYS-ONE\nname: One\n")
        self.assertEqual(working.changed(), [])

    def test_a_long_answer_is_cut(self) -> None:
        working = self.working()
        self.hook(*["line %02d %s" % (number, "x" * 80) for number in range(40)])
        put(working.root, RECORD, "id: SYS-ONE\nname: Uno\n")
        with self.assertRaises(team.TeamError) as caught:
            working.save("Ada", "Refused")
        self.assertIn("pre-receive hook declined; line 00", str(caught.exception))
        self.assertLess(len(str(caught.exception)), 700)

    def test_without_a_reason_of_the_remotes_it_is_gits(self) -> None:
        ran = subprocess.CompletedProcess([], 128, "", "hint: x\nfatal: could not read from remote\nadvice\n")
        self.assertEqual(team._why_refused(ran, ""), "fatal: could not read from remote")
        ran.stderr = "remote: You may not push here.   \nfatal: unable to access: 403\n"
        self.assertEqual(team._why_refused(ran, ""), "fatal: unable to access: 403; You may not push here.")


class TestLatest(_Remote):
    def test_latest_takes_in_the_base_branch_and_a_hand_push(self) -> None:
        working = self.working()
        self.push(self.colleague("terrane/working", "on-working"), "10_MODEL/by-hand.yaml", "hand\n")
        self.push(self.colleague("main", "on-main"), "30_VIEWS/reviewed.yaml", "reviewed\n")
        self.assertEqual(working.latest(), 2)
        self.assertEqual(read(working.root, "10_MODEL/by-hand.yaml"), "hand\n")
        self.assertEqual(read(working.root, "30_VIEWS/reviewed.yaml"), "reviewed\n")
        self.assertEqual(self.on_remote(), git("rev-parse", "HEAD", cwd=working.root))
        said = git("log", "-1", "--format=%an|%ae|%cn", "terrane/working", cwd=self.remote)
        self.assertEqual(said, "Terrane|terrane@localhost.invalid|Terrane")
        self.assertEqual(working.latest(), 0)

    def test_latest_names_the_files_of_a_conflict_and_leaves_the_copy_as_it_was(self) -> None:
        working = self.working()
        put(working.root, RECORD, "id: SYS-ONE\nname: Ours\n")
        ours = working.save("Ada", "Ours")
        # A hand push comes in first, so that there is something to take back.
        hand = self.push(self.colleague("terrane/working", "on-working"), "10_MODEL/by-hand.yaml", "hand\n")
        self.push(self.colleague("main", "on-main"), RECORD, "id: SYS-ONE\nname: Theirs\n")
        with self.assertRaises(team.Conflict) as caught:
            working.latest()
        self.assertEqual(caught.exception.files, [RECORD])
        self.assertIn(RECORD, str(caught.exception))
        self.assertEqual(git("rev-parse", "HEAD", cwd=working.root), ours)
        self.assertEqual(git("status", "--porcelain", cwd=working.root), "")
        self.assertEqual(read(working.root, RECORD), "id: SYS-ONE\nname: Ours\n")
        self.assertEqual(self.on_remote(), hand)

    def _nothing_taken(self, working: team.Working, before: str) -> str:
        """What a Get latest that failed said, with the copy as it was."""
        with self.assertRaises(team.TeamError) as caught:
            working.latest()
        said = str(caught.exception)
        self.assertTrue(said.startswith("not taken in: "), said)
        # The person pressed Get latest; they saved nothing.
        self.assertNotIn("not saved", said)
        self.assertNotIn("remote.git", said)
        self.assertEqual(git("rev-parse", "HEAD", cwd=working.root), before)
        self.assertEqual(git("status", "--porcelain", cwd=working.root), "")
        self.assertFalse((working.root / "30_VIEWS" / "reviewed.yaml").exists())
        working.check()
        return said

    def test_latest_whose_push_fails_leaves_the_copy_as_it_was(self) -> None:
        working = self.working()
        before = self.on_remote()
        self.push(self.colleague("main"), "30_VIEWS/reviewed.yaml", "reviewed\n")
        # It can be read from and not written to, as with a token of too few rights.
        git("config", "remote.origin.pushurl", str(self.tmp / "nowhere.git"), cwd=working.root)
        self.assertIn("git push failed", self._nothing_taken(working, before))
        self.assertEqual(self.on_remote(), before)
        git("config", "--unset", "remote.origin.pushurl", cwd=working.root)
        self.assertEqual(working.latest(), 1)

    def test_latest_beaten_to_the_branch_says_to_press_it_again(self) -> None:
        working = self.working()
        before = self.on_remote()
        self.push(self.colleague("main", "on-main"), "30_VIEWS/reviewed.yaml", "reviewed\n")
        theirs = self.colleague("terrane/working", "on-working")
        real, pushed = working._fetch, []

        def fetch(*limit: int) -> None:
            real(*limit)
            pushed.append(self.push(theirs, "10_MODEL/theirs.yaml", "theirs\n"))

        with mock.patch.object(working, "_fetch", fetch):
            said = self._nothing_taken(working, before)
        self.assertTrue(said.endswith("press Get latest again"), said)
        self.assertEqual([self.on_remote()], pushed)
        working.latest()
        self.assertEqual(read(working.root, "10_MODEL/theirs.yaml"), "theirs\n")

    def test_latest_with_the_remote_away_says_so(self) -> None:
        working = self.working()
        before = self.on_remote()
        self.remote.rename(self.tmp / "away.git")
        self.assertIn("git fetch failed", self._nothing_taken(working, before))


class TestStatusAndChanges(_Remote):
    def test_status_counts_ahead_and_behind(self) -> None:
        working = self.working()
        for number in (1, 2):
            put(working.root, "10_MODEL/n.yaml", "%d\n" % number)
            working.save("Ada", "n")
        self.push(self.colleague("main"), "30_VIEWS/reviewed.yaml", "reviewed\n")
        self.assertEqual(working.status(), {"working": "terrane/working", "base": "main", "ahead": 2, "behind": 1,
                                            "unseen": 0})

    def test_status_counts_what_was_pushed_to_the_working_branch_by_hand(self) -> None:
        working = self.working()
        self.push(self.colleague("terrane/working"), "10_MODEL/theirs.yaml", "theirs\n")
        said = working.status()
        self.assertEqual((said["ahead"], said["behind"], said["unseen"]), (0, 0, 1))
        working.latest()
        self.assertEqual(working.counts()["unseen"], 0)

    def test_changes_lists_added_changed_and_removed(self) -> None:
        self.push(self.colleague("main", "seed"), "30_VIEWS/old.yaml", "old\n")
        working = self.working()
        put(working.root, "30_VIEWS/new.yaml", "new\n")
        put(working.root, RECORD, "id: SYS-ONE\nname: Uno\n")
        (working.root / "30_VIEWS" / "old.yaml").unlink()
        working.save("Ada", "Three kinds")
        # What arrived on the base branch since is not this branch's change.
        self.push(self.colleague("main", "later"), "library/later.yaml", "later\n")
        self.assertEqual(sorted(working.changes(), key=lambda c: c["path"]), [
            {"path": RECORD, "change": "changed"},
            {"path": "30_VIEWS/new.yaml", "change": "added"},
            {"path": "30_VIEWS/old.yaml", "change": "removed"},
        ])

    def test_status_counts_with_the_working_branch_gone_from_the_remote(self) -> None:
        """Deleted there with the pull request, and here by a git set to
        prune: the counts are about a branch that is not there to count."""
        working = self.working()
        put(working.root, RECORD, "id: SYS-ONE\nname: Uno\n")
        working.save("Ada", "Uno")
        git("config", "fetch.prune", "true", cwd=working.root)
        git("branch", "-D", "terrane/working", cwd=self.remote)
        said = working.status()
        self.assertEqual((said["ahead"], said["behind"], said["unseen"]), (1, 0, 0))
        self.assertEqual(working.counts(), said)

    def test_counts_ask_the_remote_nothing(self) -> None:
        working = self.working()
        self.push(self.colleague("main"), "30_VIEWS/reviewed.yaml", "reviewed\n")
        self.assertEqual(working.counts()["behind"], 0)
        working.status()
        self.assertEqual(working.counts()["behind"], 1)

    def test_copies_are_the_estate_before_and_after_the_working_branch(self) -> None:
        working = self.working()
        put(working.root, "30_VIEWS/new.yaml", "new\n")
        put(working.root, RECORD, "id: SYS-ONE\nname: Uno\n")
        working.save("Ada", "Two")
        # Arrived on the base branch since: no change of the working branch's.
        self.push(self.colleague("main"), "library/later.yaml", "later\n")
        working.status()
        into = self.tmp / "copies"
        into.mkdir()
        before, after = working.copies(into)
        self.assertEqual(read(before, RECORD), "id: SYS-ONE\nname: One\n")
        self.assertFalse((before / "30_VIEWS").exists())
        self.assertFalse((before / "library").exists())
        self.assertEqual(read(after, RECORD), "id: SYS-ONE\nname: Uno\n")
        self.assertEqual(read(after, "30_VIEWS/new.yaml"), "new\n")
        self.assertFalse((after / OUTSIDE).exists())
        self.assertEqual(git("status", "--porcelain", cwd=working.root), "")

    def test_a_copy_with_none_of_the_folders_is_empty(self) -> None:
        """With no folder named, `git archive` writes the whole repository."""
        bare = self._bare("begun.git", {OUTSIDE: "no estate yet\n"})
        self.settings = team.Settings(str(bare))
        theirs = self.tmp / "theirs"
        git("clone", "-q", str(bare), str(theirs), cwd=self.tmp)
        git("checkout", "-qb", "terrane/working", cwd=theirs)
        put(theirs, "10_MODEL/model.yaml", "name: Contoso\n")
        git("add", "-A", cwd=theirs)
        git("commit", "-qm", "an estate", cwd=theirs)
        git("push", "-q", "origin", "HEAD", cwd=theirs)
        into = self.tmp / "copies"
        into.mkdir()
        before, after = self.working().copies(into)
        self.assertEqual(list(before.iterdir()), [])
        self.assertEqual(read(after, "10_MODEL/model.yaml"), "name: Contoso\n")


class TestSecrets(_Remote):
    def test_git_errors_never_carry_the_address(self) -> None:
        url = "https://name:s3cret-token@127.0.0.1:1/org/repo.git"
        with self.assertRaises(team.TeamError) as caught:
            team.clone(team.Settings(url), self.tmp / "server")
        said = str(caught.exception)
        for part in ("s3cret-token", "name:", "org/repo"):
            self.assertNotIn(part, said)
        self.assertIsNone(caught.exception.__cause__)
        self.assertIsNone(caught.exception.__context__)

        working = self.working()
        git("remote", "set-url", "origin", url, cwd=working.root)
        with self.assertRaises(team.TeamError) as caught:
            team.Working(working.root, team.Settings()).status()
        for part in ("s3cret-token", "org/repo"):
            self.assertNotIn(part, str(caught.exception))

        for text in ("fatal: unable to access '%s/'" % url,
                     "fatal: unable to access 'https://127.0.0.1:1/org/repo.git/'",
                     "fatal: https://other:s3cret-token@example.com/x refused"):
            cleaned = team._without_secrets(text, url)
            self.assertNotIn("s3cret-token", cleaned)
            self.assertNotIn("org/repo", cleaned)

    def test_the_link_comes_from_the_clone_when_no_address_is_given(self) -> None:
        working = self.working()
        git("remote", "set-url", "origin", "https://name:s3cret-token@github.com/o/r.git", cwd=working.root)
        self.assertEqual(team.Working(working.root, team.Settings()).link(),
                         "https://github.com/o/r/compare/main...terrane%2Fworking?expand=1")
        self.assertNotIn("s3cret-token", repr(team.Settings("https://name:s3cret-token@github.com/o/r")))


class TestNamesAndLinks(unittest.TestCase):
    def test_author_of(self) -> None:
        self.assertEqual(team.author_of("a@b.com"), ("a@b.com", "a@b.com"))
        self.assertEqual(team.author_of("Ada Lovelace"), ("Ada Lovelace", "ada-lovelace@users.invalid"))
        self.assertEqual(team.author_of('Ada\n<Love>\r\u2028"lace"'),
                         ('AdaLove"lace"', "adalove-lace@users.invalid"))
        self.assertEqual(team.author_of("--upload-pack=x"), ("--upload-pack=x", "upload-pack-x@users.invalid"))
        self.assertEqual(team.author_of("Zoë Ångström"), ("Zoë Ångström", "zoë-ångström@users.invalid"))
        self.assertEqual(team.author_of("n" * 500), ("n" * 120, "n" * 120 + "@users.invalid"))
        for empty in ("", "  \n ", '<>"'):
            self.assertEqual(team.author_of(empty), ("someone", "someone@users.invalid"))

    def test_request_link(self) -> None:
        azure = "https://dev.azure.com/ORG/PROJECT/_git/REPO/pullrequestcreate?sourceRef=terrane%2Fworking&targetRef=main"
        old = azure.replace("https://dev.azure.com/ORG/", "https://ORG.visualstudio.com/")
        hub = "https://github.com/O/R/compare/main...terrane%2Fworking?expand=1"
        forms = [
            ("https://dev.azure.com/ORG/PROJECT/_git/REPO", azure),
            ("https://name:token@dev.azure.com/ORG/PROJECT/_git/REPO", azure),
            ("https://ORG.visualstudio.com/PROJECT/_git/REPO", old),
            ("git@ssh.dev.azure.com:v3/ORG/PROJECT/REPO", azure),
            ("https://github.com/O/R", hub),
            ("https://name:token@github.com/O/R", hub),
            ("git@github.com:O/R", hub),
            ("https://git.example.com/O/R", None),
            ("C:/repositories/estate", None),
        ]
        for url, expected in forms:
            for address in (url, url + ".git"):
                said = team.request_link(address, "terrane/working", "main")
                self.assertEqual(said, expected, address)
                self.assertNotIn("token", said or "", address)


if __name__ == "__main__":
    unittest.main()
