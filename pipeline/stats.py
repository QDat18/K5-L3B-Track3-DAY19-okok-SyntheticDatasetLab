"""Reproducible statistics counter for generated synthetic dataset."""

import argparse
import json
from collections import Counter
from pathlib import Path


def main():
    parser = argparse.ArgumentParser(description="Compute reproducible dataset stats.")
    parser.add_argument("--input", type=str, default="data/all_runs.jsonl", help="Path to all_runs.jsonl")
    parser.add_argument(
        "--reverify",
        action="store_true",
        help="Re-run the verifier on every final_sql and check it agrees with the stored verdict.",
    )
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

    if args.reverify:
        from env import SQLTextEnv

        env = SQLTextEnv()
        mismatches = 0
        for r in rows:
            env.reset(r["task_id"], seed=r["seed"])
            verdict = env.verify(r["final_sql"])
            if verdict["pass"] != r["pass"] or verdict["reason"] != r["reason"]:
                mismatches += 1
                print(f"  MISMATCH {r['task_id']} seed={r['seed']}: stored={r['reason']} now={verdict['reason']}")
        print(f"Re-verified: {total - mismatches}/{total} verdicts match the current verifier")


if __name__ == "__main__":
    main()

