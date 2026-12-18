import pytest

from pnp.circuits import circuit_attempt
from pnp.proofs import lean_binary, verify


def test_xor_nand_boundary():
    assert circuit_attempt(6, 3)["status"] == "EXPERIMENTALLY_SUPPORTED"
    result = circuit_attempt(6, 4)
    assert len(result["counterexample"]["gates"]) == 4
    assert result["counterexample"]["gates"][-1][-1] == 6


@pytest.mark.skipif(
    not lean_binary(),
    reason="Lean unavailable",
)
def test_real_kernel_accepts_and_rejects():
    for key in ("resolution", "bool_iterate_cases"):
        proof = verify(key)
        assert proof["status"] == "FORMALLY_VERIFIED", (key, proof["diagnostic"])
    rejected = verify("assoc/2")
    assert rejected["status"] == "PROOF_CANDIDATE", rejected["diagnostic"]
    assert "error:" in rejected["diagnostic"], rejected["diagnostic"]
