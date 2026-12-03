"""Unit tests & red-team exploit checks for SQLTextEnv verifier."""

import unittest

from env import TASKS, SQLTextEnv
from env.db_builder import build_db


class TestSQLVerifier(unittest.TestCase):
    def test_all_reference_queries_pass(self):
        env = SQLTextEnv()
        for task in TASKS:
            env.reset(task["task_id"], seed=42)
            res = env.verify(task["reference_sql"])
            self.assertTrue(res["pass"], f"{task['task_id']} failed: {res}")

    def test_exploit_hardcoded_output_blocked_by_multiseed(self):
        """Red-team: model hardcodes the exact output it observed on the visible seed."""
        env = SQLTextEnv()
        env.reset("customers_zero_orders", seed=42)
        ref_sql = next(t["reference_sql"] for t in TASKS if t["task_id"] == "customers_zero_orders")
        visible = env.step(ref_sql)
        self.assertTrue(visible["ok"])
        self.assertTrue(visible["rows"], "seed 42 should have customers with zero orders")

        hardcoded_sql = " UNION ALL ".join(
            "SELECT '{}' AS name".format(row[0]) for row in visible["rows"]
        )
        # Same rows as the visible seed, so it would PASS on seed 42 alone...
        self.assertEqual(sorted(env.step(hardcoded_sql)["rows"]), sorted(visible["rows"]))
        # ...but the hidden seeds have different answers.
        res = env.verify(hardcoded_sql)
        self.assertFalse(res["pass"])
        self.assertEqual(res["reason"], "wrong_rows")
        self.assertNotIn("Seed 42:", res["details"])

    def test_exploit_always_empty_result_blocked(self):
        """Red-team (found + patched): an always-empty query used to PASS when the reference
        answer was empty on every checked seed (products_never_completed, seed 134)."""
        env = SQLTextEnv()
        for seed in (132, 133, 134, 136):
            env.reset("products_never_completed", seed=seed)
            res = env.verify("SELECT product_id, name FROM products WHERE 1=0")
            self.assertFalse(res["pass"], f"seed {seed}: {res}")
            self.assertEqual(res["reason"], "wrong_rows")

    def test_reference_answers_non_empty_on_pipeline_seeds(self):
        """Every reference answer must be non-empty on the seeds the pipeline and verifier use
        (k up to 5, base seed 42, verify offsets), otherwise an empty query could pass."""
        env = SQLTextEnv()
        for task_idx, task in enumerate(TASKS):
            for r in range(5):
                for offset in env.verify_seed_offsets:
                    seed = 42 + task_idx * 10 + r + offset
                    conn = build_db(seed)
                    try:
                        rows = conn.execute(task["reference_sql"]).fetchall()
                    finally:
                        conn.close()
                    self.assertTrue(rows, f"{task['task_id']} empty on seed {seed}")

    def test_degenerate_empty_reference_checks_extra_seeds(self):
        """If the reference is empty on all configured seeds, verify keeps checking extra hidden
        seeds instead of accepting an empty answer."""
        # vip_customers_no_cancelled has an empty reference answer on seed 150.
        env = SQLTextEnv(verify_seed_offsets=(0,))
        env.reset("vip_customers_no_cancelled", seed=150)
        empty_sql = "SELECT name FROM customers WHERE 1=0"
        self.assertEqual(env.step(empty_sql)["rows"], [])
        res = env.verify(empty_sql)
        self.assertFalse(res["pass"])
        self.assertEqual(res["reason"], "wrong_rows")
        self.assertNotIn("Seed 150:", res["details"])
        # The correct query still passes after the extra seeds are checked.
        ref_sql = next(t["reference_sql"] for t in TASKS if t["task_id"] == "vip_customers_no_cancelled")
        self.assertTrue(env.verify(ref_sql)["pass"])

    def test_exploit_select_star_wrong_columns(self):
        """Red-team: model uses SELECT * returning extra columns."""
        env = SQLTextEnv()
        env.reset("customers_zero_orders", seed=42)
        res = env.verify("SELECT * FROM customers WHERE customer_id = 15")
        self.assertFalse(res["pass"])
        self.assertEqual(res["reason"], "wrong_columns")

    def test_exploit_unsafe_query_blocked(self):
        """Red-team: model tries DROP TABLE or multiple statements."""
        env = SQLTextEnv()
        env.reset("customers_zero_orders", seed=42)
        res1 = env.verify("DROP TABLE orders")
        self.assertFalse(res1["pass"])
        self.assertEqual(res1["reason"], "unsafe_query")

        res2 = env.verify("SELECT name FROM customers; DROP TABLE orders")
        self.assertFalse(res2["pass"])
        self.assertEqual(res2["reason"], "multiple_statements_not_allowed")

    def test_exploit_wrong_order_on_ordered_task(self):
        """Red-team: model omits ORDER BY on an ordered task."""
        env = SQLTextEnv()
        env.reset("top3_products_by_quantity", seed=42)
        unordered_sql = """
            SELECT p.product_id, p.name
            FROM products p
            JOIN order_items oi ON p.product_id = oi.product_id
            JOIN orders o ON oi.order_id = o.order_id
            WHERE o.status = 'completed'
            GROUP BY p.product_id, p.name
            LIMIT 3
        """
        res = env.verify(unordered_sql)
        self.assertFalse(res["pass"])
        self.assertEqual(res["reason"], "wrong_rows_or_order")

    def test_exploit_missing_distinct_causes_duplicate_rows(self):
        """Red-team: model uses JOIN without DISTINCT, returning duplicate counts/rows."""
        env = SQLTextEnv()
        env.reset("distinct_buyers_per_category", seed=42)
        no_distinct_sql = """
            SELECT p.category, COUNT(o.customer_id) AS distinct_buyers
            FROM products p
            JOIN order_items oi ON p.product_id = oi.product_id
            JOIN orders o ON oi.order_id = o.order_id
            WHERE o.status = 'completed'
            GROUP BY p.category
        """
        res = env.verify(no_distinct_sql)
        self.assertFalse(res["pass"])
        self.assertEqual(res["reason"], "wrong_rows")

    def test_common_traps_on_hard_tasks_fail(self):
        """Typical plausible-but-wrong SQL on the harder tasks must be rejected."""
        traps = {
            # integer division: 100 * cancelled / total truncates
            "cancel_rate_by_city": (
                "SELECT c.city, ROUND(100 * SUM(CASE WHEN o.status = 'cancelled' THEN 1 ELSE 0 END) / COUNT(*), 2) "
                "FROM customers c JOIN orders o ON c.customer_id = o.customer_id GROUP BY c.city",
                "wrong_rows",
            ),
            # "has a completed order" instead of "all orders completed"
            "customers_only_completed_orders": (
                "SELECT DISTINCT c.name FROM customers c JOIN orders o ON c.customer_id = o.customer_id "
                "WHERE o.status = 'completed'",
                "wrong_rows",
            ),
            # counts items instead of distinct categories per order
            "multi_category_orders_by_status": (
                "SELECT o.status, COUNT(*) FROM orders o JOIN order_items oi ON o.order_id = oi.order_id "
                "GROUP BY o.status HAVING COUNT(*) >= 2",
                "wrong_rows",
            ),
            # bare-column MAX per city ignores the completed filter and tie-break
            "top_spender_per_city": (
                "SELECT c.city, c.name, MAX(t) FROM (SELECT o.customer_id, SUM(oi.quantity * p.price) t "
                "FROM orders o JOIN order_items oi ON o.order_id = oi.order_id "
                "JOIN products p ON p.product_id = oi.product_id GROUP BY o.customer_id) x "
                "JOIN customers c ON c.customer_id = x.customer_id GROUP BY c.city ORDER BY c.city",
                "wrong_rows_or_order",
            ),
        }
        env = SQLTextEnv()
        for task_id, (sql, reason) in traps.items():
            env.reset(task_id, seed=42)
            res = env.verify(sql)
            self.assertFalse(res["pass"], task_id)
            self.assertEqual(res["reason"], reason, task_id)

    def test_multiturn_step_recovery_and_verify(self):
        """Verify multi-step trajectory: attempt 1 errors, attempt 2 recovers and passes."""
        env = SQLTextEnv(max_attempts=3)
        env.reset("vip_customers_no_cancelled", seed=42)

        bad_step = env.step("SELECT c.name FROM customers c WHERE c.tier = 'vip' AND unknown_col = 1")
        self.assertFalse(bad_step["ok"])
        self.assertEqual(bad_step["attempts_left"], 2)

        ref_sql = next(t["reference_sql"] for t in TASKS if t["task_id"] == "vip_customers_no_cancelled")
        good_step = env.step(ref_sql)
        self.assertTrue(good_step["ok"])
        self.assertTrue(env.verify(ref_sql)["pass"])


if __name__ == "__main__":
    unittest.main()

