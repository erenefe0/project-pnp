"""Research roles for generated Boolean expressions and baseline experiments."""

import json
import urllib.request
from itertools import product

import z3

from .circuits import circuit_attempt
from .proofs import construct, gate, verify
from .sat import exhaustive, pigeonhole, resolution, satisfies, verify_resolution


def catalogue():
    gates = [f"{family}/{i}" for i in range(16) for family in ("comm", "assoc")]
    circuits = [f"nand/{mask}/{budget}" for budget in range(1, 5) for mask in range(16)]
    priority = ["comm/6", "assoc/2", "width/0", "truncate/3", "nand/6/3", "nand/6/4"]
    return list(
        dict.fromkeys(
            [
                *priority,
                *(f"eliminate/{b}" for b in (0, 1, 2, 4, 8)),
                *gates,
                *circuits,
                *(f"width/{i}" for i in range(1, 5)),
            ]
        )
    )


def barriers(text):
    terms = {
        "Baker–Gill–Solovay": ("oracle", "relativiz"),
        "Razborov–Rudich": ("largeness", "natural proof", "constructive property"),
        "Aaronson–Wigderson": ("algebriz", "low-degree extension"),
    }
    return [
        name
        for name, words in terms.items()
        if any(word in text.lower() for word in words)
    ]


def prioritize(keys, failures):
    # Rotate away from families that recently produced counterexamples.
    return sorted(keys, key=lambda k: failures.count(k.split("/")[0]))


def rank_local(keys, model, cpu=False, timeout=30):
    if ":cloud" in model or "cloud" in model.lower():
        raise ValueError("local models only")
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}), NoRedirect())
    metadata = urllib.request.Request(
        "http://127.0.0.1:11434/api/show",
        json.dumps({"model": model}).encode(),
        {"Content-Type": "application/json"},
    )
    with opener.open(metadata, timeout=min(timeout, 5)) as response:
        info = json.load(response)
    if (
        info.get("remote_model")
        or info.get("remote_host")
        or not info.get("details", {}).get("quantization_level")
    ):
        raise ValueError("select installed local quantized weights")
    choices = keys[:12]
    synthesize = choices[0].startswith("synth/")
    if synthesize:
        prompt = (
            "Invent a Boolean identity. Return left and right as different postfix strings. "
            "a b c are variables, N means NOT, F applies an arbitrary unary Boolean function, "
            "A O X are binary AND OR XOR. No spaces. Use at least two variables. "
            "For example abXcA means (a XOR b) AND c. Try moving NOT across operations. "
            "Examples of terms for inspiration: "
            + json.dumps([k.split("/")[1] for k in choices])
        )
        properties = {
            # Each segment adds one operand and consumes it with a binary operator.
            name: {
                "type": "string",
                "pattern": "^[abc][NF]?[abc][NF]?[AOX][NF]?([abc][NF]?[AOX][NF]?){0,3}$",
            }
            for name in ("left", "right")
        }
    else:
        prompt = (
            "Choose a research direction. Return its key in a JSON object. Choices: "
            + json.dumps(choices)
        )
        properties = {"key": {"type": "string", "enum": choices}}
    data = json.dumps(
        {
            "model": model,
            "prompt": prompt,
            "format": {
                "type": "object",
                "properties": properties,
                "required": list(properties),
                "additionalProperties": False,
            },
            "stream": False,
            "keep_alive": 0,
            "options": {
                "temperature": 0,
                "seed": 1729,
                "num_predict": 96 if synthesize else 32,
                "num_ctx": 512,
                **({"num_gpu": 0} if cpu else {}),
            },
        }
    ).encode()
    req = urllib.request.Request(
        "http://127.0.0.1:11434/api/generate",
        data,
        {"Content-Type": "application/json"},
    )
    with opener.open(req, timeout=timeout) as result:
        response = json.loads(result.read(8192))
    try:
        proposal = json.loads(response["response"])
        if synthesize:
            from .discovery import canonical

            proposed = canonical(proposal["left"], proposal["right"])
            if len(set(proposed.split("/", 1)[1]).intersection("abc")) < 2:
                proposed = None
        else:
            proposed = proposal["key"]
    except (KeyError, TypeError, ValueError):
        proposed = None
    accepted = proposed is not None if synthesize else proposed in choices
    return {
        "key": proposed if accepted else choices[0],
        "accepted": accepted,
        "model": model,
        "quantization": info["details"]["quantization_level"],
        "tokens": response.get("eval_count"),
        "ollama_duration_ns": response.get("total_duration"),
        "cpu_requested": cpu,
    }


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args):
        return None


