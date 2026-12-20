"""Day 60, problem 3: late-arriving data and the restatement window.

Business date is when revenue happened; ingested_at is when we
learned about it. They are different clocks, and the mart must
say which one it believes. As of 2026-03-03 the mart totals 290
(150 + 80 + 60): order 5, 120 of Mar 2 revenue, has not arrived.
It lands Mar 5 - 3 days late, inside the agreed 7-day
restatement window - so Mar 2 restates from 80 to 200 and the
total becomes 410. Order 8 is the hard case: 30 of Mar 1 revenue
landing Mar 20, 19 days late, outside the window. It is
quarantined - counted, reported, handed to finance for a manual
adjustment - never silently dropped (that loses money quietly)
and never silently included (that rewrites a closed period).
The 7 days is policy; the SQL just enforces it the same way
every run.
"""

from __future__ import annotations

import sqlite3

from problem_01_grain_and_dedupe import LATEST_SQL

WINDOW_DAYS = 7

# The mart candidate: dedupe, completed only, inside the window,
# payments pre-aggregated (problem 2's guard) before the join.
MART_SQL = """
WITH ranked AS (
    SELECT *,
           ROW_NUMBER() OVER (
               PARTITION BY order_id ORDER BY version DESC
           ) AS rn
    FROM order_versions
    WHERE (:as_of IS NULL OR date(ingested_at) <= :as_of)
),
paid AS (
    SELECT order_id, SUM(amount) AS paid
    FROM payments GROUP BY order_id
)
SELECT r.business_date, COUNT(*) AS order_count, SUM(r.amount) AS revenue
FROM ranked r
JOIN paid ON paid.order_id = r.order_id
WHERE r.rn = 1
  AND r.status = 'completed'
  AND julianday(date(r.ingested_at)) - julianday(r.business_date) <= 7
GROUP BY r.business_date
ORDER BY r.business_date
"""


def mart_rows(conn: sqlite3.Connection, as_of: str | None = None) -> list[tuple]:
    """Mart candidate rows, optionally as known on a cutoff date.

    as_of='2026-03-03' -> [('2026-03-01', 2, 150),
    ('2026-03-02', 1, 80), ('2026-03-03', 1, 60)] - order 5 has
    not arrived. Final (as_of=None) -> Mar 2 restated to
    (2 orders, 200); total 410. Order 8 never appears: outside
    the window in both views.
    """
    return conn.execute(MART_SQL, {"as_of": as_of}).fetchall()


def quarantined(conn: sqlite3.Connection) -> list[tuple]:
    """[(8, 30, 19)]: completed orders outside the window.

    (order_id, amount, days_late). Quarantine is a report, not a
    delete: finance sees exactly what the mart excluded and why,
    and problem 4 uses this 30 to explain the payments gap.
    """
    rows = conn.execute(
        "SELECT order_id, amount, "
        "CAST(julianday(date(ingested_at)) - julianday(business_date) "
        "AS INTEGER) AS days_late FROM ("
        + LATEST_SQL.replace("ORDER BY order_id", "")
        + ") WHERE status = 'completed' "
        "AND julianday(date(ingested_at)) - julianday(business_date) > 7 "
        "ORDER BY order_id",
        {"as_of": None},
    ).fetchall()
    return rows
