"""Adaptive, bounded search over local statistics of finite undirected graphs."""

import argparse
import hashlib
import itertools
import json
import math
import random
import sqlite3
from collections import Counter
from pathlib import Path

import networkx as nx

ROOT = Path("research/novelty")
ARCHIVE = ROOT / "adaptive100.json"
FAIL = "COUNTEREXAMPLE_FOUND"
PASS = "EXPERIMENTALLY_SUPPORTED"
SEED = 483001
LIMIT = 6


def measure(g):
    dist = dict(nx.all_pairs_shortest_path_length(g))
    tri = nx.triangles(g)
    bridges = list(nx.bridges(g))
    cuts = set(nx.articulation_points(g))
    ecc = nx.eccentricity(g, sp=dist)
    target = {
        "triangles": sum(tri.values()) // 3,
        "bridges": len(bridges),
        "cuts": len(cuts),
        "diameter": max(ecc.values()),
        "radius": min(ecc.values()),
        "leaves": sum(d == 1 for _, d in g.degree),
        "centers": sum(e == min(ecc.values()) for e in ecc.values()),
    }
    local = {
        "degree": [],
        "two": [],
        "three": [],
        "boundary": [],
        "wedges": [],
        "gradient": [],
        "common": [],
    }
    for x in g:
        n = set(g[x])
        local["degree"].append(len(n))
        local["two"].append(sum(d == 2 for d in dist[x].values()))
        local["three"].append(sum(d == 3 for d in dist[x].values()))
        local["boundary"].append(sum(len(set(g[y]) - n - {x}) for y in n))
        local["wedges"].append(math.comb(len(n), 2) - tri[x])
        local["gradient"].append(sum(abs(len(n) - g.degree(y)) for y in n))
        local["common"].append(max(len(n & set(g[y])) for y in n))
    return target, local


def parameters():
    names = sorted(measure(nx.path_graph(3))[1])
    for a, b in itertools.combinations(names, 2):
        for op in ("abs", "min", "max", "product", "sum"):
            for agg in ("max", "min", "range", "distinct", "positive", "sum"):
                yield agg, op, a, b


def evaluate(spec, local):
    agg, op, a, b = spec
    fn = {
        "abs": lambda x, y: abs(x - y),
        "min": min,
        "max": max,
        "product": int.__mul__,
        "sum": int.__add__,
    }[op]
    v = list(map(fn, local[a], local[b]))
    return {
        "max": max,
        "min": min,
        "range": lambda z: max(z) - min(z),
        "distinct": lambda z: len(set(z)),
        "positive": lambda z: sum(x > 0 for x in z),
        "sum": sum,
    }[agg](v)


def candidates(train):
    pools = {}
    fingerprints = set()
    for spec in parameters():
        vals = tuple(evaluate(spec, row) for _, row in train)
        if len(set(vals)) < 3 or vals in fingerprints:
            continue
        fingerprints.add(vals)
        for name in train[0][0]:
            diff = [t[name] - v for (t, _), v in zip(train, vals, strict=True)]
            if min(diff) == 0 < max(diff):
                direction = ">="
            elif min(diff) < 0 == max(diff):
                direction = "<="
            else:
                continue
            tight = tuple(i for i, d in enumerate(diff) if d == 0 and vals[i] > 0)
            if len(tight) >= 3:
                pools.setdefault(name + " " + direction, []).append((spec, tight))
    return pools


def history():
    old = []
    for source in ("run100", "repairs100"):
        for a in json.loads((ROOT / (source + ".json")).read_text())["attempts"]:
            old.append({"topic": "gap <=", "status": a["status"]})
    return old


def stats(records):
    counts = {}
    for a in records:
        t = a["topic"]
        n, w, loss = counts.get(t, (0, 0, 0))
        counts[t] = (
            n + 1,
            w + int(a["status"] == PASS),
            loss + 1 if a["status"] == FAIL else 0,
        )
    return counts


def choose(pools, records):
    state = stats(records)

    def score(t):
        n, w, _ = state.get(t, (0, 0, 0))
        return (w + 1) / (n + 2) + math.sqrt(2 * math.log(len(records) + 2) / (n + 1))

    return max(
        (t for t, p in pools.items() if p and state.get(t, (0, 0, 0))[2] < LIMIT),
        key=score,
        default=None,
    )


def challenge(seed):
    for g in nx.graph_atlas_g():
        if len(g) == 7 and nx.is_connected(g):
            yield g
    rng = random.Random(seed)
    for n in range(8, 19):
        yield nx.path_graph(n)
        yield nx.cycle_graph(n)
        yield nx.star_graph(n - 1)
        yield nx.complete_graph(n)
        for i in range(16):
            g = nx.random_labeled_tree(n, seed=rng)
            for x, y in list(nx.non_edges(g)):
                if rng.random() < (i % 8) / 10:
                    g.add_edge(x, y)
            yield g


def test_claim(topic, spec, rows, graphs):
    name, sign = topic.split()
    tight = 0
    for i, (targets, local) in enumerate(rows):
        x, y = targets[name], evaluate(spec, local)
        if x < y if sign == ">=" else x > y:
            return {
                "index": i,
                "lhs": x,
                "rhs": y,
                "edges": sorted(graphs[i].edges),
            }, tight
        tight += int(x == y and x > 0)
    return None, tight


