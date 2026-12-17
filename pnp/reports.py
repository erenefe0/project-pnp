import json
from collections import Counter


def markdown(data):
    counts = Counter(row["status"] for row in data["attempts"])
    lines = ["# Project PNP research report", "", "## Evidence summary", ""]
    lines.extend(f"- {status}: {count}" for status, count in sorted(counts.items()))
    lines.extend(
        [
            "",
            "## Research attempts",
            "",
            "| Attempt | Track | Hypothesis key | Status |",
            "|---|---|---|---|",
        ]
    )
    for row in data["attempts"]:
        evidence = json.loads(row["evidence"])
        lines.append(
            f"| {row['id']} | {evidence.get('track', '—')} | {row['key']} | {row['status']} |"
        )
    lines.extend(["", "## Formal verification", ""])
    for row in data["items"]:
        if row["kind"] == "formal_proof":
            proof = json.loads(row["body"])
            lines.extend(
                [
                    f"- Record {row['id']} · source SHA-256 `{proof['sha256']}`",
                    "",
                    "```lean",
                    proof["source"].rstrip(),
                    "```",
                    "",
                ]
            )
    lines.extend(
        [
            "## Interpretation",
            "",
            "Each Lean result applies to its declared statement. Circuit bounds concern their specified gate model. Measured runtimes describe the tested instances. The JSON export contains witnesses, resource samples, sessions and source records.",
            "",
        ]
    )
    return "\n".join(lines)
