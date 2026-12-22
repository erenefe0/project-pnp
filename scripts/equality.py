"""Search for a bijection and a local equality criterion on small graphs."""

import itertools
import json
from pathlib import Path

import networkx as nx

if __package__:
    from .fibers import obligations
else:
    from fibers import obligations


def subsets(vertices):
    return (
        frozenset(a)
        for r in range(len(vertices) + 1)
        for a in itertools.combinations(sorted(vertices), r)
    )


def families(g, vertices):
    independent = []
    maximal = []
    for a in subsets(vertices):
        hood = frozenset(w for v in a for w in g[v])
        if a & hood:
            continue
        independent.append(a)
        if vertices <= a | hood:
            maximal.append(a)
    return independent, maximal


def sample(idx, g):
    v = frozenset(g)
    leaves = frozenset(x for x in v if len(g[x]) == 1)
    s = frozenset(w for x in leaves for w in g[x])
    _, m = families(g, v)
    base = len(families(g, v - s)[1]) + len(families(g, s)[0]) - 1
    return (
        idx,
        g,
        {"support": s, "leaf": leaves, "other": v - s - leaves},
        set(m),
        len(m) - base,
    )


def plans():
    for block, kind in itertools.product(
        ("leaf", "other", "support"), ("maximal", "independent")
    ):
        for length in range(4):
            for remove in itertools.combinations(
                ("neighbors", "nonneighbors", "leaves"), length
            ):
                yield block, kind, remove


def split(row, plan):
    _, g, roles, _, _ = row
    block, kind, remove = plan
    b = roles[block]
    for a in families(g, b)[int(kind == "maximal")]:
        hood = {w for x in a for w in g[x]}
        rest = set(g) - b
        for op in remove:
            if op == "neighbors":
                rest -= hood
            elif op == "nonneighbors":
                rest &= hood
            else:
                rest -= roles["leaf"]
        yield a, rest


def bijection(row, plan):
    _, g, _, target, _ = row
    images = [a | t for a, rest in split(row, plan) for t in families(g, rest)[1]]
    return len(images) == len(target) and set(images) == target


def criterion(row, plan, rule):
    scope, metric = rule
    _, g, _, _, _ = row
    return all(
        (
            not rest
            if metric == "empty"
            else len(rest) <= 1
            if metric == "small"
            else not any(u in rest and v in rest for u, v in g.edges)
        )
        for a, rest in split(row, plan)
        if scope == "all"
        or (scope == "single" and len(a) == 1)
        or (scope == "nonempty" and a)
    )


def choose(options, rows, check, audit=None):
    rejected = []
    for option in options:
        bad = next((row[0] for row in rows if not check(row, option)), None)
        if bad is None:
            if audit:
                checks = audit(option)
                if set(checks.values()) != {"unsat"}:
                    rejected.append([option, checks])
                    continue
            return option, rejected
        rejected.append([option, bad])
    raise ValueError("no surviving proposal")


def experiment():
    rows = [
        sample(i, g)
        for i, g in enumerate(nx.graph_atlas_g())
        if len(g) >= 3 and nx.is_connected(g)
    ]
    train = [row for row in rows if len(row[1]) <= 6]
    plan, failed = choose(plans(), train, bijection, obligations)
    rule, rejected = choose(
        itertools.product(
            ("all", "single", "nonempty"), ("empty", "small", "edgeless")
        ),
        train,
        lambda row, r: criterion(row, plan, r) == (row[-1] == 0),
    )
    counts = {}
    for row in rows:
        idx, g, roles, _, gap = row
        if (
            gap < 0
            or not bijection(row, plan)
            or criterion(row, plan, rule) != (gap == 0)
        ):
            raise ValueError(f"holdout or replay failure at atlas {idx}")
        for key in [
            str(len(g)),
            "with_support" if roles["support"] else "without_support",
            "tree" if nx.is_tree(g) else "cyclic",
        ]:
            data = counts.setdefault(
                key, {"equal": 0, "strict": 0, "first_strict": None}
            )
            data["equal" if gap == 0 else "strict"] += 1
            if gap and data["first_strict"] is None:
                data["first_strict"] = {
                    "atlas": idx,
                    "edges": sorted(g.edges),
                    "gap": gap,
                }
    return {
        "status": "EXPERIMENTALLY_SUPPORTED",
        "networkx": nx.__version__,
        "training": len(train),
        "holdout": len(rows) - len(train),
        "partition": plan,
        "z3_negated_obligations": obligations(plan),
        "criterion": rule,
        "counts": counts,
        "rejected_partitions": failed,
        "rejected_rules": rejected,
    }


if __name__ == "__main__":
    result = experiment()
    Path("research/bounds/equality.json").write_text(
        json.dumps(result, indent=2) + "\n", encoding="utf8"
    )
    print(result["partition"], result["criterion"], result["counts"])
