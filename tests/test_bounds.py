import json

import pytest

from pnp import bounds, engine, proofs
from pnp.agents import investigate
from pnp.graph_data import METRICS, observations
from pnp.store import database, init, uid


def test_structural_filter_and_distinct_boundaries():
    features = set()
    boundaries = set()
    pool, counts = bounds.pool()
    assert len(pool) >= 100 and counts["dominated"] and counts["repeated"]
    training = observations("train")
    for key, names, tight, _, profile in pool:
        terms, floor = bounds.parse(key)
        assert bounds.key_of(terms, floor) == key
        assert names[0] in METRICS
        assert names not in features
        features.add(names)
        face = tuple(
            i
            for i, (_, row) in enumerate(training)
            if sum(row[k] * c for k, c in terms) == floor
        )
        assert face not in boundaries and len(face) == tight >= 4
        assert len({training[i][1]["n"] for i in face}) >= 2
        assert len(profile) == 64
        boundaries.add(face)
        assert all(sum(row[k] * c for k, c in terms) >= floor for _, row in training)
        assert names not in (("W", "P"), ("B", "P", "n"))
        assert dict(terms).get("D", 0) >= 0


@pytest.mark.parametrize(
    "bad",
    [
        "bound/1D,-2D/2",
        "bound/1n,-1D/1",
        "bound/1D,-1xyz/0",
        "bound/2D,-2cut/2",
        "bound/1W,-1n/00",
        "bound/1D,-1n/-0",
        "bound/1D,-1n/1\n#eval true",
        "bound/1D/0",
    ],
)
def test_invalid_bounds_fail_closed(bad):
    with pytest.raises(ValueError):
        bounds.parse(bad)


def test_witness_and_unproved_generalization():
    result = investigate("bound/-1P,1L/-2")
    assert result["status"] == "COUNTEREXAMPLE_FOUND"
    check = result["counterexample"]
    assert (
        check["features"]["L"] + 2
        == check["lhs"]
        < check["rhs"]
        == check["features"]["P"]
    )
    assert result["violations"] == sum(
        x["violations"] for x in result["by_size"].values()
    )
    key = "bound/1D,-1diam/0"
    survivor = investigate(key)
    assert survivor["tested_graphs"] == 1024 and survivor["violations"] == 0
    assert survivor["status"] == "EXPERIMENTALLY_SUPPORTED" and "proof" not in survivor
    with pytest.raises(ValueError):
        proofs.proof_input(key)


def test_session_does_not_leak_current_test_outcomes(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    init()
    sid = engine.create(engine.options())
    key = "bound/-1P,1L/-2"
    outcome = investigate(key)
    with database() as db:
        db.execute(
            "insert into attempts values(?,?,?,'UNTESTED','{}')", (uid(), sid, key)
        )
        before = bounds.propose(db, 17, limit=1000, sid=sid)
        db.execute(
            "update attempts set status=?,evidence=?",
            (outcome["status"], json.dumps(outcome)),
        )
        assert before == bounds.propose(db, 17, limit=1000, sid=sid)
        later = bounds.propose(db, 17, limit=1000, sid="different")
        assert later and later.keys() < before.keys()
        for candidate, meta in later.items():
            assert meta["reused_witnesses"] == 1
            lhs, rhs = bounds.evaluate(
                outcome["counterexample"]["features"], *bounds.parse(candidate)
            )
            assert lhs >= rhs
        assert key not in before


def test_corpus_regenerates_from_descriptions():
    from pnp.graph_data import DIRECTORY, build

    for partition, text in build():
        assert text == (DIRECTORY / f"{partition}.txt").read_text(encoding="ascii")


def test_unreviewed_graph_proof_is_rejected_before_execution(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    (tmp_path / "lean").mkdir()
    (tmp_path / "lean" / "GraphDNF.lean").write_text("theorem fake : False := by sorry")
    with pytest.raises(ValueError, match="reviewed source"):
        proofs.verify("graph_support")


@pytest.mark.skipif(not proofs.lean_binary(), reason="Lean unavailable")
def test_separate_support_proof_checks_the_named_declaration():
    proof = proofs.verify("graph_support")
    assert proof["status"] == "FORMALLY_VERIFIED", proof["diagnostic"]
    assert proof["related_bound"] == "bound/1D,-1support/1"
    assert proof["diagnostic"].endswith(
        "'ProjectPNP.GraphDNF.dnfTermsGeSupportPlusOne' does not depend on any axioms"
    )
