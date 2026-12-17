"""Exact straight-line NAND synthesis over two inputs, without free constants."""

from itertools import combinations_with_replacement


def nand_frontier(budget):
    """One representative program per set of available four-bit truth tables."""
    frontier = {(0b1010, 0b1100): ()}  # The two free input wires
    reached = {12: (), 10: ()}
    counts = []
    for _ in range(budget):
        following = {}
        for signals, program in frontier.items():
            for x, y in combinations_with_replacement(signals, 2):
                output = 15 ^ (x & y)
                if output in signals:
                    continue
                available = tuple(sorted((*signals, output)))
                witness = (*program, (x, y, output))
                following.setdefault(available, witness)
                reached.setdefault(output, witness)
        counts.append(len(following))
        frontier = following
    return reached, counts


def circuit_attempt(mask, budget):
    reached, counts = nand_frontier(budget)
    witness = reached.get(mask)
    statement = f"No circuit of at most {budget} two-input NAND gates computes table {mask} from a,b without free constants."
    result = {
        "statement": statement,
        "track": "B",
        "status": "EXPERIMENTALLY_SUPPORTED",
        "frontier_sizes": counts,
        "scope": "Two-input single-output NAND DAGs; fan-out and repeated gate inputs allowed.",
        "reasoning": "Topologically order gates. Enumerate each new signal from each unordered pair already available. A repeated signal can reuse its earlier wire. Equal signal sets have identical one-gate extensions.",
    }
    if witness is not None:
        signals = {12, 10}
        for x, y, out in witness:
            if x not in signals or y not in signals or out != (15 ^ (x & y)):
                raise RuntimeError("invalid circuit certificate")
            signals.add(out)
        if mask not in signals or len(witness) > budget:
            raise RuntimeError("circuit does not establish counterexample")
        result.update(
            status="COUNTEREXAMPLE_FOUND",
            counterexample={"gates": witness, "output": mask},
        )
    return result
