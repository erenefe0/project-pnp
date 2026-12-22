"""Second-generation bounded graph experiment. No execution of text from papers."""

import hashlib
import json
import random
import re
import sqlite3
from collections import Counter

import networkx as nx

from .novelty import ROOT, features, graphs, maximal
from .structure import OFFSET, RULES, SOURCES, node, review, value

OUT = ROOT / "repairs100.json"
DOMAIN = ("connected", "leaf")
SEED = 481005


def mutations(base):
    for k in (
        "peak",
        "spread",
        "surplus",
        "pairs",
        "matching",
        "components",
        "bad",
        "supports",
        "clique",
        "width",
    ):
        for j in ("live", "bad", "peak", "pairs", "spread", "matching", "components"):
            yield node("+", base, node("*", k, j)), None
            yield node("+", base, node("max", k, j)), None
            yield node("max", base, node("+", "single", node("*", k, j))), None
        yield node("+", base, node("*", k, node("-", k, 1))), None
        yield node("*", base, node("+", 1, k)), None
    for k in (
        "cycles",
        "degree",
        "components",
        "matching",
        "clique",
        "pairs",
        "spread",
        "active",
        "rich",
        "supports",
        "width",
        "bad",
    ):
        for limit in (0, 1, 2, 3):
            yield base, (k, limit)


def parse(claim):
    op, x, y = re.fullmatch(r"gap <= (.+)\((\w+),(\w+)\)", claim).groups()
    return node(op, x, y)


def challenge():
    yield from graphs(SEED, 500)
    rng = random.Random(SEED)
    for n in range(3, 9):
        for k in range(1, 6):
            for h in [
                nx.path_graph(n),
                nx.cycle_graph(n),
                nx.complete_graph(n),
                nx.star_graph(n - 1),
            ]:
                for i in range(k):
                    h.add_edges_from([(rng.randrange(n), n + i), (n + i, n + k + i)])
                yield h


def passes(guard, f):
    return not guard or f[guard[0]] <= guard[1]


def generate(parent, train, seen, usage):
    base = parse(parent["claim"])
    idx = parent["witness"]["index"]
    failures = [i for i, (gap, f) in enumerate(train) if gap > value(base, f)]
    if not failures:
        raise ValueError(f"missing parent counterexample {idx}")
    pool = []
    for expr, guard in mutations(base):
        if any(
            passes(guard, train[i][1]) and value(expr, train[i][1]) < train[i][0]
            for i in failures
        ):
            continue
        # Mutations only restrict the domain or increase a nonnegative parent RHS.
        sig = tuple(value(expr, f) if passes(guard, f) else None for _, f in train)
        if sig in seen:
            continue
        informative = [
            (v - gap, f["single"] + f["peak"] * (f["live"] - f["bad"]) - v)
            for v, (gap, f) in zip(sig, train, strict=True)
            if v is not None and gap > 0
        ]
        if len(informative) < 60 or any(d < 0 for d, _ in informative):
            continue
        gain = sum(g > 0 for _, g in informative)
        if not gain:
            continue
        kind = guard[0] if guard else (expr[0], str(expr[1])[:4])
        key = (
            usage[kind],
            -gain,
            -sum(d == 0 for d, _ in informative),
            -len(informative),
        )
        pool.append((key, expr, guard, sig, kind))
    for _, expr, guard, sig, kind in sorted(pool, key=lambda item: item[0]):
        checks = review(expr, guard, DOMAIN)
        if any(
            c in {"same_rhs", "equivalent_on_domain", "implied_on_domain"}
            for c in checks.values()
        ):
            continue
        seen.add(sig)
        usage[kind] += 1
        yield expr, guard, checks


def stress():
    # Clique of supports, a private leaf per support and a common triangle vertex.
    for k in range(1, 9):
        g = nx.complete_graph(k)
        g.add_edges_from((i, k + i) for i in range(k))
        g.add_edges_from((i, 2 * k) for i in range(k))
        nx.add_cycle(g, [2 * k, 2 * k + 1, 2 * k + 2])
        yield g


