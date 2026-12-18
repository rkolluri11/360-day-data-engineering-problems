"""Day 57, problem 2: partition pruning - touch 1 month, skip 11.

Split the year by the column every query filters on - the month -
and a March query only opens the March slice. SQLite has no
native PARTITION BY, so this problem models partitions as twelve
per-month tables (fact_2025_01 .. fact_2025_12), which is exactly
what a partitioned table is under the hood in Postgres or
BigQuery: separate physical slices, one logical table. The March
query touches 1 of 12 partitions and examines 1,000 rows instead
of 12,000 - 91.7% of the table skipped - and returns the same
1,000 rows / $548,300. On the single unpartitioned table, an
index on the partition key (event_month) flips the plan from
SCAN to SEARCH: same skipping, different mechanism. A Q1 range
touches 3 partitions / 3,000 rows / $1,644,900 - pruning works
for ranges, not just equality, as long as the filter is on the
partition key itself.
"""

from __future__ import annotations

import sqlite3

PARTITIONS = [f"fact_2025_{month:02d}" for month in range(1, 13)]


def build_partitions(conn: sqlite3.Connection) -> list[str]:
    """Create the 12 monthly partition tables from fact_events.
    Returns the partition names; each holds exactly 1,000 rows."""
    for month, name in enumerate(PARTITIONS, start=1):
        conn.execute(f"DROP TABLE IF EXISTS {name}")
        conn.execute(
            f"CREATE TABLE {name} AS SELECT * FROM fact_events "
            f"WHERE event_month = '2025-{month:02d}'"
        )
    return list(PARTITIONS)


def partition_sizes(conn: sqlite3.Connection) -> list[int]:
    """[1000] * 12: every monthly slice, after build_partitions."""
    return [
        conn.execute(f"SELECT COUNT(*) FROM {name}").fetchone()[0]
        for name in PARTITIONS
    ]


def march_via_partition(conn: sqlite3.Connection) -> tuple[int, int]:
    """(1000, 548300): March read from its partition alone - the
    other 11 partitions are never opened. That is pruning."""
    return conn.execute(
        "SELECT COUNT(*), SUM(amount) FROM fact_2025_03"
    ).fetchone()


def q1_via_partitions(conn: sqlite3.Connection) -> tuple[int, int]:
    """(3000, 1644900): Q1 reads 3 partitions, skips 9 - range
    filters on the partition key prune too."""
    return conn.execute(
        "SELECT COUNT(*), SUM(amount) FROM ("
        "SELECT * FROM fact_2025_01 UNION ALL "
        "SELECT * FROM fact_2025_02 UNION ALL "
        "SELECT * FROM fact_2025_03)"
    ).fetchone()


def march_plan_with_index(conn: sqlite3.Connection) -> list[str]:
    """Add an index on the partition key and the single-table March
    query flips to SEARCH - the planner now skips straight to the
    March rows instead of scanning the year."""
    conn.execute(
        "CREATE INDEX IF NOT EXISTS idx_fact_month "
        "ON fact_events(event_month)"
    )
    return [
        row[3]
        for row in conn.execute(
            "EXPLAIN QUERY PLAN SELECT COUNT(*), SUM(amount) "
            "FROM fact_events WHERE event_month = '2025-03'"
        )
    ]
