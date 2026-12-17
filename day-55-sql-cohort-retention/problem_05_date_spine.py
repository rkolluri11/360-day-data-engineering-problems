"""Day 55, problem 5: the date spine - zero is not missing.

The inner-join grid from problem 2 returns 13 rows, but the
full cohort x offset grid (5 cohorts x offsets 0..3) has 20
cells. The 7 missing cells are two different things wearing the
same absence: 6 are in the future (February +3 is May; March
+2/+3 and April +1/+2/+3 are later still) and 1 is a genuine
zero (December +2: February came, nobody from December did).

The fix is a spine: generate every (cohort, offset) cell with a
recursive CTE, LEFT JOIN the retained counts onto it, and mark
each cell observable or not by comparing its month to the last
month of data (2026-04). Observable cells with no retained row
are true zeros - COALESCE to 0. Future cells stay NULL: not yet
observable. COALESCE everything and you fabricate 6
zero-retention months that simply have not happened, and the
newest cohorts look like your worst.
"""

from __future__ import annotations

import sqlite3

SPINE_SQL = """
WITH RECURSIVE offsets(k) AS (
    SELECT 0 UNION ALL SELECT k + 1 FROM offsets WHERE k < 3
),
cohorts AS (
    SELECT strftime('%Y-%m', signup_date) AS cm, COUNT(*) AS n
    FROM app_users GROUP BY 1
),
retained AS (
    SELECT strftime('%Y-%m', u.signup_date) AS cm,
           (CAST(strftime('%Y', a.activity_date) AS INT)
            - CAST(strftime('%Y', u.signup_date) AS INT)) * 12
           + CAST(strftime('%m', a.activity_date) AS INT)
           - CAST(strftime('%m', u.signup_date) AS INT) AS k,
           COUNT(DISTINCT a.user_id) AS r
    FROM app_users u JOIN user_activity a ON a.user_id = u.user_id
    GROUP BY 1, 2
)
SELECT c.cm, o.k, c.n, r.r,
       strftime('%Y-%m', c.cm || '-01', '+' || o.k || ' months') AS cell_month
FROM cohorts c
CROSS JOIN offsets o
LEFT JOIN retained r ON r.cm = c.cm AND r.k = o.k
ORDER BY 1, 2
"""


def last_data_month(conn: sqlite3.Connection) -> str:
    """'2026-04' - the last month activity data exists for. A
    cell is observable only if its month is <= this."""
    return conn.execute(
        "SELECT MAX(strftime('%Y-%m', activity_date)) FROM user_activity"
    ).fetchone()[0]


def spine_grid(conn: sqlite3.Connection) -> list[tuple]:
    """All 20 cells as (cohort_month, offset, cohort_size,
    retained, cell_month, observable). Retained is the true
    count for observable cells (0 for December +2) and None for
    the 6 future cells - zero and not-yet are different facts."""
    horizon = last_data_month(conn)
    cells = []
    for cm, k, n, r, cell_month in conn.execute(SPINE_SQL):
        observable = cell_month <= horizon
        cells.append((cm, k, n, (r or 0) if observable else None,
                      cell_month, observable))
    return cells


def genuine_zero_cells(conn: sqlite3.Connection) -> list[tuple[str, int]]:
    """Observable cells where nobody came back: [('2025-12', 2)].
    One true zero in the whole grid."""
    return [(cm, k) for cm, k, n, r, _, obs in spine_grid(conn)
            if obs and r == 0]


def not_yet_observable_cells(conn: sqlite3.Connection) -> list[tuple[str, int]]:
    """The 6 future cells: Feb +3, Mar +2/+3, Apr +1/+2/+3.
    These are incomplete cohorts, not failing ones."""
    return [(cm, k) for cm, k, n, r, _, obs in spine_grid(conn)
            if not obs]
