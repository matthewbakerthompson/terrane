"""A proposal sent for approval: a branch on the estate's remote and a pull
request, made in a clone, with the estate itself left as it was."""

from __future__ import annotations

import io
import json
import os
import subprocess
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

from _fixture import remove_scratch

from terrane import agent, cli, submit

SERVICE = {
    "systems": [{"system_id": "SYS-CHARGEBACK-ANALYTICS", "name": "Chargeback Analytics",
                 "company_domain": "Payments", "criticality": "Medium"}],
    "interfaces": [{"interface_id": "INT-CHARGEBACK-LEDGER", "source_system_id": "SYS-CHARGEBACK-ANALYTICS",
                    "target_system_id": "SYS-CORE-LEDGER", "protocol": "HTTPS"}],
}

#: The tests' own git identity, so a machine with none configured commits.
WHO = {"GIT_AUTHOR_NAME": "A Tester", "GIT_AUTHOR_EMAIL": "tester@example.com",
       "GIT_COMMITTER_NAME": "A Tester", "GIT_COMMITTER_EMAIL": "tester@example.com"}


def git(where: Path, *args: str) -> str:
    done = subprocess.run(["git", "-c", "core.longpaths=true", "-C", str(where), *args], capture_output=True,
                          text=True, env=dict(os.environ, **WHO))
    if done.returncode:
        raise AssertionError("git %s: %s" % (" ".join(args), done.stderr))
    return done.stdout.strip()


