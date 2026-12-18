import sqlite3
from itertools import combinations, permutations, product

import pytest

from pnp import discovery, streams


@pytest.fixture
def history():
    db = sqlite3.connect(":memory:")
    db.row_factory = sqlite3.Row
    db.execute("create table attempts(key, status, evidence)")
    try:
        yield db
    finally:
        db.close()


@pytest.mark.parametrize(
    "left,right",
    [
        ("abAabAX", "abOabOX"),  # constant false
        ("abAcOcA", "abAcA"),  # left side ignores a and b
        ("abAaFaFXO", "abA"),  # inert function
        ("abAabAA", "abA"),  # idempotent compound
        ("abOaO", "abO"),  # idempotent after flattening
        ("abAaXaX", "abA"),  # repeated XOR
        ("abAaaNXA", "abA"),  # hidden constant
        ("abONN", "abO"),  # double negation
        ("aF", "aFFF"),  # one variable
    ],
)
def test_weak_equations_can_be_replayed_but_are_not_proposed(left, right):
    key = discovery.canonical(left, right)
    assert not discovery.is_useful(key)
    assert discovery.theorem(key)[0]


def test_quality_gate_is_neither_a_parser_bypass_nor_a_proof():
    assert not discovery.is_useful("synth/abA/abX\n#eval true")
    assert discovery.is_useful(discovery.canonical("abA", "abX"))
    assert discovery.is_useful(discovery.canonical("abAcO", "acObcOA"))


def table(code, order=(0, 1, 2)):
    return tuple(
        discovery.evaluate(code, tuple(p[i] for i in order) + p[3:])
        for p in discovery.POINTS
    )


def test_verified_equation_covers_other_presentations_and_renamings(history):
    first = discovery.canonical("aNbO", "abNAN")
    second = discovery.canonical("aNbO", "aNaNbXO")
    x, y = first.split("/")[1], second.split("/")[1]
    assert table(x) != table(y)
    assert table(x) == table(y, (1, 0, 2))
    history.execute("insert into attempts values(?, 'PROOF_CANDIDATE', '{}')", (first,))
    assert discovery.is_useful(second, discovery.verified_signatures(history))
    history.execute("update attempts set status='FORMALLY_VERIFIED'")
    assert not discovery.is_useful(second, discovery.verified_signatures(history))


def test_generated_functions_are_distinct_even_after_permutation(history):
    first = discovery.canonical("abAcO", "acObcOA")
    history.execute(
        "insert into attempts values(?, 'FORMALLY_VERIFIED', '{}')", (first,)
    )
    batch = discovery.propose(history, seed=37)
    assert batch
    covered = set()
    for key in (first, *batch):
        assert discovery.is_useful(key)
        orbit = {
            table(code, order)
            for code in key.split("/")[1:]
            for order in permutations(range(3))
        }
        assert covered.isdisjoint(orbit)
        covered.update(orbit)


def test_no_weak_fallback_when_the_filter_declines_every_candidate(
    history, monkeypatch
):
    monkeypatch.setattr(discovery, "is_useful", lambda key, covered: False)
    assert discovery.propose(history, seed=37) == {}


def test_different_automata_for_a_verified_language_are_filtered(history):
    old = "stream/0110-10/012010-100"
    previous, other = streams.machines(old)
    assert streams.explore(previous, other)[1] is None
    history.execute("insert into attempts values(?, 'PROOF_CANDIDATE', '{}')", (old,))
    before = streams.propose(history, seed=8)
    assert any(
        key != old and streams.explore(previous, streams.machines(key)[0])[1] is None
        for key in before
    )
    history.execute("update attempts set status='FORMALLY_VERIFIED'")
    after = streams.propose(history, seed=8)
    assert after
    for key in after:
        for machine in streams.machines(key):
            assert streams.explore(previous, machine)[1] is not None
    for first, second in combinations(after, 2):
        for a, b in product(streams.machines(first), streams.machines(second)):
            assert streams.explore(a, b)[1] is not None


def test_proposals_require_more_than_a_single_bit_or_a_short_exception(history):
    proposals = streams.propose(history, seed=37)
    assert proposals
    words = ("01", "10", "001", "010", "011", "100", "101", "110")
    for key in proposals:
        for machine in streams.machines(key):
            for index in (0, -1):
                assert any(
                    a[index] == b[index] and machine.accepts(a) != machine.accepts(b)
                    for a, b in combinations(words, 2)
                )
