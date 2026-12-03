"""Deterministic SQLite database builder for Text-to-SQL environment."""

import random
import sqlite3
from datetime import date, timedelta

SCHEMA_SQL = """
CREATE TABLE customers (
    customer_id INTEGER PRIMARY KEY,
    name TEXT NOT NULL,
    city TEXT NOT NULL,
    tier TEXT NOT NULL
);

CREATE TABLE products (
    product_id INTEGER PRIMARY KEY,
    name TEXT NOT NULL,
    category TEXT NOT NULL,
    price INTEGER NOT NULL
);

CREATE TABLE orders (
    order_id INTEGER PRIMARY KEY,
    customer_id INTEGER NOT NULL,
    order_date TEXT NOT NULL,
    status TEXT NOT NULL,
    FOREIGN KEY (customer_id) REFERENCES customers(customer_id)
);

CREATE TABLE order_items (
    item_id INTEGER PRIMARY KEY,
    order_id INTEGER NOT NULL,
    product_id INTEGER NOT NULL,
    quantity INTEGER NOT NULL,
    FOREIGN KEY (order_id) REFERENCES orders(order_id),
    FOREIGN KEY (product_id) REFERENCES products(product_id)
);
"""

SCHEMA_DESCRIPTION = """Tables:
- customers(customer_id INTEGER, name TEXT, city TEXT, tier TEXT ['standard', 'gold', 'vip'])
- products(product_id INTEGER, name TEXT, category TEXT ['electronics', 'books', 'home', 'fashion'], price INTEGER)
- orders(order_id INTEGER, customer_id INTEGER, order_date TEXT 'YYYY-MM-DD', status TEXT ['completed', 'cancelled', 'pending'])
- order_items(item_id INTEGER, order_id INTEGER, product_id INTEGER, quantity INTEGER)"""


def build_db(seed: int) -> sqlite3.Connection:
    """Create an in-memory SQLite database populated deterministically from seed."""
    rng = random.Random(seed)
    conn = sqlite3.connect(":memory:")
    conn.executescript(SCHEMA_SQL)

    cities = ["Hanoi", "HCMC", "Danang", "Haiphong", "Cantho"]
    tiers = ["standard", "gold", "vip"]
    customers = [
        (
            i,
            f"Customer_{i}",
            rng.choice(cities),
            rng.choice(tiers),
        )
        for i in range(1, 16)
    ]
    conn.executemany("INSERT INTO customers VALUES (?, ?, ?, ?)", customers)

    categories = ["electronics", "books", "home", "fashion"]
    products = [
        (
            i,
            f"Product_{i}",
            rng.choice(categories),
            rng.randint(50, 500) * 1000,
        )
        for i in range(1, 13)
    ]
    conn.executemany("INSERT INTO products VALUES (?, ?, ?, ?)", products)

    # Seed-dependent "cold" products that never appear in completed orders, so tasks such as
    # products_never_completed always have a non-empty answer that also changes between seeds
    # (an always-empty answer would let "SELECT ... WHERE 1=0" pass the verifier).
    cold_rng = random.Random(seed * 7919 + 17)
    cold_pids = set(cold_rng.sample(range(1, 13), cold_rng.randint(1, 3)))
    warm_pids = [pid for pid in range(1, 13) if pid not in cold_pids]

    start_date = date(2026, 1, 1)
    statuses = ["completed", "completed", "completed", "cancelled", "pending"]
    orders = []
    # Leave customer 15 without orders on some seeds to test LEFT JOIN / NULL cases
    active_customer_ids = list(range(1, 15))
    for oid in range(1, 31):
        cid = rng.choice(active_customer_ids)
        odate = (start_date + timedelta(days=rng.randint(0, 120))).isoformat()
        status = rng.choice(statuses)
        orders.append((oid, cid, odate, status))
    conn.executemany("INSERT INTO orders VALUES (?, ?, ?, ?)", orders)

    items = []
    item_id = 1
    for oid, _cid, _odate, status in orders:
        n_items = rng.randint(1, 3)
        pool = warm_pids if status == "completed" else range(1, 13)
        chosen_pids = rng.sample(pool, n_items)
        for pid in chosen_pids:
            qty = rng.randint(1, 5)
            items.append((item_id, oid, pid, qty))
            item_id += 1
    conn.executemany("INSERT INTO order_items VALUES (?, ?, ?, ?)", items)
    conn.commit()
    return conn

