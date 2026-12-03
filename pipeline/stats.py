"""Reproducible statistics counter for generated synthetic dataset."""

import argparse
import json
from collections import Counter
from pathlib import Path


def main():
    parser = argparse.ArgumentParser(description="Compute reproducible dataset stats.")
    parser.add_argument("--input", type=str, default="data/all_runs.jsonl", help="Path to all_runs.jsonl")
    args = parser.parse_args()

    path = Path(args.input)
    if not path.exists():
        raise FileNotFoundError(f"File not found: {path}")

    rows = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]
    total = len(rows)
    passed = sum(1 for r in rows if r["pass"])
    failed = total - passed
    reasons = Counter(r["reason"] for r in rows if not r["pass"])

    models = Counter(r.get("model") or "unknown" for r in rows)
    print(f"Model(s)   : {', '.join(f'{m} ({c})' for m, c in models.most_common())}")
    print(f"Total runs : {total}")
    print(f"PASS (kept): {passed} ({(passed / total * 100) if total else 0:.1f}%)")
    print(f"FAIL       : {failed} ({(failed / total * 100) if total else 0:.1f}%)")
    if reasons:
        print("Failure breakdown:")
        for reason, count in reasons.most_common():
            print(f"  - {reason}: {count}")


if __name__ == "__main__":
    main()

