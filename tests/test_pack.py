from pathlib import Path

import pytest

from scripts.pack import lean_binary, run, search, source


def test_budget():
    assert run(177) == (None, {"status": "UNKNOWN"})
    assert [i for i, _ in search(size=2)] == [178, 179, 207, 208]


def test_regeneration():
    src = source(next(search())[1])
    assert src == Path("research/bounds/Pack.lean").read_text(encoding="utf8")
    assert "bound48" not in src
    assert "supportLowerBound" not in src


def test_generalization():
    if not lean_binary():
        pytest.skip("Lean unavailable")
    src, result = run()
    assert src and result["status"] == "PROOF_CANDIDATE"


def test_spurious_two_index_plans():
    assert [i for i, _ in search(size=3)] == [178]
    for _, plan in list(search(size=2))[1:]:
        with pytest.raises(ValueError, match="failed three-index screen"):
            source(plan)
