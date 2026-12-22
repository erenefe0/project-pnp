import networkx as nx

from scripts.equality import experiment, sample
from scripts.fibers import obligations


def test_holdout():
    r = experiment()
    assert r["training"] == 141 and r["holdout"] == 853
    assert r["counts"]["with_support"]["equal"] == 226
    assert r["counts"]["7"]["strict"] == 170
    assert r["z3_negated_obligations"] == {"split": "unsat", "join": "unsat"}


def test_bad_decomposition():
    assert "sat" in obligations(("support", "independent", ())).values()


def test_boundaries():
    for n in range(3, 11):
        assert (sample(n, nx.path_graph(n))[-1] == 0) == (n <= 6)
        assert sample(n, nx.cycle_graph(n))[-1] == 0
