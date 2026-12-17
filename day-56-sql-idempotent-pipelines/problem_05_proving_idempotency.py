"""Day 56, problem 5: proving idempotency - counts, checksums,
reconciliation.

"Safe to rerun" is a claim; this rung makes it a measurement.
Three checks, run after one load and after two:

1. Row count and SUM(amount) - catches doubling, misses a swap.
2. A weighted checksum, SUM(order_id * amount) - catches a
   same-total different-rows swap that count+sum would wave
   through.
3. Per-date reconciliation, source vs target - returns the dates
   that differ; zero differing dates is the pass. (Against the
   corrected Mar 2 batch, the expected source for Mar 2 is the
   corrected slice, so the reconciliation compares fact_sales to
   src_sales with Mar 2 replaced - exactly what the overwrite
   loaded.)

The naive double-insert from problem 1 fails all three: 18 rows,
$196,000, checksum doubled. The insert-overwrite passes all
three after any number of runs.
"""

from __future__ import annotations

import sqlite3

from problem_02_insert_overwrite import initial_load, overwrite_mar02

EXPECTED_SQL = """
SELECT * FROM src_sales WHERE sale_date <> '2026-03-02'
UNION ALL
SELECT * FROM stg_sales_mar02_corrected
"""


def fingerprint(conn: sqlite3.Connection, table: str) -> tuple[int, int, int]:
    """(count, sum, weighted checksum) for a sales-shaped table."""
    return conn.execute(
        f"SELECT COUNT(*), SUM(amount), SUM(order_id * amount) FROM {table}"
    ).fetchone()


def differing_dates(conn: sqlite3.Connection) -> list[str]:
    """Dates where fact_sales disagrees with the expected source
    (src_sales with the corrected Mar 2 slice). [] means reconciled."""
    return [
        d
        for (d,) in conn.execute(
            "WITH expected AS (" + EXPECTED_SQL + "), "
            "exp AS (SELECT sale_date, COUNT(*) n, SUM(amount) s "
            "        FROM expected GROUP BY 1), "
            "act AS (SELECT sale_date, COUNT(*) n, SUM(amount) s "
            "        FROM fact_sales GROUP BY 1) "
            "SELECT COALESCE(exp.sale_date, act.sale_date) "
            "FROM exp FULL OUTER JOIN act "
            "  ON exp.sale_date = act.sale_date "
            "WHERE exp.n IS NULL OR act.n IS NULL "
            "   OR exp.n <> act.n OR exp.s <> act.s "
            "ORDER BY 1"
        )
    ]


def fingerprint_after_runs(conn: sqlite3.Connection, runs: int) -> tuple:
    """Initial load, then the Mar 2 overwrite `runs` times;
    fingerprint the result. runs=1 and runs=2 must agree."""
    initial_load(conn)
    for _ in range(runs):
        overwrite_mar02(conn)
    return fingerprint(conn, "fact_sales")
