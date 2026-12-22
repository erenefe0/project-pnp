"""Synthesize witness families by searching equivariant Boolean predicates."""

import hashlib
import itertools
import json
import os
import subprocess
import tempfile
from pathlib import Path

from pnp.proofs import graph_support_input, lean_binary

# Each orbit is a role, a block of rows and an optional diagonal test.
ORBITS = [
    (r, b, d)
    for r in "slc"
    for b in "sc"
    for d in ((True, False) if (r == "c") == (b == "c") else (None,))
]


def models(plan, size):
    return [
        {
            (r, j)
            for r, j in itertools.product("slc", range(size))
            if (r, b, (i == j) if (r == "c") == (b == "c") else None) in plan
        }
        for b, i in itertools.product("sc", range(size))
    ]


def edge(x, y):
    if x == y:
        return False
    if "l" in (x[0], y[0]):
        return {x[0], y[0]} == {"s", "l"} and x[1] == y[1]
    return True


def forced(x, y):
    return edge(x, y) and ("l" in (x[0], y[0]) or x[0] == y[0] == "c")


def search(limit=256, size=3):
    for step, plan in enumerate(
        itertools.chain.from_iterable(
            itertools.combinations(ORBITS, n) for n in range(len(ORBITS) + 1)
        ),
        1,
    ):
        if step > limit:
            return
        sets = models(plan, size)
        if any(edge(x, y) for row in sets for x, y in itertools.combinations(row, 2)):
            continue
        if all(
            any(forced(x, y) for x in a for y in b)
            for a, b in itertools.combinations(sets, 2)
        ):
            yield step, plan


def predicate(plan):
    parts = []
    for r, b, d in plan:
        size = "q" if r == "c" else "k"
        idx = "k + i.val" if r == "c" else "i.val"
        cond = "a.val < k" if b == "s" else "k ≤ a.val"
        if d is not None:
            op = "=" if d else "≠"
            cond += f" ∧ a.val {op} {idx}"
        parts.append(f"(∃ i : Fin {size}, v = {r} i ∧ {cond})")
    return " ∨ ".join(parts)


def free(plan):
    lines = []
    for var, index in [("hv", "i"), ("hw", "j")]:
        pat = " | ".join([f"⟨{index},rfl,h{index}⟩"] * len(plan))
        lines.append(("" if not lines else "all_goals ") + f"rcases {var} with {pat}")
    for (r, b, d), (t, u, f) in itertools.product(plan, repeat=2):
        if b != u:
            proof = "omega"
        elif r == t and r != "l":
            proof = f"have eq : i = j := by omega\n      subst j\n      exact simple ({r} i) e"
        else:
            a, x, y, h = (
                (t, "i", "j", "e") if r == "l" else (r, "j", "i", "(sym _ _ e)")
            )
            eq = f"((leaf {x} _).mp {h}).symm"
            if a == "s":
                proof = f"have eq := inj _ _ {eq}\n      omega"
            else:
                rule = "apart" if a == "l" else "outside"
                proof = f"exact {rule} {x} {y} {eq}"
        lines.append("· " + proof)
    return "\n    ".join(lines)


def separate(plan):
    # Find an edge certificate for each ordered pair of row blocks.
    lines = []
    for b, u in itertools.product("sc", repeat=2):
        candidates = []
        for m, (r, v, d) in enumerate(plan):
            for n, (t, w, f) in enumerate(plan):
                if (v, w) != (b, u):
                    continue
                for z in ("i", "j"):
                    for y in ("i", "j"):
                        if (r == "c") != ((b if z == "i" else u) == "c") or (
                            t == "c"
                        ) != ((b if y == "i" else u) == "c"):
                            continue
                        if (d is not None and d != (z == "i")) or (
                            f is not None and f != (y == "j")
                        ):
                            continue
                        if forced((r, z), (t, y)):
                            candidates.append((m, n, r, z, t, y))
        if not candidates:
            raise ValueError("no uniform separator")
        m, n, r, z, t, y = candidates[0]

        def witness(idx, name):
            tac = (
                "omega"
                if plan[idx][2] is None
                else "constructor <;> dsimp [i,j] <;> omega"
            )
            expr = f"⟨{name}, rfl, by {tac}⟩"
            if idx < len(plan) - 1:
                expr = "(Or.inl " + expr + ")"
            return "(Or.inr " * idx + expr + ")" * idx

        edgeproof = {
            "s": f"(sym _ _ ((leaf {z} _).mpr rfl))",
            "l": f"((leaf {z} _).mpr rfl)",
            "c": f"(clique {z} {y} (by intro h; have hh := congrArg Fin.val h; dsimp [i,j] at hh; omega))",
        }[r]

        def index(block, row):
            return (
                f"Fin k := ⟨{row}.val, by omega⟩"
                if block == "s"
                else f"Fin q := ⟨{row}.val-k, by omega⟩"
            )

        lines.append(f"""· let i : {index(b, "a")}
    let j : {index(u, "b")}
    exact no ({r} {z}) ({t} {y}) {witness(m, z)} {witness(n, y)} {edgeproof}""")
    return "by_cases x : a.val < k <;> by_cases y : b.val < k\n  " + "\n  ".join(
        line for line in lines if line.startswith("·")
    )


def source(plan):
    if not any(candidate == plan for _, candidate in search(size=3)):
        raise ValueError("failed three-index screen")
    base = graph_support_input()["source"]
    base = base[: base.index("variable {k : Nat}")]
    base = "\n".join(x for x in base.splitlines() if not x.startswith("#print")) + "\n"
    template = Path("lean/Pack.lean.in").read_text(encoding="utf8")
    if (
        hashlib.sha256(template.encode()).hexdigest()
        != "01a08700cb25f5aaa4eb2371f00562c7eebf29d20f3677e282c7a258fa09a403"
    ):
        raise ValueError("unreviewed template")
    return base + template.replace("PREDICATE", predicate(plan)).replace(
        "FREE", free(plan)
    ).replace("SEPARATE", separate(plan))


EXPECTED = "'ProjectPNP.GraphDNF.pack' depends on axioms: [propext, Classical.choice, Quot.sound]"


def run(limit=256):
    with tempfile.TemporaryDirectory() as d:
        path = Path(d, "Pack.lean")
        for step, plan in search(limit):
            src = source(plan)
            path.write_bytes(src.encode())
            try:
                p = subprocess.run(
                    [lean_binary(), str(path)],
                    cwd=d,
                    timeout=30,
                    check=False,
                    env={
                        k: v
                        for k, v in os.environ.items()
                        if not k.upper().startswith("LEAN_")
                    },
                    capture_output=True,
                    encoding="utf8",
                )
            except subprocess.TimeoutExpired:
                continue
            if p.returncode == 0 and not p.stderr and p.stdout.strip() == EXPECTED:
                return src, {
                    "step": step,
                    "plan": plan,
                    "axioms": EXPECTED,
                    "status": "PROOF_CANDIDATE",
                    "sha256": hashlib.sha256(src.encode()).hexdigest(),
                }
    return None, {"status": "UNKNOWN"}


if __name__ == "__main__":
    proof, result = run()
    print(json.dumps(result))
    if proof is None:
        raise SystemExit(1)
    out = Path("research/bounds/Pack.lean")
    out.write_bytes(proof.encode())
    out.with_suffix(".json").write_text(
        json.dumps(result, indent=2) + "\n", encoding="utf8"
    )
