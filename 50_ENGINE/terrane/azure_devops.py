"""A pull request on Azure DevOps, for `terrane.submit`.

Through its REST API and nothing to install. It signs in with the credential
git itself has for the remote (`git credential fill`): whoever can push the
branch can open the request, on a person's machine as in a container, and
there is no second secret to keep.
"""

from __future__ import annotations

import base64
import json
import os
import re
import subprocess
import urllib.error
import urllib.request
from pathlib import Path
from typing import NamedTuple, Optional, Tuple
from urllib.parse import quote, unquote, urlsplit

#: What Azure DevOps takes of a request's description.
DESCRIPTION = 4000


class Repository(NamedTuple):
    project: str        # https://dev.azure.com/org/project, no login in it
    name: str
    login: str          # the one written in the remote, if any


def repository(remote: str) -> Optional[Repository]:
    """The repository a remote names, None when it is not Azure DevOps'.
    Each part comes out percent-encoded, as an address needs it."""
    ssh = re.match(r"^(?:ssh://)?[^@/]+@(?:ssh\.dev\.azure\.com|vs-ssh\.visualstudio\.com)(?::\d+)?[:/]v3/"
                   r"([^/]+)/([^/]+)/([^/]+?)/?$", remote)
    if ssh:
        org, project, name = (quote(unquote(part), safe="") for part in ssh.groups())
        return Repository("https://dev.azure.com/%s/%s" % (org, project), name, "")
    parts = urlsplit(remote)
    before, git, name = parts.path.partition("/_git/")
    if parts.scheme not in ("https", "http") or not parts.hostname or not git or not name.strip("/"):
        return None
    if parts.scheme == "http" and parts.hostname not in ("127.0.0.1", "localhost"):
        return None     # the credential would cross the network in the clear
    name = quote(unquote(name.strip("/")), safe="")
    path = [quote(unquote(p), safe="") for p in before.split("/") if p]
    # A project's own repository may be written without the project.
    hosted = parts.hostname.lower()
    named = [p for p in path if p.lower() != "defaultcollection"]
    if hosted == "dev.azure.com" and len(named) < 2 or hosted.endswith(".visualstudio.com") and not named:
        path.append(name)
    where = parts.hostname + (":%d" % parts.port if parts.port else "")
    return Repository("/".join(["%s://%s" % (parts.scheme, where)] + path), name, unquote(parts.username or ""))


def credential(repo: Repository) -> Tuple[str, str]:
    """The login and secret git has for the repository, ("", "") for none.
    Never asked of a person: nobody is at this server's keyboard."""
    parts = urlsplit(repo.project)
    asked = {"protocol": parts.scheme, "host": parts.netloc,
             "path": unquote("%s/_git/%s" % (parts.path.strip("/"), repo.name))}
    if repo.login:
        asked["username"] = repo.login
    try:
        done = subprocess.run(["git", "credential", "fill"], input="".join("%s=%s\n" % i for i in asked.items()) + "\n",
                              capture_output=True, text=True, encoding="utf-8", timeout=60,
                              env=dict(os.environ, GIT_TERMINAL_PROMPT="0", GCM_INTERACTIVE="never"))
    except (OSError, subprocess.TimeoutExpired):
        return "", ""
    said = dict(line.split("=", 1) for line in done.stdout.splitlines() if "=" in line)
    return (said.get("username", ""), said.get("password", "")) if done.returncode == 0 else ("", "")


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    """Refused a credential, Azure DevOps sends its caller to a sign-in
    page, and urllib would carry the credential along."""

    def redirect_request(self, *_args, **_kwargs):
        return None


def open_request(clone: Path, branch: str, base: str, title: str, body: str) -> str:
    """The pull request opened, and its address (`terrane.submit.OpenPr`)."""
    from .submit import SubmitError, _git

    repo = repository(_git(clone, "remote", "get-url", "origin"))
    if repo is None:
        raise SubmitError("the estate's remote is not an Azure DevOps repository, as "
                          "https://dev.azure.com/organization/project/_git/repository")
    login, secret = credential(repo)
    if not secret:
        raise SubmitError("git has no credential for %s to open it with" % urlsplit(repo.project).netloc)
    if len(body) > DESCRIPTION:
        body = body[:DESCRIPTION - 30].rsplit("\n", 1)[0] + "\n\n(and more, in the files)"
    # Git's own sign-in for Azure DevOps hands out an Entra token, which is a
    # bearer's; a personal access token goes as a password.
    bearer = secret.count(".") == 2 and secret.startswith("eyJ")
    signed = "Bearer " + secret if bearer else \
        "Basic " + base64.b64encode(("%s:%s" % (login, secret)).encode("utf-8")).decode("ascii")
    request = urllib.request.Request(
        "%s/_apis/git/repositories/%s/pullrequests?api-version=7.1" % (repo.project, repo.name), method="POST",
        data=json.dumps({"sourceRefName": "refs/heads/" + branch, "targetRefName": "refs/heads/" + base,
                         "title": title[:400], "description": body}).encode("utf-8"),
        headers={"Authorization": signed, "Content-Type": "application/json", "Accept": "application/json"})
    try:
        with urllib.request.build_opener(_NoRedirect).open(request, timeout=60) as answer:
            said = json.loads(answer.read().decode("utf-8"))
        number = int(said["pullRequestId"])
    except urllib.error.HTTPError as exc:
        why = "it refused the sign-in" if exc.code in (302, 401, 403) else ""
        if not why:
            try:
                why = str(json.loads(exc.read().decode("utf-8")).get("message") or "")
            except (ValueError, AttributeError):
                pass
        raise SubmitError("Azure DevOps answered %d%s" % (exc.code, ": " + why if why else "")) from None
    except (OSError, ValueError, KeyError, TypeError) as exc:
        # A page and not JSON is its sign-in page, with a 203.
        raise SubmitError("Azure DevOps did not open it (%s)" % (
            "it answered with a sign-in page" if isinstance(exc, ValueError) else exc)) from None
    return "%s/_git/%s/pullrequest/%d" % (repo.project, repo.name, number)
