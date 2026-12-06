"""Day 52, problem 1: count first, then count what counts.

The beginner foothold. A data-quality check is a query that returns
PASS or FAIL - and the first check on any table is the count. But
which count? COUNT(*) on orders returns 8; COUNT(amount) returns
7. One row is a NULL pending quote - 1 in 8, 12.5%. COUNT(*) counts
rows, COUNT(amount) counts values. The two numbers disagree, and
that disagreement IS the finding.

The trap is to treat the NULL as a broken row and delete it. It is
not broken - it is a quote that has not been priced yet, and the
table is honest about it. So the check watches the rate, not the
row: at a 20% threshold this table PASSES (12.5% is below it); at
a 10% threshold it FAILS. The threshold is a business decision,
not a property of the data - the check just makes the rate
visible, every load, before anyone trusts the table.
"""

from __future__ import annotations

import sqlite3


def count_summary(conn: sqlite3.Connection) -> dict[str, float | int]:
    """Rows, priced rows, NULL rows and the NULL rate on orders.

    8 rows, 7 priced, 1 NULL - a 12.5% NULL rate.
    """
    row = conn.execute(
        "SELECT COUNT(*), COUNT(amount), SUM(amount IS NULL), "
        "100.0 * SUM(amount IS NULL) / COUNT(*) FROM orders"
    ).fetchone()
    return {
        "rows": row[0],
        "priced": row[1],
        "nulls": row[2],
        "pct_null": row[3],
    }


def null_rate_pct(conn: sqlite3.Connection) -> float:
    """NULL rate on orders.amount: 12.5%."""
    return conn.execute(
        "SELECT 100.0 * SUM(amount IS NULL) / COUNT(*) FROM orders"
    ).fetchone()[0]


def check_null_rate(conn: sqlite3.Connection, threshold_pct: float = 20.0) -> str:
    """PASS when the NULL rate is at or under the threshold, else FAIL.

    The threshold is the business's call. 12.5% passes 20% and
    fails 10% - same table, same data, different verdict.
    """
    return "PASS" if null_rate_pct(conn) <= threshold_pct else "FAIL"
