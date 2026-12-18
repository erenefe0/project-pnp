"""Synthesize equations from observations of Boolean expression trees."""

import json
from functools import lru_cache
from itertools import permutations, product
from random import Random

import z3

VARIABLES = "abc"
_NAMES = {v: v for v in VARIABLES}
OPERATORS = {"A": "&&", "O": "||", "X": "^^"}
# Each point specifies a,b,c and the two outputs of an arbitrary unary f.
POINTS = list(product((False, True), repeat=5))
# Reorder inputs a,b,c without permuting the two outputs of f.
_RENAMINGS = [
    tuple(POINTS.index(tuple(p[i] for i in order) + p[3:]) for p in POINTS)
    for order in permutations(range(3))
]


def parse(code):
    """Postfix, with no identifiers or executable syntax supplied by the proposer."""
    if not isinstance(code, str) or not 1 <= len(code) <= 31:
        raise ValueError("invalid term length")
    stack = []
    for token in code:
        if token in VARIABLES:
            stack.append((token,))
        elif token in "NF" and stack:
            stack.append((token, stack.pop()))
        elif token in OPERATORS and len(stack) >= 2:
            right = stack.pop()
            stack.append((token, stack.pop(), right))
        else:
            raise ValueError("invalid operation or arity")
    if len(stack) != 1:
        raise ValueError("incomplete expression")
    return stack[0]


def encode(tree, names):
    token, *args = tree
    if not args:
        return names[token]
    return "".join(sorted(encode(arg, names) for arg in args)) + token


def canonical(left, right):
    trees = parse(left), parse(right)
    variables = sorted(set(left + right).intersection(VARIABLES))
    variants = []
    for order in permutations(VARIABLES[: len(variables)]):
        names = dict(zip(variables, order, strict=True))
        pair = sorted(encode(t, names) for t in trees)
        variants.append("/".join(pair))
    a, b = min(variants).split("/")
    if a == b:
        raise ValueError("reflexive equation")
    return f"synth/{a}/{b}"


def terms(key):
    family, left, right = key.split("/")
    if family != "synth" or canonical(left, right) != key:
        raise ValueError("expected canonical synthesized equation")
    return parse(left), parse(right)


def lean(tree):
    token, *args = tree
    if not args:
        return token
    if token == "F":
        return f"(f {lean(args[0])})"
    if token == "N":
        return f"(!{lean(args[0])})"
    return f"({lean(args[0])} {OPERATORS[token]} {lean(args[1])})"


def theorem(key):
    left, right = terms(key)
    codes = key.split("/", 1)[1]
    variables = [v for v in VARIABLES if v in codes]
    binder = "(f : Bool → Bool) " if "F" in codes else ""
    equation = f"{lean(left)} = {lean(right)}"
    statement = f"{binder}({' '.join(variables)} : Bool) : {equation}"
    steps = ["cases " + v for v in variables]
    if "F" in codes:
        steps.extend(["cases x", "cases y", "rfl"])
        tactic = f"""suffices aux : ∀ x y : Bool, f false = x → f true = y → {equation} by
    exact aux _ _ rfl rfl
  intro x y hx hy
  have hf (z : Bool) : f z = (if z then y else x) := by cases z <;> first | exact hx | exact hy
  simp only [hf]
  all_goals {" <;> ".join(steps)}"""
        return statement, tactic
    return statement, " <;> ".join([*steps, "rfl"])


def evaluate(code, point):
    stack = []
    for op in code:
        if op in VARIABLES:
            stack.append(point[VARIABLES.index(op)])
        elif op == "N":
            stack[-1] = not stack[-1]
        elif op == "F":
            stack[-1] = point[3 + int(stack[-1])]
        else:
            y, x = stack.pop(), stack.pop()
            stack.append({"A": x and y, "O": x or y, "X": x != y}[op])
    return stack[0]


def symbolic(tree, inputs):
    token, *args = tree
    if not args:
        return inputs[VARIABLES.index(token)]
    x = symbolic(args[0], inputs)
    if token == "F":
        return z3.If(x, inputs[4], inputs[3])
    if token == "N":
        return z3.Not(x)
    return {"A": z3.And, "O": z3.Or, "X": z3.Xor}[token](x, symbolic(args[1], inputs))


def investigate_equation(key, log):
    from .proofs import verify

    left, right = terms(key)
    _, a, b = key.split("/")
    log(
        "Adversarial Mathematics",
        "Cross-check every assignment and unary function against Z3",
    )
    inputs = z3.Bools("a b c f0 f1")
    solver = z3.Solver()
    solver.set(timeout=1500)
    solver.add(symbolic(left, inputs) != symbolic(right, inputs))
    answer = solver.check()
    bad = [i for i, p in enumerate(POINTS) if evaluate(a, p) != evaluate(b, p)]
    if answer != z3.unknown and (answer == z3.sat) != bool(bad):
        raise RuntimeError("term evaluator and Z3 disagree")
    result = {
        "track": "C",
        "statement": theorem(key)[0],
        "solver_result": str(answer),
        "scope": "Boolean terms with optional arbitrary unary Boolean function",
        "assignments_checked": len(POINTS),
        "failing_points": bad,
    }
    if bad:
        point = POINTS[bad[0]]
        witness = dict(zip(("a", "b", "c", "f(false)", "f(true)"), point, strict=True))
        witness.update(lhs=evaluate(a, point), rhs=evaluate(b, point))
        return dict(result, status="COUNTEREXAMPLE_FOUND", counterexample=witness)
    log(
        "Proof Construction",
        "Generate a case split for the free variables and function outputs",
    )
    log("Formal Verification", "Check the generated equation and audit its axioms")
    proof = verify(key)
    return dict(result, status=proof["status"], proof=proof)


