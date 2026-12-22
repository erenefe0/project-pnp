"""Mine conjectures about the excess in the support-vertex counting inequality."""

import argparse
import hashlib
import itertools
import json
import random
import sqlite3
from collections import Counter
from pathlib import Path

import networkx as nx

from .prior import CACHE, ROOT, TOPICS, refresh, words

FEATURES = {
    "single": "support",
    "peak": "miss",
    "residual": "independent",
    "live": "edges",
    "surplus": "miss",
    "mult": "components",
    "disjoint": "matching",
    "spread": "degree",
    "rich": "clique",
    "blocks": "cycles",
    "leafPairs": "tree",
    "supports": "support",
    "bad": "miss",
    "misses": "miss",
    "exposed": "edges",
    "cover": "cover",
    "clique": "clique",
    "components": "components",
    "matching": "matching",
    "degree": "degree",
    "cycles": "cycles",
    "choices": "independent",
    "twins": "twin",
    "leaves": "tree",
    "edges": "edges",
    "active": "support",
    "width": "degree",
    "pairs": "independent",
    "core": "components",
    "defect": "cover",
}


def maximal(g):
    return sum(1 for _ in nx.find_cliques(nx.complement(g))) if g else 1


def features(g):
    leaves = {x for x in g if g.degree(x) == 1}
    s = {y for x in leaves for y in g[x]}
    h = g.subgraph(set(g) - s)
    c = h.subgraph(set(h) - leaves)
    choices = list(nx.enumerate_all_cliques(nx.complement(g.subgraph(s))))
    gaps = [
        {tuple(sorted((u, v))) for u, v in h.edges if u not in g[x] and v not in g[x]}
        for x in s
    ]
    exposed = set().union(*gaps)
    gap = maximal(g) - maximal(h) - len(choices)
    alpha = max(map(len, nx.find_cliques(nx.complement(c))), default=0)
    local = [maximal(c.subgraph(set(c) - set(g[x]))) - 1 for x in s]
    live = sum(
        any(all(u not in g[x] and v not in g[x] for x in a) for u, v in c.edges)
        for a in choices
    )
    return gap, {
        "single": sum(local),
        "peak": max(local, default=0),
        "residual": maximal(c) - 1,
        "live": live,
        "surplus": sum(max(0, x - 1) for x in local),
        "mult": 2 ** nx.number_connected_components(c) - 1,
        "disjoint": 2 ** len(nx.max_weight_matching(c, maxcardinality=True)) - 1,
        "spread": len(set(local)),
        "rich": sum(1 for a in nx.find_cliques(c) if len(a) >= 3),
        "blocks": sum(len(a) for a in nx.biconnected_components(c) if len(a) > 2),
        "leafPairs": len(leaves) - len(s),
        "supports": len(s),
        "bad": sum(map(bool, gaps)),
        "misses": sum(map(len, gaps)),
        "exposed": len(exposed),
        "cover": len(c) - alpha,
        "clique": max(map(len, nx.find_cliques(c)), default=0),
        "components": nx.number_connected_components(c),
        "matching": len(nx.max_weight_matching(c, maxcardinality=True)),
        "degree": max((d for _, d in c.degree), default=0),
        "cycles": len(nx.cycle_basis(c)),
        "choices": len(choices),
        "twins": len(c) - len({frozenset(g[x]) for x in c}),
        "leaves": len(leaves),
        "edges": c.number_of_edges(),
        "active": sum(bool(set(g[x]) & s) for x in c),
        "width": max(map(len, gaps), default=0),
        "pairs": sum(len(a) == 2 for a in choices),
        "core": len(c),
        "defect": len(c) - nx.number_connected_components(c),
    }


