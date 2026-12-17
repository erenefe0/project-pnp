"""Replay independent proposal batches without reading the user's database."""

import argparse
import json
from contextlib import chdir
from pathlib import Path
from tempfile import TemporaryDirectory

from pnp import discovery, store, streams
from pnp.agents import investigate


def generate(seed):
    with TemporaryDirectory() as path, chdir(path):
        store.init()
        with store.database() as db:
            return {**discovery.propose(db, seed), **streams.propose(db, seed)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seed", type=int, default=1729)
    parser.add_argument("--output-dir", type=Path, default=Path("replay"))
    args = parser.parse_args()
    out = args.output_dir
    out.mkdir(parents=True, exist_ok=False)
    records = {}
    for key, observations in generate(args.seed).items():
        result = investigate(key)
        proof = result.pop("proof", None)
        if proof:
            filename = f"Example{len(records) + 1:02}.lean"
            (out / filename).write_bytes(proof.pop("source").encode())
            result["proof"] = dict(proof, file=filename)
        records[key] = dict(result, discovery=observations)
        print(result["status"], key)
    (out / "results.json").write_text(
        json.dumps({"seed": args.seed, "attempts": records}, indent=2) + "\n",
        encoding="utf-8",
        newline="\n",
    )


if __name__ == "__main__":
    main()
