"""Synthesize counting arguments for tiny, restricted monotone CLIQUE tables."""

import hashlib
import itertools
import json
import math
import random
import sqlite3
from collections import Counter
from pathlib import Path

from .clique_game import cases, game, metrics, optimum, splits, verify
from .clique_study import LINK, MODEL, ROOT, reviewed

SEED = 913740
ARCHIVE = ROOT / "methods100.json"
# Only nonnegative integer weight expressions over local cell statistics.
ATOMS = ("choices", "largest", "smallest", "neighbors", "row", "column")
OPS = ("sum", "product", "difference", "min", "max")
FAMILIES = tuple(itertools.product(("area", "packing", "dual"), (False, True)))


def expression(rng, parents):
    def leaf():
        return (rng.choice(ATOMS), rng.choice((1, -1)))

    if parents and rng.random() < 0.8:
        p = rng.choice(parents)
        left = rng.choice(p[1:]) if len(p) == 3 else p
    else:
        left = leaf()
    right = leaf()
    if left == right:
        return left
    return (rng.choice(OPS), *sorted((left, right), key=repr))


def weights(expr, features):
    if len(expr) == 2:
        name, direction = expr
        v = features[name]
        if direction > 0:
            return v
        limit = 1 + max(v)
        return tuple(limit - i for i in v)
    op, left, right = expr
    fn = {
        "sum": int.__add__,
        "product": int.__mul__,
        "difference": lambda a, b: 1 + abs(a - b),
        "min": min,
        "max": max,
    }[op]
    return tuple(map(fn, weights(left, features), weights(right, features)))


