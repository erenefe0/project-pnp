import pytest

from scripts.check_fibers import lean_binary, replay


@pytest.mark.skipif(not lean_binary(), reason="Lean unavailable")
def test_fiber_proofs():
    record = replay()
    assert record["main_status"] == "PROOF_CANDIDATE"
    assert len(record["lean_output"]) == 3
