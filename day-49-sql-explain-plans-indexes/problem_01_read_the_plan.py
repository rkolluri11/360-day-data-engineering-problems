"""Day 49, problem 1: read the plan - SCAN vs SEARCH.

The beginner foothold. EXPLAIN QUERY PLAN is the X-ray: before you
tune anything, you read it. Two words matter:

- SCAN <table>: SQLite reads every row. On 10,000 rows that is
  10,000 row visits for a lookup that matches 20.
- SEARCH <table> USING INDEX ...: SQLite walks the B-tree straight
  to the matching rows.

The lookup below asks for one user out of 500. With no index on
page_views there is nothing for the planner to walk, so it scans.
That is the honest baseline every later problem is measured
against: same query, same 20 rows, a different plan.
"""

from __future__ import annotations

import sqlite3


def explain_plan(
    conn: sqlite3.Connection, sql: str, params: tuple = ()
) -> list[str]:
    """The EXPLAIN QUERY PLAN detail lines for a query, in order."""
    rows = conn.execute("EXPLAIN QUERY PLAN " + sql, params).fetchall()
    return [r[3] for r in rows]


def plan_uses_scan(plan: list[str]) -> bool:
    """True when any plan line starts a full table scan."""
    return any(line.startswith("SCAN ") for line in plan)


def plan_uses_search(plan: list[str]) -> bool:
    """True when any plan line is an index search."""
    return any(line.startswith("SEARCH ") for line in plan)


def lookup_plan(conn: sqlite3.Connection, user_id: int = 42) -> list[str]:
    """The plan for looking up one user out of 500, no index yet."""
    return explain_plan(
        conn, "SELECT * FROM page_views WHERE user_id = ?", (user_id,)
    )


def lookup_row_count(conn: sqlite3.Connection, user_id: int = 42) -> int:
    """Rows for one user: 20 out of 10,000, with or without an index."""
    return conn.execute(
        "SELECT COUNT(*) FROM page_views WHERE user_id = ?", (user_id,)
    ).fetchone()[0]
