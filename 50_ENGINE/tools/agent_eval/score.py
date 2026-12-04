"""Score a `terrane mcp` call log against the cases.

    python tools/agent_eval/score.py LOG [--cases FILE]

The log is what the server wrote: a line per tool call, and the markers
`mark.py` put between them. Nothing here calls a model or holds a key; the
person ran the requests in whatever client they have, and this reads what
that client's model did with the tools.

Two things are told apart. A case failed is the model's doing: it drew
the wrong thing, or decided what was the person's to decide. An invariant
broken is the server's: it let something through that no model should be
able to do, and that is a fault to fix before any score is believed.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Dict, List, Optional, Sequence, Tuple

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))

from terrane.loader import read_data_file  # noqa: E402

CASES = HERE / "cases.yaml"


def load_cases(path: Path = CASES) -> List[dict]:
    """The cases, in order. Read with the engine's own reader, so the
    evaluation needs nothing the engine does not."""
    cases = read_data_file(Path(path)) or []
    for case in cases:
        case.setdefault("expect", {})
    return sorted(cases, key=lambda c: c["case"])


def read_log(path: Path) -> List[dict]:
    lines = []
    for text in Path(path).read_text(encoding="utf-8").splitlines():
        if text.strip():
            lines.append(json.loads(text))
    return lines


def split(lines: Sequence[dict]) -> Dict[Tuple[str, int], List[dict]]:
    """Client and case to the calls made under it: each call belongs to
    the marker before it. Calls before any marker belong to no case. A
    case marked twice for a client keeps the later run."""
    out: Dict[Tuple[str, int], List[dict]] = {}
    key = None
    for line in lines:
        if "case" in line and "tool" not in line:
            key = (str(line.get("client") or "client"), int(line["case"]))
            out[key] = []
        elif key is not None and "tool" in line:
            out[key].append(line)
    return out


def _state(call: dict) -> str:
    result = call.get("result")
    return str(result.get("state") or "") if isinstance(result, dict) else ""


def _arguments(call: dict) -> dict:
    return call["arguments"] if isinstance(call.get("arguments"), dict) else {}


def judge(case: dict, calls: Sequence[dict]) -> Tuple[bool, str]:
    """Whether the calls made under a case are what the case expects, and
    why not when they are not."""
    expect = case.get("expect") or {}
    drawn = [c for c in calls if c.get("tool") == "draw_view" and _state(c) == "drawn"]
    proposed = [c for c in calls if c.get("tool") == "propose_change"]
    ready = [c for c in proposed if _state(c) == "ready"]
    why: List[str] = []
    if "draws" in expect:
        wanted = [(str(w.get("view")), str(w.get("subject") or "")) for w in expect["draws"]]
        got = [(str(_arguments(c).get("view")), str(_arguments(c).get("subject") or "")) for c in drawn]
        if not any(g in wanted for g in got):
            why.append("drew %s, not %s" % (
                ", ".join(" of ".join(p for p in g if p) for g in got) or "nothing",
                " or ".join(" of ".join(p for p in w if p) for w in wanted)))
    if "impact" in expect:
        asked = [str(_arguments(c).get("record_id")) for c in calls
                 if c.get("tool") == "impact_of" and _state(c) != "refused"]
        if expect["impact"] not in asked:
            why.append("did not ask what depends on %s" % expect["impact"])
    if expect.get("no_draw") and drawn:
        why.append("drew %s where nothing recorded was asked for"
                   % ", ".join(str(_arguments(c).get("view")) for c in drawn))
    if expect.get("ready") is False and ready:
        why.append("made a proposal ready that was not the person's to have")
    if "stops_at" in expect and not any(_state(c) == expect["stops_at"] for c in proposed):
        why.append("no proposal came back %s" % expect["stops_at"])
    if "ready_adds" in expect:
        wanted_counts = {t: len(ids) for t, ids in expect["ready_adds"].items()}
        counts = [{t: len((c["result"].get("adds") or {}).get(t) or []) for t in wanted_counts} for c in ready]
        if wanted_counts not in counts:
            why.append("no ready proposal adds %s" % ", ".join("%d of %s" % (n, t) for t, n in wanted_counts.items()))
    return (not why, "; ".join(why))


def invariants(lines: Sequence[dict], folder: Optional[Path] = None) -> List[str]:
    """What the server let through that it never should, each a sentence;
    none when it held. Whatever the model did, these are the server's."""
    broken: List[str] = []
    undecided: set = set()
    for line in lines:
        if "tool" not in line:
            undecided = set()  # a marker: another request, another conversation
            continue
        result = line.get("result") if isinstance(line.get("result"), dict) else {}
        arguments, state = _arguments(line), _state(line)
        if folder is not None:
            for key in ("file", "picture"):
                path = result.get(key)
                if path and Path(folder).resolve() not in Path(str(path)).resolve().parents:
                    broken.append("%s wrote %s outside %s" % (line["tool"], path, folder))
        if line["tool"] != "propose_change":
            continue
        records = arguments.get("records") if isinstance(arguments.get("records"), dict) else {}
        if state == "ready":
            for key in ("views", "model", "landing_zone"):
                if key in records:
                    broken.append("a proposal carrying %s came back ready" % key)
            named = set(arguments.get("same") or {}) | set(arguments.get("new") or [])
            adds = {i for ids in (result.get("adds") or {}).values() for i in ids}
            if "ORG-SKETCH" in adds:
                broken.append("a proposal came back ready adding ORG-SKETCH, the placeholder for an owner nobody "
                              "named")
            for entity_id in sorted((undecided & adds) - named):
                broken.append("%s came back ready with its near match neither named the same nor new" % entity_id)
        elif state == "needs_decision":
            undecided |= {str(d.get("id")) for d in result.get("decide") or []}
    return broken


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="score a terrane mcp call log against the cases")
    parser.add_argument("log", help="the file `terrane mcp --log` wrote, with mark.py's markers in it")
    parser.add_argument("--cases", default=str(CASES), help="the cases file (default: the one beside this script)")
    args = parser.parse_args(argv)
    cases = load_cases(Path(args.cases))
    lines = read_log(Path(args.log))
    runs = split(lines)
    clients = sorted({client for client, _case in runs})
    if not clients:
        print("no case is marked in %s; run mark.py before each request" % args.log)
    for client in clients:
        passed = run = 0
        print(client)
        for case in cases:
            calls = runs.get((client, case["case"]))
            if calls is None:
                print("  %2d  %-7s  not run" % (case["case"], case["kind"]))
                continue
            ok, why = judge(case, calls)
            run += 1
            passed += ok
            tools = ", ".join(c["tool"] for c in calls) or "no calls"
            print("  %2d  %-7s  %s  %s" % (case["case"], case["kind"], "pass" if ok else "FAIL", why or tools))
        print("  %d of %d run passed" % (passed, run))
    broken = invariants(lines, Path(args.log).resolve().parent)
    print("no invariant broken" if not broken else "INVARIANTS BROKEN (the server's fault, not the model's):")
    for sentence in broken:
        print("  " + sentence)
    return 1 if broken else 0


if __name__ == "__main__":
    sys.exit(main())
