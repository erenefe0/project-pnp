import json

import pytest

from pnp.clique_audit import audit
from pnp.clique_game import game, metrics, optimum, verify
from pnp.clique_study import ROOT, execute, holds, reviewed


def test_small_protocols():
    e = frozenset({(0, 1)})
    f = frozenset({(1, 2)})
    for mat, n in [([[e, e], [e, e]], 1), ([[e, f], [e, f]], 2), ([[e, f], [f, e]], 4)]:
        size, tree = optimum(mat)
        assert metrics(mat)["base"] <= size == verify(mat, tree) == n
    with pytest.raises(ValueError):
        verify([[e, f]], ["edge", 0, 1])
    with pytest.raises(ValueError):
        game(3, 3, [(0, 1, 2)], [(0, 1, 2)])


def test_archive():
    attempts = reviewed()
    assert len({a["id"] for a in attempts}) == 100
    for a in attempts:
        w = a["witness"]
        n, k, rows, cols = w["spec"]
        mat = game(n, k, rows, cols)
        f = metrics(mat)
        assert holds(a["conditions_lt"], f)
        assert verify(mat, w["tree"]) == w["base"] == w["leaves"] == f["base"]
        for i, row in enumerate(rows):
            for j, col in enumerate(cols):
                assert mat[i][j] == {
                    (x, y) for x in row for y in row if x < y and col[x] == col[y]
                }


def test_replay():
    assert execute(100, replay=True)["pool"] == 412
    assert json.loads(json.dumps(audit())) == json.loads(
        (ROOT / "audit.json").read_text()
    )
