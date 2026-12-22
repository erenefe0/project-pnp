"""Additional audit of survivors on trees and structured graphs."""

import json

import networkx as nx

from .adaptive import ARCHIVE, ROOT, expand, measure, test_claim


def audit():
    graphs = [g for n in range(8, 14) for g in nx.nonisomorphic_trees(n)]
    trees = len(graphs)
    for i in range(2, 10):
        for j in range(2, 10):
            graphs.extend(
                [
                    nx.complete_bipartite_graph(i, j),
                    nx.barbell_graph(i, j),
                    nx.lollipop_graph(i, j),
                    nx.convert_node_labels_to_integers(nx.grid_2d_graph(i, j)),
                ]
            )
    rows = [measure(g) for g in graphs]
    extra = expand(rows)
    bad = {}
    remaining = []
    for a in json.loads(ARCHIVE.read_text())["attempts"]:
        if a["witness"]:
            continue
        w, _ = test_claim(
            a["topic"], a["parameter"], extra if "_" in a["topic"] else rows, graphs
        )
        if w:
            bad[str(a["iteration"])] = w
        else:
            remaining.append(a["iteration"])
    return {
        "trees": trees,
        "total": len(graphs),
        "refuted": bad,
        "remaining": remaining,
    }


if __name__ == "__main__":
    result = audit()
    (ROOT / "audit100.json").write_text(json.dumps(result, indent=1), encoding="utf8")
    print(
        result["trees"],
        result["total"],
        list(result["refuted"]),
        len(result["remaining"]),
    )
