from itertools import combinations_with_replacement, product

import pytest
from pysat.solvers import Solver

from pnp import sat
from pnp.agents import barriers, investigate
from pnp.proofs import construct, verify


def oracle(n, rows, methods):
    with Solver(name="g3", bootstrap_with=rows) as s:
        expected = s.solve()
    for method in methods:
        model = method(n, rows)
        assert (model is not None) == expected
        if model is not None:
            assert len(model) == n and sat.satisfies(rows, model)


def test_all_small_two_sat():
    clauses = [
        (),
        (1,),
        (-1,),
        (2,),
        (-2,),
        *product((1, -1), (2, -2)),
        (1, -1),
        (2, 2),
    ]
    for count in range(4):
        for rows in combinations_with_replacement(clauses, count):
            oracle(2, rows, [sat.two_sat, sat.dpll, sat.exhaustive])


def test_seeded_differential():
    for seed in range(50):
        for generator in (sat.random_three, sat.planted_three):
            rows = generator(6, 25, seed)
            oracle(6, rows, [sat.exhaustive, sat.dpll])
            if generator == sat.planted_three:
                assert sat.satisfies(rows, [True] * 6)


@pytest.mark.parametrize("rows", [sat.pigeonhole(2), sat.tseitin_cycle(4), [()]])
def test_resolution(rows):
    result, steps = sat.resolution(rows)
    assert result == "UNSAT" and sat.verify_resolution(rows, steps)
    assert sat.dpll(max((abs(x) for c in rows for x in c), default=0), rows) is None


def test_resolution_limits():
    assert sat.resolution([(1,), (-1,)], 0) == ("UNKNOWN", [])
    assert sat.resolution([(1,)])[0] == "UNKNOWN"
    assert not sat.verify_resolution([(1,), (-1,)], [(0, 1, -1)])
    assert not sat.verify_resolution([(1,), (-1,)], [(-1, 1, 1)])


def test_domain():
    with pytest.raises(ValueError):
        sat.two_sat(3, [(1, 2, 3)])
    with pytest.raises(ValueError):
        sat.dpll(2, [(0,)])
    with pytest.raises(ValueError):
        construct("comm/1; run_tac")
    assert investigate("assoc/2")["counterexample"]
    assert investigate("truncate/3")["status"] == "COUNTEREXAMPLE_FOUND"
    assert barriers("oracle and low-degree extension") == [
        "Baker–Gill–Solovay",
        "Aaronson–Wigderson",
    ]


def test_catalogue_fail_closed(monkeypatch, tmp_path):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr("pnp.proofs.shutil.which", lambda _: None)
    assert verify("double_neg")["status"] == "PROOF_CANDIDATE"
