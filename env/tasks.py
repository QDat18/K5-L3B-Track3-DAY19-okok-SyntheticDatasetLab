"""Task definitions with reference SQL queries of medium difficulty."""

TASKS = [
    {
        "task_id": "top_cities_completed_orders",
        "question": "Liệt kê thành phố (city) và số lượng đơn hàng đã hoàn thành (status = 'completed') của mỗi thành phố, sắp xếp giảm dần theo số đơn hàng, sau đó tăng dần theo tên thành phố.",
        "ordered": True,
        "reference_sql": """
            SELECT c.city, COUNT(o.order_id) AS completed_count
            FROM customers c
            JOIN orders o ON c.customer_id = o.customer_id
            WHERE o.status = 'completed'
            GROUP BY c.city
            ORDER BY completed_count DESC, c.city ASC
        """,
    },
    {
        "task_id": "vip_customers_no_cancelled",
        "question": "Tìm tên (name) của các khách hàng hạng 'vip' chưa từng có bất kỳ đơn hàng nào bị hủy (status = 'cancelled').",
        "ordered": False,
        "reference_sql": """
            SELECT c.name
            FROM customers c
            WHERE c.tier = 'vip'
              AND NOT EXISTS (
                  SELECT 1 FROM orders o
                  WHERE o.customer_id = c.customer_id AND o.status = 'cancelled'
              )
        """,
    },
    {
        "task_id": "revenue_by_category",
        "question": "Tính tổng doanh thu (quantity * price) theo từng danh mục sản phẩm (category), chỉ tính các đơn hàng có status = 'completed'. Trả về category và tổng doanh thu.",
        "ordered": False,
        "reference_sql": """
            SELECT p.category, SUM(oi.quantity * p.price) AS total_revenue
            FROM order_items oi
            JOIN orders o ON oi.order_id = o.order_id
            JOIN products p ON oi.product_id = p.product_id
            WHERE o.status = 'completed'
            GROUP BY p.category
        """,
    },
    {
        "task_id": "customers_spent_over_threshold",
        "question": "Liệt kê customer_id và tổng tiền đã chi tiêu (chỉ tính đơn 'completed') của những khách hàng có tổng chi tiêu lớn hơn 3000000.",
        "ordered": False,
        "reference_sql": """
            SELECT o.customer_id, SUM(oi.quantity * p.price) AS total_spent
            FROM orders o
            JOIN order_items oi ON o.order_id = oi.order_id
            JOIN products p ON oi.product_id = p.product_id
            WHERE o.status = 'completed'
            GROUP BY o.customer_id
            HAVING SUM(oi.quantity * p.price) > 3000000
        """,
    },
    {
        "task_id": "top3_products_by_quantity",
        "question": "Tìm 3 sản phẩm (trả về product_id và name) có tổng số lượng bán ra (quantity) cao nhất trong các đơn 'completed'. Sắp xếp giảm dần theo tổng số lượng, nếu bằng nhau thì tăng dần theo product_id.",
        "ordered": True,
        "reference_sql": """
            SELECT p.product_id, p.name
            FROM products p
            JOIN order_items oi ON p.product_id = oi.product_id
            JOIN orders o ON oi.order_id = o.order_id
            WHERE o.status = 'completed'
            GROUP BY p.product_id, p.name
            ORDER BY SUM(oi.quantity) DESC, p.product_id ASC
            LIMIT 3
        """,
    },
    {
        "task_id": "customers_zero_orders",
        "question": "Tìm tên (name) của tất cả khách hàng chưa từng đặt đơn hàng nào.",
        "ordered": False,
        "reference_sql": """
            SELECT c.name
            FROM customers c
            LEFT JOIN orders o ON c.customer_id = o.customer_id
            WHERE o.order_id IS NULL
        """,
    },
    {
        "task_id": "march_2026_orders_count",
        "question": "Đếm số đơn hàng được đặt trong tháng 3 năm 2026 (order_date từ '2026-03-01' đến '2026-03-31') theo từng status. Trả về status và số lượng đơn.",
        "ordered": False,
        "reference_sql": """
            SELECT o.status, COUNT(*) AS order_count
            FROM orders o
            WHERE o.order_date >= '2026-03-01' AND o.order_date <= '2026-03-31'
            GROUP BY o.status
        """,
    },
    {
        "task_id": "distinct_buyers_per_category",
        "question": "Đếm số lượng khách hàng duy nhất (không tính trùng lặp) đã từng mua sản phẩm thuộc mỗi danh mục (category) trong các đơn 'completed'. Trả về category và số khách hàng.",
        "ordered": False,
        "reference_sql": """
            SELECT p.category, COUNT(DISTINCT o.customer_id) AS distinct_buyers
            FROM products p
            JOIN order_items oi ON p.product_id = oi.product_id
            JOIN orders o ON oi.order_id = o.order_id
            WHERE o.status = 'completed'
            GROUP BY p.category
        """,
    },
    {
        "task_id": "avg_order_value_by_tier",
        "question": "Tính giá trị trung bình của mỗi đơn hàng 'completed' (làm tròn 2 chữ số thập phân bằng ROUND(..., 2)) theo từng hạng khách hàng (tier). Trả về tier và giá trị trung bình.",
        "ordered": False,
        "reference_sql": """
            WITH order_totals AS (
                SELECT o.order_id, o.customer_id, SUM(oi.quantity * p.price) AS total_amount
                FROM orders o
                JOIN order_items oi ON o.order_id = oi.order_id
                JOIN products p ON oi.product_id = p.product_id
                WHERE o.status = 'completed'
                GROUP BY o.order_id, o.customer_id
            )
            SELECT c.tier, ROUND(AVG(ot.total_amount), 2) AS avg_order_value
            FROM order_totals ot
            JOIN customers c ON ot.customer_id = c.customer_id
            GROUP BY c.tier
        """,
    },
    {
        "task_id": "products_never_completed",
        "question": "Tìm product_id và name của các sản phẩm chưa từng xuất hiện trong bất kỳ đơn hàng 'completed' nào.",
        "ordered": False,
        "reference_sql": """
            SELECT p.product_id, p.name
            FROM products p
            WHERE NOT EXISTS (
                SELECT 1
                FROM order_items oi
                JOIN orders o ON oi.order_id = o.order_id
                WHERE oi.product_id = p.product_id AND o.status = 'completed'
            )
        """,
    },
    # --- Harder tasks: natural-language questions without formula hints, each with a common trap ---
    {
        # Trap: integer division (cancelled / total = 0 in SQLite) and forgetting to round.
        "task_id": "cancel_rate_by_city",
        "question": "Với mỗi thành phố, tỉ lệ phần trăm đơn hàng bị hủy trên tổng số đơn hàng của khách ở thành phố đó là bao nhiêu? Làm tròn 2 chữ số thập phân. Trả về thành phố và tỉ lệ.",
        "ordered": False,
        "reference_sql": """
            SELECT c.city,
                   ROUND(100.0 * SUM(CASE WHEN o.status = 'cancelled' THEN 1 ELSE 0 END) / COUNT(*), 2) AS cancel_rate
            FROM customers c
            JOIN orders o ON c.customer_id = o.customer_id
            GROUP BY c.city
        """,
    },
    {
        # Trap: ties between customers, cities with no completed orders, returning several rows per city.
        "task_id": "top_spender_per_city",
        "question": "Ở mỗi thành phố, khách hàng nào chi tiêu nhiều nhất (chỉ tính đơn đã hoàn thành)? Nếu bằng nhau thì chọn khách có customer_id nhỏ hơn. Trả về thành phố, tên khách và số tiền, sắp xếp theo tên thành phố.",
        "ordered": True,
        "reference_sql": """
            WITH spend AS (
                SELECT c.city, c.customer_id, c.name, SUM(oi.quantity * p.price) AS total_spent
                FROM customers c
                JOIN orders o ON c.customer_id = o.customer_id
                JOIN order_items oi ON o.order_id = oi.order_id
                JOIN products p ON oi.product_id = p.product_id
                WHERE o.status = 'completed'
                GROUP BY c.city, c.customer_id, c.name
            ),
            ranked AS (
                SELECT city, name, total_spent,
                       ROW_NUMBER() OVER (PARTITION BY city ORDER BY total_spent DESC, customer_id ASC) AS rn
                FROM spend
            )
            SELECT city, name, total_spent
            FROM ranked
            WHERE rn = 1
            ORDER BY city
        """,
    },
    {
        # Trap: month formatting, running total, ordering.
        "task_id": "monthly_revenue_running_total",
        "question": "Doanh thu từ các đơn đã hoàn thành theo từng tháng (dạng 'YYYY-MM') là bao nhiêu, và doanh thu cộng dồn từ đầu năm đến hết tháng đó? Trả về tháng, doanh thu tháng, doanh thu cộng dồn, sắp xếp theo tháng tăng dần.",
        "ordered": True,
        "reference_sql": """
            WITH monthly AS (
                SELECT strftime('%Y-%m', o.order_date) AS month, SUM(oi.quantity * p.price) AS revenue
                FROM orders o
                JOIN order_items oi ON o.order_id = oi.order_id
                JOIN products p ON oi.product_id = p.product_id
                WHERE o.status = 'completed'
                GROUP BY month
            )
            SELECT month, revenue, SUM(revenue) OVER (ORDER BY month) AS running_total
            FROM monthly
            ORDER BY month
        """,
    },
    {
        # Trap: "all orders completed" (not "has a completed order"); customers with no orders must be excluded.
        "task_id": "customers_only_completed_orders",
        "question": "Những khách hàng nào đã đặt hàng và mọi đơn hàng của họ đều đã hoàn thành? Trả về tên khách hàng.",
        "ordered": False,
        "reference_sql": """
            SELECT c.name
            FROM customers c
            JOIN orders o ON c.customer_id = o.customer_id
            GROUP BY c.customer_id, c.name
            HAVING SUM(CASE WHEN o.status <> 'completed' THEN 1 ELSE 0 END) = 0
        """,
    },
    {
        # Trap: counting distinct categories per order, then counting orders (two-level aggregation).
        "task_id": "multi_category_orders_by_status",
        "question": "Có bao nhiêu đơn hàng chứa sản phẩm thuộc từ 2 danh mục trở lên, tính riêng theo từng trạng thái đơn? Trả về trạng thái và số đơn.",
        "ordered": False,
        "reference_sql": """
            SELECT o.status, COUNT(*) AS order_count
            FROM orders o
            WHERE (
                SELECT COUNT(DISTINCT p.category)
                FROM order_items oi
                JOIN products p ON oi.product_id = p.product_id
                WHERE oi.order_id = o.order_id
            ) >= 2
            GROUP BY o.status
        """,
    },
]
