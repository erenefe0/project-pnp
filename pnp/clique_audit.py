"""Follow-up for the nine inconclusive or surviving claims. No new hypotheses."""

import json

from .clique_study import ROOT, SEED, cases, game, holds, metrics, optimum, verify


def audit():
    claims = [
        a
        for a in json.loads((ROOT / "run100.json").read_text())["attempts"]
        if not a["violations"]
    ]
    result = {str(a["iteration"]): {"id": a["id"], "hits": 0} for a in claims}
    sizes = [
        (2, 4),
        (3, 3),
        (3, 5),
        (4, 3),
        (4, 4),
        (4, 5),
        (5, 4),
        (5, 5),
        (5, 6),
        (6, 5),
    ]
    for index, spec in enumerate(cases(SEED + 200000, 12000, sizes)):
        m = game(*spec)
        f = metrics(m)
        eligible = [
            result[str(a["iteration"])] for a in claims if holds(a["conditions_lt"], f)
        ]
        for item in eligible:
            item["hits"] += 1
        if not any("witness" not in item for item in eligible):
            continue
        size, tree = optimum(m)
        if size != verify(m, tree) or size < f["base"]:
            raise ValueError("audit mismatch")
        if size == f["base"]:
            for item in eligible:
                item.setdefault(
                    "witness",
                    {
                        "index": index,
                        "spec": spec,
                        "leaves": size,
                        "base": f["base"],
                        "tree": tree,
                    },
                )
    return result


if __name__ == "__main__":
    data = audit()
    (ROOT / "audit.json").write_text(json.dumps(data, indent=1), encoding="utf8")
    print([(i, a["hits"], a.get("witness", {}).get("index")) for i, a in data.items()])
