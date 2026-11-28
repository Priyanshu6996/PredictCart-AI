from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path

from .agent import StreamingIntentAgent


def read_catalogue(path: str) -> list[dict[str, str]]:
    with Path(path).open(newline="", encoding="utf-8-sig") as handle:
        return list(csv.DictReader(handle))


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--catalogue", required=True)
    parser.add_argument("--text", required=True)
    args = parser.parse_args()
    decision = StreamingIntentAgent(read_catalogue(args.catalogue)).run(args.text)
    print(json.dumps({"product": decision.product, "filters": decision.filters.active(), "committed": decision.committed, "verified": decision.verified, "reason": decision.reason}, indent=2, default=str))


if __name__ == "__main__":
    main()
