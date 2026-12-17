"""Day 55, problem 4: cohort view vs calendar view.

The calendar view says the product is growing: active users per
month go 4, 12, 14, 16, 17 from December to April - up 41.7%
from January to April. The cohort view says the January cohort
decayed 100% -> 60% -> 50% -> 40%, losing 6 of its 10 people
over the same months. Both are correct. They answer different
questions.

The calendar view mixes every cohort together, so new signups
mask churn: April's 17 actives include 5 people who signed up
that month and have not had the chance to leave yet. The cohort
view cannot be flattered by growth, because each row's
denominator froze at signup. Report growth from the calendar;
report whether the product keeps people from the cohort grid.
Confusing the two is how a leaking bucket looks like a filling
one.
"""

from __future__ import annotations

import sqlite3


def calendar_active_users(conn: sqlite3.Connection) -> dict[str, int]:
    """Distinct active users per calendar month:
    {'2025-12': 4, '2026-01': 12, '2026-02': 14, '2026-03': 16,
    '2026-04': 17}. Growth every month - and it hides the churn."""
    return {
        month: n
        for month, n in conn.execute(
            "SELECT strftime('%Y-%m', activity_date), "
            "COUNT(DISTINCT user_id) FROM user_activity "
            "GROUP BY 1 ORDER BY 1"
        )
    }


def calendar_growth_jan_to_apr(conn: sqlite3.Connection) -> float:
    """(17 - 12) / 12 = 0.4166... - the calendar view is up
    41.7% while the January cohort lost 60% of its people."""
    active = calendar_active_users(conn)
    return (active["2026-04"] - active["2026-01"]) / active["2026-01"]


def january_cohort_decay(conn: sqlite3.Connection) -> list[float]:
    """The January row of the grid: [1.0, 0.6, 0.5, 0.4]."""
    rows = conn.execute(
        "SELECT (CAST(strftime('%Y', a.activity_date) AS INT) - 2026) * 12 "
        "+ CAST(strftime('%m', a.activity_date) AS INT) - 1 AS offset, "
        "CAST(COUNT(DISTINCT a.user_id) AS REAL) / 10 "
        "FROM app_users u JOIN user_activity a ON a.user_id = u.user_id "
        "WHERE strftime('%Y-%m', u.signup_date) = '2026-01' "
        "GROUP BY offset ORDER BY offset"
    ).fetchall()
    return [rate for _, rate in rows]


def april_actives_who_just_signed_up(conn: sqlite3.Connection) -> int:
    """5 of April's 17 actives signed up in April. They have not
    had the chance to churn yet - the calendar view counts them
    as health; the cohort view waits for their month +1."""
    return conn.execute(
        "SELECT COUNT(DISTINCT a.user_id) FROM app_users u "
        "JOIN user_activity a ON a.user_id = u.user_id "
        "WHERE strftime('%Y-%m', u.signup_date) = '2026-04' "
        "AND strftime('%Y-%m', a.activity_date) = '2026-04'"
    ).fetchone()[0]