def graphs(seed, count):
    rng = random.Random(seed)
    for i in range(count):
        n = rng.randint(4, 10)
        g = nx.random_labeled_tree(n, seed=rng)
        p = rng.choice([0, 0.1, 0.25, 0.5, 0.85])
        for u, v in list(nx.non_edges(g)):
            if rng.random() < p:
                g.add_edge(u, v)
        for j, x in enumerate(rng.sample(range(n), rng.randint(1, min(5, n)))):
            g.add_edge(x, n + j)
        yield g


def rhs(expr, f):
    a, op, b = expr
    x, y = f[a], f[b]
    return {"+": x + y, "-": x - y, "*": x * y, "max": max(x, y), "min": min(x, y)}[op]


def mine(train):
    seen = set()
    pool = []
    rejected = Counter()
    for a, b in itertools.combinations(sorted(FEATURES), 2):
        for expr in [(a, o, b) for o in ("+", "*", "max", "min", "-")] + [(b, "-", a)]:
            vals = tuple(rhs(expr, f) for _, f in train)
            for sign in (1, -1):
                delta = [
                    sign * (gap - v) for (gap, _), v in zip(train, vals, strict=True)
                ]
                if min(delta) < 0:
                    rejected["training_counterexample"] += 1
                    continue
                if sign == 1 and all(
                    v <= f["single"] + f["live"] - f["bad"]
                    for v, (_, f) in zip(vals, train, strict=True)
                ):
                    rejected["no_lower_gain"] += 1
                    continue
                if sign == -1 and all(
                    v >= f["live"] * f["peak"]
                    for v, (_, f) in zip(vals, train, strict=True)
                ):
                    rejected["no_upper_gain"] += 1
                    continue
                tight = tuple(
                    i for i, x in enumerate(delta) if not x and train[i][0] > 0
                )
                if not tight or not any(delta) or len(set(vals)) < 3:
                    rejected["degenerate"] += 1
                    continue
                if (sign, vals) in seen:
                    rejected["same_values"] += 1
                    continue
                seen.add((sign, vals))
                pool.append((sign, expr, tight))
    return pool, rejected


def rank(expr, cache):
    topics = sorted({FEATURES[expr[0]], FEATURES[expr[2]]})
    candidates = {}
    for topic in topics:
        for r in cache.get(topic, {}).get("records", []):
            title = words(r["title"])
            terms = title | set(r["terms"])
            if not {"independent", "sets", "maximal"} <= terms:
                continue
            hits = sum(
                bool(
                    (
                        words(TOPICS[t])
                        - {"vertices", "number", "graphs", "sets", "independent"}
                    )
                    & terms
                )
                for t in topics
            )
            score = (
                hits,
                int({"maximal", "independent", "sets"} <= title),
                len(terms & {"equality", "recurrence", "bounds"}),
            )
            candidates[r["id"]] = score
    ids = sorted(candidates, key=lambda x: candidates[x], reverse=True)[:4]
    status = "INSUFFICIENT_COVERAGE"
    if ids and all(cache.get(t, {}).get("records") for t in topics):
        status = (
            "TOPIC_OVERLAP"
            if candidates[ids[0]][0] == len(topics)
            else "PARTIAL_OVERLAP"
        )
    return {"topics": topics, "references": ids, "review": status}


def statement(item):
    sign, (a, op, b), _ = item
    return f"gap {'>=' if sign == 1 else '<='} {op}({a},{b})"