def expand(rows):
    # Construct new objectives from each local observable. Exclude the
    # observable itself on the opposite side during candidate selection.
    return [
        (
            {
                op + "_" + name: fn(vals)
                for name, vals in local.items()
                for op, fn in (("total", sum), ("variety", lambda v: len(set(v))))
            },
            local,
        )
        for _, local in rows
    ]


def run(previous=(), count=100):
    records = history() + list(previous)
    seed = SEED + len(previous)
    train = [
        measure(g)
        for g in nx.graph_atlas_g()
        if 3 <= len(g) <= 6 and nx.is_connected(g)
    ]
    witnesses = {
        json.dumps(a["witness"]["edges"]) for a in previous if a.get("witness")
    }
    train.extend(measure(nx.Graph(json.loads(e))) for e in sorted(witnesses))
    pools = candidates(train)
    prior = {(a["topic"], tuple(a["parameter"])) for a in previous}
    for t in pools:
        pools[t] = [(s, h) for s, h in pools[t] if (t, s) not in prior]
    graphs = list(challenge(seed))
    rows = [measure(g) for g in graphs]
    attempts = []
    usage = Counter()
    blocked = [t for t, (_, _, loss) in stats(records).items() if loss >= LIMIT]
    events = [{"after": 0, "topic": t, "reason": "prior_loss_streak"} for t in blocked]
    expanded = False
    for i in range(count):
        t = choose(pools, records)
        if t is None and not expanded:
            expanded = True
            events.append({"after": i, "reason": "new_objectives"})
            train = expand(train)
            rows = expand(rows)
            pools = candidates(train)
            for topic in pools:
                atom = topic.split()[0].split("_")[1]
                pools[topic] = [
                    (s, h)
                    for s, h in pools[topic]
                    if atom not in s[2:] and (topic, s) not in prior
                ]
            t = choose(pools, records)
        if t is None:
            break

        def priority(pair, t=t):
            spec, hits = pair
            return usage[spec] + usage[(t, hits)], -len(hits)

        spec, hits = min(pools[t], key=priority)
        pools[t].remove((spec, hits))
        usage[spec] += 1
        usage[t, hits] += 1
        w, ties = test_claim(t, spec, rows, graphs)
        record = {
            "iteration": i + 1,
            "topic": t,
            "parameter": spec,
            "training_ties": len(hits),
            "id": hashlib.sha256(json.dumps([t, spec]).encode()).hexdigest(),
            "checked": len(rows) if w is None else w["index"] + 1,
            "positive_ties": ties,
            "witness": w,
            "status": FAIL if w else PASS,
        }
        attempts.append(record)
        records.append(record)
        if stats(records)[t][2] >= LIMIT:
            events.append({"after": i + 1, "topic": t, "reason": "loss_streak"})
        elif not pools[t]:
            events.append({"after": i + 1, "topic": t, "reason": "exhausted"})
    return {
        "seed": seed,
        "networkx": nx.__version__,
        "training": len(train),
        "challenge": len(rows),
        "prior": len(records) - len(attempts),
        "events": events,
        "attempts": attempts,
    }


def audited_history(previous):
    archive = json.loads(ARCHIVE.read_text(encoding="utf8"))["attempts"]
    extra = json.loads((ROOT / "audit100.json").read_text(encoding="utf8"))["refuted"]
    merged = {a["id"]: a for a in archive + previous}
    for index, w in extra.items():
        key = archive[int(index) - 1]["id"]
        merged[key] = dict(merged[key], status=FAIL, witness=w)
    return list(merged.values())


def reviewed_history(previous):
    records = audited_history(previous)
    review = json.loads((ROOT / "triage50.json").read_text(encoding="utf8"))
    by_id = {r["id"]: r for r in review["rows"]}
    for a in records:
        result = by_id.get(a["id"])
        if result and result["witness"]:
            a.update(status=FAIL, witness=result["witness"])
    return records


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--extend", action="store_true")
    parser.add_argument("--replay", action="store_true")
    parser.add_argument("--count", type=int, default=100)
    args = parser.parse_args()
    if not 1 <= args.count <= 100:
        parser.error("count must be in 1..100")
    if args.replay:
        if json.loads(json.dumps(run())) != json.loads(ARCHIVE.read_text()):
            raise SystemExit("replay mismatch")
        print("Replay matched")
        return
    Path(".pnp").mkdir(exist_ok=True)
    with sqlite3.connect(".pnp/novelty.sqlite") as db:
        db.execute(
            "CREATE TABLE IF NOT EXISTS adaptive(id TEXT PRIMARY KEY, record TEXT)"
        )
        previous = [
            json.loads(r[0])
            for r in db.execute("SELECT record FROM adaptive ORDER BY rowid")
        ]
        if args.extend:
            report = run(count=args.count)
            if json.loads(json.dumps(report["attempts"][: len(previous)])) != previous:
                raise SystemExit("Cannot reproduce previous prefix")
        else:
            report = run(reviewed_history(previous), args.count)
        attempts = report["attempts"]
        if not attempts:
            raise SystemExit("No untried active topics")
        db.executemany(
            "INSERT INTO adaptive VALUES(?,?)",
            [
                (r["id"], json.dumps(r))
                for r in (attempts[len(previous) :] if args.extend else attempts)
            ],
        )
    path = ROOT / "adaptive-latest.json"
    path.write_text(json.dumps(report, indent=1), encoding="utf8")
    print(Counter(r["status"] for r in attempts), report["events"])


if __name__ == "__main__":
    main()
