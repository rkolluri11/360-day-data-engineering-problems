"""Day 56, problem 1: the rerun problem - the same INSERT twice.

The beginner foothold. Idempotent, in plain words: running the
same load twice leaves the table exactly as one run left it. A
plain INSERT INTO ... SELECT is not idempotent - it appends, so a
retry after a timeout, a scheduler double-fire, or an operator
re-running a "failed" job that actually succeeded doubles the
table: src_sales has 9 orders / $98,000, and two naive loads land
18 rows / $196,000. The source never changed; only the number of
runs did. Every pattern in this folder exists to make the second
run a no-op.
"""

from __future__ import annotations

import sqlite3


def source_totals(conn: sqlite3.Connection) -> tuple[int, int]:
    """(9, 98000): the source extract - 3 days, 3 orders a day."""
    return conn.execute(
        "SELECT COUNT(*), SUM(amount) FROM src_sales"
    ).fetchone()


def naive_load(conn: sqlite3.Connection) -> None:
    """The append-only load. Creates fact_sales_naive if needed and
    INSERTs the whole extract. Safe exactly once."""
    conn.execute(
        "CREATE TABLE IF NOT EXISTS fact_sales_naive ("
        "order_id INTEGER, sale_date TEXT, seller TEXT, amount INTEGER)"
    )
    conn.execute(
        "INSERT INTO fact_sales_naive SELECT * FROM src_sales"
    )


def naive_totals(conn: sqlite3.Connection) -> tuple[int, int]:
    """(rows, amount) currently in the naive target."""
    return conn.execute(
        "SELECT COUNT(*), SUM(amount) FROM fact_sales_naive"
    ).fetchone()


def totals_after_two_naive_runs(conn: sqlite3.Connection) -> tuple[int, int]:
    """Run the naive load twice on a fresh target: (18, 196000).
    Doubled - the rerun problem in one tuple."""
    conn.execute("DROP TABLE IF EXISTS fact_sales_naive")
    naive_load(conn)
    naive_load(conn)
    return naive_totals(conn)
