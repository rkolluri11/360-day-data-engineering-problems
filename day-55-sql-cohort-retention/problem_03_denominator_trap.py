"""Day 55, problem 3: the denominator trap.

Same numerator, four answers. The January cohort in April: 4 of
the original 10 came back. The retention rate is 4/10 = 40% -
the denominator is the cohort size, the number who started.

Divide by the wrong thing and the story changes. April had 17
active users in total: 4/17 = 23.5%, which punishes January for
other cohorts' growth. March had 5 January users still active:
4/5 = 80%, which is survivorship dressed as retention - it
forgets the 5 who had already left. All 33 users ever: 4/33 =
12.1%, which answers a question nobody asked.

The rule: retention's denominator is fixed at signup and never
moves. If your denominator changes month to month, you are
measuring something else and calling it retention.
"""

from __future__ import annotations

import sqlite3


def january_retained_in_april(conn: sqlite3.Connection) -> int:
    """The numerator every version shares: 4."""
    return conn.execute(
        "SELECT COUNT(DISTINCT a.user_id) FROM app_users u "
        "JOIN user_activity a ON a.user_id = u.user_id "
        "WHERE strftime('%Y-%m', u.signup_date) = '2026-01' "
        "AND strftime('%Y-%m', a.activity_date) = '2026-04'"
    ).fetchone()[0]


def retention_rate_correct(conn: sqlite3.Connection) -> float:
    """4 / 10 = 0.4. Denominator: the January cohort size."""
    return january_retained_in_april(conn) / conn.execute(
        "SELECT COUNT(*) FROM app_users "
        "WHERE strftime('%Y-%m', signup_date) = '2026-01'"
    ).fetchone()[0]


def retention_rate_active_month(conn: sqlite3.Connection) -> float:
    """4 / 17 = 0.235... Denominator: everyone active in April.
    Wrong - it punishes January for other cohorts' growth."""
    return january_retained_in_april(conn) / conn.execute(
        "SELECT COUNT(DISTINCT user_id) FROM user_activity "
        "WHERE strftime('%Y-%m', activity_date) = '2026-04'"
    ).fetchone()[0]


def retention_rate_previous_month(conn: sqlite3.Connection) -> float:
    """4 / 5 = 0.8. Denominator: January users active in March.
    Wrong - survivorship. The 5 who left before March vanish
    from the calculation, and 40% retention reads as 80%."""
    return january_retained_in_april(conn) / conn.execute(
        "SELECT COUNT(DISTINCT a.user_id) FROM app_users u "
        "JOIN user_activity a ON a.user_id = u.user_id "
        "WHERE strftime('%Y-%m', u.signup_date) = '2026-01' "
        "AND strftime('%Y-%m', a.activity_date) = '2026-03'"
    ).fetchone()[0]


def retention_rate_all_users(conn: sqlite3.Connection) -> float:
    """4 / 33 = 0.121... Denominator: every user ever. Wrong -
    it answers a question nobody asked."""
    return january_retained_in_april(conn) / conn.execute(
        "SELECT COUNT(*) FROM app_users"
    ).fetchone()[0]
