"""Day 51, problem 2: a view is a saved query, not saved results.

Insert a row and the view moves with it - nothing is copied,
nothing goes stale, because the view re-runs its query on every
read. Order 9 (David, East, $11,000) lands and David/East goes
from 2 rows / $20,000 to 3 rows / $31,000; the total goes from
$81,000 to $92,000. That is the whole point of a view: the
playlist changes when the library changes.

The limit: a view takes no parameters. It is a table-shaped
thing, not a function - calling seller_region_sales('East') fails
with 'no such function'. Filter with WHERE, the way you would
filter any table.
"""

from __future__ import annotations

import sqlite3

from problem_01_create_view import create_seller_region_sales_view


def insert_order(
    conn: sqlite3.Connection,
    order_id: int,
    employee_id: int,
    region: str,
    amount: int | None,
    order_date: str,
) -> None:
    """Insert one order into the orders table."""
    conn.execute(
        "INSERT INTO orders VALUES (?, ?, ?, ?, ?)",
        (order_id, employee_id, region, amount, order_date),
    )
    conn.commit()


def call_view_as_function(conn: sqlite3.Connection, region: str = "East"):
    """Try to call the view like a function. Raises - a view is
    not a function, and SQLite says so."""
    return conn.execute(
        "SELECT seller_region_sales(?)", (region,)
    ).fetchall()


def filter_view(
    conn: sqlite3.Connection, region: str
) -> list[tuple[str, int, int | None]]:
    """The right way to parameterize a view: filter it with WHERE."""
    rows = conn.execute(
        "SELECT seller, orders, total FROM seller_region_sales "
        "WHERE region = ? ORDER BY seller",
        (region,),
    ).fetchall()
    return [tuple(r) for r in rows]


def david_east(conn: sqlite3.Connection) -> tuple[int, int | None]:
    """David Kim's East row: (orders, total)."""
    return conn.execute(
        "SELECT orders, total FROM seller_region_sales "
        "WHERE seller = 'David Kim' AND region = 'East'"
    ).fetchone()
