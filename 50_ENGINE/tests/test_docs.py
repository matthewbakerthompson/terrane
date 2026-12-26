"""The documents a person reads, held to what is there: every link inside the
repository opens something, every heading a link names is on the page, and
every `terrane` command and option written down is one the command line takes.

Prose goes stale one rename at a time, and nobody notices a dead link by
writing a different page.
"""

from __future__ import annotations

import argparse
import re
import shlex
import sys
import unittest
from pathlib import Path
from typing import Dict, Iterator, List, Set, Tuple

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

REPO = Path(__file__).resolve().parents[2]

#: The pages a person is sent to. The changelog is read as far as the newest
#: release: below that it says what a command was called at the time.
PAGES = sorted(
    p for pattern in ("README.md", "SECURITY.md", "CHANGELOG.md", "docs/*.md", "00_METHOD/*.md", "[2-6]*_*/README.md",
                      "60_SOURCES/*/README.md", "80_APP/README.md", "90_EXAMPLE/README.md",
                      "90_EXAMPLE/*/README.md", "deploy/*/README.md", "plugins/*/README.md")
    for p in REPO.glob(pattern))

LINK = re.compile(r"(?<!!)\[[^\]]*\]\(([^)\s]+)\)|!\[[^\]]*\]\(([^)\s]+)\)")
FENCE = re.compile(r"^( *)(```|~~~)")


def _read(page: Path) -> str:
    text = page.read_text(encoding="utf-8")
    return "".join(re.split(r"^(?=## )", text, flags=re.M)[:2]) if page.name == "CHANGELOG.md" else text


def _parts(text: str) -> Tuple[str, List[str]]:
    """The prose, and the lines inside code fences, a line that ends in a
    backslash joined to the next."""
    prose, code, inside = [], [], False
    for line in text.splitlines():
        if FENCE.match(line):
            inside = not inside
        elif inside:
            if code and code[-1].endswith("\\"):
                code[-1] = code[-1][:-1] + line.strip()
            else:
                code.append(line.strip())
        else:
            prose.append(line)
    return "\n".join(prose), code


def _anchors(text: str) -> Set[str]:
    """GitHub's name for each heading: lower case, punctuation out, spaces
    to hyphens, and a number after a name seen before."""
    seen: Dict[str, int] = {}
    out = set()
    prose, _ = _parts(text)
    for line in prose.splitlines():
        head = re.match(r"^#{1,6}\s+(.*?)\s*#*$", line)
        if not head:
            continue
        said = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", head.group(1)).replace("`", "").lower()
        name = re.sub(r"[^\w\- ]", "", said).replace(" ", "-")
        out.add(name + ("-%d" % seen[name] if name in seen else ""))
        seen[name] = seen.get(name, 0) + 1
    return out


def _commands(text: str) -> Iterator[List[str]]:
    """Each `terrane` command written on the page, in a fence or in the
    prose, as its words."""
    prose, code = _parts(text)
    spans = [" ".join(s.split()) for s in re.findall(r"`([^`]+)`", prose)]
    for said in code + spans:
        for one in re.split(r"&&|\|\||;| \| ", said):
            one = re.sub(r"^\$ ", "", one.strip())
            one = re.sub(r"^(?:python3?|py) -m terrane\b", "terrane", one)
            if not re.match(r"^terrane( |$)", one):
                continue
            try:
                yield shlex.split(one, comments=True)[1:]
            except ValueError:
                yield one.split()[1:]


def _subparsers(parser: argparse.ArgumentParser) -> Dict[str, argparse.ArgumentParser]:
    for action in parser._actions:
        if isinstance(action, argparse._SubParsersAction):
            return dict(action.choices)
    return {}


def _wrong(parser: argparse.ArgumentParser, words: List[str]) -> str:
    """What the command line would not know in these words, or nothing."""
    options = set(parser._option_string_actions)
    under = _subparsers(parser)
    skip = False
    for i, word in enumerate(words):
        if skip:
            skip = False
        elif re.match(r"^-+>?$", word) or "<" in word:
            return ""       # an arrow of a drawing, or a place to fill in
        elif word.startswith("--"):
            name = word.split("=")[0].rstrip(".,:")
            if name not in options:
                return name
            skip = parser._option_string_actions[name].nargs != 0 and "=" not in word
        elif under and re.fullmatch(r"[a-z][a-z-]*", word):
            return _wrong(under[word], words[i + 1:]) if word in under else word
        elif under:
            return ""       # `terrane ...`, `terrane X`: a manner of speaking
    return ""


class TestTheDocuments(unittest.TestCase):
    def test_every_link_opens_something(self):
        anchors: Dict[Path, Set[str]] = {}
        dead = []
        for page in PAGES:
            prose, _ = _parts(_read(page))
            for match in LINK.finditer(re.sub(r"`[^`]*`", "", prose)):
                target = match.group(1) or match.group(2)
                if re.match(r"^[a-z]+:", target):
                    continue
                path, _, heading = target.partition("#")
                file = (page.parent / path).resolve() if path else page
                where = "%s: %s" % (page.relative_to(REPO).as_posix(), target)
                if not file.exists():
                    dead.append(where)
                elif heading and file.suffix == ".md":
                    if file not in anchors:
                        anchors[file] = _anchors(file.read_text(encoding="utf-8"))
                    if heading not in anchors[file]:
                        dead.append(where + " (no such heading)")
        self.assertEqual(dead, [])

    def test_every_command_is_one_there_is(self):
        from terrane.cli import build_parser

        parser, wrong, read = build_parser(), [], 0
        for page in PAGES:
            for words in _commands(_read(page)):
                read += 1
                said = _wrong(parser, words)
                if said:
                    wrong.append("%s: terrane %s (%s)" % (page.relative_to(REPO).as_posix(), " ".join(words), said))
        self.assertGreater(read, 200)
        self.assertEqual(wrong, [])

    def test_the_drawing_guide_shows_the_text_each_kind_is_drawn_from(self):
        """The guide's examples are the ones the canvas and the assistant are
        tested with, so what a person pastes in draws."""
        from terrane.diagram_kinds import KINDS

        guide = (REPO / "docs" / "DIAGRAMS.md").read_text(encoding="utf-8")
        for kind in KINDS.values():
            self.assertIn("```text\n%s\n```" % kind.example, guide, kind.title)


if __name__ == "__main__":
    unittest.main()
