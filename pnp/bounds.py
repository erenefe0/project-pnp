"""Conjecture inequalities for restricted representations of graph CNFs.

Only training rows enter synthesis. The test set stays outside the generator.
A survivor is an unproved statement about *all* connected simple graphs n >= 4.
"""

import hashlib
import json
import math
import re
from collections import Counter
from functools import lru_cache
from itertools import combinations, product

from .graph_data import (
    DEFINITIONS,
    METRICS,
    decode,
    edges_of,
    metrics,
    observations,
    structural,
)

SCOPE = (
    "Connected simple undirected graphs with n >= 4. F_G is the AND of "
    "(x_u OR x_v) over edges. D allows negative literals. W and B use a "
    "fixed variable order, reading every variable once without early exits. "
    "Orders minimize each metric separately. No unrestricted circuit or time bound."
)


def key_of(terms, floor):
    return "bound/" + ",".join(f"{c}{name}" for name, c in terms) + "/" + str(floor)


def parse(key):
    if not isinstance(key, str) or len(key) > 64:
        raise ValueError("invalid graph bound")
    family, raw, value = key.split("/")
    terms = []
    for token in raw.split(","):
        m = re.fullmatch(r"(-?[123])([a-zA-Z0-9]+)", token)
        if not m or m[2] not in DEFINITIONS:
            raise ValueError("invalid feature")
        terms.append((m[2], int(m[1])))
    names = [name for name, c in terms]
    floor = int(value)
    if (
        family != "bound"
        or len(terms) not in (2, 3)
        or names != [k for k in DEFINITIONS if k in names]
        or names[0] not in METRICS
        or abs(floor) > 4
        or math.gcd(*(c for _, c in terms)) != 1
        or key_of(terms, floor) != key
    ):
        raise ValueError("noncanonical graph bound")
    return tuple(terms), floor


def statement(key):
    terms, floor = parse(key)

    def side(sign):
        parts = [
            (f"{abs(c)} " if abs(c) != 1 else "") + k for k, c in terms if sign * c > 0
        ]
        if sign * floor < 0:
            parts.append(str(abs(floor)))
        return " + ".join(parts) or "0"

    return f"For every connected simple graph G on n >= 4 vertices, {side(1)} >= {side(-1)}."


def evaluate(row, terms, floor):
    lhs = max(0, -floor) + sum(c * row[k] for k, c in terms if c > 0)
    rhs = max(0, floor) - sum(c * row[k] for k, c in terms if c < 0)
    return lhs, rhs


@lru_cache(maxsize=1)
def pool():
    """Fit the sharp integer offset for each short primitive linear form."""
    samples = [values for _, values in observations("train")]
    columns = {k: tuple(r[k] for r in samples) for k in DEFINITIONS}
    order = columns["n"]
    regular = [r["high"] < r["n"] - 1 and r["levels"] >= 2 for r in samples]
    screened = Counter()
    promising = []
    for width in (2, 3):
        for names in combinations(DEFINITIONS, width):
            if names[0] not in METRICS:
                continue
            for coefficients in product((-3, -2, -1, 1, 2, 3), repeat=width):
                if math.gcd(*coefficients) != 1:
                    continue
                # P >= W by definition. Also B >= 1 + 2n + (P - 2)
                # since every input is essential. L is derived from D.
                # Linear upper bounds on D are defeated by subdivided stars:
                # k arms of length two give 2^k minimal covers, but all other
                # features here grow at most polynomially on that family.
                if (
                    names in (("W", "P"), ("B", "P", "n"), ("B", "W", "n"))
                    or "D" in names
                    and ("L" in names or coefficients[0] < 0)
                ):
                    screened["elementary"] += 1
                    continue
                terms = tuple(zip(names, coefficients, strict=True))
                a, b = terms[:2]
                values = [
                    a[1] * x + b[1] * y
                    for x, y in zip(columns[a[0]], columns[b[0]], strict=True)
                ]
                if width == 3:
                    k, c = terms[2]
                    values = [
                        x + c * y for x, y in zip(values, columns[k], strict=True)
                    ]
                floor = min(values)
                if (
                    abs(floor) > 4
                    or min(coefficients) > 0
                    and floor <= 0
                    or max(coefficients) < 0
                    and floor >= 0
                ):
                    screened["offset"] += 1
                    continue
                boundary = tuple(i for i, v in enumerate(values) if v == floor)
                if (
                    len(boundary) < 4
                    or len(samples) - len(boundary) < 20
                    or len({order[i] for i in boundary}) < 2
                    or not any(regular[i] for i in boundary)
                ):
                    screened["sparse_boundary"] += 1
                    continue
                # Each variable must matter on the equality boundary. Reject
                # constants and faces obtained by stacking unrelated inequalities.
                vectors = [{columns[k][i] for i in boundary} for k in names]
                if min(map(len, vectors)) < 2 or len(vectors[0]) < 3:
                    screened["degenerate"] += 1
                    continue
                if width == 3:
                    xy = {(columns[a[0]][i], columns[b[0]][i]) for i in boundary}
                    x, y = min(xy)
                    u, v = max(xy)
                    if all((p - x) * (v - y) == (q - y) * (u - x) for p, q in xy):
                        screened["degenerate"] += 1
                        continue
                slack = tuple(x - floor for x in values)
                key = key_of(terms, floor)
                complexity = sum(map(abs, coefficients)) + abs(floor)
                # Prefer tight, short relations supported at several sizes.
                score = (
                    len({order[i] for i in boundary}),
                    len(vectors[0]),
                    len(boundary) / (1 + complexity),
                    -sum(slack),
                    -complexity,
                )
                promising.append((score, key, names, boundary, slack))
    # Different algebraic forms cutting out an identical training face do not
    # merit separate attempts. Only one relation per unordered feature set.
    seen_faces, seen_sets, seen_profiles = set(), set(), set()
    accepted = []
    eligible_keys = {rec[1] for rec in promising}
    for score, key, names, boundary, slack in sorted(promising, reverse=True):
        # Avoid the weaker copy of the same linear prediction under W <= P.
        terms, floor = parse(key)
        rename = {"W": "P", "P": "W"}
        if ("W" in names) != ("P" in names):
            metric = "W" if "W" in names else "P"
            if dict(terms)[metric] * (1 if metric == "W" else -1) < 0:
                other = {rename.get(k, k): c for k, c in terms}
                if (
                    key_of([(k, other[k]) for k in DEFINITIONS if k in other], floor)
                    in eligible_keys
                ):
                    screened["dominated"] += 1
                    continue
        if boundary in seen_faces or slack in seen_profiles or names in seen_sets:
            screened["repeated"] += 1
            continue
        seen_faces.add(boundary)
        seen_profiles.add(slack)
        seen_sets.add(names)
        accepted.append(
            (
                key,
                names,
                len(boundary),
                score,
                hashlib.sha256(bytes(boundary)).hexdigest(),
            )
        )
    return tuple(accepted), dict(screened)


