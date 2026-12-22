"""Replay five directed Lean proofs and search for intermediate derivations."""

import hashlib
import json
import os
import subprocess
import tempfile
from pathlib import Path

from pnp.proofs import GRAPH_DECLARATIONS, graph_support_input, lean_binary

PIN = "5484e885a69934c5014f1924b88d074a55003ec62418edf455ce68c6bcf15499"
IDS = (48, 60, 31, 49, 95)
STEPS = {
    48: (
        "exact fun a => (rep _).mpr (cov a)",
        "intro a; apply (rep _).mpr; solve_by_elim",
    ),
    60: (
        "exact Nat.add_le_add h (u.2 (Nat.lt_succ_of_le l))",
        "apply Nat.add_le_add; · assumption\n        apply u.2; solve_by_elim [Nat.lt_succ_of_le]",
    ),
    31: (
        "exact degree v f inj (fun i => sym _ _ (twins first i v h))",
        "apply degree v f inj; intro i; apply sym; solve_by_elim [twins]",
    ),
    49: (
        "exact Or.inl (a.symm ▸ List.Mem.head _)",
        "subst u; solve_by_elim [Or.inl, List.Mem.head]",
    ),
    95: ("exact Or.inl a", "solve_by_elim [Or.inl, Or.inr]"),
}


def check(src):
    expected = [
        "'ProjectPNP.GraphDNF." + name + "' does not depend on any axioms"
        for name in [*GRAPH_DECLARATIONS, *("bound" + str(i) for i in IDS)]
    ]
    with tempfile.TemporaryDirectory() as d:
        path = Path(d, "Five.lean")
        path.write_bytes(src.encode())
        p = subprocess.run(
            [lean_binary(), str(path)],
            cwd=d,
            check=False,
            timeout=45,
            encoding="utf8",
            env={
                k: v for k, v in os.environ.items() if not k.upper().startswith("LEAN_")
            },
            capture_output=True,
        )
        return (
            p.returncode == 0
            and not p.stderr
            and p.stdout.strip().splitlines() == expected,
            p.stdout + p.stderr,
        )


def main():
    extra = Path("lean/BoundProofs.lean").read_text(encoding="utf8")
    if hashlib.sha256(extra.encode()).hexdigest() != PIN:
        raise ValueError("unreviewed proof input")
    src = graph_support_input()["source"] + "\n" + extra
    results = {}
    for i, (old, new) in STEPS.items():
        if src.count(old) != 1:
            raise ValueError(old)
        attempt = src.replace(old, new)
        passed, log = check(attempt)
        results[i] = "tactic search" if passed else "reviewed step"
        if passed:
            src = attempt
        else:
            print(i, log.splitlines()[7:10])
    passed, log = check(src)
    if not passed:
        raise RuntimeError(log)
    out = Path("research/bounds")
    (out / "Five.lean").write_bytes(src.encode())
    record = {
        "steps": results,
        "sha256": hashlib.sha256(src.encode()).hexdigest(),
        "audit": log.splitlines(),
    }
    (out / "five.json").write_text(json.dumps(record, indent=2) + "\n", encoding="utf8")
    print(results)


if __name__ == "__main__":
    main()
