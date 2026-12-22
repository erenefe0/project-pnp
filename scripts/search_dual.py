"""Bounded joint proof search on a reviewed template. Never execute model text."""

import hashlib
import json
import os
import subprocess
import tempfile
from pathlib import Path

from pnp.proofs import lean_binary

PIN = "6336800b846990e319527e17f6dfe08a9732ead01d635227910571fad47810a2"
EXPECTED = [
    "'Dual.capacity' does not depend on any axioms",
    "'Dual.weighted' depends on axioms: [propext]",
    *[
        f"'Dual.{t}' depends on axioms: [propext, Classical.choice, Quot.sound]"
        for t in ("rounded", "firstSplit")
    ],
]
RULES = [
    "fits",
    "Nat.add_le_add",
    "Nat.sub_le_sub_right, Nat.add_le_add_right, weighted",
    "Nat.add_le_add, rounded, Nat.le_trans",
]


def synthesize():
    template = Path("lean/Dual.lean.in").read_text(encoding="utf8")
    if hashlib.sha256(template.encode()).hexdigest() != PIN:
        raise ValueError("changed template")
    with tempfile.TemporaryDirectory() as d:
        file = Path(d, "Check.lean")
        for depth in range(1, 14):
            src = "import Lean.Elab.Tactic.SolveByElim\n" + template
            for i, rules in enumerate(RULES):
                tactic = f"solve_by_elim (maxDepth := {depth}) [{rules}]"
                if i == 3:
                    tactic = "apply Nat.le_trans le; " + tactic
                src = src.replace(f"TARGET{i}", tactic)
            file.write_bytes(src.encode())
            try:
                p = subprocess.run(
                    [lean_binary(), str(file)],
                    cwd=d,
                    timeout=15,
                    capture_output=True,
                    encoding="utf8",
                    check=False,
                    env={
                        k: v
                        for k, v in os.environ.items()
                        if not k.upper().startswith("LEAN_")
                    },
                )
            except subprocess.TimeoutExpired:
                continue
            if p.returncode == 0 and not p.stderr and p.stdout.splitlines() == EXPECTED:
                return src, {
                    "depth": depth,
                    "axioms": EXPECTED,
                    "status": "PROOF_CANDIDATE",
                }
            print(
                depth,
                [
                    s.split("Check.lean")[-1][:110]
                    for s in p.stdout.splitlines()
                    if "error:" in s
                ][:5],
            )
    raise RuntimeError("search exhausted or unexpected axiom report")


if __name__ == "__main__":
    src, record = synthesize()
    Path("lean/Dual.lean").write_bytes(src.encode())
    Path("research/clique/dual.json").write_text(
        json.dumps(record, indent=2), encoding="utf8"
    )
    print(record)
