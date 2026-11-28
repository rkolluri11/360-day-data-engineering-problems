"""Day 49, problem 3: composite indexes and the leftmost prefix.

An index on (user_id, page) is ONE B-tree sorted by user first,
then page within each user. A query constraining BOTH columns walks
straight in. A query constraining ONLY page cannot use it at all:
without the leftmost column there is no entry point, so it scans -
SQLite does not skip-scan here, because 500 distinct users is far
too many dives to be worth it.

The rule: put the column your queries filter on first, or most
often, leftmost. A composite index is not two single-column
indexes, and adding a second column to the wrong end helps nobody.
"""

from __future__ import annotations

import sqlite3

from problem_01_read_the_plan import explain_plan

INDEX_NAME = "idx_page_views_user_page"


def create_user_page_index(conn: sqlite3.Connection) -> None:
    """The composite index: user first, page second."""
    conn.execute(f"CREATE INDEX {INDEX_NAME} ON page_views(user_id, page)")
    conn.commit()


def plan_user_and_page(
    conn: sqlite3.Connection, user_id: int = 1, page: str = "home"
) -> list[str]:
    """Both columns constrained: the index serves the whole lookup."""
    return explain_plan(
        conn,
        "SELECT * FROM page_views WHERE user_id = ? AND page = ?",
        (user_id, page),
    )


def plan_page_only(conn: sqlite3.Connection, page: str = "home") -> list[str]:
    """Only the second column constrained: no entry point, it scans."""
    return explain_plan(
        conn, "SELECT * FROM page_views WHERE page = ?", (page,)
    )


def rows_user_and_page(
    conn: sqlite3.Connection, user_id: int = 1, page: str = "home"
) -> int:
    """Rows for user 1 on 'home': 20."""
    return conn.execute(
        "SELECT COUNT(*) FROM page_views WHERE user_id = ? AND page = ?",
        (user_id, page),
    ).fetchone()[0]


def rows_page_only(conn: sqlite3.Connection, page: str = "home") -> int:
    """Rows on 'home' across all users: 2,000."""
    return conn.execute(
        "SELECT COUNT(*) FROM page_views WHERE page = ?", (page,)
    ).fetchone()[0]
