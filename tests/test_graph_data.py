"""Cross-check the graph observations using explicit CNF truth tables."""

from collections import Counter, defaultdict
from functools import cache
from itertools import permutations

import networkx as nx
import pytest

from pnp import graph_data


def test_graph_corpus_partitions():
    partitions = {}
    for kind, expected in (
        ("train", {4: 6, 5: 21, 6: 112}),
        ("test", {7: 853, 8: 69, 9: 102}),
    ):
        rows = graph_data.observations(kind)
        assert Counter(row["n"] for _, row in rows) == expected
        partitions[kind] = {key for key, _ in rows}
        assert len(partitions[kind]) == len(rows)
    assert partitions["train"].isdisjoint(partitions["test"])


def truth_table_counts(graph):
    """Group complete assignments by prefix values and compare suffix tables."""
    n = len(graph)
    assignments = range(1 << n)
    clauses = [(1 << u, 1 << v) for u, v in graph.edges]
    truth = [all((x & u) or (x & v) for u, v in clauses) for x in assignments]
    covers = [x for x in assignments if truth[x]]
    # A cover is inclusion-minimal precisely when it has no proper subcover.
    minimal = sum(not any(y != x and (x & y) == y for y in covers) for x in covers)
    counts = []
    for prefix in assignments:
        tables = defaultdict(bytearray)
        # For any fixed prefix value, increasing integers visit the remaining
        # bits in a common order. Constant functions get tables of their own.
        for x, value in enumerate(truth):
            tables[x & prefix].append(value)
        counts.append(len(set(map(bytes, tables.values()))))
    return minimal, counts


@cache
def prefix_lattice(n):
    """Each path from the empty set to the full set is a variable order."""
    lattice = nx.DiGraph()
    for prefix in range(1 << n):
        for i in range(n):
            target = prefix | (1 << i)
            if target != prefix:
                lattice.add_edge(prefix, target)
    return lattice


def peak_by_threshold(n, counts):
    """Find the least width cap that permits a complete variable order."""
    lattice = prefix_lattice(n)
    for limit in sorted(set(counts)):
        if limit < max(counts[0], counts[-1]):
            continue
        allowed = [p for p, width in enumerate(counts) if width <= limit]
        if nx.has_path(lattice.subgraph(allowed), 0, (1 << n) - 1):
            return limit
    pytest.fail("No path even at the maximum residual count")


def costs_by_permutations(n, counts):
    totals, peaks = [], []
    for order in permutations(range(n)):
        prefix = 0
        levels = [counts[0]]
        for vertex in order:
            prefix |= 1 << vertex
            levels.append(counts[prefix])
        totals.append(sum(levels))
        peaks.append(max(levels))
    # The two objectives need not select the same variable order.
    return min(totals), min(peaks)


@pytest.mark.parametrize("kind", ["train", "test"])
def test_every_graph_against_direct_restrictions(kind):
    for key, row in graph_data.observations(kind):
        graph = graph_data.decode(key)
        n = len(graph)
        assert (n, graph.number_of_edges()) == (row["n"], row["m"]), key
        d, counts = truth_table_counts(graph)
        assert graph_data.widths(graph) == (d, counts), key
        w = min(c for p, c in enumerate(counts) if p.bit_count() == n // 2)
        b = counts[0] + nx.shortest_path_length(
            prefix_lattice(n),
            0,
            (1 << n) - 1,
            weight=lambda _u, v, _attrs, widths=counts: widths[v],
        )
        peak = peak_by_threshold(n, counts)
        if n <= 6:
            assert (b, peak) == costs_by_permutations(n, counts), key
        expected = {"D": d, "W": w, "B": b, "P": peak}
        computed = graph_data.metrics(graph)
        assert {metric: computed[metric] for metric in expected} == expected, key
        assert {metric: row[metric] for metric in expected} == expected, key
