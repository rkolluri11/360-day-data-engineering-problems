"""Day 57, problem 1: the full scan - reading a year to answer a month.

The beginner foothold. Partition pruning, in plain words: the
database skips the parts of the table your query cannot possibly
match, instead of reading everything and throwing most of it away.
fact_events holds one year of events: 12 months x 1,000 rows =
12,000 rows / $6,579,600. March 2025 is 1,000 rows / $548,300.
With no partitions and no index, EXPLAIN QUERY PLAN says SCAN
fact_events - the database reads all 12,000 rows to return 1,000.
Rows examined 12,000, rows returned 1,000: 11 of every 12 rows
read were discarded. The answer is correct; the work is the bug.
Every pattern in this folder exists to shrink rows examined
without changing the answer.
"""

from __future__ import annotations

import sqlite3


def table_totals(conn: sqlite3.Connection) -> tuple[int, int]:
    """(12000, 6579600): the whole year - 12 months, 1,000 rows each."""
    return conn.execute(
        "SELECT COUNT(*), SUM(amount) FROM fact_events"
    ).fetchone()


def march_totals(conn: sqlite3.Connection) -> tuple[int, int]:
    """(1000, 548300): March 2025, the month the query actually wants."""
    return conn.execute(
        "SELECT COUNT(*), SUM(amount) FROM fact_events "
        "WHERE event_month = '2025-03'"
    ).fetchone()


def march_plan(conn: sqlite3.Connection) -> list[str]:
    """The plan for the March query with no index and no partitions:
    ['SCAN fact_events'] - read everything, keep 1 row in 12."""
    return [
        row[3]
        for row in conn.execute(
            "EXPLAIN QUERY PLAN SELECT COUNT(*), SUM(amount) "
            "FROM fact_events WHERE event_month = '2025-03'"
        )
    ]


def scan_waste(conn: sqlite3.Connection) -> tuple[int, int, int]:
    """(examined, returned, discarded) for the March query as a full
    scan: (12000, 1000, 11000). Examined is the table size because
    a SCAN touches every row; that gap is what pruning closes."""
    examined = conn.execute("SELECT COUNT(*) FROM fact_events").fetchone()[0]
    returned = conn.execute(
        "SELECT COUNT(*) FROM fact_events WHERE event_month = '2025-03'"
    ).fetchone()[0]
    return examined, returned, examined - returned
