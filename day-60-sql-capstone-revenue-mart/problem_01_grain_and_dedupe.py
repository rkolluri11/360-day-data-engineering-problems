"""Day 60, problem 1: grain first, then dedupe to the latest version.

The SQL capstone (Days 31-60 finale): one trustworthy daily revenue
mart, built end to end. Rung 1 is the sentence every mart starts
with - what is one row? Here the mart grain is one row per
business_date, but the raw feed's grain is one row per
(order_id, version): 10 raw rows for 8 orders. Order 1 was
corrected from 90 to 100; order 3 completed at 200 and was then
refunded. Sum every completed raw version and revenue is 730 -
order 1 counted twice, the refunded order counted at its old
status. Keep only the latest version per order (ROW_NUMBER over
version, deterministic) and completed orders total 440 across
6 orders. The naive sum overstates revenue by 290, and no join
downstream can fix a grain mistake made here.
"""

from __future__ import annotations

import sqlite3

# Latest version per order. The optional ingested-before cutoff is
# applied BEFORE ranking, so an as-of build never sees a version
# that had not arrived yet (problem 3 leans on this).
LATEST_SQL = """
WITH ranked AS (
    SELECT *,
           ROW_NUMBER() OVER (
               PARTITION BY order_id ORDER BY version DESC
           ) AS rn
    FROM order_versions
    WHERE (:as_of IS NULL OR date(ingested_at) <= :as_of)
)
SELECT order_id, business_date, amount, status, ingested_at
FROM ranked
WHERE rn = 1
ORDER BY order_id
"""


def table_counts(conn: sqlite3.Connection) -> tuple[int, int]:
    """(10, 8): 10 raw versions, 8 distinct orders."""
    raw = conn.execute("SELECT COUNT(*) FROM order_versions").fetchone()[0]
    orders = conn.execute(
        "SELECT COUNT(DISTINCT order_id) FROM order_versions"
    ).fetchone()[0]
    return raw, orders


def naive_completed_total(conn: sqlite3.Connection) -> int:
    """730: every completed raw version summed - the grain mistake.

    Order 1 contributes 90 + 100, refunded order 3 contributes its
    old completed 200. This is the number finance would (rightly)
    reject.
    """
    return conn.execute(
        "SELECT SUM(amount) FROM order_versions "
        "WHERE status = 'completed'"
    ).fetchone()[0]


def deduped_completed(conn: sqlite3.Connection) -> list[tuple]:
    """Latest version per order, completed only: 6 orders, 440.

    [(1, '2026-03-01', 100), (2, ..., 50), (4, ..., 80),
     (5, ..., 120), (6, ..., 60), (8, ..., 30)] - order 3 is gone
    (latest version: refunded), order 7 is gone (cancelled).
    Order 8 is still here; the late-arrival window (problem 3)
    is what removes it from the mart, explicitly.
    """
    return conn.execute(
        "SELECT order_id, business_date, amount FROM ("
        + LATEST_SQL.replace("ORDER BY order_id", "")
        + ") WHERE status = 'completed' ORDER BY order_id",
        {"as_of": None},
    ).fetchall()
