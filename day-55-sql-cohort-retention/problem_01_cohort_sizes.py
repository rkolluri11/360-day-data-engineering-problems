"""Day 55, problem 1: the cohort - who started together.

The beginner foothold. A cohort is a group of users who share a
starting line: here, the month they signed up. Cohort retention
asks one question per group: of the people who started together,
how many came back later? The cohort size is the denominator of
every retention number that follows - 4 users signed up in
December 2025, 10 in January 2026, 8 in February, 6 in March,
5 in April: 33 users total.

Month 0 is 100% for every cohort by construction - everyone is
active in their signup month. That is not a result, it is the
starting line. Retention only becomes interesting from month +1,
and it is only honest if the denominator stays the number who
started, not the number who happen to still be around.
"""

from __future__ import annotations

import sqlite3


def cohort_sizes(conn: sqlite3.Connection) -> dict[str, int]:
    """Users per signup cohort: {'2025-12': 4, '2026-01': 10,
    '2026-02': 8, '2026-03': 6, '2026-04': 5}. The cohort month
    is strftime('%Y-%m', signup_date); COUNT(*) is the size."""
    return {
        month: n
        for month, n in conn.execute(
            "SELECT strftime('%Y-%m', signup_date), COUNT(*) "
            "FROM app_users GROUP BY 1 ORDER BY 1"
        )
    }


def total_users(conn: sqlite3.Connection) -> int:
    """33 users across all five cohorts."""
    return conn.execute("SELECT COUNT(*) FROM app_users").fetchone()[0]


def month_zero_retention(conn: sqlite3.Connection) -> dict[str, float]:
    """Retention in the signup month itself: 1.0 for every cohort.
    Join users to their activity in the same month and divide by
    the cohort size. Month 0 is the starting line, not a result -
    if this ever comes back below 100%, the activity data is
    missing signup-month rows, not the users."""
    return {
        month: rate
        for month, rate in conn.execute(
            "SELECT strftime('%Y-%m', u.signup_date), "
            "CAST(COUNT(DISTINCT a.user_id) AS REAL) / COUNT(DISTINCT u.user_id) "
            "FROM app_users u LEFT JOIN user_activity a "
            "ON a.user_id = u.user_id "
            "AND strftime('%Y-%m', a.activity_date) = strftime('%Y-%m', u.signup_date) "
            "GROUP BY 1 ORDER BY 1"
        )
    }
