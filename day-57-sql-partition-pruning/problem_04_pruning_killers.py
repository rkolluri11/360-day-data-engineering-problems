"""Day 57, problem 4: the pruning killers - same question, full scan.

Pruning is fragile: it only fires when the filter touches the
partition key directly, in the stored format. With an index on
event_month in place, WHERE event_month = '2025-03' SEARCHes -
1,000 rows examined. Rewrite the same question four innocent ways
and watch the plan collapse:

- Function on the column: strftime('%Y-%m', event_date) =
  '2025-03' - the database must compute the function for every
  row before it can compare, so SCAN: same 1,000 rows back,
  12,000 examined.
- OR across columns: event_month = '2025-03' OR region = 'East'
  (3,750 rows) - the OR branch can match in any partition, so
  no partition can be skipped: SCAN.
- Leading wildcard: region LIKE '%ast' (3,000 rows) - a sorted
  structure cannot seek a suffix: SCAN.
- Wrong format: event_month = 202503 - SEARCHes happily, returns
  0 rows. Pruned to nothing: wrong answer, no error. The silent
  killer is the dangerous one; the others are merely slow.

The fix for the first is the pattern to remember: filter on the
bare column with a range or equality in the stored format -
event_month = '2025-03', or event_date >= '2025-03-01' AND
event_date < '2025-04-01' - never wrap the column in a function.
"""

from __future__ import annotations

import sqlite3


def ensure_month_index(conn: sqlite3.Connection) -> None:
    """The index every query in this problem is trying to use."""
    conn.execute(
        "CREATE INDEX IF NOT EXISTS idx_fact_month "
        "ON fact_events(event_month)"
    )


def _plan_and_count(conn: sqlite3.Connection, where: str) -> tuple[list[str], int]:
    plan = [
        row[3]
        for row in conn.execute(
            f"EXPLAIN QUERY PLAN SELECT COUNT(*) FROM fact_events WHERE {where}"
        )
    ]
    count = conn.execute(
        f"SELECT COUNT(*) FROM fact_events WHERE {where}"
    ).fetchone()[0]
    return plan, count


def bare_column(conn: sqlite3.Connection) -> tuple[list[str], int]:
    """event_month = '2025-03': SEARCH, 1000 rows. The control case."""
    ensure_month_index(conn)
    return _plan_and_count(conn, "event_month = '2025-03'")


def function_on_column(conn: sqlite3.Connection) -> tuple[list[str], int]:
    """strftime('%Y-%m', event_date) = '2025-03': SCAN, 1000 rows.
    Same answer, 12x the rows examined."""
    ensure_month_index(conn)
    return _plan_and_count(conn, "strftime('%Y-%m', event_date) = '2025-03'")


def or_across_columns(conn: sqlite3.Connection) -> tuple[list[str], int]:
    """event_month = '2025-03' OR region = 'East': SCAN, 3750 rows.
    The OR can match anywhere, so nothing can be skipped."""
    ensure_month_index(conn)
    return _plan_and_count(conn, "event_month = '2025-03' OR region = 'East'")


def leading_wildcard(conn: sqlite3.Connection) -> tuple[list[str], int]:
    """region LIKE '%ast': SCAN, 3000 rows. Sorted structures seek
    prefixes, not suffixes."""
    ensure_month_index(conn)
    return _plan_and_count(conn, "region LIKE '%ast'")


def wrong_format(conn: sqlite3.Connection) -> tuple[list[str], int]:
    """event_month = 202503: SEARCH, 0 rows. Perfectly pruned,
    perfectly wrong - no error, just an empty March."""
    ensure_month_index(conn)
    return _plan_and_count(conn, "event_month = 202503")
