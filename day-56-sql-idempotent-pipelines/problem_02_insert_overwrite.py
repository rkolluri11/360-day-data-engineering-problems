"""Day 56, problem 2: insert-overwrite - replace exactly one slice.

Delete-then-insert by partition (here: one sale_date) is the
workhorse idempotent pattern. The corrected Mar 2 batch re-sends
the whole day: Frank's order fixed $5,000 -> $5,500, plus one late
$4,000 order - 4 rows / $24,500 replacing 3 rows / $20,000. Load
it as DELETE the Mar 2 slice, INSERT the batch, in one
transaction: the fact goes 9 rows / $98,000 -> 10 rows /
$102,500, and Mar 1 ($52,000) and Mar 3 ($26,000) are never
touched. Run the same overwrite again and nothing changes - that
is the point. In Spark/BigQuery spelling this is INSERT OVERWRITE
PARTITION; the SQL shape is identical.
"""

from __future__ import annotations

import sqlite3

CORRECTED_DATE = "2026-03-02"


def initial_load(conn: sqlite3.Connection) -> None:
    """Fresh fact_sales from the source extract: 9 rows / $98,000."""
    conn.execute("DROP TABLE IF EXISTS fact_sales")
    conn.execute(
        "CREATE TABLE fact_sales ("
        "order_id INTEGER PRIMARY KEY, sale_date TEXT NOT NULL, "
        "seller TEXT NOT NULL, amount INTEGER NOT NULL)"
    )
    conn.execute("INSERT INTO fact_sales SELECT * FROM src_sales")


def overwrite_mar02(conn: sqlite3.Connection) -> None:
    """Replace the Mar 2 slice with the corrected batch, atomically.
    Safe to run any number of times."""
    conn.execute("BEGIN")
    try:
        conn.execute(
            "DELETE FROM fact_sales WHERE sale_date = ?", (CORRECTED_DATE,)
        )
        conn.execute(
            "INSERT INTO fact_sales SELECT * FROM stg_sales_mar02_corrected"
        )
        conn.execute("COMMIT")
    except Exception:
        conn.execute("ROLLBACK")
        raise


def fact_totals(conn: sqlite3.Connection) -> tuple[int, int]:
    """(rows, amount) in fact_sales."""
    return conn.execute(
        "SELECT COUNT(*), SUM(amount) FROM fact_sales"
    ).fetchone()


def totals_by_date(conn: sqlite3.Connection) -> dict[str, tuple[int, int]]:
    """Per-date (rows, amount): after the overwrite, Mar 1 is
    (3, 52000), Mar 2 is (4, 24500), Mar 3 is (3, 26000)."""
    return {
        d: (n, total)
        for d, n, total in conn.execute(
            "SELECT sale_date, COUNT(*), SUM(amount) FROM fact_sales "
            "GROUP BY 1 ORDER BY 1"
        )
    }
