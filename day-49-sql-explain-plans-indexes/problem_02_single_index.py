"""Day 49, problem 2: one index changes everything.

CREATE INDEX idx_page_views_user ON page_views(user_id) - the same
lookup from problem 1 goes from SCAN to SEARCH ... USING INDEX ...
(user_id=?). Same 20 rows back, found by B-tree descent instead of
reading all 10,000. Nothing about the query changed; the planner
finally has a structure to walk.

The index costs write time and disk on every insert; it pays for
itself on reads. That trade is the whole reason indexes exist.
"""

from __future__ import annotations

import sqlite3

from problem_01_read_the_plan import explain_plan, lookup_row_count

INDEX_NAME = "idx_page_views_user"


def create_user_index(conn: sqlite3.Connection) -> None:
    """The one-column index on the lookup column."""
    conn.execute(f"CREATE INDEX {INDEX_NAME} ON page_views(user_id)")
    conn.commit()


def index_exists(conn: sqlite3.Connection, name: str = INDEX_NAME) -> bool:
    """True when the index is recorded in sqlite_master."""
    row = conn.execute(
        "SELECT COUNT(*) FROM sqlite_master "
        "WHERE type = 'index' AND name = ?",
        (name,),
    ).fetchone()
    return row[0] == 1


def lookup_plan_after_index(
    conn: sqlite3.Connection, user_id: int = 42
) -> list[str]:
    """The plan for the same lookup once the index exists."""
    return explain_plan(
        conn, "SELECT * FROM page_views WHERE user_id = ?", (user_id,)
    )


def lookup_rows_after_index(
    conn: sqlite3.Connection, user_id: int = 42
) -> int:
    """Rows for one user with the index: still 20. Indexes change
    plans, never results."""
    return lookup_row_count(conn, user_id)
