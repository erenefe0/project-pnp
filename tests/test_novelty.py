import json
import re

import networkx as nx

from pnp.novelty import ROOT, features, rank, rhs
from scripts.equality import sample


def test_literature_missing():
    assert rank(("bad", "+", "pairs"), {})["review"] == "INSUFFICIENT_COVERAGE"


def test_witnesses():
    attempts = json.loads((ROOT / "run100.json").read_text())["attempts"]
    assert (
        len({a["id"] for a in attempts}) == len({a["claim"] for a in attempts}) == 100
    )
    examples = {}
    for a in attempts:
        w = a["witness"]
        key = json.dumps(w["edges"])
        if key not in examples:
            g = nx.Graph(w["edges"])
            assert nx.is_connected(g) and min(dict(g.degree).values()) == 1
            gap, f = features(g)
            assert sample(0, g)[-1] == gap
            examples[key] = (gap, f)
        gap, f = examples[key]
        op, x, y = re.fullmatch(r"gap <= (.+)\((\w+),(\w+)\)", a["claim"]).groups()
        assert gap == w["gap"] > w["rhs"] == rhs((x, op, y), f)
    assert len(examples) == 7
