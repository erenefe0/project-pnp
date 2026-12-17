import json
from itertools import product
from types import SimpleNamespace

import pytest

from pnp import engine, proofs, sat
from pnp.agents import investigate
from pnp.elimination import decide
from pnp.store import init, snapshot


@pytest.mark.parametrize("solver", [sat.exhaustive, sat.dpll, sat.two_sat])
def test_single_pass_inputs(solver):
    assert solver(1, iter([(1,), (-1,)])) is None
    assert solver(1, (iter(c) for c in [(1,)])) == (True,)
    with pytest.raises(ValueError):
        sat.satisfies([(0,)], (False,))


def test_elimination_single_pass():
    assert decide(1, iter([iter([1])]), 2)[0]
    with pytest.raises(ValueError):
        decide(1, [(0,)], 2)


def test_mismatched_proof_cannot_promote(monkeypatch, tmp_path):
    monkeypatch.chdir(tmp_path)
    init()
    sid = engine.create(dict(engine.options(iterations=1), key="comm/6"))
    wrong = proofs.proof_input("comm/0")
    wrong.update(
        status="FORMALLY_VERIFIED",
        diagnostic="'pnpChecked' does not depend on any axioms",
    )

    def unrelated(*args):
        return {
            "statement": wrong["statement"],
            "proof": wrong,
            "status": wrong["status"],
            "track": "C",
        }, 0

    monkeypatch.setattr(engine, "bounded", unrelated)
    with pytest.raises(ValueError, match="verification evidence"):
        engine.run(sid)
    assert snapshot()["attempts"][0]["status"] == "UNTESTED"
    assert snapshot()["sessions"][0]["completed"] == 0


def test_resume_preserves_planner_and_papers(monkeypatch, tmp_path):
    monkeypatch.chdir(tmp_path)
    init()
    sid = engine.create(engine.options(iterations=1, model="fixture", mode="baseline"))
    planner = {"key": "truncate/3", "accepted": True}

    def interrupt(*args, choices=None):
        if choices:
            return planner, 0
        raise InterruptedError()

    original = engine.bounded
    monkeypatch.setattr(engine, "bounded", interrupt)
    assert engine.run(sid)["state"] == "paused"
    attempt = snapshot()["attempts"][0]
    before = json.loads(attempt["evidence"])
    assert before["local_inference"] == planner
    paper = tmp_path / "new.txt"
    paper.write_text("SAT", encoding="utf-8")
    from pnp.store import ingest

    ingest(paper)
    monkeypatch.setattr(engine, "bounded", original)
    assert engine.run(sid, resume=True)["state"] == "completed"
    after = json.loads(snapshot()["attempts"][0]["evidence"])
    assert after["local_inference"] == planner
    assert after["literature"] == before["literature"]


def test_var_elimination_for_every_two_variable_cnf():
    clauses = [(1,), (-1,), (2,), (-2,), (1, 2), (1, -2), (-1, 2), (-1, -2)]
    for subset in product((False, True), repeat=len(clauses)):
        rows = [c for c, include in zip(clauses, subset) if include]
        expected = sat.exhaustive(2, rows) is not None
        for bound in (0, 1, 2, 4, 8):
            actual, _, _ = decide(2, rows, bound)
            assert actual == expected


@pytest.mark.parametrize(
    "diagnostic",
    [
        "'pnpChecked' depends on axioms: [sorryAx]",
        "'pnpChecked' depends on axioms: [userAxiom]",
        "'differentDeclaration' does not depend on any axioms",
        "warning: declaration uses 'sorry'\n'pnpChecked' does not depend on any axioms",
    ],
)
def test_axiom_audit_fails_closed(monkeypatch, tmp_path, diagnostic):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(proofs.shutil, "which", lambda _: "fixture-lean")

    def fake(command, **kwargs):
        return SimpleNamespace(
            returncode=0,
            stdout="Lean fixture" if "--version" in command else diagnostic,
            stderr="",
        )

    monkeypatch.setattr(proofs.subprocess, "run", fake)
    assert proofs.verify("resolution")["status"] != "FORMALLY_VERIFIED"


def test_certificate_validation():
    assert sat.resolution([(1,), (-1,), ()], 0) == ("UNSAT", [])
    for bad in [(0, 1), (True, 1, 1), (0, 1, 0), (1, 3, 1), "abc"]:
        assert not sat.verify_resolution([(1,), (-1,)], [bad])


def test_independent_negative_distributivity():
    out = investigate("distribute/6/6")
    assert out["status"] == "COUNTEREXAMPLE_FOUND"
    witness = out["counterexample"]
    a, b, c = [witness[k] for k in "abc"]
    assert (a ^ (b ^ c)) != ((a ^ b) ^ (a ^ c))


def test_stop_before_worker_and_resume(monkeypatch, tmp_path):
    monkeypatch.chdir(tmp_path)
    init()
    sid = engine.create(dict(engine.options(iterations=1), key="eliminate/2"))
    engine.stop(sid)
    assert engine.run(sid)["state"] == "paused"
    assert not snapshot()["attempts"]
    assert engine.run(sid, resume=True, limits={"seconds": 15})["state"] == "completed"
    data = snapshot()
    assert json.loads(data["sessions"][0]["config"])["seconds"] == 15
    assert data["attempts"][0]["status"] == "EXPERIMENTALLY_SUPPORTED"
