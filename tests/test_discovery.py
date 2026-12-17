import json
import sys
from itertools import product

import pytest
import z3

from pnp import discovery, engine, proofs
from pnp.agents import catalogue, investigate
from pnp.store import database, init, snapshot, uid


def test_canonical_equation_ignores_names_operand_order_and_orientation():
    key = discovery.canonical("abAcO", "abcOA")
    assert discovery.canonical("acObA", "acbAO") == key
    assert discovery.canonical("abcOA", "abAcO") == key
    assert discovery.canonical("abAcX", "abcOA") != key
    with pytest.raises(ValueError):
        discovery.canonical("abAcO", "cbaAO")


@pytest.mark.parametrize(
    "bad", ["", "aX", "ab", "F", "a" + "N" * 31, "a\n#eval true", "a/b", "a; sorry"]
)
def test_invalid_terms_cannot_reach_lean(bad):
    with pytest.raises(ValueError):
        proofs.proof_input(f"synth/a/{bad}")


def test_stack_and_symbolic_evaluators_agree_with_direct_semantics():
    code = "abXFNacAFO"
    tree = discovery.parse(code)
    for point in product((False, True), repeat=5):
        a, b, c, at_false, at_true = point
        f = (at_false, at_true)
        expected = (not f[a != b]) or f[a and c]
        assert discovery.evaluate(code, point) is expected
        expr = discovery.symbolic(tree, tuple(map(z3.BoolVal, point)))
        assert z3.is_true(z3.simplify(expr == expected))


def test_witness_replays_and_informs_new_proposals(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    init()
    key = discovery.canonical("aF", "bF")
    result = investigate(key)
    assert result["status"] == "COUNTEREXAMPLE_FOUND"
    assert result["solver_result"] == "sat"
    assert "proof" not in result
    witness = result["counterexample"]
    f = witness["f(false)"], witness["f(true)"]
    assert f[witness["a"]] == witness["lhs"] != witness["rhs"] == f[witness["b"]]

    sid = engine.create(engine.options(mode="discover"))
    with database() as db:
        db.execute(
            "insert into attempts(id,session,key,status,evidence) values(?,?,?,?,?)",
            (uid(), sid, key, result["status"], json.dumps(result)),
        )
        proposals = discovery.propose(db, seed=37)
    assert proposals and key not in proposals
    for candidate, metadata in proposals.items():
        _, left, right = candidate.split("/")
        assert set(result["failing_points"]) <= set(metadata["learned_indices"])
        for i in result["failing_points"]:
            point = discovery.POINTS[i]
            assert discovery.evaluate(left, point) == discovery.evaluate(right, point)


@pytest.mark.parametrize("seed", [0, 71])
def test_proposals_are_synthesized_from_observations(tmp_path, monkeypatch, seed):
    monkeypatch.chdir(tmp_path)
    init()
    with database() as db:
        proposals = discovery.propose(db, seed=seed)
        assert proposals == discovery.propose(db, seed=seed)
        assert proposals.keys() != discovery.propose(db, seed=seed + 1).keys()
    assert proposals and proposals.keys().isdisjoint(catalogue())
    for key, metadata in proposals.items():
        left, right = metadata["observed_terms"]
        _, x, y = key.split("/")
        assert discovery.canonical(left, right) == key
        assert metadata["sample_indices"]
        for i in metadata["sample_indices"]:
            point = discovery.POINTS[i]
            assert discovery.evaluate(left, point) == discovery.evaluate(right, point)
            assert discovery.evaluate(x, point) == discovery.evaluate(y, point)


def test_another_proposal_from_the_same_batch_remains_testable(
    tmp_path, monkeypatch, capsys
):
    from pnp.cli import main

    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(
        sys,
        "argv",
        ["pnp", "hypothesis", "generate", "--mode", "discover", "--seed", "71"],
    )
    main()
    batch = json.loads(capsys.readouterr().out)
    for key in batch["candidates"][:2]:
        monkeypatch.setattr(sys, "argv", ["pnp", "hypothesis", "test", key])
        main()
        output = json.loads(capsys.readouterr().out.split("\n", 1)[1])
        assert output["attempts"][0]["statement"] == batch["equations"][key]
        record = snapshot()["attempts"][0]
        assert record["key"] == key
        assert json.loads(record["evidence"])["discovery"]["seed"] == 71
        with database() as db, pytest.raises(ValueError, match="already attempted"):
            engine.explicit_task(db, key)


def test_local_model_can_invent_a_key_and_known_failure_is_filtered(
    tmp_path, monkeypatch
):
    monkeypatch.chdir(tmp_path)
    init()
    config = engine.options(mode="discover", model="fixture")
    sid = engine.create(config)
    proposed = discovery.canonical("abA", "abX")

    def plan(*args, choices):
        assert proposed not in choices
        return {"key": proposed, "accepted": True}, 0

    monkeypatch.setattr(engine, "bounded", plan)
    with database() as db:
        key, info = engine.select_task(db, config, 0, None, sid)
        assert (
            key == proposed and info["discovery"]["method"] == "local model synthesis"
        )
        earlier = discovery.canonical("abO", "abA")
        failure = investigate(earlier)
        db.execute(
            "insert into attempts values(?,?,?,?,?)",
            (uid(), sid, earlier, failure["status"], json.dumps(failure)),
        )
        key, info = engine.select_task(db, config, 1, None, sid)
        assert key != proposed
        assert not info["local_inference"]["accepted"]
        assert info["discovery"]["method"] == "observational synthesis"


def test_resume_keeps_the_generated_equation_and_its_evidence(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    init()
    sid = engine.create(engine.options(iterations=1, mode="discover", seed=23))
    original = engine.bounded

    def interrupt(key, *args, **kwargs):
        if key and key.startswith("synth/"):
            raise InterruptedError()
        return original(key, *args, **kwargs)

    with monkeypatch.context() as patch:
        patch.setattr(engine, "bounded", interrupt)
        assert engine.run(sid)["state"] == "paused"
    (pending,) = snapshot()["attempts"]
    assert pending["status"] == "UNTESTED"
    metadata = json.loads(pending["evidence"])["discovery"]
    assert metadata["observed_terms"]
    assert engine.run(sid, resume=True)["state"] == "completed"
    (done,) = snapshot()["attempts"]
    assert (done["id"], done["key"]) == (pending["id"], pending["key"])
    evidence = json.loads(done["evidence"])
    assert evidence["statement"] == discovery.theorem(done["key"])[0]
    assert evidence["discovery"] == metadata
    with database() as db:
        assert done["key"] not in discovery.propose(db, seed=23)


def test_absent_lean_keeps_synthesized_proof_as_candidate(monkeypatch):
    monkeypatch.setattr(proofs, "lean_binary", lambda: None)
    result = investigate(discovery.canonical("aFNbX", "aFbNX"))
    assert result["solver_result"] == "unsat"
    assert result["status"] == result["proof"]["status"] == "PROOF_CANDIDATE"


@pytest.mark.skipif(not proofs.lean_binary(), reason="Lean unavailable")
@pytest.mark.parametrize("left,right", [("abAcO", "acObcOA"), ("aFbXF", "aFFFbXF")])
def test_kernel_checks_synthesized_equation(left, right):
    key = discovery.canonical(left, right)
    result = investigate(key)
    assert result["status"] == "FORMALLY_VERIFIED"
    assert (
        result["statement"] == result["proof"]["statement"] == discovery.theorem(key)[0]
    )
    assert result["proof"]["diagnostic"] == "'pnpChecked' does not depend on any axioms"
