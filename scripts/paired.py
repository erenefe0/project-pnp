"""Paired ablations for archived finite CLIQUE games. No fitting."""

import json
from collections import Counter

from pnp.methods import ARCHIVE, ROOT, Instance, cases, weights

SEEDS = (24054, 54024)


def check(t, expr, mode):
    w = weights(expr, t.features)
    order = sorted(range(len(w)), key=lambda i: -w[i])
    if mode == "reverse_ties":
        order = sorted(range(len(w)), key=lambda i: (-w[i], -i))
    if mode == "unsorted":
        order = list(range(len(w)))
    cap = 60
    mass = [0] * len(w)
    slack = dict.fromkeys(t.rects, cap)
    for phase in range(1 if mode == "one_pass" else 2):
        for i in order:
            amount = min(slack[e] for e in t.cells[i])
            if not phase and mode != "greedy":
                amount = min(amount, max(1, cap * w[i] // max(w)))
            mass[i] += amount
            for e in t.cells[i]:
                slack[e] -= amount
    if any(sum(mass[i] for i in indices) > cap for indices in t.rects.values()):
        raise ValueError("overloaded edge")
    return (sum(mass) + cap - 1) // cap


def analyze(spec, programs):
    t = Instance(spec)
    scores = {"base": t.base, "optimum": t.size}
    for name, expr in [
        ("neighbors", ("neighbors", -1)),
        ("largest", ("largest", -1)),
        ("choices", ("choices", -1)),
    ]:
        scores[name] = t.bound(("dual", True, expr))
    for name, p in programs.items():
        expr = p[2]
        scores[name] = t.bound(p)
        scores[name + "_root"] = t.bound(("dual", False, expr))
        for mode in ("unsorted", "reverse_ties", "one_pass", "greedy", "control"):
            b = min(
                (check(u, expr, mode) + check(v, expr, mode) for u, v in t.parts),
                default=1,
            )
            if b > t.size:
                raise ValueError("invalid bound")
            if mode == "control":
                if max(t.base, b) != scores[name]:
                    raise ValueError("implementation mismatch")
            else:
                scores[name + "_" + mode] = max(t.base, b)
    return scores


def summary(rows):
    return {
        "count": len(rows),
        "exact": {k: sum(r[k] == r["optimum"] for r in rows) for k in rows[0]},
        "gain": {k: sum(r[k] - r["base"] for r in rows) for k in rows[0]},
        "paired": Counter(
            "24" if r["24"] > r["54"] else "54" if r["54"] > r["24"] else "tie"
            for r in rows
        ),
        "tie_sensitive": {
            k: sum(r[k] != r[k + "_reverse_ties"] for r in rows) for k in ("24", "54")
        },
    }


def study():
    d = json.loads(ARCHIVE.read_text())
    programs = {str(i): d["attempts"][i - 1]["program"] for i in (24, 54)}
    batches = {"archive": [r["spec"] for r in d["validation"]]}
    for seed in SEEDS:
        batches[str(seed)] = list(
            cases(seed, 200, [(3, 3), (4, 4), (4, 5), (5, 4), (5, 5)])
        )
    rows = {k: [analyze(s, programs) for s in specs] for k, specs in batches.items()}
    if any(
        r["24"] != v["bound"]
        for r, v in zip(rows["archive"], d["validation"], strict=True)
    ):
        raise ValueError("archive mismatch")
    return {
        "programs": programs,
        "summary": {k: summary(v) for k, v in rows.items()},
        "fresh": summary(rows[str(SEEDS[0])] + rows[str(SEEDS[1])]),
        "rows": rows,
    }


if __name__ == "__main__":
    report = study()
    print(report["summary"]["archive"], report["fresh"])
    (ROOT / "paired.json").write_text(json.dumps(report, indent=1), encoding="utf8")
