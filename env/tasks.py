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
]

