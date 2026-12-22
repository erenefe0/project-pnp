import json

import networkx as nx

from pnp.repairs import OUT, ROOT, features, passes, stress, value
from pnp.structure import compare, node, review
from scripts.equality import sample


def test_structural():
    assert compare(("+", "bad", "single"), ("+", "single", "bad")) == "same_rhs"
    assert compare(node("+", "peak", 1), "peak") == "implied_on_domain"
    assert compare("pairs", 1, ("pairs", 1)) == "candidate_rhs_no_larger"
    assert review("peak", None, ("connected",))["SV07"] == "missing_assumption"


def test_recount_and_parent():
    previous = {
        a["id"]: a for a in json.loads((ROOT / "run100.json").read_text())["attempts"]
    }
    attempts = json.loads(OUT.read_text())["attempts"]
    assert (
        len({a["id"] for a in attempts}) == len({a["parent"] for a in attempts}) == 100
    )
    for a in attempts:
        parent = previous[a["parent"]]
        gap, f = features(nx.Graph(parent["witness"]["edges"]))
        assert not passes(a["guard_le"], f) or gap <= value(a["gap_le"], f)
        w = a["witness"]
        g = nx.Graph(w["edges"])
        gap, f = features(g)
        assert passes(a["guard_le"], f)
        assert sample(0, g)[-1] == gap == w["gap"] > w["rhs"] == value(a["gap_le"], f)


def test_stress():
    for k, g in enumerate(stress(), 1):
        gap, f = features(g)
        assert gap == k and f["pairs"] == 0 and f["clique"] * f["disjoint"] == 3
