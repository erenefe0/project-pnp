import json
import subprocess
from pathlib import Path

import pytest

from pnp.proofs import lean_binary
from scripts.paired import ROOT, study
from scripts.search_dual import EXPECTED


def test_pair():
    results = study()
    assert json.loads(json.dumps(results)) == json.loads(
        (ROOT / "paired.json").read_text()
    )
    assert results["fresh"]["paired"] == {"24": 2, "54": 1, "tie": 397}
    assert all(
        r["24"] == r["neighbors"] for rows in results["rows"].values() for r in rows
    )


@pytest.mark.skipif(not lean_binary(), reason="Lean unavailable")
def test_dual():
    p = Path("lean/Dual.lean")
    assert "TARGET" not in p.read_text(encoding="utf8")
    r = subprocess.run(
        [lean_binary(), str(p)],
        capture_output=True,
        encoding="utf8",
        timeout=30,
        check=True,
    )
    assert not r.stderr
    assert r.stdout.splitlines() == EXPECTED
