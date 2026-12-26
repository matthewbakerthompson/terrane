"""A proposal sent to the catalog's owner: a branch on the estate's remote,
and a pull request where a provider is named.

This is the one thing an agent can set off that reaches outside the
machine, so it is narrow on purpose. It takes a proposal's id and nothing
else: the records are the ones `terrane.agent.propose_change` checked and
saved, not ones a model can restate on the way. It works in a clone of
the remote, made in a scratch folder, so the estate on this machine is
never touched, not its files and not its `.git`. It checks the proposal
again against the clone, since the catalog may have moved since it was
made ready. And it merges nothing: what it opens is a request, and the
approval is a person's, in the repository's own review.
"""

from __future__ import annotations

import json
import re
import subprocess
import tempfile
from pathlib import Path
from typing import Callable, List, Optional

from .agent import AgentError, propose_change
from .schema import ENTITY_TYPES

#: The providers a pull request is opened through. `none` pushes the
#: branch and leaves the request to a person.
PROVIDERS = ("none", "github", "azure")

_PROPOSAL = re.compile(r"^P-[0-9a-f]{10}$")

OpenPr = Callable[[Path, str, str, str, str], str]


class SubmitError(AgentError):
    """Why a proposal could not be sent, as a sentence."""


def _git(where: Path, *args: str) -> str:
    """One git command's output; what git said, as a refusal, when it fails."""
    try:
        done = subprocess.run(["git", "-c", "core.longpaths=true", "-C", str(where), *args], capture_output=True,
                              text=True, encoding="utf-8", errors="replace")
    except OSError as exc:
        raise SubmitError("git could not be run: %s" % exc) from exc
    if done.returncode:
        said = (done.stderr or done.stdout).strip().splitlines()
        raise SubmitError("git %s failed: %s" % (args[0], said[-1] if said else "it did not say why"))
    return done.stdout.strip()


def _github(clone: Path, branch: str, base: str, title: str, body: str) -> str:
    """The pull request opened with GitHub's own command, and its address."""
    try:
        done = subprocess.run(["gh", "pr", "create", "--head", branch, "--base", base, "--title", title,
                               "--body", body], cwd=str(clone), capture_output=True, text=True, encoding="utf-8",
                              errors="replace")
    except OSError as exc:
        raise SubmitError("gh, GitHub's command, could not be run: %s" % exc) from exc
    if done.returncode:
        raise SubmitError((done.stderr or done.stdout).strip() or "gh pr create failed")
    lines = [line for line in done.stdout.strip().splitlines() if line.startswith("http")]
    return lines[-1] if lines else done.stdout.strip()


def _azure(clone: Path, branch: str, base: str, title: str, body: str) -> str:
    from .azure_devops import open_request

    return open_request(clone, branch, base, title, body)


def _line(value: object) -> str:
    """A value on one line. A record's name with a line break in it wrote a
    line of its own into the request, "Asked for by" the CIO if it liked."""
    return " ".join(str(value or "").split())


def _words(saved: dict, sender: str = "") -> tuple:
    """The request's title and body, from what the proposal adds."""
    adds = saved.get("adds") or {}
    # Each record's name by its own id. Read off any field ending in `_id`,
    # the connection's record gave the system it starts at the connection's name.
    named = {}
    for type_name, rows in (saved.get("records") or {}).items():
        if type_name in ENTITY_TYPES and isinstance(rows, list):
            for record in rows:
                entity_id = str(record.get(ENTITY_TYPES[type_name].pk) or "")
                named[entity_id] = _line(record.get("name") or entity_id)
    things = [named.get(i, i) for t, ids in adds.items() if t != "interfaces" for i in ids]
    lines = len(adds.get("interfaces", []))
    title = "Proposal %s: %s" % (saved["proposal"], ", ".join(things[:3]) or "%d connection(s)" % lines)
    if len(things) > 3:
        title += " and %d more" % (len(things) - 3)
    # Written to be read as Markdown, where lines that touch run together:
    # the first real request showed who asked and the owner as one sentence.
    body: List[str] = ["Proposed through the catalog's agent and checked against the catalog before it was sent. "
                       "Nothing is in the catalog until this is approved and merged.", ""]
    if saved.get("requester"):
        body.append("- Asked for by: %s" % _line(saved["requester"]))
    if sender and _line(sender) != _line(saved.get("requester")):
        body.append("- Sent by: %s" % _line(sender))
    if saved.get("owner"):
        body.append("- Owner named for what had none: %s" % _line(saved["owner"]))
    body.append("")
    body.append("Adds:")
    body.append("")
    for type_name, ids in adds.items():
        for entity_id in ids:
            body.append("- %s %s%s" % (type_name, entity_id,
                                       " (%s)" % named[entity_id] if named.get(entity_id, entity_id) != entity_id
                                       else ""))
    for new, old in (saved.get("same") or {}).items():
        body.append("- %s was said to be the recorded %s, and is not added" % (_line(new), _line(old)))
    for entity_id in saved.get("new") or []:
        if entity_id not in named:
            continue        # not a record of the proposal's
        body.append("- %s resembles a recorded record and was said to be new: worth a second look" % entity_id)
    return title, "\n".join(body)


