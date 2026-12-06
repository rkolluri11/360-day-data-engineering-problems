"""Day 52, problem 5: reconcile two sources - SQL flags, humans decide.

online_orders plus store_orders is 8 rows, $86,000. Orders is 8
rows, $81,000. Counts match; totals differ by $5,000. Two sources
that agree on the count and disagree on the money - that is the
reconciliation check doing its job.

The suspect: Frank Lopez, $5,000, 2026-02-02 - in both files.
UNION ALL counts it twice (8 rows); UNION counts it once (7).
Two real purchases, or one counted twice? SQL cannot answer
that - it can only show that the same customer, amount and date
appears in both sources, and that the $5,000 gap is exactly that
row. The check's verdict is MISMATCH, and the decision - keep
both, or drop one - belongs to a human who knows whether Frank
bought twice.
"""

from __future__ import annotations

import sqlite3


def source_totals(conn: sqlite3.Connection) -> dict[str, int]:
    """Each source on its own: online 4 rows $57,000, store 4 rows
    $29,000, combined 8 rows $86,000, orders 8 rows $81,000."""
    online = conn.execute(
        "SELECT COUNT(*), SUM(amount) FROM online_orders"
    ).fetchone()
    store = conn.execute(
        "SELECT COUNT(*), SUM(amount) FROM store_orders"
    ).fetchone()
    orders = conn.execute("SELECT COUNT(*), SUM(amount) FROM orders").fetchone()
    return {
        "online_rows": online[0],
        "online_total": online[1],
        "store_rows": store[0],
        "store_total": store[1],
        "combined_rows": online[0] + store[0],
        "combined_total": online[1] + store[1],
        "orders_rows": orders[0],
        "orders_total": orders[1],
    }


def reconcile(conn: sqlite3.Connection) -> dict[str, int | str]:
    """Compare the two sources against orders: counts match (diff 0),
    totals differ by $5,000 - verdict MISMATCH, investigate."""
    totals = source_totals(conn)
    row_diff = totals["combined_rows"] - totals["orders_rows"]
    total_diff = totals["combined_total"] - totals["orders_total"]
    verdict = "MATCH" if row_diff == 0 and total_diff == 0 else "MISMATCH"
    return {
        "combined_rows": totals["combined_rows"],
        "orders_rows": totals["orders_rows"],
        "row_diff": row_diff,
        "combined_total": totals["combined_total"],
        "orders_total": totals["orders_total"],
        "total_diff": total_diff,
        "verdict": verdict,
    }


def union_vs_union_all(conn: sqlite3.Connection) -> tuple[int, int]:
    """(UNION ALL rows, UNION rows) across the two sources: (8, 7).

    The gap of 1 is the Frank Lopez $5,000 row appearing in both.
    """
    union_all = conn.execute(
        "SELECT COUNT(*) FROM (SELECT customer, amount, order_date "
        "FROM online_orders UNION ALL SELECT customer, amount, "
        "order_date FROM store_orders)"
    ).fetchone()[0]
    union = conn.execute(
        "SELECT COUNT(*) FROM (SELECT customer, amount, order_date "
        "FROM online_orders UNION SELECT customer, amount, "
        "order_date FROM store_orders)"
    ).fetchone()[0]
    return (union_all, union)


def duplicate_source_rows(conn: sqlite3.Connection) -> list[tuple[str, int, str, int]]:
    """Rows appearing in both sources: Frank Lopez, $5,000,
    2026-02-02, twice."""
    rows = conn.execute(
        "SELECT customer, amount, order_date, COUNT(*) c FROM "
        "(SELECT customer, amount, order_date FROM online_orders "
        "UNION ALL SELECT customer, amount, order_date FROM store_orders) "
        "GROUP BY customer, amount, order_date HAVING c > 1"
    ).fetchall()
    return [tuple(r) for r in rows]
