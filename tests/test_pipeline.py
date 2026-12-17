from pnp import engine
from pnp.benchmark import run as benchmark
from pnp.store import database, ingest, init, snapshot


def test_checkpoint_and_resume(monkeypatch, tmp_path):
    monkeypatch.chdir(tmp_path)
    init()
    sid = engine.create(engine.options(iterations=3))
    real = engine.bounded

    def interrupted(*args):
        raise InterruptedError()

    monkeypatch.setattr(engine, "bounded", interrupted)
    assert engine.run(sid)["state"] == "paused"
    pending = snapshot()["attempts"][0]["id"]
    monkeypatch.setattr(engine, "bounded", real)
    assert engine.run(sid)["state"] == "completed"
    data = snapshot()
    assert len(data["attempts"]) == 3 and pending in {r["id"] for r in data["attempts"]}
    assert len(data["edges"]) >= 3
    with database() as db:
        assert all(r["key"] not in engine.available(db) for r in data["attempts"])


def test_ingest(monkeypatch, tmp_path):
    monkeypatch.chdir(tmp_path)
    init()
    paper = tmp_path / "paper.txt"
    paper.write_text("Boolean identity", encoding="utf-8")
    key = ingest(paper)
    row = next(r for r in snapshot()["items"] if r["id"] == key)
    assert "sha256:" in row["source"] and row["status"] == "UNTESTED"


def test_benchmark():
    records = benchmark(1729)
    assert len(records) > 24
    assert all(r["ns"] >= 0 and r["python_peak_bytes"] >= 0 for r in records)
