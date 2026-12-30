"""Rebuild the offline lab from synthetic symbols or check it without writing."""

import argparse
import io
import json
from dataclasses import asdict
from pathlib import Path

from r550_acquisition import Summary, advance, encode, verify
from r550_acquisition.synthetic import CASES, demo

ROOT = Path(__file__).resolve().parents[1]


def fixtures() -> dict[str, bytes]:
    runs = {}
    for case in CASES:
        session = demo(case)
        data = encode(session.events)
        if verify(io.BytesIO(data)) != session.state:
            raise ValueError("Replay mismatch")
        state = Summary()
        steps = [asdict(state)]
        for event in session.events:
            state = advance(state, event)
            steps.append(asdict(state))
        runs[case] = {"steps": steps, "trace": data.decode("ascii")}
    script = "window.R550_EXAMPLES = " + json.dumps(runs, indent=2, sort_keys=True) + ";\n"
    return {
        "examples/pause.jsonl": runs["pause"]["trace"].encode("ascii"),
        "docs/assets/runs.js": script.encode("ascii"),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--refresh", action="store_true", help="replace generated examples")
    args = parser.parse_args()
    for name, content in fixtures().items():
        target = ROOT / name
        if args.refresh:
            target.write_bytes(content)
        if target.read_bytes() != content:
            parser.error(f"Out of date: {name}")
        print(f"OK  {name}")


if __name__ == "__main__":
    main()
