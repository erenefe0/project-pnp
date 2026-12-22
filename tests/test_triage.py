import json
import subprocess
from collections import Counter
from pathlib import Path

import networkx as nx
import pytest

from pnp.adaptive import FAIL, ROOT, reviewed_history
from pnp.proofs import lean_binary
from scripts.triage import triage


def test_triage():
    rows = triage()
    assert len({r["id"] for r in rows}) == 50
    assert Counter(r["decision"] for r in rows) == {
        "elementary": 42,
        "review": 2,
        "refuted": 6,
    }
    assert (
        json.loads(json.dumps(rows))
        == json.loads((ROOT / "triage50.json").read_text())["rows"]
    )
    assert sum(a["status"] == FAIL for a in reviewed_history([])) == 56
    w = next(a["witness"] for a in rows if a["iteration"] == 83)
    g = nx.Graph(w["edges"])
    cuts = sum(not nx.is_connected(g.subgraph(set(g) - {v})) for v in g)
    diff = 0
    for v in g:
        two = len(nx.descendants_at_distance(g, v, 2))
        wedges = nx.complement(g.subgraph(list(g[v]))).number_of_edges()
        diff += abs(two - wedges)
    assert (cuts, diff) == (6, 4)


@pytest.mark.skipif(not lean_binary(), reason="Lean unavailable")
def test_distance():
    for p in [Path("lean/Distance.lean"), ROOT / "DistanceSearch.lean"]:
        result = subprocess.run(
            [lean_binary(), str(p)],
            timeout=30,
            capture_output=True,
            encoding="utf8",
            check=True,
        )
        assert result.stdout.splitlines() == [
            f"'Distance.bound{i}' does not depend on any axioms" for i in (98, 100)
        ]
