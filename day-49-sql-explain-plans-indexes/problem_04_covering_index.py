"""Day 49, problem 4: covering indexes - answer from the index alone.

An index on (user_id, duration_ms) holds both columns the query
needs, so SQLite never touches the table at all: SEARCH ... USING
COVERING INDEX. The index IS the answer.

SELECT * breaks the cover: the other columns live only in the
table, so the planner drops back to a plain SEARCH ... USING INDEX
- it still uses the index to find the rows, then visits the table
for the rest. The lesson: a covering index is a query-shape
decision, not just an index decision, and SELECT * is usually
what kills it.
"""

from __future__ import annotations

import sqlite3

from problem_01_read_the_plan import explain_plan

INDEX_NAME = "idx_page_views_cover"


def create_covering_index(conn: sqlite3.Connection) -> None:
    """The covering index: lookup column plus the selected column."""
    conn.execute(
        f"CREATE INDEX {INDEX_NAME} ON page_views(user_id, duration_ms)"
    )
    conn.commit()


def is_covering(plan: list[str]) -> bool:
    """True when the plan is answered from the index alone."""
    return any("USING COVERING INDEX" in line for line in plan)


def plan_covered_select(
    conn: sqlite3.Connection, user_id: int = 42
) -> list[str]:
    """Only indexed columns selected: the index answers alone."""
    return explain_plan(
        conn,
        "SELECT duration_ms FROM page_views WHERE user_id = ?",
        (user_id,),
    )


def plan_star_select(conn: sqlite3.Connection, user_id: int = 42) -> list[str]:
    """SELECT * needs columns outside the index: cover broken."""
    return explain_plan(
        conn, "SELECT * FROM page_views WHERE user_id = ?", (user_id,)
    )


def covered_row_count(conn: sqlite3.Connection, user_id: int = 42) -> int:
    """Rows the covered query returns: 20."""
    return conn.execute(
        "SELECT COUNT(*) FROM page_views WHERE user_id = ?", (user_id,)
    ).fetchone()[0]