class TestSubmit(unittest.TestCase):
    """One estate with a remote for the class: the packaged sample in a
    repository of its own, pushed to a bare one beside it. Each test
    proposes something of its own, so none waits on another's branch."""

    @classmethod
    def setUpClass(cls) -> None:
        cls.tmp = Path(tempfile.mkdtemp(prefix="aac-submit-test-"))
        cls.addClassCleanup(remove_scratch, cls.tmp, "aac-submit-test-")
        cls.root, cls.remote, cls.out = cls.tmp / "estate", cls.tmp / "remote.git", cls.tmp / "out"
        with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
            assert cli.main(["init", str(cls.root), "--sample"]) == 0
        subprocess.run(["git", "init", "--bare", "-b", "main", str(cls.remote)], capture_output=True, check=True)
        git(cls.root, "init", "-b", "main")
        git(cls.root, "add", "-A")
        git(cls.root, "commit", "-q", "-m", "The estate")
        git(cls.root, "remote", "add", "origin", str(cls.remote))
        git(cls.root, "push", "-q", "origin", "main")
        cls._env = dict(os.environ)
        os.environ.update(WHO)
        cls.addClassCleanup(lambda: (os.environ.clear(), os.environ.update(cls._env)))
        cls.ready = agent.propose_change(cls.root, cls.out, SERVICE, owner="ORG-FRAUD", requester="a.person")
        assert cls.ready["state"] == "ready", cls.ready

    def _another(self, n: int) -> str:
        records = {"systems": [{"system_id": "SYS-ZETA-%d" % n, "name": "Zeta Quorum %d" % n,
                                "company_domain": "Payments"}]}
        said = agent.propose_change(self.root, self.out, records, owner="ORG-FRAUD")
        self.assertEqual(said["state"], "ready", said)
        return said["proposal"]

    def test_a_proposal_becomes_a_branch_on_the_remote_and_the_estate_is_untouched(self) -> None:
        head, branches = git(self.root, "rev-parse", "HEAD"), git(self.root, "branch", "--list")
        main = git(self.remote, "rev-parse", "main")
        said = submit.submit_proposal(self.root, self.out, self.ready["proposal"])
        self.assertEqual(said["state"], "pushed", said)
        self.assertEqual(said["branch"], "terrane/proposal-%s" % self.ready["proposal"])
        changed = git(self.remote, "show", "--stat", "--format=%s%n%b", said["branch"])
        self.assertIn("SYS-CHARGEBACK-ANALYTICS.yaml", changed)
        self.assertIn("INT-CHARGEBACK-LEDGER.yaml", changed)
        self.assertIn(self.ready["proposal"], changed)
        # Named as a person named it: the connection beside it carries the
        # system's id too, and its record took the name's place.
        self.assertIn("Chargeback Analytics", changed.splitlines()[0])
        self.assertIn("a.person", changed)
        self.assertNotIn("Co-Authored", changed)
        # Nothing of the estate moved: not its files, its HEAD or its branches.
        self.assertEqual(git(self.root, "status", "--porcelain"), "")
        self.assertEqual(git(self.root, "rev-parse", "HEAD"), head)
        self.assertEqual(git(self.root, "branch", "--list"), branches)
        self.assertEqual(git(self.remote, "rev-parse", "main"), main)  # and nothing is merged
        # And a second asking opens no second branch.
        again = submit.submit_proposal(self.root, self.out, self.ready["proposal"])
        self.assertEqual(again["state"], "already_submitted", again)

    def test_a_pull_request_is_opened_where_a_provider_is_named(self) -> None:
        asked = []

        def open_pr(clone: Path, branch: str, base: str, title: str, body: str) -> str:
            asked.append((branch, base, title, body))
            return "https://example.test/pull/7"

        proposal = self._another(1)
        said = submit.submit_proposal(self.root, self.out, proposal, provider="github", open_pr=open_pr)
        self.assertEqual(said["state"], "submitted", said)
        self.assertEqual(said["pull_request"], "https://example.test/pull/7")
        branch, base, title, body = asked[0]
        self.assertEqual((branch, base), ("terrane/proposal-%s" % proposal, "main"))
        self.assertIn("Zeta Quorum 1", title)
        self.assertIn("SYS-ZETA-1", body)
        self.assertIn("ORG-FRAUD", body)
        # Read as Markdown, where lines that touch run together: the first
        # real request showed who asked and the owner as one sentence.
        lines = body.splitlines()
        for at, line in enumerate(lines[:-1]):
            if line and not line.startswith("- "):
                self.assertEqual(lines[at + 1], "", "%r runs into %r" % (line, lines[at + 1]))

    def test_a_pull_request_that_cannot_be_opened_leaves_the_branch_and_says_so(self) -> None:
        def open_pr(*_args) -> str:
            raise submit.SubmitError("gh is not signed in")

        said = submit.submit_proposal(self.root, self.out, self._another(2), provider="github", open_pr=open_pr)
        self.assertEqual(said["state"], "pushed", said)
        self.assertIn("gh is not signed in", said["said"])

    def test_a_catalog_that_changed_since_is_checked_again(self) -> None:
        # Someone records the same system on the remote before the proposal is sent.
        proposal = self._another(3)
        other = self.tmp / "other"
        subprocess.run(["git", "-c", "core.longpaths=true", "clone", "-q", str(self.remote), str(other)],
                       capture_output=True, check=True)
        (other / "10_MODEL" / "systems" / "SYS-ZETA-3.yaml").write_text(
            "system_id: SYS-ZETA-3\nname: Zeta Quorum 3\nstatus: Active\nowner_org_id: ORG-FRAUD\n"
            "criticality: Medium\ncompany_domain: Payments\n", encoding="utf-8")
        git(other, "add", "-A")
        git(other, "commit", "-q", "-m", "Recorded meanwhile")
        git(other, "push", "-q", "origin", "main")
        said = submit.submit_proposal(self.root, self.out, proposal)
        self.assertEqual(said["state"], "not_submitted", said)
        self.assertIn("changed", said["said"])
        self.assertEqual(git(self.remote, "branch", "--list", "terrane/proposal-%s" % proposal), "")

    def test_only_a_proposal_that_was_made_ready_here_is_sent(self) -> None:
        for proposal in ("P-0000000000", "../../x", "P-34959fc62e/../..", "", 7):
            with self.assertRaises(agent.AgentError):
                submit.submit_proposal(self.root, self.out, proposal)

    def test_an_estate_with_no_remote_is_refused(self) -> None:
        alone = self.tmp / "alone"
        with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
            cli.main(["init", str(alone), "--sample"])
        (self.out / "proposals").mkdir(parents=True, exist_ok=True)
        with self.assertRaises(agent.AgentError) as caught:
            submit.submit_proposal(alone, self.out, self.ready["proposal"])
        self.assertIn("git", str(caught.exception))

    def test_an_estate_in_a_folder_of_a_larger_repository_is_sent_from_its_folder(self) -> None:
        repo, remote, out = self.tmp / "mono", self.tmp / "mono.git", self.tmp / "mono-out"
        estate = repo / "estates" / "acme"
        with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
            assert cli.main(["init", str(estate), "--sample"]) == 0
        (repo / "README.md").write_text("Other things live here too.\n", encoding="utf-8")
        subprocess.run(["git", "init", "--bare", "-b", "main", str(remote)], capture_output=True, check=True)
        git(repo, "init", "-b", "main")
        git(repo, "add", "-A")
        git(repo, "commit", "-q", "-m", "A repository with an estate in it")
        git(repo, "remote", "add", "origin", str(remote))
        git(repo, "push", "-q", "origin", "main")
        ready = agent.propose_change(estate, out, SERVICE, owner="ORG-FRAUD")
        self.assertEqual(ready["state"], "ready", ready)
        said = submit.submit_proposal(estate, out, ready["proposal"])
        self.assertEqual(said["state"], "pushed", said)
        changed = git(remote, "show", "--stat", "--format=", said["branch"])
        self.assertIn("estates/acme/10_MODEL/systems/SYS-CHARGEBACK-ANALYTICS.yaml", changed)
        self.assertEqual(git(repo, "status", "--porcelain"), "")

    def test_the_tool_is_off_unless_the_server_was_started_with_it(self) -> None:
        said = agent.call(self.root, self.out, "submit_proposal", {"proposal": self.ready["proposal"]})
        self.assertEqual(said["state"], "refused", said)
        self.assertIn("--submit", said["said"])
        self.assertIn("pull request", agent.TOOLS["submit_proposal"])
        self.assertIn("confirm", agent.TOOLS["submit_proposal"])
        on = agent.call(self.root, self.out, "submit_proposal", {"proposal": "P-0000000000"}, submit="none")
        self.assertEqual(on["state"], "refused", on)
        self.assertIn("P-0000000000", on["said"])
        saved = json.loads((self.out / "proposals" / ("%s.json" % self.ready["proposal"])).read_text("utf-8"))
        self.assertEqual(saved["requester"], "a.person")


if __name__ == "__main__":
    unittest.main()
