"""Follow up the frozen graph study without changing its original outcomes."""

import csv
import json
from pathlib import Path
from random import Random

import networkx as nx
import z3

from pnp import bounds
from pnp import graph_data as gd


def rules(x):
    thin, cover = z3.Ints("thin_layers cover_number")
    return {
        "order": x["n"] >= 4,
        "connected": x["m"] >= x["n"] - 1,
        "degree": x["high"] <= x["n"] - 1,
        "twins": x["open"] <= x["high"],
        "middle": x["P"] >= x["W"],
        "nonconstant": x["W"] >= 2,
        "thin_layers_bound": thin <= x["open"],
        "layer_sum": x["B"] >= 3 * x["n"] - thin,
        "levels": x["B"] >= 2 * x["n"] + x["P"] - 1,
        "path": x["D"] >= x["diam"],
        "clique": x["D"] >= x["closed"],
        "leaves": x["D"] >= x["support"] + 1,
        "clique_leaves": z3.Implies(
            x["closed"] >= 2, x["D"] >= x["closed"] + x["support"]
        ),
        "cover_encoding": x["L"] <= cover,
        "nonleaf_cover": cover <= x["n"] - x["leaf"],
        "hub_cover": cover <= x["m"] - x["high"] + 1,
        "triangle_clique": z3.Implies(x["closed"] >= 4, x["tri"] >= x["closed"]),
        "trivial": z3.And(x["D"] >= 2, x["closed"] >= 1, x["tri"] >= 0),
    }


def derive(key):
    terms, floor = bounds.parse(key)
    x = {k: z3.Int("feature_" + k) for k in gd.DEFINITIONS}
    solver = z3.Solver()
    solver.set(timeout=2000)
    for label, lemma in rules(x).items():
        solver.assert_and_track(lemma, label)
    solver.add(sum(c * x[k] for k, c in terms) < floor)
    check = solver.check()
    return str(check), sorted(
        map(str, solver.unsat_core())
    ) if check == z3.unsat else []


def challenges(count):
    rng = Random(19731)
    seen = {code for code, _ in gd.observations("test")}
    for i in range(count):
        n = 8 + i % 2
        g = nx.from_prufer_sequence([rng.randrange(n) for _ in range(n - 2)])
        missing = sorted(nx.non_edges(g))
        g.add_edges_from(rng.sample(missing, rng.randrange(len(missing))))
        code = gd.graph_id(g)
        if code not in seen:
            seen.add(code)
            yield code, gd.metrics(g) | gd.structural(g)


def main():
    root = Path("research/bounds")
    with (root / "results.tsv").open(encoding="utf8") as stream:
        rows = [
            r
            for r in csv.DictReader(stream, delimiter="\t")
            if r["experimental_status"] == "EXPERIMENTALLY_SUPPORTED"
        ]
    tests = list(challenges(1200))
    results = []
    for row in rows:
        key = row["key"]
        terms, floor = bounds.parse(key)
        check, dependencies = derive(key)
        outcome = "OPEN"
        evidence = {}
        for code, features in tests:
            a, b = bounds.evaluate(features, terms, floor)
            if a < b:
                if check == "unsat":
                    raise ValueError("contradictory lemma basis")
                outcome = "COUNTEREXAMPLE_FOUND"
                evidence = {"graph": code, "lhs": a, "rhs": b, "features": features}
                break
        else:
            if check == "unsat":
                outcome = "PROOF_CANDIDATE"
                if dependencies == ["path"]:
                    outcome = "KNOWN_COROLLARY"
                if dependencies == ["leaves"]:
                    outcome = "PREVIOUS_LEAN_RESULT"
            elif (
                not any(k == "D" for k, _ in terms)
                and sum(c for k, c in terms if k in {"P", "W", "B"}) < 0
                and all(c < 0 for k, c in terms if k in {"P", "W", "B"})
            ):
                outcome = "EXPANDER_REFUTATION"
        results.append(
            dict(
                index=int(row["index"]),
                key=key,
                bound=row["bound"],
                outcome=outcome,
                z3=str(check),
                dependencies=dependencies,
                **evidence,
            )
        )
        print(row["index"], outcome, dependencies)
    (root / "followup.json").write_text(
        json.dumps({"samples": len(tests), "results": results}, indent=2) + "\n",
        encoding="utf8",
    )


if __name__ == "__main__":
    main()
