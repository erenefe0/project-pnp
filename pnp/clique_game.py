"""Track B: finite restrictions of the monotone CLIQUE vs coloring game."""

import itertools
import random
from functools import lru_cache


def game(vertices, k, cliques, colors):
    if not (
        3 <= k <= vertices <= 12 and 1 <= len(cliques) <= 6 and 1 <= len(colors) <= 6
    ):
        raise ValueError("outside finite game budget")
    if any(
        len(c) != k or len(set(c)) != k or not set(c) <= set(range(vertices))
        for c in cliques
    ):
        raise ValueError("invalid clique")
    if any(len(c) != vertices or not set(c) <= set(range(k - 1)) for c in colors):
        raise ValueError("invalid coloring")
    return tuple(
        tuple(
            frozenset(
                (x, y) for x, y in itertools.combinations(sorted(c), 2) if f[x] == f[y]
            )
            for f in colors
        )
        for c in cliques
    )


def cases(seed, count, sizes):
    rng = random.Random(seed)
    for i in range(count):
        r, c = rng.choice(sizes)
        k = rng.choice((3, 4, 5, 6))
        n = rng.randint(max(6, k + 2), k + 5)
        cliques = rng.sample(list(itertools.combinations(range(n), k)), r)
        colors = []
        patterns = set()
        for _ in range(300):
            f = tuple(rng.randrange(k - 1) for _ in range(n))
            signature = tuple(
                f[x] == f[y] for x, y in itertools.combinations(range(n), 2)
            )
            if signature not in patterns:
                patterns.add(signature)
                colors.append(f)
            if len(colors) == c:
                break
        if len(colors) != c:
            raise RuntimeError("color sample exhausted")
        yield (n, k, cliques, colors)


@lru_cache(maxsize=64)
def splits(s):
    for_cache = []
    for mask in range((1 << (len(s) - 1)) - 1):
        left = (s[0],) + tuple(x for i, x in enumerate(s[1:]) if mask >> i & 1)
        for_cache.append((left, tuple(x for x in s if x not in left)))
    return for_cache


def optimum(matrix):
    """Every binary protocol either stops or partitions one player's input set."""

    @lru_cache(maxsize=4096)
    def visit(rows, cols):
        shared = frozenset.intersection(*(matrix[i][j] for i in rows for j in cols))
        if shared:
            return 1, ["edge", *min(shared)]
        best = len(rows) * len(cols) + 1
        tree = None
        for side, items in enumerate((rows, cols)):
            for left, right in splits(items):
                a, u = visit(left, cols) if not side else visit(rows, left)
                if a + 1 >= best:
                    continue
                b, v = visit(right, cols) if not side else visit(rows, right)
                if a + b < best:
                    best, tree = a + b, [side, left, u, v]
                    if best == 2:
                        return best, tree
        return best, tree

    result = visit(tuple(range(len(matrix))), tuple(range(len(matrix[0]))))
    visit.cache_clear()
    return result


def verify(matrix, tree):
    def step(rows, cols, node):
        if node[0] == "edge":
            if not all(tuple(node[1:]) in matrix[i][j] for i in rows for j in cols):
                raise ValueError("invalid edge")
            return 1
        side, subset, u, v = node
        left = set(subset)
        items = (rows, cols)[side]
        if side not in (0, 1) or not left < items or not left:
            raise ValueError("invalid partition")
        if side == 0:
            return step(left, cols, u) + step(items - left, cols, v)
        return step(rows, left, u) + step(rows, items - left, v)

    return step(set(range(len(matrix))), set(range(len(matrix[0]))), tree)


def metrics(m):
    cells = list(itertools.chain.from_iterable(m))
    edges = set().union(*cells)
    r, c = len(m), len(m[0])
    if not all(cells):
        raise ValueError("empty cell")
    rects = {frozenset(i for i, s in enumerate(cells) if e in s) for e in edges}
    maximal = [s for s in rects if not any(s < t for t in rects)]
    area = max(map(len, maximal))
    # Remove repeated and dominated edge rectangles before computing statistics.
    reduced = [frozenset(s for s in maximal if i in s) for i in range(r * c)]

    def lines(groups):
        return [len(set().union(*line)) for line in groups]

    rows = [reduced[i * c : i * c + c] for i in range(r)]
    cols = list(zip(*rows, strict=True))
    a, b = lines(rows), lines(cols)
    essential = {next(iter(s)) for s in reduced if len(s) == 1}
    uncovered = sum(not s & essential for s in reduced)
    cap = max(sum(not reduced[i] & essential for i in rect) for rect in maximal)
    lower = len(essential) + (uncovered + cap - 1) // cap if cap else len(essential)
    return {
        "base": lower,
        "area": area,
        "labels": len(maximal),
        "forced": len(essential),
        "height": r,
        "width": c,
        "rowTypes": len(set(map(tuple, rows))),
        "colTypes": len(set(cols)),
        "rowMax": max(a),
        "colMax": max(b),
        "rowMin": min(a),
        "colMin": min(b),
        "rowSpread": max(a) - min(a),
        "colSpread": max(b) - min(b),
        "choices": max(map(len, reduced)),
        "ambiguous": sum(len(s) > 1 for s in reduced),
        "residual": uncovered,
        "overlap": sum(map(len, maximal)) - r * c,
        "fullRows": sum(bool(frozenset.intersection(*line)) for line in rows),
        "fullCols": sum(bool(frozenset.intersection(*line)) for line in cols),
    }
