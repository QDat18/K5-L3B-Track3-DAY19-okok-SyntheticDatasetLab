"""Generate, verify, and filter synthetic Text-to-SQL trajectories."""

import argparse
import json
import os
import random
import time
import urllib.error
import urllib.request
from pathlib import Path
from typing import Callable, Dict, List

from env import TASKS, SQLTextEnv


def call_openai_compatible(messages: List[Dict[str, str]]) -> str:
    """Call an OpenAI-compatible chat completions endpoint (e.g. Ollama, Groq, OpenRouter, Gemini)."""
    base_url = os.environ.get("OPENAI_BASE_URL", "http://localhost:11434/v1").rstrip("/")
    api_key = os.environ.get("OPENAI_API_KEY", "ollama")
    model = os.environ.get("MODEL_NAME", "qwen2.5:3b")

    body = {
        "model": model,
        "messages": messages,
        "temperature": 0.7,
        "max_tokens": int(os.environ.get("MAX_TOKENS", "350")),
    }
    if os.environ.get("REASONING_EFFORT"):
        body["reasoning_effort"] = os.environ["REASONING_EFFORT"]
    payload = json.dumps(body).encode("utf-8")

    req = urllib.request.Request(
        f"{base_url}/chat/completions",
        data=payload,
        headers={
            "Content-Type": "application/json",
            "Authorization": f"Bearer {api_key}",
            "User-Agent": "lab19-sql-pipeline/1.0",
        },
        method="POST",
    )
    for attempt in range(6):
        try:
            with urllib.request.urlopen(req, timeout=60) as resp:
                data = json.loads(resp.read().decode("utf-8"))
            return data["choices"][0]["message"].get("content") or ""
        except urllib.error.HTTPError as exc:
            if exc.code not in (429, 500, 502, 503) or attempt == 5:
                body = exc.read().decode("utf-8", errors="replace")[:300]
                raise RuntimeError(f"API error HTTP {exc.code}: {body}") from exc
            retry_after = exc.headers.get("retry-after")
            wait = float(retry_after) if retry_after else 5.0 * (attempt + 1)
            print(f"  HTTP {exc.code}, retrying in {wait:.0f}s...")
            time.sleep(wait)
    raise RuntimeError("unreachable")


def make_mock_model(seed: int) -> Callable[[List[Dict[str, str]], Dict], str]:
    """Mock model that mixes correct SQL with realistic failure modes for pipeline testing."""
    rng = random.Random(seed)

    def _mock(_messages: List[Dict[str, str]], task: Dict) -> str:
        roll = rng.random()
        if roll < 0.50:
            return task["reference_sql"].strip()
        if roll < 0.70:
            return "SELECT * FROM customers LIMIT 5"
        if roll < 0.85:
            return "SELECT wrong_column FROM non_existent_table"
        return "DROP TABLE orders"

    return _mock


def run_episode(env: SQLTextEnv, task: Dict, seed: int, model_fn: Callable, model_name: str = "") -> Dict:
    obs = env.reset(task["task_id"], seed=seed)
    messages = [
        {
            "role": "system",
            "content": "You are a SQLite expert. Return ONLY a single valid SQLite SELECT query, no explanation.",
        },
        {
            "role": "user",
            "content": f"{obs['schema']}\n\nQuestion: {obs['question']}",
        },
    ]

    trajectory = []
    final_sql = ""
    for attempt in range(1, obs["max_attempts"] + 1):
        sql = model_fn(messages, task)
        final_sql = sql
        step_res = env.step(sql)
        trajectory.append(
            {
                "attempt": attempt,
                "sql": sql,
                "step_ok": step_res["ok"],
                "step_error": step_res["error"],
            }
        )
        if step_res["ok"]:
            break
        messages.append({"role": "assistant", "content": sql})
        messages.append(
            {
                "role": "user",
                "content": f"Query failed with error: {step_res['error']}. Fix the SQLite SELECT query.",
            }
        )

    verdict = env.verify(final_sql)
    return {
        "task_id": task["task_id"],
        "model": model_name,
        "seed": seed,
        "question": obs["question"],
        "final_sql": final_sql,
        "trajectory": trajectory,
        "pass": verdict["pass"],
        "reason": verdict["reason"],
        "details": verdict["details"],
    }


def main():
    parser = argparse.ArgumentParser(description="Generate & filter synthetic SQL dataset.")
    parser.add_argument("--k", type=int, default=3, help="Rollouts per task.")
    parser.add_argument("--seed", type=int, default=42, help="Base seed.")
    parser.add_argument("--mock", action="store_true", help="Use mock model instead of LLM API.")
    parser.add_argument("--out-dir", type=str, default="data", help="Output directory.")
    args = parser.parse_args()

    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    env = SQLTextEnv(max_attempts=3)
    if args.mock:
        mock_fn = make_mock_model(args.seed)
        model_fn = mock_fn
        model_name = "mock"
    else:
        model_name = os.environ.get("MODEL_NAME", "qwen2.5:3b")
        model_fn = lambda msgs, _task: call_openai_compatible(msgs)

    all_runs = []
    for task_idx, task in enumerate(TASKS):
        for r in range(args.k):
            run_seed = args.seed + task_idx * 10 + r
            record = run_episode(env, task, seed=run_seed, model_fn=model_fn, model_name=model_name)
            all_runs.append(record)

    passed = [r for r in all_runs if r["pass"]]
    rejected = [r for r in all_runs if not r["pass"]]

    def _write_jsonl(path: Path, rows: List[Dict]):
        with path.open("w", encoding="utf-8") as f:
            for row in rows:
                f.write(json.dumps(row, ensure_ascii=False) + "\n")

    _write_jsonl(out_dir / "all_runs.jsonl", all_runs)
    _write_jsonl(out_dir / "dataset_pass.jsonl", passed)
    _write_jsonl(out_dir / "rejected_samples.jsonl", rejected)

    print(f"Model: {model_name}")
    print(f"Generated: {len(all_runs)} | PASS (kept): {len(passed)} | FAIL (rejected): {len(rejected)}")


if __name__ == "__main__":
    main()

