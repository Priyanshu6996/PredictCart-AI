from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

from .agent import StreamingIntentAgent
from .cli import read_catalogue


def request_text(record: dict[str, Any]) -> str:
    return str(record.get("request") or record.get("text") or record.get("query") or "")


def benchmark(catalogue: list[dict[str, Any]], records: list[dict[str, Any]]) -> dict[str, Any]:
    """Diagnostic metrics only; official evaluate.py remains the score source."""
    rows = []
    for record in records:
        text = request_text(record)
        agent = StreamingIntentAgent(catalogue)
        decision = agent.run(text)
        first_commit = next((i + 1 for i, event in enumerate(decision.events) if event.committed), None)
        rows.append({"request": text, "words": len(text.split()), "first_commit_word": first_commit, "verified": decision.verified, "searches": sum(event.searched for event in decision.events), "reason": decision.reason})
    count = len(rows)
    return {"status": "diagnostic_only_not_official_score", "requests": count, "verified_unique_rate": (sum(row["verified"] for row in rows) / count if count else None), "mean_searches": (sum(row["searches"] for row in rows) / count if count else None), "mean_commit_words_before_end": (sum(row["words"] - row["first_commit_word"] for row in rows if row["first_commit_word"] is not None) / sum(row["first_commit_word"] is not None for row in rows) if any(row["first_commit_word"] for row in rows) else None), "rows": rows}


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--catalogue", required=True)
    parser.add_argument("--dev", required=True)
    parser.add_argument("--output", default="outputs/dev_diagnostic.json")
    args = parser.parse_args()
    with Path(args.dev).open(encoding="utf-8") as handle:
        records = [json.loads(line) for line in handle if line.strip()]
    result = benchmark(read_catalogue(args.catalogue), records)
    Path(args.output).parent.mkdir(parents=True, exist_ok=True)
    Path(args.output).write_text(json.dumps(result, indent=2), encoding="utf-8")
    print(json.dumps({key: value for key, value in result.items() if key != "rows"}, indent=2))


if __name__ == "__main__":
    main()
