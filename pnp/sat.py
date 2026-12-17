"""CNF literals are signed, one-based integers. Models are ordered Boolean tuples."""

from itertools import combinations, product
from random import Random

import networkx as nx


def validate(n, clauses):
    # Both the outer sequence and its clauses may be single-pass iterators.
    rows = tuple(tuple(c) for c in clauses)
    if (
        type(n) is not int
        or n < 0
        or any(type(x) is not int or not 1 <= abs(x) <= n for c in rows for x in c)
    ):
        raise ValueError("invalid literal or variable count")
    return rows


def satisfies(clauses, model):
    clauses = validate(len(model), clauses)
    return _satisfies(clauses, model)


def _satisfies(clauses, model):
    return all(any(model[abs(x) - 1] == (x > 0) for x in c) for c in clauses)


def exhaustive(n, clauses):
    clauses = validate(n, clauses)
    return next(
        (m for m in product((False, True), repeat=n) if _satisfies(clauses, m)), None
    )


def dpll(n, clauses):
    clauses = validate(n, clauses)

    def search(rows, assigned):
        while rows:
            if any(not c for c in rows):
                return None
            lit = next((c[0] for c in rows if len(c) == 1), None)
            if lit is None:
                pivot = rows[0][0]
                for choice in (pivot, -pivot):
                    result = search([(choice,), *rows], assigned.copy())
                    if result is not None:
                        return result
                return None
            assigned[abs(lit)] = lit > 0
            rows = [tuple(x for x in c if x != -lit) for c in rows if lit not in c]
        return tuple(assigned.get(i, False) for i in range(1, n + 1))

    return search(list(clauses), {})


def two_sat(n, clauses):
    clauses = validate(n, clauses)
    if any(len(c) > 2 for c in clauses):
        raise ValueError("requires clauses of width at most two")
    graph = nx.DiGraph()
    for i in range(1, n + 1):
        graph.add_nodes_from((i, -i))
    for c in clauses:
        if not c:
            return None
        a, b = c[0], c[-1]
        graph.add_edges_from(((-a, b), (-b, a)))
    dag = nx.condensation(graph)
    order = {node: rank for rank, node in enumerate(nx.topological_sort(dag))}
    component = dag.graph["mapping"]
    if any(component[i] == component[-i] for i in range(1, n + 1)):
        return None
    return tuple(order[component[i]] > order[component[-i]] for i in range(1, n + 1))


def random_three(n, count, seed):
    rng = Random(seed)
    return [
        tuple(i * rng.choice((-1, 1)) for i in rng.sample(range(1, n + 1), 3))
        for _ in range(count)
    ]


def planted_three(n, count, seed):
    rows = random_three(n, count, seed)
    return [c if max(c) > 0 else (-c[0], *c[1:]) for c in rows]


def pigeonhole(holes):
    slots = [tuple(range(i * holes + 1, (i + 1) * holes + 1)) for i in range(holes + 1)]
    return slots + [(-a, -b) for col in zip(*slots) for a, b in combinations(col, 2)]


def tseitin_cycle(n):
    if n < 3:
        raise ValueError("cycle needs three vertices")
    rows = []
    for i in range(n):
        a, b = i + 1, (i + 1) % n + 1
        rows.extend(((a, b), (-a, -b)) if i == 0 else ((-a, b), (a, -b)))
    return rows


def resolution(clauses, limit=1000):
    rows = list(map(frozenset, clauses))
    if limit < 0 or any(type(x) is not int or x == 0 for c in rows for x in c):
        raise ValueError("invalid resolution problem")
    known = set(rows)
    if frozenset() in known:
        return "UNSAT", []
    steps = []
    i = 0
    while i < len(rows):
        for j in range(i):
            for p in sorted(rows[i]):
                if -p not in rows[j]:
                    continue
                c = (rows[i] - {p}) | (rows[j] - {-p})
                if c in known or any(-x in c for x in c):
                    continue
                if len(steps) >= limit:
                    return "UNKNOWN", steps
                steps.append((i, j, p))
                rows.append(c)
                known.add(c)
                if not c:
                    return "UNSAT", steps
        i += 1
    return "UNKNOWN", steps


def verify_resolution(clauses, steps):
    rows = list(map(frozenset, clauses))
    if any(type(x) is not int or x == 0 for c in rows for x in c):
        return False
    for step in steps:
        if (
            not isinstance(step, (tuple, list))
            or len(step) != 3
            or any(type(value) is not int for value in step)
        ):
            return False
        i, j, p = step
        if not (
            0 <= i < len(rows)
            and 0 <= j < len(rows)
            and p
            and p in rows[i]
            and -p in rows[j]
        ):
            return False
        rows.append((rows[i] - {p}) | (rows[j] - {-p}))
    return frozenset() in rows
