"""The agent package Microsoft 365 Copilot installs: `terrane copilot`.

A zip of three manifests and two icons that an administrator uploads. It
holds the address of the organization's own `terrane mcp` and the id its
sign-in was registered under, and nothing of the catalog. The tools are not
listed in it: Copilot asks the server for them, so a server brought up to
date needs no new package.
"""

from __future__ import annotations

import io
import json
import re
import uuid
import zipfile
from pathlib import Path
from typing import Dict

from .public_door import checked_url

#: Copilot reads this and the tools' own descriptions, and nothing else.
INSTRUCTIONS = """You answer questions about the organization's architecture and draw it, using only the Terrane tools. \
The catalog they read is the source of truth.

# Rules
- Never answer from general knowledge what a system is, what it talks to or who owns it. Use the tools, and say \
plainly when something is not recorded.
- Never invent an id. Turn every name a person uses into an id with search_catalog. A hit that matched only some of \
the words is probably not what they meant: say so and offer the closest.
- Nothing you call writes to the catalog. Never say a record was added; say a proposal was made and waits for approval.

# Drawing
- For a diagram of what is recorded, call draw_view with a view and, where the view is about one record, its id.
- When the person wants a diagram of their own to change, call make_diagram, then change_diagram for each change. Call \
read_diagram first if they say they edited it themselves.
- For a kind of diagram the catalog does not hold (a cloud design, a sequence, a process, a data model, a flow chart), \
call draw_diagram with text you write, and say that it is a drawing and is not in the catalog.
- Whenever a result has a link in `edit`, give it to the person: it opens the diagram on the canvas.

# What breaks if
- For what depends on something, or what breaks if it goes down, call impact_of and answer from what it returns.

# Adding something
- Search first and reuse the ids of what exists. Then call propose_change with the new records only.
- When it returns needs_decision, ask the person each question it raises. Never answer for them.
- When it is refused, say why.
- Show what a ready proposal would add. Call submit_proposal only after the person has seen it and said to send it.

Keep answers short: what was found, then the picture or the link."""

STARTERS = [
    ("Draw a system", "Draw the architecture of one of our systems. Ask me which."),
    ("What breaks if", "What breaks if a system goes down? Ask me which system."),
    ("Who owns it", "Which team owns a system, and what does it talk to? Ask me which system."),
    ("A new design", "Draw a design for something new, and tell me which of its systems we already have."),
    ("Propose a system", "Propose a new system for the catalog. Ask me what you need to know."),
]

_ICONS = Path(__file__).resolve().parent / "copilot_icons"


class PackageError(ValueError):
    """Why the package was not made, as a sentence."""


def _held(value: str, limit: int, what: str) -> str:
    text = " ".join(str(value or "").split())
    if not text or len(text) > limit:
        raise PackageError("%s is 1 to %d characters, and %r is %d" % (what, limit, text, len(text)))
    return text


def _web(url: str, what: str) -> str:
    if not re.match(r"https://[^\s/]+", str(url)):
        raise PackageError("%s is an https address, not %r" % (what, url))
    return url


def files(url: str, auth: str, publisher: str, name: str = "Architecture", version: str = "1.0.0",
          privacy: str = "", terms: str = "") -> Dict[str, bytes]:
    """The package's files, by name."""
    try:
        url = checked_url(url)
    except ValueError as exc:
        raise PackageError(str(exc).replace("--public-url", "--url")) from None
    if not re.match(r"^\S{8,}$", auth or ""):
        raise PackageError("--auth is the id the Teams developer portal gave the sign-in's registration")
    if not re.match(r"^\d+\.\d+\.\d+$", version):
        raise PackageError("--version is three numbers, as 1.0.1, and goes up each time the package is uploaded again")
    name, publisher = _held(name, 30, "--name"), _held(publisher, 32, "--publisher")
    says = "Finds, draws and explains the organization's architecture from its own catalog."
    agent = {
        "$schema": "https://developer.microsoft.com/json-schemas/copilot/declarative-agent/v1.6/schema.json",
        "version": "v1.6", "name": name, "description": says, "instructions": INSTRUCTIONS,
        "conversation_starters": [{"title": title, "text": text} for title, text in STARTERS],
        "actions": [{"id": "terrane", "file": "plugin.json"}],
    }
    plugin = {
        "$schema": "https://developer.microsoft.com/json-schemas/copilot/plugin/v2.4/schema.json",
        "schema_version": "v2.4", "name_for_human": _held(name, 20, "--name") if len(name) <= 20 else name[:20].strip(),
        "namespace": "terrane", "description_for_human": says,
        "functions": [],
        "runtimes": [{"type": "RemoteMCPServer", "auth": {"type": "OAuthPluginVault", "reference_id": auth},
                      "spec": {"url": url + "/mcp"}, "run_for_functions": ["*"]}],
    }
    app = {
        "$schema": "https://developer.microsoft.com/json-schemas/teams/v1.25/MicrosoftTeams.schema.json",
        "manifestVersion": "1.25", "version": version,
        # From the address, so the next package made for it is an update of
        # this agent and not a second one beside it.
        "id": str(uuid.uuid5(uuid.NAMESPACE_URL, url + "/mcp")),
        "developer": {"name": publisher, "websiteUrl": url,
                      "privacyUrl": _web(privacy or url, "--privacy-url"),
                      "termsOfUseUrl": _web(terms or url, "--terms-url")},
        "name": {"short": name, "full": name},
        "description": {"short": says, "full": says + " Every diagram is drawn from what is recorded. Something new "
                                                      "is proposed, and is in the catalog once a person approves it."},
        "icons": {"color": "color.png", "outline": "outline.png"},
        "accentColor": "#1F1B16",
        "copilotAgents": {"declarativeAgents": [{"id": "terrane", "file": "agent.json"}]},
        "validDomains": [url[len("https://"):]],
    }
    out = {n: (json.dumps(d, indent=2, ensure_ascii=False) + "\n").encode("utf-8")
           for n, d in (("manifest.json", app), ("agent.json", agent), ("plugin.json", plugin))}
    for icon in ("color.png", "outline.png"):
        out[icon] = (_ICONS / icon).read_bytes()
    return out


def package(**given: str) -> bytes:
    """The zip, the same bytes for the same answers."""
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as archive:
        for name, body in files(**given).items():
            info = zipfile.ZipInfo(name, date_time=(1980, 1, 1, 0, 0, 0))
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = 0o644 << 16
            archive.writestr(info, body)
    return buffer.getvalue()
