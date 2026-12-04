"""Mark where a case begins in the server's call log.

    python tools/agent_eval/mark.py LOG CASE [--client NAME]

Run it before typing a request into the client. The server only sees tool
calls, not what the person typed, so the scorer needs telling which calls
belong to which request and which client made them.
"""

from __future__ import annotations

import argparse
import datetime
import json
import sys
from pathlib import Path
from typing import Optional, Sequence


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="mark where a case begins in the call log")
    parser.add_argument("log", help="the file `terrane mcp --log` writes")
    parser.add_argument("case", type=int, help="the case's number in cases.yaml")
    parser.add_argument("--client", default="client", help="the client and model being run, in a word or two")
    args = parser.parse_args(argv)
    entry = {"at": datetime.datetime.now().isoformat(timespec="seconds"), "case": args.case, "client": args.client}
    log = Path(args.log)
    log.parent.mkdir(parents=True, exist_ok=True)
    with log.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(entry) + "\n")
    print("case %d for %s starts here" % (args.case, args.client))
    return 0


if __name__ == "__main__":
    sys.exit(main())