def propose(db, seed, limit=6, sid=None):
    """Rank candidates without adapting to outcomes from this session."""
    attempted = set()
    witnesses = {}
    used = Counter()
    for row in db.execute(
        "select session,key,evidence,status from attempts where key like 'bound/%' order by rowid"
    ):
        key = row["key"]
        attempted.add(key)
        names, _ = parse(key)
        used.update(name for name, _ in names)
        if row["session"] != sid and row["status"] == "COUNTEREXAMPLE_FOUND":
            witness = json.loads(row["evidence"])["counterexample"]
            witnesses[witness["graph"]] = witness["features"]
    candidates, filtered = pool()
    ranking = []
    for key, names, tight, score, profile in candidates:
        if key in attempted:
            continue
        terms, floor = parse(key)
        if any(
            l < r for l, r in (evaluate(v, terms, floor) for v in witnesses.values())
        ):
            continue
        models = [k for k in names if k in METRICS]
        rarity = sum(used[k] for k in names if k not in METRICS)
        tie = hashlib.sha256(f"{seed}/{key}".encode()).digest()
        # Favor short or cross-model predictions, while balancing the five
        # measures rather than taking a hundred variants about DNF alone.
        priority = 0 if len(names) == 2 else 1 if len(models) > 1 else 2
        rank = (
            sum(used[k] for k in models) / len(models),
            priority,
            -score[0],
            rarity,
            -score[1],
            -score[2],
            tie,
        )
        ranking.append((rank, key, tight, profile))
    return {
        key: {
            "method": "graph bounds",
            "seed": seed,
            "training_graphs": len(observations("train")),
            "reused_witnesses": len(witnesses),
            "tight_graphs": tight,
            "profile": profile,
            "screened": sum(filtered.values()) + len(candidates),
            "eligible": len(candidates),
            "filtered": filtered,
            "statement": statement(key),
        }
        for _, key, tight, profile in sorted(ranking)[:limit]
    }


def investigate(key, log):
    terms, floor = parse(key)
    log(
        "Adversarial Mathematics",
        "Check unseen connected graphs and replay the strongest violation",
    )
    scored = []
    for code, values in observations("test"):
        lhs, rhs = evaluate(values, terms, floor)
        scored.append((lhs - rhs, code, values))

    def example(row):
        _, code, values = row
        graph = decode(code)
        recomputed = metrics(graph) | structural(graph)
        if recomputed != values:
            raise RuntimeError("graph measurement mismatch")
        lhs, rhs = evaluate(recomputed, terms, floor)
        return {
            "graph": code,
            "n": len(graph),
            "edges": edges_of(graph),
            "features": values,
            "lhs": lhs,
            "rhs": rhs,
        }

    worst = min(scored)
    violations = sum(gap < 0 for gap, *_ in scored)
    train = observations("train")
    if min(l - r for l, r in (evaluate(v, terms, floor) for _, v in train)) != 0:
        raise ValueError("candidate is not tight on the training partition")
    log(
        "Proof Construction",
        "Check equality cases and distinguish observations from a general theorem",
    )
    log("Formal Verification", "No general proof certificate for a mined inequality")
    result = {
        "statement": statement(key),
        "scope": SCOPE,
        "track": "B",
        "definitions": DEFINITIONS,
        "status": "EXPERIMENTALLY_SUPPORTED",
        "tested_graphs": len(scored),
        "violations": violations,
        "tight_examples": sum(gap == 0 for gap, *_ in scored),
        "example": example(min(scored, key=lambda r: abs(r[0]))),
        "reasoning": "Every minimal vertex cover requires its own matching DNF term. Prefix states correspond to distinct residual functions. The experiment checks a finite corpus only.",
        "by_size": {
            str(n): {
                "tested": sum(v["n"] == n for _, _, v in scored),
                "violations": sum(v["n"] == n and gap < 0 for gap, _, v in scored),
            }
            for n in (7, 8, 9)
        },
    }
    if violations:
        result.update(status="COUNTEREXAMPLE_FOUND", counterexample=example(worst))
    return result
