import json
from itertools import product

import pytest

from pnp import engine, proofs, store, streams
from pnp.agents import investigate


@pytest.fixture
def stream_db(tmp_path, monkeypatch):
    monkeypatch.setattr(store, "ROOT", tmp_path)
    store.init()
    with store.database() as db:
        yield db


def replay(code, word):
    """Read the serialized transitions directly, independently of Machine.accepts."""
    edges, accepting = code.split("-")
    state = 0
    for bit in word:
        state = int(edges[2 * state + int(bit)])
    return accepting[state] == "1"


def test_seeded_stream_hypotheses_match_recorded_observations(stream_db):
    batch = streams.propose(stream_db, seed=37)
    assert batch and batch == streams.propose(stream_db, seed=37)
    assert batch.keys() != streams.propose(stream_db, seed=38).keys()
    for key, evidence in batch.items():
        _, left, right = key.split("/")
        samples = evidence["sample_words"]
        assert "" in samples
        assert [m.encode() for m in streams.machines(key)] == [left, right]
        for code in (left, right):
            assert [replay(code, word) for word in samples] == list(
                evidence["observations"]
            )


@pytest.mark.parametrize(
    "key",
    [
        "stream/0101-01/0101-10",  # distinguishable on the empty word
        "stream/122022-011/12302321-0111",  # agrees on lengths zero through three
    ],
)
def test_shortest_witness_and_strict_lean_gate(key):
    result = investigate(key)
    assert result["status"] == "COUNTEREXAMPLE_FOUND"
    assert "proof" not in result
    witness = result["counterexample"]
    word = witness["word"]
    _, left, right = key.split("/")
    assert replay(left, word) == witness["lhs"] != witness["rhs"] == replay(right, word)
    for length in range(len(word)):
        for shorter in product("01", repeat=length):
            assert replay(left, shorter) == replay(right, shorter)
    with pytest.raises(ValueError):
        proofs.proof_input(key)


def test_feedback_adds_distinguishing_word_to_future_samples(stream_db):
    key = "stream/122022-011/12302321-0111"
    failure = investigate(key)
    word = failure["counterexample"]["word"]
    assert len(word) > 3
    session = engine.create(engine.options(mode="stream"))
    stream_db.execute(
        "insert into attempts(id,session,key,status,evidence) values(?,?,?,?,?)",
        (store.uid(), session, key, failure["status"], json.dumps(failure)),
    )
    proposals = streams.propose(stream_db, seed=9)
    assert proposals and key not in proposals
    for candidate, evidence in proposals.items():
        assert word in evidence["sample_words"]
        _, left, right = candidate.split("/")
        assert replay(left, word) == replay(right, word)


def equivalent_pair(db):
    for key in streams.propose(db, seed=37):
        left, right = streams.machines(key)
        pairs, witness = streams.explore(left, right)
        if witness is None:
            return key, left, right, pairs
    pytest.fail("the seeded batch did not yield an equivalent pair")


def test_inductive_relation_is_exactly_the_reachable_pairs(stream_db):
    _, left, right, pairs = equivalent_pair(stream_db)
    reachable = {(0, 0)}
    while True:
        successors = {
            (left.transitions[p][bit], right.transitions[q][bit])
            for p, q in reachable
            for bit in (0, 1)
        }
        if successors <= reachable:
            break
        reachable.update(successors)
    assert pairs[0] == (0, 0)
    assert len(pairs) == len(reachable) and set(pairs) == reachable
    assert all((p in left.accepting) == (q in right.accepting) for p, q in pairs)


@pytest.mark.skipif(not proofs.lean_binary(), reason="Lean unavailable")
def test_lean_checks_generated_machines_for_every_word(stream_db):
    key, left, right, pairs = equivalent_pair(stream_db)
    result = investigate(key)
    assert result["invariant"] == pairs
    assert result["status"] == "FORMALLY_VERIFIED"
    proof = result["proof"]
    assert proof["statement"] == result["statement"] == streams.statement(left, right)
    assert "(w : List Bool)" in proof["statement"]
    assert proof["source"] == proofs.proof_input(key)["source"]
    assert proof["diagnostic"] == "'pnpChecked' does not depend on any axioms"


@pytest.mark.parametrize(
    "key",
    [
        "stream/0101-01/0101-01",  # identical
        "stream/0101-10/0101-01",  # reversed
        "stream/0000-01/0101-01",  # unreachable
        "stream/0101-01/210001-001",  # noncanonical BFS numbering
        "stream/0101-01/2101-10",  # out of range
        "stream/0101-01/101-10",  # missing transition
        "stream/0101-01/1111-11",  # trivial language
        "stream/0101-01/1111-01\n#eval true",
    ],
)
def test_reject_malformed_or_noncanonical_machines(key):
    with pytest.raises(ValueError):
        streams.machines(key)
    with pytest.raises(ValueError):
        proofs.proof_input(key)
