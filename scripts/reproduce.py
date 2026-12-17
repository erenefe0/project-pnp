"""Run from the repository root after installing the project."""

import argparse
import json
from pathlib import Path

from pnp.agents import investigate
from pnp.benchmark import run
from pnp.proofs import verify


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    keys = [
        "truncate/3",
        "eliminate/2",
        "nand/6/3",
        "nand/6/4",
        "assoc/2",
        "comm/6",
        "distribute/6/6",
    ]
    report = {
        "seed": 1729,
        "attempts": {key: investigate(key) for key in keys},
        "proofs": {key: verify(key) for key in ("double_neg", "resolution")},
        "benchmark": run(1729),
    }
    encoded = json.dumps(report, indent=2)
    if args.output:
        args.output.write_text(encoded + "\n", encoding="utf-8")
    else:
        print(encoded)


if __name__ == "__main__":
    main()
