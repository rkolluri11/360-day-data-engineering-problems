"""Day 52, problem 4: ranges and distributions - the tripwire.

A distribution check is a tripwire: it describes what normal
looks like, so the day normal breaks, it fires first. page_views
holds 10,000 rows - 500 users at exactly 20 rows each, 2,000 per
page, 3,333 purchases (33.33%), duration_ms 100 to 4,999, 0
NULLs, 0 outside 0..10,000 ms. None of those numbers is
interesting on its own. Together they are a fingerprint: the day
a page drops to 0 rows, or one user jumps to 2,000, the profile
changes and the check fires before the dashboard does.

Same idea on a small table: orders amounts run $5,000 to
$25,000, none zero or negative. Zero would mean a free order,
negative would mean a refund hiding as a sale - both are
business rules, not SQL errors, and only a check that knows the
valid range can catch them.
"""

from __future__ import annotations

import sqlite3


def page_view_profile(conn: sqlite3.Connection) -> dict[str, float | int]:
    """The page_views fingerprint: 10,000 rows, 500 users x 20,
    2,000 per page, 3,333 purchases (33.33%), duration 100..4,999,
    0 NULLs, 0 out of range."""
    row = conn.execute(
        "SELECT COUNT(*), COUNT(DISTINCT user_id), "
        "MIN(duration_ms), MAX(duration_ms), "
        "SUM(duration_ms IS NULL), "
        "SUM(duration_ms < 0 OR duration_ms > 10000), "
        "SUM(event_type = 'purchase'), "
        "100.0 * SUM(event_type = 'purchase') / COUNT(*) "
        "FROM page_views"
    ).fetchone()
    per_user = conn.execute(
        "SELECT MIN(c), MAX(c) FROM "
        "(SELECT COUNT(*) c FROM page_views GROUP BY user_id)"
    ).fetchone()
    per_page = conn.execute(
        "SELECT COUNT(*), MIN(c), MAX(c) FROM "
        "(SELECT page, COUNT(*) c FROM page_views GROUP BY page)"
    ).fetchone()
    return {
        "rows": row[0],
        "distinct_users": row[1],
        "duration_min": row[2],
        "duration_max": row[3],
        "duration_nulls": row[4],
        "duration_out_of_range": row[5],
        "purchases": row[6],
        "purchase_pct": row[7],
        "per_user_min": per_user[0],
        "per_user_max": per_user[1],
        "distinct_pages": per_page[0],
        "per_page_min": per_page[1],
        "per_page_max": per_page[2],
    }


def check_duration_range(
    conn: sqlite3.Connection, low: int = 0, high: int = 10000
) -> str:
    """PASS: no NULL durations and none outside the valid range."""
    profile = page_view_profile(conn)
    if profile["duration_nulls"] != 0:
        return "FAIL"
    return (
        "PASS"
        if low <= profile["duration_min"] and profile["duration_max"] <= high
        else "FAIL"
    )


def order_amount_range(conn: sqlite3.Connection) -> dict[str, int]:
    """Orders amounts: $5,000 to $25,000, 0 zero or negative."""
    row = conn.execute(
        "SELECT MIN(amount), MAX(amount), SUM(amount <= 0) FROM orders"
    ).fetchone()
    return {"min": row[0], "max": row[1], "non_positive": row[2]}


def check_order_amounts(conn: sqlite3.Connection) -> str:
    """PASS: every priced order is a positive amount."""
    return "PASS" if order_amount_range(conn)["non_positive"] == 0 else "FAIL"