def investigate(key, log=lambda agent, task: None):
    if key.startswith("bound/"):
        from .bounds import investigate as investigate_bound

        return investigate_bound(key, log)
    if key.startswith("stream/"):
        from .streams import investigate as investigate_stream

        return investigate_stream(key, log)
    if key.startswith("synth/"):
        from .discovery import investigate_equation

        return investigate_equation(key, log)
    if key.startswith("eliminate/"):
        from .elimination import evaluate

        log("Algorithm Discovery", "Construct a bounded variable-elimination algorithm")
        log(
            "Adversarial Mathematics",
            "Compare candidate decisions against Glucose on structured and seeded CNFs",
        )
        return evaluate(int(key.split("/")[1]))
    if key.startswith("nand/"):
        log(
            "Algorithm Discovery",
            "Enumerate NAND programs and replay any circuit witness",
        )
        _, mask, budget = key.split("/")
        return circuit_attempt(int(mask), int(budget))
    if key.startswith("distribute/"):
        _, left, right = key.split("/")
        g, h = int(left), int(right)
        statement, _ = construct(key)
        log(
            "Adversarial Mathematics",
            "Exhaustively search assignments for a distributivity failure",
        )
        result = {
            "statement": statement,
            "track": "C",
            "domain": "Boolean values",
            "g": g,
            "h": h,
        }
        for a, b, c in product((False, True), repeat=3):
            lhs = gate(g, a, gate(h, b, c))
            rhs = gate(h, gate(g, a, b), gate(g, a, c))
            if lhs != rhs:
                return dict(
                    result,
                    status="COUNTEREXAMPLE_FOUND",
                    counterexample={"a": a, "b": b, "c": c, "lhs": lhs, "rhs": rhs},
                )
        log(
            "Proof Construction",
            "Translate composed gates into a closed Lean statement",
        )
        log("Formal Verification", "Compile exhaustive case proof and inspect axioms")
        proof = verify(key)
        return dict(result, status=proof["status"], proof=proof)
    family, raw = key.split("/")
    n = int(raw)
    if family == "truncate":
        log(
            "Algorithm Discovery",
            "Compare the truncation reduction with exhaustive SAT",
        )
        rows = [(1, 2, 3), (-1,), (-2,)]
        reduced = [c[:2] for c in rows]
        model = exhaustive(3, rows)
        if not (
            model is not None
            and satisfies(rows, model)
            and exhaustive(3, reduced) is None
        ):
            raise RuntimeError("truncation witness failed independent replay")
        return {
            "statement": "Dropping the third literal of every ternary clause preserves satisfiability.",
            "track": "A",
            "status": "COUNTEREXAMPLE_FOUND",
            "counterexample": {"original": rows, "reduced": reduced, "model": model},
            "algorithm": {
                "problem": "Decide 3-CNF satisfiability",
                "method": "Truncate then run SCC 2-SAT",
                "correctness": "Reduced SAT implies original SAT. Converse refuted.",
                "termination": "One truncation pass followed by finite SCC traversal.",
                "time": "O(n+m) for width at most three",
                "space": "O(n+m)",
                "baseline": "Exhaustive search on both formulas",
            },
        }
    if family == "width":
        log(
            "Adversarial Mathematics",
            "Replay bounded resolution on the pigeonhole instance",
        )
        rows = pigeonhole(2)
        state, steps = resolution(rows, n)
        if state == "UNSAT" and not verify_resolution(rows, steps):
            raise RuntimeError("certificate mismatch")
        # This concerns one specified search order and step budget only.
        state_status = (
            "EXPERIMENTALLY_SUPPORTED" if state == "UNSAT" else "COUNTEREXAMPLE_FOUND"
        )
        result = {
            "statement": f"The baseline resolution procedure derives contradiction for PHP(3,2) within {n} generated resolvents.",
            "track": "B",
            "status": state_status,
            "solver_result": state,
            "steps": steps,
            "budget": n,
        }
        if state == "UNKNOWN":
            result["counterexample"] = {
                "clauses": rows,
                "trace": steps,
                "scope": "Budget exhausted by this procedure. Shorter proofs may exist.",
            }
        return result
    statement, _ = construct(key)
    log(
        "Adversarial Mathematics",
        "Compare Z3 disequality search with a truth-table witness",
    )
    a, b, c = z3.Bools("a b c")

    def g(x, y):
        return z3.Or(
            *[
                z3.And(x == i, y == j)
                for i, j in product((False, True), repeat=2)
                if gate(n, i, j)
            ]
        )

    pairs = (g(a, b), g(b, a)) if family == "comm" else (g(g(a, b), c), g(a, g(b, c)))
    solver = z3.Solver()
    solver.set(timeout=1000)
    solver.add(pairs[0] != pairs[1])
    answer = solver.check()
    witness = None
    for x, y, z in product((False, True), repeat=3):
        lhs, rhs = (
            (gate(n, x, y), gate(n, y, x))
            if family == "comm"
            else (gate(n, gate(n, x, y), z), gate(n, x, gate(n, y, z)))
        )
        if lhs != rhs:
            witness = {"a": x, "b": y, "c": z, "lhs": lhs, "rhs": rhs}
            break
    if answer != z3.unknown and (answer == z3.sat) != (witness is not None):
        raise RuntimeError("independent adversarial checks disagree")
    from sympy import symbols
    from sympy.logic.boolalg import ANFform

    anf = ANFform(
        symbols("x y"),
        [int(gate(n, i, j)) for i, j in product((False, True), repeat=2)],
    )
    result = {
        "statement": statement,
        "track": "C",
        "solver_result": str(answer),
        "counterexample": witness,
        "algebraic_normal_form": str(anf),
    }
    if witness:
        return dict(result, status="COUNTEREXAMPLE_FOUND")
    log("Proof Construction", "Generate an exact Lean theorem and Boolean case split")
    log("Formal Verification", "Compile theorem and inspect its axiom report")
    proof = verify(key)
    return dict(result, status=proof["status"], proof=proof)
