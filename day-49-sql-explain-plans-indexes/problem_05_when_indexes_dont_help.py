"""Day 49, problem 5: when an index does NOT help - the production traps.

The hardest lesson of the day: an index existing does not mean the
planner uses it. Three ways engineers get burned, all on indexes
that are perfectly healthy:

1. LIKE '%check%': a leading wildcard has no B-tree entry point -
   every value could match, so it scans. Even LIKE 'check%' scans
   here: LIKE is case-insensitive by default, so a plain B-tree
   index cannot serve it. The fix is an index on page COLLATE
   NOCASE, or GLOB for a case-sensitive prefix match.
2. UPPER(country) = 'US': a function on the indexed column hides
   the value from the B-tree. The fix is an expression index on
   UPPER(country), or storing the value already upper-cased.
3. The control: the same country index serves a plain equality
   lookup fine. The index is healthy - the queries are the problem.
   When a query stays slow after you add an index, re-read the
   plan before adding a second one.
"""

from __future__ import annotations

import sqlite3

from problem_01_read_the_plan import explain_plan

PAGE_INDEX = "idx_page_views_page"
COUNTRY_INDEX = "idx_page_views_country"


def create_page_index(conn: sqlite3.Connection) -> None:
    """The index the LIKE queries cannot use."""
    conn.execute(f"CREATE INDEX {PAGE_INDEX} ON page_views(page)")
    conn.commit()


def create_country_index(conn: sqlite3.Connection) -> None:
    """The index the UPPER() query cannot use."""
    conn.execute(f"CREATE INDEX {COUNTRY_INDEX} ON page_views(country)")
    conn.commit()


def plan_like_search(
    conn: sqlite3.Connection, pattern: str = "%check%"
) -> list[str]:
    """Leading wildcard: no entry point, it scans."""
    return explain_plan(
        conn, "SELECT * FROM page_views WHERE page LIKE ?", (pattern,)
    )


def plan_like_prefix(
    conn: sqlite3.Connection, pattern: str = "check%"
) -> list[str]:
    """No leading wildcard - still scans: LIKE is case-insensitive
    by default, so the plain B-tree index cannot serve it."""
    return explain_plan(
        conn, "SELECT * FROM page_views WHERE page LIKE ?", (pattern,)
    )


def plan_upper_country(
    conn: sqlite3.Connection, country: str = "US"
) -> list[str]:
    """Function on the indexed column: the value is hidden, it scans."""
    return explain_plan(
        conn, "SELECT * FROM page_views WHERE UPPER(country) = ?", (country,)
    )


def plan_plain_country(
    conn: sqlite3.Connection, country: str = "US"
) -> list[str]:
    """The control: the same index serves a plain equality lookup."""
    return explain_plan(
        conn, "SELECT * FROM page_views WHERE country = ?", (country,)
    )


def rows_like_search(conn: sqlite3.Connection, pattern: str = "%check%") -> int:
    """Rows matching '%check%': 2,000, the 'checkout' pages."""
    return conn.execute(
        "SELECT COUNT(*) FROM page_views WHERE page LIKE ?", (pattern,)
    ).fetchone()[0]


def rows_upper_country(conn: sqlite3.Connection, country: str = "US") -> int:
    """Rows for the US, wrapped or not: 2,000 either way."""
    return conn.execute(
        "SELECT COUNT(*) FROM page_views WHERE UPPER(country) = ?", (country,)
    ).fetchone()[0]
