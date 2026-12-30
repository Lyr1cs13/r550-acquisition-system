"""Command-line entry point for the offline reference system."""

import argparse
import io
import json
from dataclasses import asdict
from pathlib import Path

from .synthetic import CASES, demo
from .trace import TraceError, encode, save, verify


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="r550", description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    run = commands.add_parser("demo", help="execute a symbolic example and check replay")
    run.add_argument("--case", choices=CASES, default="complete")
    run.add_argument("--out", type=Path, help="create a new trace, never overwrite")
    check = commands.add_parser("verify", help="verify and project a closed trace")
    check.add_argument("trace", type=Path)
    args = parser.parse_args(argv)
    try:
        if args.command == "demo":
            session = demo(args.case)
            result = verify(io.BytesIO(encode(session.events)))
            if result != session.state:
                parser.exit(1, "Replay disagrees with live state\n")
            if args.out is not None:
                save(args.out, session.events)
        else:
            with args.trace.open("rb") as stream:
                result = verify(stream)
    except FileExistsError:
        parser.exit(2, "Destination already exists\n")
    except OSError:
        parser.exit(2, "Trace file unavailable\n")
    except TraceError as exc:
        parser.exit(2, f"Invalid trace: {exc}\n")
    print(json.dumps(asdict(result), sort_keys=True))
    return 0