def run(cache, count=100, seed=48773, prior=(), witnesses=()):

    train = [
        features(g)
        for g in nx.graph_atlas_g()
        if len(g) >= 3 and nx.is_connected(g) and any(d == 1 for _, d in g.degree)
    ]
    train.extend(features(g) for g in witnesses)
    pool, excluded = mine(train)
    previous = set(prior)
    pool = [item for item in pool if statement(item) not in previous]
    if len(pool) < count:
        raise ValueError(f"Only {len(pool)} unseen candidates available")

    trials = []
    usage = Counter()
    holdout = list(graphs(seed, 900))
    for n in range(3, 14):
        holdout.extend([nx.path_graph(n), nx.star_graph(n)])
        g = nx.windmill_graph(n, 3)
        g.add_edges_from([(0, 2 * n + 1), (2 * n + 1, 2 * n + 2)])
        holdout.append(g)
    rows = [features(g) for g in holdout]
    literature = {expr: rank(expr, cache) for _, expr, _ in pool}
    for i in range(count):
        if not pool:
            break

        def priority(item):
            sign, (a, op, b), tight = item
            return (
                usage[a] + usage[b] + usage[op] + usage[sign] + usage[tight],
                literature[item[1]]["review"] == "INSUFFICIENT_COVERAGE",
                -len(tight),
            )

        sign, expr, tight = min(pool, key=priority)
        pool.remove((sign, expr, tight))
        a, op, b = expr
        bad = next(
            (j for j, (gap, f) in enumerate(rows) if sign * (gap - rhs(expr, f)) < 0),
            None,
        )
        usage.update([a, b, op, sign, tight])
        if bad is not None:
            usage[tight] += 3
        claim = f"gap {'>=' if sign == 1 else '<='} {op}({a},{b})"
        record = {
            "iteration": i + 1,
            "id": hashlib.sha256((str(seed) + claim).encode()).hexdigest(),
            "claim": claim,
            "tight": len(tight),
            "literature": literature[expr],
            "status": "EXPERIMENTALLY_SUPPORTED"
            if bad is None
            else "COUNTEREXAMPLE_FOUND",
        }
        if bad is not None:
            gap, f = rows[bad]
            record["witness"] = {
                "index": bad,
                "edges": sorted(holdout[bad].edges),
                "gap": gap,
                "rhs": rhs(expr, f),
            }
        trials.append(record)
    return {
        "seed": seed,
        "networkx": nx.__version__,
        "training": len(train),
        "validation": len(rows),
        "excluded": excluded,
        "remaining": len(pool),
        "attempts": trials,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--online", action="store_true")
    parser.add_argument("--replay", action="store_true")
    parser.add_argument("--count", type=int, default=100)
    args = parser.parse_args()
    if not 1 <= args.count <= 100:
        parser.error("count must be 1..100")
    if args.replay and args.online:
        parser.error("replay requires the archived cache")
    if args.replay:
        expected = json.loads((ROOT / "run100.json").read_text(encoding="utf8"))
        actual = run(json.loads(CACHE.read_text(encoding="utf8")))
        if json.loads(json.dumps(actual)) != expected:
            raise SystemExit("replay mismatch")
        print("100 attempts reproduced")
        raise SystemExit(0)
    data = (
        refresh(ROOT / "latest-search.json")
        if args.online
        else json.loads(CACHE.read_text(encoding="utf8"))
    )
    dbpath = Path(".pnp/novelty.sqlite")
    dbpath.parent.mkdir(exist_ok=True)
    with sqlite3.connect(dbpath) as db:
        db.execute(
            "CREATE TABLE IF NOT EXISTS trials(id TEXT PRIMARY KEY, claim TEXT UNIQUE, record TEXT)"
        )
        previous = [
            json.loads(row[0]) for row in db.execute("SELECT record FROM trials")
        ]
        examples = {
            json.dumps(r["witness"]["edges"]) for r in previous if "witness" in r
        }
        history = [nx.Graph(json.loads(edges)) for edges in sorted(examples)]
        try:
            report = run(
                data,
                count=args.count,
                prior=[r["claim"] for r in previous],
                witnesses=history,
            )
        except ValueError as exc:
            raise SystemExit(str(exc)) from exc
        db.executemany(
            "INSERT INTO trials VALUES(?,?,?)",
            [(a["id"], a["claim"], json.dumps(a)) for a in report["attempts"]],
        )
    (ROOT / "latest.json").write_text(json.dumps(report, indent=1), encoding="utf8")
    print(Counter(t["status"] for t in report["attempts"]))
