"""Bounded-cost variable elimination followed by a complete decision procedure."""

from itertools import product

from pysat.solvers import Solver

from .sat import (
    dpll,
    pigeonhole,
    planted_three,
    random_three,
    tseitin_cycle,
    two_sat,
    validate,
)


def decide(n, clauses, bound):
    clauses = validate(n, clauses)
    rows = {frozenset(c) for c in clauses if not any(-x in c for x in c)}
    eliminated = []
    for pivot in range(1, n + 1):
        pos = [c for c in rows if pivot in c]
        neg = [c for c in rows if -pivot in c]
        if not (pos or neg) or len(pos) * len(neg) > bound:
            continue
        rows.difference_update(pos, neg)
        for a, b in product(pos, neg):
            resolvent = (a - {pivot}) | (b - {-pivot})
            if not any(-lit in resolvent for lit in resolvent):
                rows.add(resolvent)
        eliminated.append(pivot)
    remainder = [tuple(sorted(c)) for c in sorted(rows, key=lambda c: tuple(sorted(c)))]
    solver = two_sat if all(len(c) <= 2 for c in remainder) else dpll
    return solver(n, remainder) is not None, eliminated, solver.__name__


def evaluate(bound):
    cases = [(6, pigeonhole(2)), (5, tseitin_cycle(5)), (0, []), (0, [()])]
    for seed in range(12):
        cases.extend([(5, random_three(5, 24, seed)), (5, planted_three(5, 24, seed))])
    results = []
    for n, rows in cases:
        actual, removed, fallback = decide(n, rows, bound)
        with Solver(name="g3", bootstrap_with=rows) as baseline:
            expected = baseline.solve()
        if actual != expected:
            return {
                "status": "COUNTEREXAMPLE_FOUND",
                "track": "A",
                "statement": f"Bound-{bound} elimination preserves SAT decisions",
                "counterexample": {
                    "n": n,
                    "rows": rows,
                    "actual": actual,
                    "expected": expected,
                },
            }
        results.append(
            {
                "n": n,
                "clauses": len(rows),
                "eliminated": removed,
                "fallback": fallback,
                "sat": actual,
            }
        )
    return {
        "status": "EXPERIMENTALLY_SUPPORTED",
        "track": "A",
        "statement": f"Bound-{bound} single-pass elimination with complete fallback decides CNF satisfiability.",
        "cases": results,
        "algorithm": {
            "problem": "Boolean CNF decision, n variables and m clauses.",
            "method": f"Eliminate a variable when its positive and negative occurrence counts have product at most {bound}. Use SCC on a binary remainder and DPLL otherwise.",
            "correctness": "Each original model satisfies every resolvent. Given a model of all resolvents, competing pivot requirements would falsify one resolvent. Choose a consistent pivot value and extend in reverse elimination order.",
            "termination": "The preprocessing loop visits n pivots. Every DPLL branch assigns a fresh variable.",
            "time": "With bound B, active clauses S ≤ m+nB. Expected hash-table preprocessing time O(n*S*n + n*B*n). A conservative DPLL bound is O(2^n * (n+1)^2 * (S+1)) on canonical clauses. Exponential worst-case upper bound.",
            "space": "O((n+1)^2*(S+1)) literal slots across retained DPLL frames, plus input representation.",
            "baseline": "Glucose 3 on the identical CNFs",
            "adversarial": "Pigeonhole, odd-charge cycle, empty clause, empty formula, random and planted ternary instances.",
            "provenance": "Bounded Davis–Putnam elimination variant. No novelty claim.",
        },
    }
