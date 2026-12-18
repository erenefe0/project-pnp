"""Freeze or recheck a clean bounds experiment without touching research memory."""

import argparse
import hashlib
import json
import sqlite3
from pathlib import Path

from pnp import bounds
from pnp.graph_data import DIRECTORY


def plan(count, seed):
    if not 1 <= count <= 1000:
        raise ValueError("expected 1 to 1000 attempts")
    db = sqlite3.connect(":memory:")
    db.row_factory = sqlite3.Row
    db.execute("create table attempts(session,key,evidence,status)")
    keys = []
    try:
        for _ in range(count):
            batch = bounds.propose(db, seed, sid="blind")
            if not batch:
                raise ValueError("exhausted the eligible graph bounds")
            key = next(iter(batch))
            keys.append(key)
            db.execute("insert into attempts values('blind',?,'{}','UNTESTED')", (key,))
    finally:
        db.close()
    return {
        "seed": seed,
        "keys": keys,
        "sha256": {
            k: hashlib.sha256((DIRECTORY / f"{k}.txt").read_bytes()).hexdigest()
            for k in ("train", "test")
        },
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("path", type=Path)
    parser.add_argument("--count", type=int, default=100)
    parser.add_argument("--seed", type=int, default=1729)
    parser.add_argument(
        "--check",
        action="store_true",
        help="Check an existing plan and repeat every finite measurement",
    )
    args = parser.parse_args()
    if args.check:
        original = json.loads(args.path.read_text(encoding="utf8"))
        if original != plan(len(original["keys"]), original["seed"]):
            raise ValueError("candidate order or corpus digest changed")
        for i, key in enumerate(original["keys"], 1):
            outcome = bounds.investigate(key, lambda *_: None)
            print(
                i,
                key,
                outcome["status"],
                outcome["violations"],
                outcome.get("counterexample", {}).get("graph", "-"),
            )
    else:
        study = plan(args.count, args.seed)
        with args.path.open("x", encoding="utf8", newline="\n") as out:
            json.dump(study, out, indent=2)
            out.write("\n")
        print(f"{len(study['keys'])} candidates frozen at {args.path}")


if __name__ == "__main__":
    main()