def depends_on(signature, variable):
    # POINTS is lexicographic. Toggle one input bit, holding all others fixed.
    toggle = 1 << (4 - variable)
    return any(value != signature[i ^ toggle] for i, value in enumerate(signature))


@lru_cache(maxsize=2048)
def _table(code):
    return tuple(evaluate(code, p) for p in POINTS)


@lru_cache(maxsize=2048)
def _signature(code):
    table = _table(code)
    return min(tuple(table[i] for i in order) for order in _RENAMINGS)


def verified_signatures(db):
    """One orbit of truth tables per verified Boolean function."""
    return {
        _signature(row["key"].split("/")[1])
        for row in db.execute(
            "select key from attempts where key like 'synth/%' and status='FORMALLY_VERIFIED'"
        )
    }


@lru_cache(maxsize=2048)
def _shape(tree):
    """Normalize associative nodes, declining duplicate operands and obvious rewrites."""
    op, *args = tree
    if not args:
        return tree
    children = [_shape(child) for child in args]
    if None in children:
        return None
    # Do this for subterms too. An irrelevant input can hide in a constant
    # branch even when it affects the other branch of the expression.
    code = encode(tree, _NAMES)
    table = _table(code)
    if any(v in code and not depends_on(table, i) for i, v in enumerate(VARIABLES)):
        return None
    if "F" in code and not (depends_on(table, 3) or depends_on(table, 4)):
        return None
    if op in OPERATORS:
        operands = []
        for child in children:
            operands.extend(child[1:] if child[0] == op else [child])
        if len(set(operands)) != len(operands):
            return None
        return (op, *sorted(operands))
    if (op == "N" and children[0][0] == "N") or "FFF" in code:
        return None
    return (op, *children)


def is_useful(key, covered=()):
    """A proposal filter only. Both genuine conjectures and false ones may pass."""
    if not isinstance(key, str):
        return False
    try:
        left, right = terms(key)
    except ValueError:
        return False
    _, a, b = key.split("/")
    inputs = set(a) & set(VARIABLES + "F")
    if len(inputs - {"F"}) < 2 or inputs != set(b) & set(VARIABLES + "F"):
        return False
    if _signature(a) in covered or _signature(b) in covered:
        return False
    shapes = _shape(left), _shape(right)
    return None not in shapes and shapes[0] != shapes[1]


def propose(db, seed, limit=6):
    seen = set()
    learned = set()
    prior = {}
    covered = verified_signatures(db)
    for row in db.execute(
        "select key,status,evidence from attempts where key like 'synth/%' order by rowid"
    ):
        seen.add(row["key"])
        if row["status"] == "COUNTEREXAMPLE_FOUND":
            learned.update(json.loads(row["evidence"]).get("failing_points", []))
        if row["status"] == "FORMALLY_VERIFIED":
            for term in row["key"].split("/")[1:]:
                prior[term] = row["key"]
    rng = Random(seed + len(seen))
    reused = rng.sample(sorted(prior), min(4, len(prior)))
    pool = list(VARIABLES) + reused
    sources = {t: set() for t in VARIABLES}
    sources.update({t: {prior[t]} for t in reused if t not in VARIABLES})
    samples = sorted(learned.union(rng.sample(range(len(POINTS)), 20)))
    buckets = {}
    candidates = {}
    scores = {}

    def draw():
        return rng.choice(VARIABLES if rng.random() < 0.35 else pool)

    for _ in range(1500):
        x = draw()
        op = rng.choice("AFFONX")
        if op in "FN":
            if x.endswith("N") and op == "N":
                continue
            code = x + op
            parents = sources[x]
        else:
            y = draw()
            if x == y:
                continue
            code = x + y + op
            parents = sources[x] | sources[y]
        if len(code) > min(31, 10 + len(seen) // 3) or "FFF" in code or code in sources:
            continue
        pool.append(code)
        sources[code] = parents
        signature = tuple(_table(code)[i] for i in samples)
        if len(set(signature)) == 1:
            continue
        group = buckets.setdefault(signature, [])
        for other in group[:4]:
            if (
                code in other
                or other in code
                or code[-1] == other[-1]
                and code[-1] in "FN"
            ):
                continue
            if len(set(other + code).intersection(VARIABLES)) < 2:
                continue
            try:
                key = canonical(code, other)
            except ValueError:
                continue
            if key in seen or key in candidates:
                continue
            _, a, b = key.split("/")
            # Normalizing names may permute sample points. Require agreement
            # in the exact variable order that will later appear in Lean.
            if any(_table(a)[i] != _table(b)[i] for i in samples):
                continue
            if not is_useful(key, covered):
                continue
            covered.update((_signature(a), _signature(b)))
            sig = _table(a)
            support = sum(depends_on(sig, i) for i in range(3))
            cost_difference = abs(
                sum(t.isupper() for t in a) - sum(t.isupper() for t in b)
            )
            scores[key] = (
                support,
                depends_on(sig, 3) or depends_on(sig, 4),
                cost_difference,
                -len(a + b),
            )
            candidates[key] = {
                "method": "observational synthesis",
                "seed": seed + len(seen),
                "sample_indices": samples,
                "learned_indices": sorted(learned),
                "observed_terms": [code, other],
                "operator_count_difference": cost_difference,
                "previous_terms": sorted(sources[code] | sources[other]),
            }
            if len(candidates) >= 5 * limit:
                break
        group.append(code)
        if len(candidates) >= 5 * limit:
            break
    return {
        k: candidates[k] for k in sorted(scores, key=scores.get, reverse=True)[:limit]
    }
