"""Reviewed triage rules and bounded Lean proof completion."""

import hashlib
import json
import os
import subprocess
import tempfile
from pathlib import Path

import networkx as nx

from pnp.adaptive import PASS, ROOT, audited_history, expand, measure, test_claim
from pnp.proofs import lean_binary

PIN = "239b83dcc5d01d88c7b916f5953713d0a0a86723a31aeafc9ab4c67c35c858cf"
GROUPS = {
    "triangle_incidence": [6, 13, 21, 23, 27, 29, 36, 39, 43, 48],
    "cut_neighborhood": [2, 11, 20, 22, 44, 59, 85, 86],
    "nonleaf_center": [3, 25, 35, 45],
    "vertex_count": [16, 28, 38, 46, 84],
    "bridge_forest": [30, 40, 50],
    "leaf_neighbor": [31, 52, 62, 70, 76, 81, 82],
    "leaf_charge": [80],
    "double_count": [57, 95, 96],
    "degree_difference": [94],
    "distance_packing": [98, 100],
}
LEVEL = {
    "degree_difference": (2, 2),
    "double_count": (1, 2),
    "leaf_charge": (1, 2),
    "distance_packing": (3, 3),
}


def probes():
    g = nx.Graph(
        [
            (0, 3),
            (0, 7),
            (0, 10),
            (1, 3),
            (1, 7),
            (1, 10),
            (2, 5),
            (2, 8),
            (2, 9),
            (3, 6),
            (4, 5),
            (4, 8),
            (4, 9),
            (5, 7),
            (5, 8),
            (6, 7),
            (6, 10),
        ]
    )
    h = nx.compose(g, nx.relabel_nodes(g, lambda i: i + 11))
    h.add_edge(0, 11)
    return [h] + [nx.balanced_tree(2, d) for d in range(3, 7)]


def triage():
    graphs = probes()
    rows = [measure(g) for g in graphs]
    result = []
    for a in audited_history([]):
        if a["status"] != PASS:
            continue
        i = a["iteration"]
        w, _ = test_claim(
            a["topic"],
            a["parameter"],
            expand(rows) if "_" in a["topic"] else rows,
            graphs,
        )
        group = (
            "counterexample"
            if w
            else next(name for name, ids in GROUPS.items() if i in ids)
        )
        importance, difficulty = LEVEL.get(group, (0, 0) if w else (1, 1))
        result.append(
            {
                "iteration": i,
                "id": a["id"],
                "topic": a["topic"],
                "parameter": a["parameter"],
                "group": group,
                "importance": importance,
                "difficulty": difficulty,
                "witness": w,
                "decision": "refuted"
                if w
                else "review"
                if importance == 3
                else "elementary",
            }
        )
    return result


def search():
    src = Path("lean/Distance.lean").read_text(encoding="utf8")
    if hashlib.sha256(src.encode()).hexdigest() != PIN:
        raise ValueError("unreviewed input")
    expected = [f"'Distance.bound{i}' does not depend on any axioms" for i in (98, 100)]
    results = {}
    for i in (100, 98):
        start = src.index("  intro i k j a b", src.index(f"theorem bound{i} "))
        end = src.index("\n\n", start)
        src = src[:start] + f"  intro i k j a b\n  HOLE{i}" + src[end:]
    tactics = [
        "assumption",
        "apply inj <;> assumption",
        "obtain ⟨h,k'⟩ := a; obtain ⟨g,m'⟩ := b; apply inj <;> first | solve_by_elim only [swapUnique,h,g] | solve_by_elim only [Eq.trans,Eq.symm,k',m']",
        "have h := decode a b; obtain ⟨u',v'⟩ := h; apply inj <;> assumption",
    ]
    with tempfile.TemporaryDirectory() as folder:
        file = Path(folder, "Attempt.lean")

        def check(code, lines):
            file.write_bytes(code.encode())
            try:
                r = subprocess.run(
                    [lean_binary(), str(file)],
                    capture_output=True,
                    timeout=10,
                    encoding="utf8",
                    check=False,
                    cwd=folder,
                    env={
                        k: v
                        for k, v in os.environ.items()
                        if not k.upper().startswith("LEAN_")
                    },
                )
            except subprocess.TimeoutExpired:
                return False
            return r.returncode == 0 and not r.stderr and r.stdout.splitlines() == lines

        for i in (100, 98):
            for n, tactic in enumerate(tactics, 1):
                candidate = src.replace(f"HOLE{i}", tactic)
                trial = candidate
                if i == 100:
                    trial = (
                        trial[: trial.index("theorem bound98")]
                        + "#print axioms bound100\nend Distance\n"
                    )
                if check(trial, expected[-1:] if i == 100 else expected):
                    src = candidate
                    results[i] = {"trials": n, "tactic": tactic}
                    break
            if i not in results:
                raise RuntimeError(f"unresolved {i}")
        if not check(src, expected):
            raise RuntimeError("joint verification failed")
    (ROOT / "DistanceSearch.lean").write_bytes(src.encode())
    return results


if __name__ == "__main__":
    rows = triage()
    results = search()
    print({i: r["trials"] for i, r in results.items()})
    (ROOT / "triage50.json").write_text(
        json.dumps({"rows": rows, "search": results}, indent=1), encoding="utf8"
    )
