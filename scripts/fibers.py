"""Check a proposed decomposition with first-order counterexample queries."""

import z3 as z


def obligations(plan):
    block, kind, ops = plan
    V = z.DeclareSort("Vertex")
    x, y, u, v = z.Consts("x y u v", V)
    B = z.BoolSort()
    E = z.Function("adj", V, V, B)
    S, L, A, T, M = [
        z.Function(name, V, B) for name in ("support", "leaf", "part", "rest", "whole")
    ]
    P = {"support": S, "leaf": L, "other": lambda t: z.Not(z.Or(S(t), L(t)))}[block]
    graph = [
        z.ForAll([x, y], E(x, y) == E(y, x)),
        z.ForAll(x, z.Not(E(x, x))),
        z.ForAll(
            x,
            z.Implies(
                S(x),
                z.Exists(
                    y,
                    z.And(
                        L(y),
                        E(x, y),
                        z.Not(S(y)),
                        z.ForAll(u, z.Implies(E(y, u), u == x)),
                    ),
                ),
            ),
        ),
    ]

    def clear(t, f):
        return z.Not(z.Exists(v, z.And(E(t, v), f(v))))

    def residual(t):
        filters = {
            "neighbors": clear(t, A),
            "nonneighbors": z.Not(clear(t, A)),
            "leaves": z.Not(L(t)),
        }
        return z.And(z.Not(P(t)), *[filters[o] for o in ops])

    whole = z.ForAll(x, M(x) == clear(x, M))
    part = (
        z.ForAll(x, z.Implies(A(x), z.And(P(x), clear(x, A))))
        if kind == "independent"
        else z.ForAll(x, A(x) == z.And(P(x), clear(x, A)))
    )
    rest = z.ForAll(x, T(x) == z.And(residual(x), clear(x, T)))
    project = z.And(
        z.ForAll(x, A(x) == z.And(M(x), P(x))),
        z.ForAll(x, T(x) == z.And(M(x), z.Not(P(x)))),
    )
    merge = z.ForAll(x, M(x) == z.Or(A(x), T(x)))
    results = {}
    for name, given, goal in [
        ("split", [whole, project], z.And(part, rest, merge)),
        ("join", [part, rest, merge], z.And(whole, project)),
    ]:
        solver = z.Solver()
        solver.set(timeout=4000)
        solver.add(*graph, *given, z.Not(goal))
        results[name] = str(solver.check())
    return results