class Table:
    def __init__(self, cells):
        labels = set().union(*cells)
        self.rects = {
            e: tuple(i for i, c in enumerate(cells) if e in c) for e in labels
        }
        self.cells = cells
        sizes = [[len(self.rects[e]) for e in c] for c in cells]
        self.features = {
            "choices": tuple(map(len, cells)),
            "largest": tuple(map(max, sizes)),
            "smallest": tuple(map(min, sizes)),
            "neighbors": tuple(sum(bool(c & d) for d in cells) for c in cells),
        }
        self.cache = {}

    def certify(self, method, expr, details=False):
        if len(self.cells) == 1:
            return (1, ([1], 1)) if details else 1
        w = weights(expr, self.features)
        key = (method, w)
        if not details and key in self.cache:
            return self.cache[key]
        if method == "area":
            mass = w
            cap = max(sum(w[i] for i in indices) for indices in self.rects.values())
        elif method == "packing":
            used = set()
            mass = [0] * len(w)
            cap = 1
            for i in sorted(range(len(w)), key=lambda j: -w[j]):
                if not used & self.cells[i]:
                    used.update(self.cells[i])
                    mass[i] = 1
        elif method == "dual":
            # Allocate units in two passes, then fill remaining slack.
            cap = 60
            slack = dict.fromkeys(self.rects, cap)
            mass = [0] * len(w)
            order = sorted(range(len(w)), key=lambda j: -w[j])
            for first in (True, False):
                for i in order:
                    d = min(slack[e] for e in self.cells[i])
                    if first:
                        d = min(d, max(1, cap * w[i] // max(w)))
                    mass[i] += d
                    for e in self.cells[i]:
                        slack[e] -= d
        else:
            raise ValueError(method)
        result = (sum(mass) + cap - 1) // cap
        if details:
            return result, (mass, cap)
        self.cache[key] = result
        return result


def table(m, rows, cols):
    cells = [m[i][j] for i in rows for j in cols]
    t = Table(cells)
    t.features["row"] = tuple(
        len(set().union(*(m[i][j] for j in cols))) for i in rows for _ in cols
    )
    t.features["column"] = tuple(
        len(set().union(*(m[i][j] for i in rows))) for _ in rows for j in cols
    )
    return t


class Instance:
    def __init__(self, spec):
        self.spec = spec
        m = game(*spec)
        self.base = metrics(m)["base"]
        self.size, self.tree = optimum(m)
        if verify(m, self.tree) != self.size:
            raise ValueError("upper certificate failed")
        r, c = tuple(range(len(m))), tuple(range(len(m[0])))
        self.root = table(m, r, c)
        self.parts = []
        if not frozenset.intersection(*self.root.cells):
            for side, items in enumerate((r, c)):
                for a, b in splits(items):
                    self.parts.append(
                        tuple(
                            table(m, r, s) if side else table(m, s, c) for s in (a, b)
                        )
                    )

    def bound(self, program):
        method, split, expr = program
        if split and self.parts:
            b = min(
                u.certify(method, expr) + v.certify(method, expr) for u, v in self.parts
            )
        else:
            b = self.root.certify(method, expr)
        result = max(self.base, b)
        if result > self.size:
            raise ValueError("invalid bound")
        return result


def identity(program):
    return hashlib.sha256(json.dumps(program).encode()).hexdigest()


def evolve(train, count, seed, exclude):
    rng = random.Random(seed)
    used = set(exclude)
    records = []
    archive = {k: [] for k in FAMILIES}
    successes = Counter()
    visits = Counter()
    for i in range(count):

        def score(k, i=i):
            if not visits[k]:
                return float("inf")
            return successes[k] / visits[k] + math.sqrt(2 * math.log(i + 1) / visits[k])

        family = max(FAMILIES, key=score)
        elite = sorted(archive[family], key=lambda a: -a["gain"])[:4]
        for _ in range(500):
            expr = expression(rng, [x["program"][2] for x in elite])
            if len(repr(expr)) > 240:
                continue
            program = (*family, expr)
            key = identity(program)
            if key not in used:
                break
        else:
            raise ValueError("expression budget exhausted")
        used.add(key)
        bounds = [t.bound(program) for t in train]
        gain = sum(b - t.base for b, t in zip(bounds, train, strict=True))
        available = sum(t.size - t.base for t in train)
        successes[family] += gain / max(1, available)
        visits[family] += 1
        record = {
            "iteration": i + 1,
            "id": key,
            "program": program,
            "gain": gain,
            "improved": sum(b > t.base for b, t in zip(bounds, train, strict=True)),
            "fingerprint": hashlib.sha256(bytes(bounds)).hexdigest(),
        }
        archive[family].append(record)
        records.append(record)
    return records


def study(count=100, exclude=()):
    seed = SEED + len(exclude)
    previous = sorted({json.dumps(r["witness"]["spec"]) for r in reviewed()})
    train = [Instance(json.loads(s)) for s in previous]
    train.extend(Instance(s) for s in cases(seed, 60, [(3, 4), (4, 4), (4, 5)]))
    records = evolve(train, count, seed, exclude)
    # Freeze the best training method before constructing any validation table.
    winner = max(records, key=lambda a: a["gain"])
    tests = []
    for s in cases(seed + 100000, 200, [(3, 3), (4, 4), (4, 5), (5, 4), (5, 5)]):
        t = Instance(s)
        bound = t.bound(winner["program"])
        tests.append(
            {
                "spec": s,
                "base": t.base,
                "bound": bound,
                "optimum": t.size,
                "tree": t.tree,
            }
        )
    return {
        "seed": seed,
        "model": MODEL,
        "link": LINK,
        "training": len(train),
        "available_gain": sum(t.size - t.base for t in train),
        "winner": winner["iteration"],
        "attempts": records,
        "validation": tests,
    }


def execute(count=100, replay=False):
    if not 1 <= count <= 100:
        raise ValueError("count must be in 1..100")
    if replay:
        report = study()
        if json.loads(json.dumps(report)) != json.loads(ARCHIVE.read_text()):
            raise ValueError("replay mismatch")
    else:
        Path(".pnp").mkdir(exist_ok=True)
        with sqlite3.connect(".pnp/novelty.sqlite") as db:
            db.execute(
                "CREATE TABLE IF NOT EXISTS method_trials(id TEXT PRIMARY KEY, record TEXT)"
            )
            previous = [r[0] for r in db.execute("SELECT id FROM method_trials")]
            report = study(count, previous)
            db.executemany(
                "INSERT INTO method_trials VALUES(?,?)",
                [(a["id"], json.dumps(a)) for a in report["attempts"]],
            )
        (ROOT / "methods-latest.json").write_text(
            json.dumps(report, indent=1), encoding="utf8"
        )
    rows = report["validation"]
    return {
        "winner": report["winner"],
        "iterations": len(report["attempts"]),
        "distinct_training_outcomes": len(
            {r["fingerprint"] for r in report["attempts"]}
        ),
        "validation": len(rows),
        "improved": sum(r["bound"] > r["base"] for r in rows),
        "baseline_exact": sum(r["base"] == r["optimum"] for r in rows),
        "winner_exact": sum(r["bound"] == r["optimum"] for r in rows),
    }
