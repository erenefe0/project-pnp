"""Structural comparisons of upper bounds using manually reviewed theorem records."""

from functools import lru_cache

import z3

# All formulas have the form m(G) <= offset + rhs, unless specified.
# offset = m(G-S) + i(G[S]) - 1. Using inequalities over independent
# integer atoms is conservative: a satisfiable abstract model need not be a graph.
SOURCES = {
    "SV07": "https://arxiv.org/pdf/math/0505048#page=5",
    "STW1": "https://arxiv.org/pdf/2412.15950#page=3",
    "STW2": "https://arxiv.org/pdf/2412.15950#page=5",
}


def node(op, x, y):
    if op in {"max", "min", "+", "*"} and repr(x) > repr(y):
        x, y = y, x
    if op in {"max", "min"} and x == y:
        return x
    return op, x, y


def value(t, f, symbolic=False):
    if isinstance(t, int):
        return t
    if isinstance(t, str):
        return f[t]
    op, a, b = t
    x, y = value(a, f, symbolic), value(b, f, symbolic)
    if op == "+":
        return x + y
    if op == "-":
        return x - y
    if op == "*":
        return x * y
    if op in ("min", "max"):
        if symbolic:
            return z3.If(x <= y, x, y) if op == "min" else z3.If(x >= y, x, y)
        return min(x, y) if op == "min" else max(x, y)
    raise ValueError(op)


OFFSET = node("+", node("+", "residual", 1), "choices")
RULES = {
    "STW1": ("connected", "threePowGlobalMatching"),
    "SV07": ("leaf", node("+", "deleteClosedLeaf", "deleteClosedSupport")),
    "SV07+STW2": ("leaf", node("+", OFFSET, node("*", "peak", "live"))),
    "refined": (
        "leaf",
        node(
            "+",
            OFFSET,
            node("+", "single", node("*", "peak", node("-", "live", "bad"))),
        ),
    ),
}


class Atoms(dict):
    def __missing__(self, key):
        self[key] = z3.Int(key)
        return self[key]


@lru_cache(maxsize=4096)
def compare(candidate, known, guard=None):
    f = Atoms()
    x, y = value(candidate, f, True), value(known, f, True)
    if z3.is_true(z3.simplify(x == y)):
        return "same_rhs"
    s = z3.Solver()
    s.set(timeout=150)
    if guard:
        s.add(f[guard[0]] <= guard[1])
    s.add(
        f["live"] >= f["bad"],
        f["single"] >= f["bad"],
        f["single"] <= f["bad"] * f["peak"],
        f["choices"] >= f["live"],
    )
    s.add(*[v >= 0 for v in f.values()])

    def impossible(cond):
        s.push()
        s.add(cond)
        result = s.check()
        s.pop()
        return result

    weaker = impossible(x < y)
    stronger = impossible(x > y)
    if weaker == stronger == z3.unsat:
        return "equivalent_on_domain"
    if weaker == z3.unsat:
        return "implied_on_domain"
    if stronger == z3.unsat:
        return "candidate_rhs_no_larger"
    if z3.unknown in (weaker, stronger):
        return "unknown"
    return "unresolved"


def review(rhs, guard, assumptions):
    full = node("+", OFFSET, rhs)
    return {
        key: compare(full, term, guard)
        if required in assumptions
        else "missing_assumption"
        for key, (required, term) in RULES.items()
    }
