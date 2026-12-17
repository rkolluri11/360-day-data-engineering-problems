"""Day 55, problem 2: the retention grid - who came back.

The grid is the whole lesson in one table: rows are cohorts,
columns are months since signup, cells are retained / cohort
size. December: 100%, 50%, 0%, 25%. January: 100%, 60%, 50%,
40%. February: 100%, 50%, 50%. March: 100%, 50%. April: 100%.

Two things to read correctly. First, recent cohorts are
incomplete, not bad: February's month +3 is May, which has not
happened yet, so the cell does not exist - it is not 0%.
Second, retention is not monotonic: December drops to zero in
February, then one user returns in March (and again in April,
month +4). Users resurrect; a grid that assumes they only leave
will misread them.

The query is a self-join in spirit: users joined to their own
activity, with the offset computed as the month difference
between activity and signup. COUNT(DISTINCT user_id) because
retention counts people, not events.
"""

from __future__ import annotations

import sqlite3

OFFSET_SQL = (
    "(CAST(strftime('%Y', a.activity_date) AS INT) "
    "- CAST(strftime('%Y', u.signup_date) AS INT)) * 12 "
    "+ CAST(strftime('%m', a.activity_date) AS INT) "
    "- CAST(strftime('%m', u.signup_date) AS INT)"
)


def retention_grid(
    conn: sqlite3.Connection, max_offset: int = 3
) -> dict[tuple[str, int], tuple[int, float]]:
    """{(cohort_month, offset): (retained, rate)} for offsets
    0..max_offset, inner join only - cells with nobody retained
    (December +2) and cells in the future (February +3) are both
    absent. 13 cells at max_offset=3. Problem 5 fixes the
    absence; here, notice it."""
    rows = conn.execute(
        f"SELECT strftime('%Y-%m', u.signup_date), {OFFSET_SQL}, "
        "COUNT(DISTINCT a.user_id) "
        "FROM app_users u JOIN user_activity a ON a.user_id = u.user_id "
        f"GROUP BY 1, 2 HAVING {OFFSET_SQL} <= ? ORDER BY 1, 2",
        (max_offset,),
    ).fetchall()
    sizes = {
        month: n
        for month, n in conn.execute(
            "SELECT strftime('%Y-%m', signup_date), COUNT(*) "
            "FROM app_users GROUP BY 1"
        )
    }
    return {(month, offset): (retained, retained / sizes[month])
            for month, offset, retained in rows}


def cohort_retention(
    conn: sqlite3.Connection, cohort_month: str, offset: int
) -> tuple[int, int, float]:
    """(retained, cohort_size, rate) for one cell, computed with a
    LEFT JOIN so a genuine zero returns 0 instead of no row:
    January +3 is (4, 10, 0.4); December +2 is (0, 4, 0.0)."""
    retained, size = conn.execute(
        "SELECT COUNT(DISTINCT a.user_id), COUNT(DISTINCT u.user_id) "
        "FROM app_users u LEFT JOIN user_activity a "
        "ON a.user_id = u.user_id "
        f"AND {OFFSET_SQL} = ? "
        "WHERE strftime('%Y-%m', u.signup_date) = ?",
        (offset, cohort_month),
    ).fetchone()
    return (retained, size, retained / size if size else 0.0)