def instantiate(g):
    gap, f = features(g)
    leaf = next(x for x, d in g.degree if d == 1)
    s = next(iter(g[leaf]))

    def deleted(x):
        return maximal(g.subgraph(set(g) - {x} - set(g[x])))

    f.update(
        deleteClosedLeaf=deleted(leaf),
        deleteClosedSupport=deleted(s),
        threePowGlobalMatching=3 ** len(nx.max_weight_matching(g, maxcardinality=True)),
    )
    bounds = {key: value(term, f) for key, (_, term) in RULES.items()}
    m = gap + value(OFFSET, f)
    if bounds["SV07"] != m or min(bounds.values()) < m:
        raise ValueError("theorem instantiation mismatch")
    return gap, f, bounds


def order_examples(expr, eligible, instances):
    evidence = {key: {} for key in RULES}
    for i in eligible:
        _, f, bounds = instances[i]
        proposed = value(OFFSET, f) + value(expr, f)
        for key, b in bounds.items():
            if proposed != b:
                side = "smaller" if proposed < b else "larger"
                evidence[key].setdefault(side, [i, proposed, b])
    return evidence


def run():
    parents = json.loads((ROOT / "run100.json").read_text())["attempts"]
    witnesses = {a["witness"]["index"]: a["witness"]["edges"] for a in parents}
    train = [
        features(g)
        for g in nx.graph_atlas_g()
        if len(g) >= 3 and nx.is_connected(g) and min(dict(g.degree).values()) == 1
    ]
    train.extend(features(nx.Graph(edges)) for edges in witnesses.values())
    train.extend(features(g) for g in graphs(SEED - 1, 120))
    test = list(challenge())
    original = len(test)
    test.extend(stress())
    instances = [instantiate(g) for g in test]
    rows = [(gap, f) for gap, f, _ in instances]
    seen = {tuple(value(parse(p["claim"]), f) for _, f in train) for p in parents}
    usage = Counter()
    streams = [(p, generate(p, train, seen, usage)) for p in parents]
    attempts = []
    while streams and len(attempts) < 100:
        nxt = []
        for parent, stream in streams:
            candidate = next(stream, None)
            if candidate is None:
                continue
            nxt.append((parent, stream))
            expr, guard, checks = candidate
            eligible = [i for i, (_, f) in enumerate(rows) if passes(guard, f)]
            bad = [i for i in eligible if value(expr, rows[i][1]) < rows[i][0]]
            aid = hashlib.sha256(json.dumps([SEED, expr, guard]).encode()).hexdigest()
            a = {
                "iteration": len(attempts) + 1,
                "id": aid,
                "parent": parent["id"],
                "parent_no": parent["iteration"],
                "guard_le": guard,
                "gap_le": expr,
                "comparison": checks,
                "order_examples": order_examples(expr, eligible, instances),
                "first_pass_eligible": sum(i < original for i in eligible),
                "first_pass_violations": sum(i < original for i in bad),
                "eligible": len(eligible),
                "violations": len(bad),
                "positive_gap": sum(rows[i][0] > 0 for i in eligible),
                "status": "COUNTEREXAMPLE_FOUND"
                if bad
                else "EXPERIMENTALLY_SUPPORTED"
                if eligible
                else "UNTESTED",
            }
            if bad:
                i = min(bad, key=lambda j: (len(test[j]), test[j].number_of_edges()))
                gap, f = rows[i]
                a["witness"] = {
                    "index": i,
                    "edges": sorted(test[i].edges),
                    "gap": gap,
                    "rhs": value(expr, f),
                }
            attempts.append(a)
            if len(attempts) == 100:
                break
        streams = nxt
    return {
        "seed": SEED,
        "networkx": nx.__version__,
        "train": len(train),
        "challenge": len(rows),
        "first_pass": original,
        "sources": SOURCES,
        "rules": RULES,
        "attempts": attempts,
    }


if __name__ == "__main__":
    report = run()
    attempts = report["attempts"]
    print(len(attempts), Counter(a["status"] for a in attempts))
    if len(attempts) != 100:
        raise SystemExit("candidate pool exhausted")
    from pathlib import Path

    Path(".pnp").mkdir(exist_ok=True)
    with sqlite3.connect(".pnp/novelty.sqlite") as db:
        db.execute(
            "CREATE TABLE IF NOT EXISTS repairs(id TEXT PRIMARY KEY, parent TEXT, record TEXT)"
        )
        db.executemany(
            "INSERT INTO repairs VALUES(?,?,?) ON CONFLICT(id) DO UPDATE SET record=excluded.record",
            [(a["id"], a["parent"], json.dumps(a)) for a in attempts],
        )
    OUT.write_text(json.dumps(report, indent=1), encoding="utf8")
