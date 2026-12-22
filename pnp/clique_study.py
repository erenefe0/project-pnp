"""Bounded monotone CLIQUE lower-bound conjectures, independent of graph-statistic runs."""

import hashlib
import itertools
import json
import sqlite3
from collections import Counter
from pathlib import Path

from .clique_game import cases, game, metrics, optimum, verify

ROOT = Path("research/clique")
SEED = 91373
MODEL = "monotone CLIQUE vs (k-1)-coloring, restricted binary protocol leaf count L"
QUESTION = "For every finite restriction satisfying both comparisons, is L >= base+1?"
LINK = "Every monotone binary AND/OR formula for CLIQUE induces a protocol on every restriction with at most its number of leaves."


def sample(spec):
    matrix = game(*spec)
    size, tree = optimum(matrix)
    f = metrics(matrix)
    if verify(matrix, tree) != size or f["base"] > size:
        raise ValueError("failed integrity check")
    return f, size, spec, tree


def holds(rule, f):
    return all(f[a] < f[b] for a, b in rule)


def candidates(rows):
    valid = 0
    atoms = {}
    for i, (f, size, *_) in enumerate(rows):
        if size > f["base"]:
            valid |= 1 << i
    for a, b in itertools.permutations(sorted(rows[0][0]), 2):
        bits = sum(1 << i for i, (f, *_) in enumerate(rows) if f[a] < f[b])
        if bits & ~valid and (bits & valid).bit_count() >= 3:
            atoms.setdefault(bits, (a, b))
    unique = {}
    for x, y in itertools.combinations(atoms, 2):
        support = x & y
        if support.bit_count() >= 3 and not support & ~valid:
            unique.setdefault(support, tuple(sorted((atoms[x], atoms[y]))))
    return unique


def training(seed):
    buckets = [[], []]
    for spec in cases(seed, 1600, [(3, 3), (3, 4), (4, 3), (4, 4)]):
        row = sample(spec)
        bucket = buckets[int(row[1] > row[0]["base"])]
        if len(bucket) < 100:
            bucket.append(row)
        if min(map(len, buckets)) == 100:
            break
    return buckets[0] + buckets[1]


def identifier(rule):
    return hashlib.sha256(json.dumps([MODEL, QUESTION, rule]).encode()).hexdigest()


def run(count=100, previous=()):
    seed = SEED + len(previous)
    train = training(seed)
    old = {a["id"] for a in previous}
    prior = {json.dumps(a["witness"]["spec"]) for a in previous if a.get("witness")}
    train.extend(sample(json.loads(s)) for s in sorted(prior))
    pool = {sig: r for sig, r in candidates(train).items() if identifier(r) not in old}
    if len(pool) < count:
        raise ValueError(f"only {len(pool)} distinct untested proposals")
    selected = []
    usage = Counter()
    for _ in range(count):

        def priority(sig):
            rule = pool[sig]
            return sum(usage[v] for pair in rule for v in pair), -sig.bit_count(), rule

        sig = min(pool, key=priority)
        rule = pool.pop(sig)
        usage.update(v for pair in rule for v in pair)
        selected.append((sig.bit_count(), rule))
    # Selection is frozen before validation. Do not tune hypotheses to this sample.
    tests = [
        sample(s)
        for s in cases(
            seed + 100000, 800, [(3, 4), (4, 3), (4, 4), (4, 5), (5, 4), (5, 5)]
        )
    ]
    attempts = []
    for i, (support, rule) in enumerate(selected, 1):
        hits = [r for r in tests if holds(rule, r[0])]
        bad = [r for r in hits if r[1] <= r[0]["base"]]
        a = {
            "iteration": i,
            "id": identifier(rule),
            "conditions_lt": rule,
            "training_hits": support,
            "validation_hits": len(hits),
            "violations": len(bad),
            "status": "COUNTEREXAMPLE_FOUND"
            if bad
            else "EXPERIMENTALLY_SUPPORTED"
            if len(hits) >= 5
            else "UNTESTED",
        }
        if bad:
            f, size, spec, tree = min(bad, key=lambda r: r[1])
            a["witness"] = {
                "spec": spec,
                "tree": tree,
                "leaves": size,
                "base": f["base"],
            }
        elif hits:
            f, size, spec, _ = hits[0]
            a["example"] = {"spec": spec, "leaves": size, "base": f["base"]}
        attempts.append(a)
    return {
        "model": MODEL,
        "question": QUESTION,
        "link": LINK,
        "seed": seed,
        "training": len(train),
        "validation": len(tests),
        "pool": len(pool) + count,
        "attempts": attempts,
    }


def reviewed(previous=()):
    archive = json.loads((ROOT / "run100.json").read_text())["attempts"]
    extra = json.loads((ROOT / "audit.json").read_text())
    merged = {a["id"]: a for a in archive + list(previous)}
    for record in extra.values():
        if "witness" in record:
            a = merged[record["id"]]
            w = record["witness"]
            matrix = game(*w["spec"])
            f = metrics(matrix)
            if (
                not holds(a["conditions_lt"], f)
                or verify(matrix, w["tree"]) != f["base"]
            ):
                raise ValueError("invalid supplementary witness")
            merged[a["id"]] = dict(a, status="COUNTEREXAMPLE_FOUND", witness=w)
    return list(merged.values())


def execute(count, replay=False):
    if not 1 <= count <= 100:
        raise ValueError("count must be 1..100")
    if replay:
        expected = json.loads((ROOT / "run100.json").read_text())
        report = run()
        if json.loads(json.dumps(report)) != expected:
            raise ValueError("replay mismatch")
    else:
        Path(".pnp").mkdir(exist_ok=True)
        with sqlite3.connect(".pnp/novelty.sqlite") as db:
            db.execute(
                "CREATE TABLE IF NOT EXISTS clique_trials(id TEXT PRIMARY KEY, record TEXT)"
            )
            previous = [
                json.loads(x[0])
                for x in db.execute("SELECT record FROM clique_trials ORDER BY rowid")
            ]
            previous = reviewed(previous)
            db.executemany(
                "INSERT OR REPLACE INTO clique_trials VALUES(?,?)",
                [(x["id"], json.dumps(x)) for x in previous],
            )
            report = run(count, previous)
            db.executemany(
                "INSERT INTO clique_trials VALUES(?,?)",
                [(x["id"], json.dumps(x)) for x in report["attempts"]],
            )
        ROOT.mkdir(parents=True, exist_ok=True)
        (ROOT / "latest.json").write_text(json.dumps(report, indent=1), encoding="utf8")
    return {
        "model": MODEL,
        "seed": report["seed"],
        "pool": report["pool"],
        "results": Counter(a["status"] for a in report["attempts"]),
    }
