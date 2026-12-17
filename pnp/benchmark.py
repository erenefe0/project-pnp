import time
import tracemalloc

from pysat.solvers import Solver

from .sat import (
    dpll,
    exhaustive,
    pigeonhole,
    planted_three,
    random_three,
    satisfies,
    tseitin_cycle,
    two_sat,
)


def glucose(n, rows):
    with Solver(name="g3", bootstrap_with=rows) as solver:
        if not solver.solve():
            return None
        literals = set(solver.get_model() or ())
        return tuple(i in literals for i in range(1, n + 1))


def run(seed=1729):
    records = []
    for n in (4, 6, 8):
        cases = {
            "random": random_three(n, 4 * n, seed + n),
            "planted": planted_three(n, 4 * n, seed + n),
            "tseitin": tseitin_cycle(n),
            "pigeonhole": pigeonhole(2),
        }
        for family, rows in cases.items():
            size = max(abs(x) for c in rows for x in c)
            with Solver(name="g3", bootstrap_with=rows) as oracle:
                expected = oracle.solve()
            methods = [exhaustive, dpll, glucose]
            if all(len(c) <= 2 for c in rows):
                methods.append(two_sat)
            for method in methods:
                tracemalloc.start()
                try:
                    start = time.perf_counter_ns()
                    model = method(size, rows)
                    elapsed = time.perf_counter_ns() - start
                    peak = tracemalloc.get_traced_memory()[1]
                finally:
                    tracemalloc.stop()
                if (
                    (model is not None) != expected
                    or model is not None
                    and not satisfies(rows, model)
                ):
                    raise RuntimeError(
                        f"differential failure: {family}/{method.__name__}"
                    )
                records.append(
                    {
                        "family": family,
                        "n": size,
                        "clauses": len(rows),
                        "solver": method.__name__,
                        "ns": elapsed,
                        "python_peak_bytes": peak,
                        "sat": expected,
                        "seed": seed,
                    }
                )
    return records
