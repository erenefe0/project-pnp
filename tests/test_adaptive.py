import json

import networkx as nx

from pnp.adaptive import ARCHIVE, FAIL, choose, evaluate, expand, measure, run


def test_leave():
    bad = [{"topic": "lost", "status": FAIL}] * 6
    assert choose({"lost": [1], "fresh": [1]}, bad) == "fresh"
    assert choose({"lost": [1]}, bad) is None


def test_replay():
    report = run()
    assert json.loads(json.dumps(report)) == json.loads(ARCHIVE.read_text())
    assert len({a["id"] for a in report["attempts"]}) == 100
    for a in report["attempts"]:
        if not a["witness"]:
            continue
        g = nx.Graph(a["witness"]["edges"])
        name, op = a["topic"].split()
        row = measure(g)
        t, l = expand([row])[0] if "_" in name else row
        y = evaluate(a["parameter"], l)
        assert t[name] < y if op == ">=" else t[name] > y


def test_audit_memory():
    from pnp.adaptive import audited_history

    records = audited_history([])
    assert len(records) == 100
    assert sum(a["status"] == FAIL for a in records) == 50
    assert audited_history(records) == records
