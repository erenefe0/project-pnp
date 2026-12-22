"""Independent certificate checks, enumerating all oriented first partitions."""

import itertools
import json

from pnp.clique_game import game, metrics, verify
from pnp.methods import ARCHIVE, FAMILIES, execute, table


def checked(m, program):
    method, split, expr = program

    def leaf_bound(rows, cols):
        t = table(m, rows, cols)
        b, (weights, cap) = t.certify(method, expr, details=True)
        cells = [m[i][j] for i in rows for j in cols]
        assert cap > 0 and len(cells) == len(weights) and min(weights) >= 0
        for label in set().union(*cells):
            assert (
                sum(w for w, c in zip(weights, cells, strict=True) if label in c) <= cap
            )
        assert b == (sum(weights) + cap - 1) // cap
        return b

    r, c = tuple(range(len(m))), tuple(range(len(m[0])))
    if not split or set.intersection(*(set(s) for row in m for s in row)):
        return leaf_bound(r, c)
    bounds = []
    for side, seq in enumerate((r, c)):
        for mask in itertools.product([False, True], repeat=len(seq)):
            if not any(mask) or all(mask):
                continue
            groups = [
                tuple(x for x in seq if mask[x] == flag) for flag in (True, False)
            ]
            bounds.append(
                sum(leaf_bound(r, g) if side else leaf_bound(g, c) for g in groups)
            )
    return min(bounds)


def test_every_family():
    m = game(
        5, 3, [(0, 1, 2), (1, 2, 3), (2, 3, 4)], [(0, 1, 1, 0, 1), (0, 0, 1, 1, 0)]
    )
    for family in FAMILIES:
        assert 1 <= checked(m, (*family, ("choices", 1))) <= 6


def test_winner():
    d = json.loads(ARCHIVE.read_text())
    assert len({a["id"] for a in d["attempts"]}) == 100
    best = max(d["attempts"], key=lambda a: a["gain"])
    assert best["iteration"] == d["winner"]
    for row in d["validation"]:
        m = game(*row["spec"])
        assert verify(m, row["tree"]) == row["optimum"]
        assert (
            max(metrics(m)["base"], checked(m, best["program"]))
            == row["bound"]
            <= row["optimum"]
        )


def test_method_replay():
    result = execute(replay=True)
    assert result["improved"] == 37
    assert result["winner_exact"] == 176