def submit_proposal(root: Path, out_dir: Path, proposal: str, provider: str = "none",
                    open_pr: Optional[OpenPr] = None, sender: str = "") -> dict:
    """Send the proposal `propose_change` saved under `out_dir` as a branch
    on the estate's remote, and open a pull request through `provider`.
    `sender` is who sends it, said on the request when that is not who
    proposed it.

    The states: `submitted` (a pull request is open, at `pull_request`),
    `pushed` (the branch is on the remote and a person opens the request),
    `already_submitted`, and `not_submitted` when the catalog on the remote
    has changed so that the proposal no longer stands as it was."""
    from .join import join_estate

    root, out_dir = Path(root), Path(out_dir)
    if not isinstance(proposal, str) or not _PROPOSAL.match(proposal):
        raise AgentError("%r is not a proposal's id; propose_change gives one, as P-0a1b2c3d4e, when a proposal "
                         "comes back ready" % (proposal,))
    file = out_dir / "proposals" / ("%s.json" % proposal)
    if not file.is_file():
        raise AgentError("there is no proposal %s here; only one propose_change made ready on this server can "
                         "be sent" % proposal)
    if provider not in PROVIDERS:
        raise AgentError("pull requests are opened through %s, not %r" % (" or ".join(PROVIDERS), provider))
    saved = json.loads(file.read_text(encoding="utf-8"))
    try:
        top = Path(_git(root, "rev-parse", "--show-toplevel"))
        url = _git(root, "remote", "get-url", "origin")
    except SubmitError as exc:
        raise AgentError("the estate is not in a git repository with a remote called origin, so there is nowhere "
                         "to send a proposal for approval (%s)" % exc) from exc
    inside = root.resolve().relative_to(top.resolve())
    branch = "terrane/proposal-%s" % proposal
    head = _git(root, "ls-remote", "--symref", url, "HEAD")
    found = re.search(r"^ref: refs/heads/(\S+)\s+HEAD", head, re.M)
    if not found:
        raise SubmitError("the remote does not say which branch is its main one")
    base = found.group(1)
    if _git(root, "ls-remote", "--heads", url, branch):
        return {"state": "already_submitted", "proposal": proposal, "branch": branch,
                "said": "this proposal was sent before and waits on the branch %s; it is not sent twice" % branch}
    with tempfile.TemporaryDirectory(prefix="aac-submit-") as tmp:
        clone = Path(tmp) / "repo"
        _git(Path(tmp), "clone", "--quiet", "--depth", "1", "--branch", base, url, str(clone))
        estate = clone / inside
        # Checked again, against the remote's catalog as it is now: the
        # proposal was made ready against this machine's copy, some time ago.
        again = propose_change(estate, Path(tmp) / "out", saved.get("records") or {}, same=saved.get("same") or {},
                               new=saved.get("new") or [], owner=saved.get("owner") or "",
                               requester=saved.get("requester") or "")
        if again.get("state") != "ready" or again.get("adds") != saved.get("adds"):
            kept = {k: v for k, v in again.items() if k in ("problems", "decide", "owner_needed", "already_here")}
            return dict(kept, state="not_submitted", proposal=proposal, found=again.get("state"),
                        said="the catalog has changed since this proposal was made ready, and it no longer stands "
                             "as it was; propose it again and show the person what comes back")
        join_estate(saved["records"], estate, owner=saved.get("owner") or None,
                    source_name="proposal %s" % proposal, same=saved.get("same") or None)
        title, body = _words(saved, sender)
        _git(clone, "checkout", "--quiet", "-b", branch)
        _git(clone, "add", "--all")
        _git(clone, "commit", "--quiet", "-m", title, "-m", body)
        _git(clone, "push", "--quiet", "origin", branch)
        result = {"state": "pushed", "proposal": proposal, "branch": branch, "base": base, "pull_request": "",
                  "said": "the proposal is on the branch %s of the catalog's repository; a pull request from it "
                          "to %s is the catalog owner's to approve, and nothing is in the catalog until then"
                          % (branch, base)}
        opener = open_pr or {"github": _github, "azure": _azure}.get(provider)
        if provider != "none" and opener is not None:
            try:
                result["pull_request"] = opener(clone, branch, base, title, body)
            except SubmitError as exc:
                result["said"] = ("the branch %s is on the catalog's repository, but the pull request could not be "
                                  "opened (%s); someone opens it by hand" % (branch, exc))
            else:
                result["state"] = "submitted"
                result["said"] = ("a pull request is open at %s for the catalog's owner to approve; nothing is in "
                                  "the catalog until it is merged" % result["pull_request"])
    (out_dir / "proposals" / ("%s.submitted.json" % proposal)).write_text(json.dumps(result, indent=2),
                                                                           encoding="utf-8")
    return result
