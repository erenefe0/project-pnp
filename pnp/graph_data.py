"""Exact observations of a fixed, tiny graph corpus for restricted models."""

from collections import Counter, defaultdict
from functools import lru_cache
from itertools import combinations
from pathlib import Path
from random import Random

import networkx as nx

DIRECTORY = Path(__file__).with_name("data")
DEFINITIONS = {
    "D": "Minimum number of DNF terms for the edge CNF",
    "W": "Minimum residual count after floor(n/2) variables, counting constants",
    "B": "Minimum total states over all levels of a complete layered ordered binary branching program, including root and outputs",
    "P": "Minimum possible peak number of states on a level over complete variable orders",
    "L": "Bits needed to index a minimum DNF term, ceiling of log2 D",
    "n": "Vertices",
    "m": "Edges",
    "leaf": "Vertices of degree one",
    "deg2": "Vertices of degree two",
    "low": "Minimum degree",
    "high": "Maximum degree",
    "diam": "Diameter",
    "cut": "Articulation vertices",
    "bridge": "Bridges",
    "match": "Maximum matching size",
    "tri": "Triangles",
    "open": "Largest class of identical open neighborhoods",
    "closed": "Largest class of identical closed neighborhoods",
    "core": "Degeneracy",
    "levels": "Number of different vertex degrees",
    "rad": "Radius",
    "support": "Vertices adjacent to at least one leaf",
    "classes": "Number of twin classes, grouping vertices with equal neighbors outside their pair",
}
METRICS = ("D", "W", "B", "P", "L")


def edges_of(graph):
    return sorted(tuple(sorted(e)) for e in graph.edges)


def graph_id(graph):
    return ".".join(f"{x}{y}" for x, y in edges_of(graph))


def decode(code):
    graph = nx.Graph()
    for pair in code.split("."):
        if (
            len(pair) != 2
            or any(c not in "012345678" for c in pair)
            or pair[0] >= pair[1]
        ):
            raise ValueError("expected a simple graph on vertices 0 through 8")
        graph.add_edge(int(pair[0]), int(pair[1]))
    if (
        not 4 <= len(graph) <= 9
        or set(graph) != set(range(len(graph)))
        or not nx.is_connected(graph)
        or graph_id(graph) != code
    ):
        raise ValueError("invalid graph identifier")
    return graph


def structural(graph):
    degrees = list(dict(graph.degree()).values())
    opens = [frozenset(graph[v]) for v in graph]
    closed = [frozenset(graph[v]) | {v} for v in graph]
    # An open twin class is independent, a closed twin class is a clique.
    # Non-singleton classes of the two kinds cannot intersect.
    classes = len(set(opens)) + len(set(closed)) - len(graph)
    return {
        "n": len(graph),
        "m": graph.number_of_edges(),
        "leaf": degrees.count(1),
        "deg2": degrees.count(2),
        "low": min(degrees),
        "high": max(degrees),
        "diam": nx.diameter(graph),
        "cut": len(list(nx.articulation_points(graph))),
        "bridge": len(list(nx.bridges(graph))),
        "match": len(nx.max_weight_matching(graph, maxcardinality=True)),
        "tri": sum(nx.triangles(graph).values()) // 3,
        "open": max(Counter(opens).values()),
        "closed": max(Counter(closed).values()),
        "core": max(nx.core_number(graph).values()),
        "levels": len(set(degrees)),
        "rad": nx.radius(graph),
        "support": len({next(iter(graph[v])) for v in graph if graph.degree(v) == 1}),
        "classes": classes,
    }


def submasks(mask):
    subset = mask
    while subset:
        yield subset
        subset = (subset - 1) & mask
    yield 0


def widths(graph):
    """List all prefix counts via zero sets. Domain restricted to at most nine bits."""
    n = len(graph)
    if not 4 <= n <= 9 or set(graph) != set(range(n)):
        raise ValueError("expected 4 to 9 consecutively numbered vertices")
    neighbors = [sum(1 << u for u in graph[v]) for v in range(n)]
    full = (1 << n) - 1
    signatures = []
    minimal = 0
    for zeros in range(1 << n):
        forced = 0
        for v, mask in enumerate(neighbors):
            if zeros & (1 << v):
                forced |= mask
        if forced & zeros:
            signatures.append(-1)
        else:
            signatures.append(forced)
            minimal += (zeros | forced) == full
    counts = []
    for prefix in range(1 << n):
        rest = full ^ prefix
        # A violated edge contributes one false function. Otherwise all
        # residuals share the suffix CNF and differ by their forced vertices.
        counts.append(
            len(
                {
                    -1 if signatures[z] < 0 else signatures[z] & rest
                    for z in submasks(prefix)
                }
            )
        )
    return minimal, counts


def metrics(graph):
    minimal, counts = widths(graph)
    w = min(v for p, v in enumerate(counts) if p.bit_count() == len(graph) // 2)
    # A complete ordering is a maximal chain of prefix sets. Count states
    # at every level, including constant residuals (no early exits).
    costs = [counts[0]]
    peaks = [counts[0]]
    for prefix in range(1, len(counts)):
        parents = [prefix ^ (1 << i) for i in range(len(graph)) if prefix & (1 << i)]
        costs.append(counts[prefix] + min(costs[p] for p in parents))
        peaks.append(max(counts[prefix], min(peaks[p] for p in parents)))
    return {
        "D": minimal,
        "W": w,
        "B": costs[-1],
        "P": peaks[-1],
        "L": (minimal - 1).bit_length(),
    }


def challenge_graphs():
    """Deterministic extra tests after the complete atlas through order seven."""
    rng = Random(8171)
    for n in (8, 9):
        candidates = list(nx.nonisomorphic_trees(n))
        candidates.extend([nx.cycle_graph(n), nx.complete_graph(n), nx.wheel_graph(n)])
        candidates.extend(
            nx.complete_bipartite_graph(i, n - i) for i in range(2, n // 2 + 1)
        )
        for density in (0.2, 0.4, 0.6, 0.8):
            for _ in range(16):
                g = nx.Graph()
                g.add_nodes_from(range(n))
                g.add_edges_from(
                    e for e in combinations(range(n), 2) if rng.random() < density
                )
                if nx.is_connected(g):
                    candidates.append(g)
        seen = defaultdict(list)
        for g in candidates:
            group = seen[tuple(sorted(d for _, d in g.degree()))]
            if not any(nx.is_isomorphic(g, h) for h in group):
                group.append(g)
                yield g


def graphs():
    for g in nx.graph_atlas_g():
        if len(g) >= 4 and nx.is_connected(g):
            yield g
    yield from challenge_graphs()


def build():
    rows = defaultdict(list)
    for graph in graphs():
        kind = "train" if len(graph) < 7 else "test"
        data = metrics(graph) | structural(graph)
        rows[kind].append(
            " ".join([graph_id(graph), *(str(data[k]) for k in DEFINITIONS)])
        )
    for kind, lines in rows.items():
        yield kind, "\n".join(["edges " + " ".join(DEFINITIONS), *lines, ""])


@lru_cache(maxsize=2)
def observations(kind):
    if kind not in {"train", "test"}:
        raise ValueError("unknown partition")
    header, *rows = (DIRECTORY / f"{kind}.txt").read_text(encoding="ascii").splitlines()
    if header.split() != ["edges", *DEFINITIONS]:
        raise ValueError("incompatible graph data")
    return tuple(
        (code, dict(zip(DEFINITIONS, map(int, values), strict=True)))
        for code, *values in map(str.split, rows)
    )
