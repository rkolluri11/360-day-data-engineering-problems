"""Day 51, problem 1: the repeated query - CREATE VIEW.

The beginner foothold. Every sales report retypes the same join:
orders to employees, grouped by seller and region, COUNT and SUM.
Retype it five times and the fifth copy has a typo - then two
teams argue over two different totals for a week.

CREATE VIEW seller_region_sales AS ... saves the query once. The
view is one source of truth: every report reads the same saved
query, so every report agrees. Six rows, $81,000 - and note the
David/West row: COUNT(*) is 1 but SUM is NULL, because order 7
is a pending quote with a NULL amount. COUNT counts the row; SUM
ignores the NULL. The view does not hide that; it shows it.
"""

from __future__ import annotations

import sqlite3

VIEW_NAME = "seller_region_sales"

VIEW_SQL = """CREATE VIEW seller_region_sales AS
SELECT e.name AS seller, o.region,
COUNT(*) AS orders, SUM(o.amount) AS total
FROM orders o JOIN employees e
ON o.employee_id = e.id
GROUP BY e.name, o.region"""


def create_seller_region_sales_view(conn: sqlite3.Connection) -> None:
    """Save the seller/region sales query once, as a view."""
    conn.execute(VIEW_SQL)
    conn.commit()


def view_exists(conn: sqlite3.Connection, name: str = VIEW_NAME) -> bool:
    """True when the view is recorded in sqlite_master."""
    row = conn.execute(
        "SELECT COUNT(*) FROM sqlite_master "
        "WHERE type = 'view' AND name = ?",
        (name,),
    ).fetchone()
    return row[0] == 1


def view_rows(conn: sqlite3.Connection) -> list[tuple[str, str, int, int | None]]:
    """Every view row, ordered by seller then region: 6 rows."""
    rows = conn.execute(
        "SELECT seller, region, orders, total FROM seller_region_sales "
        "ORDER BY seller, region"
    ).fetchall()
    return [tuple(r) for r in rows]


def view_total(conn: sqlite3.Connection) -> int:
    """Total dollars across the view: $81,000 (the NULL is ignored)."""
    return conn.execute("SELECT SUM(total) FROM seller_region_sales").fetchone()[0]


def view_row_count(conn: sqlite3.Connection) -> int:
    """Rows in the view: 6."""
    return conn.execute("SELECT COUNT(*) FROM seller_region_sales").fetchone()[0]
