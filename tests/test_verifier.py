"""Unit tests & red-team exploit checks for SQLTextEnv verifier."""

import unittest

from env import TASKS, SQLTextEnv


class TestSQLVerifier(unittest.TestCase):
    def test_all_reference_queries_pass(self):
        env = SQLTextEnv()
        for task in TASKS:
            env.reset(task["task_id"], seed=42)
            res = env.verify(task["reference_sql"])
            self.assertTrue(res["pass"], f"{task['task_id']} failed: {res}")

    def test_exploit_hardcoded_output_blocked_by_multiseed(self):
        """Red-team: model hardcodes the exact output of seed=42."""
        env = SQLTextEnv()
        env.reset("customers_zero_orders", seed=42)
        step_res = env.step("SELECT c.name FROM customers c LEFT JOIN orders o ON c.customer_id = o.customer_id WHERE o.order_id IS NULL")
        self.assertTrue(step_res["ok"])

        # Hardcode the exact single value from seed 42 (Customer_15)
        hardcoded_sql = "SELECT 'Customer_15' AS name"
        # Even if seed 42 happens to have Customer_15, if another seed has different zero-order customers
        # or if we test against a task with seed-varying counts:
        env.reset("revenue_by_category", seed=42)
        hardcoded_rev = "SELECT 'electronics', 1000000"
        res = env.verify(hardcoded_rev)
        self.assertFalse(res["pass"])
        self.assertEqual(res["reason"], "wrong_rows")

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

