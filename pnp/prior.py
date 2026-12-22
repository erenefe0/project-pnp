"""Bounded read-only OpenAlex search. Store references and vocabulary, no full texts."""

import json
import re
import urllib.parse
import urllib.request
from datetime import UTC, datetime
from pathlib import Path

from .agents import NoRedirect

TOPICS = {
    "support": "support vertices leaves",
    "miss": "pendant vertices neighborhood",
    "cover": "minimal vertex covers whiskers",
    "edges": "edges lower bounds",
    "clique": "clique number",
    "components": "connected components",
    "matching": "matching number",
    "degree": "maximum degree",
    "cycles": "cycles",
    "independent": "independent dominating sets",
    "twin": "twin free graphs",
    "tree": "trees leaves",
}
ROOT = Path("research/novelty")
CACHE = ROOT / "openalex.json"


def words(text):
    return set(re.findall(r"[a-z]{3,}", text.lower()))


def fetch(topic):
    query = '"maximal independent sets" ' + TOPICS[topic]
    url = "https://api.openalex.org/works?" + urllib.parse.urlencode(
        {
            "search": query,
            "per_page": 35,
            "select": "id,title,doi,publication_year,abstract_inverted_index",
        }
    )
    with urllib.request.build_opener(NoRedirect()).open(url, timeout=12) as resp:
        data = resp.read(2000001)
    if len(data) > 2000000:
        raise ValueError("oversized response")
    records = []
    for r in json.loads(data)["results"]:
        if not re.fullmatch(r"https://openalex.org/W[0-9]+", r["id"]):
            continue
        title = " ".join((r["title"] or "").split())[:400]
        vocab = words(" ".join(r["abstract_inverted_index"] or {}))
        records.append(
            {
                "id": r["id"],
                "title": title,
                "year": r["publication_year"],
                "doi": r["doi"],
                "terms": sorted(
                    vocab
                    & words(
                        " ".join(TOPICS.values())
                        + " equality recurrence bound bounds maximal graph graphs number independent sets"
                    )
                ),
            }
        )
    return {"query": query, "records": records, "utc": datetime.now(UTC).isoformat()}


def refresh(target=ROOT / "latest-search.json"):
    ROOT.mkdir(parents=True, exist_ok=True)
    data = {}
    for topic in TOPICS:
        try:
            data[topic] = fetch(topic)
            print(topic, len(data[topic]["records"]), flush=True)
        except (KeyError, ValueError, OSError, TypeError) as exc:
            data[topic] = {"error": str(exc)[:120], "records": []}
            print(topic, data[topic]["error"], flush=True)
    if any(d["records"] for d in data.values()):
        target.write_text(
            json.dumps(data, ensure_ascii=False, indent=1), encoding="utf8"
        )
    return data


if __name__ == "__main__":
    refresh()
