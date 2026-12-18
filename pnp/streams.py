"""Discover language equivalences and synthesize proofs by induction on input words."""

import json
from collections import deque
from dataclasses import dataclass
from itertools import product
from random import Random


@dataclass(frozen=True)
class Machine:
    transitions: tuple[tuple[int, int], ...]
    accepting: tuple[int, ...]

    def accepts(self, word):
        state = 0
        for bit in word:
            state = self.transitions[state][int(bit)]
        return state in self.accepting

    def encode(self):
        edges = "".join(str(q) for row in self.transitions for q in row)
        bits = "".join(
            "1" if q in self.accepting else "0" for q in range(len(self.transitions))
        )
        return edges + "-" + bits

    def lean(self):
        # All state numbers have already been range checked. The last branch
        # defines the transition outside the reachable states as well.
        step = "0"
        for q, (zero, one) in reversed(list(enumerate(self.transitions))):
            step = f"if q == {q} then (if b then {one} else {zero}) else ({step})"
        output = " || ".join(f"(q == {q})" for q in self.accepting)
        return f"fun (xs : List Bool) (s : Nat) => let q := xs.foldl (fun q b => {step}) s; {output}"


def normalize(rows, accepting):
    """Remove unreachable states and number the others in BFS order."""
    order = [0]
    for q in order:
        for target in rows[q]:
            if target not in order:
                order.append(target)
    transitions = tuple(
        (order.index(rows[q][0]), order.index(rows[q][1])) for q in order
    )
    return Machine(transitions, tuple(i for i, q in enumerate(order) if q in accepting))


def decode(code):
    edges, bits = code.split("-")
    size = len(bits)
    if (
        not 2 <= size <= 4
        or set(bits) != {"0", "1"}
        or len(edges) != 2 * size
        or not set(edges) <= set("0123"[:size])
    ):
        raise ValueError("invalid automaton")
    rows = [(int(edges[i]), int(edges[i + 1])) for i in range(0, len(edges), 2)]
    machine = normalize(rows, [i for i, b in enumerate(bits) if b == "1"])
    if machine.encode() != code:
        raise ValueError("unreachable or noncanonical states")
    return machine


def machines(key):
    family, a, b = key.split("/")
    if family != "stream" or a >= b:
        raise ValueError("expected two distinct canonical machines")
    return decode(a), decode(b)


def _varied(words, signature):
    """On mixed words, require more than a constant or the first/last bit."""
    mixed = [
        (word, value)
        for word, value in zip(words, signature, strict=True)
        if "0" in word and "1" in word
    ]
    return all(
        any(
            len({value for word, value in mixed if word[index] == bit}) > 1
            for bit in "01"
        )
        for index in (0, -1)
    )


def propose(db, seed, limit=6):
    history = list(
        db.execute(
            "select key,status,evidence from attempts where key like 'stream/%' order by rowid"
        )
    )
    seen = {row["key"] for row in history}
    samples = {
        "".join(bits) for length in range(4) for bits in product("01", repeat=length)
    }
    for row in history:
        witness = json.loads(row["evidence"]).get("counterexample")
        if witness:
            samples.add(witness["word"])
    words = sorted(samples, key=lambda w: (len(w), w))
    covered = {}
    for row in history:
        if row["status"] == "FORMALLY_VERIFIED":
            previous, _ = machines(row["key"])
            signature = tuple(previous.accepts(w) for w in words)
            covered.setdefault(signature, []).append(previous)
    rng = Random(seed + len(history))
    groups = {}
    proposals = {}
    # Repeated observations of the same language should not dominate a batch.
    for _ in range(2400):
        size = rng.choice((2, 3, 4, 4))
        rows = [(rng.randrange(size), rng.randrange(size)) for _ in range(size)]
        machine = normalize(rows, [q for q in range(size) if rng.randrange(2)])
        if not 0 < len(machine.accepting) < len(machine.transitions):
            continue
        signature = tuple(machine.accepts(w) for w in words)
        if signature in proposals or not _varied(words, signature):
            continue
        # Observations index possible duplicates. Only the reachable product
        # relation establishes that the entire language has been seen before.
        if any(explore(machine, old)[1] is None for old in covered.get(signature, ())):
            continue
        group = groups.setdefault(signature, [])
        if machine in group:
            continue
        for other in group:
            if len(machine.transitions) == len(other.transitions):
                continue
            a, b = sorted((machine.encode(), other.encode()))
            key = f"stream/{a}/{b}"
            if key in seen:
                continue
            proposals.setdefault(
                signature,
                (
                    key,
                    {
                        "method": "stream equivalence",
                        "seed": seed + len(history),
                        "sample_words": words,
                        "observations": signature,
                    },
                ),
            )
            break
        group.append(machine)
        if len(proposals) >= limit:
            break
    return dict(proposals.values())


def explore(left, right):
    """Return the reachable relation or a shortest distinguishing word."""
    words = {(0, 0): ""}
    queue = deque(words)
    while queue:
        p, q = pair = queue.popleft()
        if (p in left.accepting) != (q in right.accepting):
            return list(words), words[pair]
        for bit in (0, 1):
            target = (left.transitions[p][bit], right.transitions[q][bit])
            if target not in words:
                words[target] = words[pair] + str(bit)
                queue.append(target)
    return list(words), None


def statement(left, right):
    return f"(w : List Bool) : ({left.lean()}) w 0 = ({right.lean()}) w 0"


def theorem(key):
    left, right = machines(key)
    pairs, witness = explore(left, right)
    goal = statement(left, right)
    if witness is not None:
        # A direct CLI proof request for a false conjecture must fail.
        raise ValueError(f"machines disagree on word {witness!r}")
    equations = " ∧ ".join(f"l xs {p} = r xs {q}" for p, q in pairs)
    names = [f"h{i}" for i in range(len(pairs))]

    def bundle(items):
        return "⟨" + ", ".join(items) + "⟩"

    def successor(bit):
        return bundle(
            names[pairs.index((left.transitions[p][bit], right.transitions[q][bit]))]
            for p, q in pairs
        )

    proof = f"""let l := {left.lean()}
  let r := {right.lean()}
  have invariant (xs : List Bool) : {equations} := by
    induction xs with
    | nil => exact {bundle(["rfl"] * len(pairs))}
    | cons b xs ih =>
      rcases ih with {bundle(names)}
      cases b
      · exact {successor(0)}
      · exact {successor(1)}
  exact (invariant w).1"""
    return goal, proof


def investigate(key, log):
    from .proofs import verify

    left, right = machines(key)
    log(
        "Adversarial Mathematics",
        "Search the product graph for a shortest distinguishing word",
    )
    pairs, witness = explore(left, right)
    result = {
        "track": "C",
        "statement": statement(left, right),
        "description": f"Do these {len(left.transitions)}- and {len(right.transitions)}-state machines agree on every finite binary word?",
        "scope": "Deterministic binary automata starting at state zero, including the empty word",
        "machines": {"left": vars(left), "right": vars(right)},
    }
    if witness is not None:
        a, b = left.accepts(witness), right.accepts(witness)
        if a == b:
            raise RuntimeError("distinguishing word did not replay")
        return dict(
            result,
            status="COUNTEREXAMPLE_FOUND",
            counterexample={"word": witness, "lhs": a, "rhs": b},
        )
    log(
        "Proof Construction",
        f"Generate a simultaneous inductive invariant for {len(pairs)} reachable pairs",
    )
    log("Formal Verification", "Check the word induction and audit its axioms")
    proof = verify(key)
    return dict(result, status=proof["status"], proof=proof, invariant=pairs)
