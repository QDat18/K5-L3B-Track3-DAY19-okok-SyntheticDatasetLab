"""Text-to-SQL environment and deterministic multi-seed verifier."""

import re
import sqlite3
from collections import Counter
from typing import Any, Dict, List, Optional, Tuple

from .db_builder import SCHEMA_DESCRIPTION, build_db
from .tasks import TASKS

FORBIDDEN_KEYWORDS = re.compile(
    r"\b(INSERT|UPDATE|DELETE|DROP|ALTER|CREATE|REPLACE|ATTACH|DETACH|PRAGMA|VACUUM)\b",
    re.IGNORECASE,
)

EXTRA_SEED_OFFSET_BASE = 10_000


def _strip_sql_markdown(sql: str) -> str:
    """Extract raw SQL if wrapped in markdown code fences."""
    cleaned = sql.strip()
    match = re.search(r"```(?:sql)?\s*(.*?)```", cleaned, re.DOTALL | re.IGNORECASE)
    if match:
        cleaned = match.group(1).strip()
    return cleaned.rstrip(";").strip()


def _is_safe_select(sql: str) -> Tuple[bool, str]:
    if not sql:
        return False, "empty_query"
    if ";" in sql:
        return False, "multiple_statements_not_allowed"
    if FORBIDDEN_KEYWORDS.search(sql):
        return False, "unsafe_query"
    upper = sql.lstrip().upper()
    if not (upper.startswith("SELECT") or upper.startswith("WITH")):
        return False, "only_select_allowed"
    return True, "ok"


def _run_query(conn: sqlite3.Connection, sql: str) -> Tuple[bool, List[str], List[Tuple[Any, ...]], str]:
    try:
        conn.execute("PRAGMA query_only = ON;")
        cursor = conn.execute(sql)
        columns = [desc[0] for desc in (cursor.description or [])]
        rows = cursor.fetchall()
        return True, columns, rows, ""
    except sqlite3.Error as exc:
        return False, [], [], str(exc)


class SQLTextEnv:
    """Environment for Text-to-SQL with multi-step error feedback and multi-seed verification."""

    def __init__(
        self,
        max_attempts: int = 3,
        verify_seed_offsets: Tuple[int, ...] = (0, 1000, 2000),
        max_extra_seeds: int = 5,
    ):
        self.max_attempts = max_attempts
        self.max_extra_seeds = max_extra_seeds
        self.verify_seed_offsets = verify_seed_offsets
        self._tasks_by_id = {t["task_id"]: t for t in TASKS}
        self._current_task: Optional[Dict[str, Any]] = None
        self._seed: int = 0
        self._attempts_left: int = max_attempts
        self._conn: Optional[sqlite3.Connection] = None

    def reset(self, task_id: str, seed: int = 42) -> Dict[str, Any]:
        if task_id not in self._tasks_by_id:
            raise ValueError(f"Unknown task_id: {task_id}")
        if self._conn is not None:
            self._conn.close()
        self._current_task = self._tasks_by_id[task_id]
        self._seed = seed
        self._attempts_left = self.max_attempts
        self._conn = build_db(seed)
        return {
            "task_id": task_id,
            "seed": seed,
            "question": self._current_task["question"],
            "schema": SCHEMA_DESCRIPTION,
            "max_attempts": self.max_attempts,
        }

    def step(self, raw_sql: str) -> Dict[str, Any]:
        if self._current_task is None or self._conn is None:
            raise RuntimeError("Call reset() before step().")
        if self._attempts_left <= 0:
            return {
                "ok": False,
                "rows": [],
                "columns": [],
                "error": "no_attempts_left",
                "attempts_left": 0,
            }

        self._attempts_left -= 1
        sql = _strip_sql_markdown(raw_sql)
        safe, reason = _is_safe_select(sql)
        if not safe:
            return {
                "ok": False,
                "rows": [],
                "columns": [],
                "error": reason,
                "attempts_left": self._attempts_left,
            }

        ok, cols, rows, err = _run_query(self._conn, sql)
        return {
            "ok": ok,
            "columns": cols,
            "rows": rows[:20],
            "error": err if not ok else "",
            "attempts_left": self._attempts_left,
        }

    def verify(self, raw_sql: str) -> Dict[str, Any]:
        """Verify SQL against reference SQL across multiple DB seeds to prevent hardcoding."""
        if self._current_task is None:
            raise RuntimeError("Call reset() before verify().")

        sql = _strip_sql_markdown(raw_sql)
        safe, reason = _is_safe_select(sql)
        if not safe:
            return {"pass": False, "reason": reason, "details": "Blocked by safety check."}

        ref_sql = self._current_task["reference_sql"].strip()
        ordered = self._current_task["ordered"]

        offsets = list(self.verify_seed_offsets)
        checked = 0
        saw_non_empty_ref = False
        while offsets:
            offset = offsets.pop(0)
            check_seed = self._seed + offset
            conn = build_db(check_seed)
            try:
                ref_ok, ref_cols, ref_rows, ref_err = _run_query(conn, ref_sql)
                if not ref_ok:
                    raise RuntimeError(f"Reference SQL failed on seed {check_seed}: {ref_err}")
                saw_non_empty_ref = saw_non_empty_ref or bool(ref_rows)

                cand_ok, cand_cols, cand_rows, cand_err = _run_query(conn, sql)
                if not cand_ok:
                    return {
                        "pass": False,
                        "reason": "syntax_or_runtime_error",
                        "details": f"Seed {check_seed}: {cand_err}",
                    }

                if len(cand_cols) != len(ref_cols):
                    return {
                        "pass": False,
                        "reason": "wrong_columns",
                        "details": f"Seed {check_seed}: expected {len(ref_cols)} columns, got {len(cand_cols)}.",
                    }

                if ordered:
                    if cand_rows != ref_rows:
                        return {
                            "pass": False,
                            "reason": "wrong_rows_or_order",
                            "details": f"Seed {check_seed}: expected {ref_rows[:5]}, got {cand_rows[:5]}.",
                        }
                else:
                    if Counter(cand_rows) != Counter(ref_rows):
                        return {
                            "pass": False,
                            "reason": "wrong_rows",
                            "details": f"Seed {check_seed}: row multiset mismatch.",
                        }
            finally:
                conn.close()
            checked += 1

            # Guard against degenerate checks: if every seed so far had an empty reference answer,
            # an always-empty query (e.g. "... WHERE 1=0") would match. Keep checking extra hidden
            # seeds until at least one non-empty reference result has been compared.
            if not offsets and not saw_non_empty_ref:
                if checked >= len(self.verify_seed_offsets) + self.max_extra_seeds:
                    return {
                        "pass": False,
                        "reason": "degenerate_reference_empty",
                        "details": f"Reference result empty on all {checked} checked seeds.",
                    }
                offsets.append(EXTRA_SEED_OFFSET_BASE + checked * 1000)

        return {
            "pass": True,
            "reason": "pass",
            "details": f"Matched reference on {checked} seeds.",
        }

