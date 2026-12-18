"""Day 57, problem 5: proving it - same answer, fewer rows read.

Pruning and clustering are only safe if the answer does not move.
So prove it the way Day 56 proved idempotency: a fingerprint -
count, SUM(amount), and the weighted checksum SUM(event_id *
amount) - computed three ways for March: full scan over the year,
the March partition alone, and the indexed single table. All
three read (1000, 548300, 1372416000). East-in-March fingerprints
(250, 136250) clustered and unclustered. Rows examined is the
only thing that changed: 12,000 -> 1,000 (partition) -> 250
(clustered). And the partitioned copy reconciles against the
source month by month with zero differing months - the split
lost nothing and duplicated nothing. If a "faster" layout ever
changes the fingerprint, it is not an optimization; it is a bug
with good marketing.
"""

from __future__ import annotations

import sqlite3

from problem_02_partition_pruning import PARTITIONS, build_partitions
from problem_03_clustering import build_clustered_march


def march_fingerprint_full_scan(conn: sqlite3.Connection) -> tuple[int, int, int]:
    """(1000, 548300, 1372416000): March via scanning the whole year."""
    return conn.execute(
        "SELECT COUNT(*), SUM(amount), SUM(event_id * amount) "
        "FROM fact_events WHERE event_month = '2025-03'"
    ).fetchone()


def march_fingerprint_partition(conn: sqlite3.Connection) -> tuple[int, int, int]:
    """The same fingerprint from the March partition alone."""
    build_partitions(conn)
    return conn.execute(
        "SELECT COUNT(*), SUM(amount), SUM(event_id * amount) "
        "FROM fact_2025_03"
    ).fetchone()


def march_fingerprint_indexed(conn: sqlite3.Connection) -> tuple[int, int, int]:
    """The same fingerprint via the event_month index SEARCH."""
    conn.execute(
        "CREATE INDEX IF NOT EXISTS idx_fact_month "
        "ON fact_events(event_month)"
    )
    return march_fingerprint_full_scan(conn)


def east_fingerprint_clustered(conn: sqlite3.Connection) -> tuple[int, int]:
    """(250, 136250): East in March from the region-clustered layout."""
    build_clustered_march(conn)
    return conn.execute(
        "SELECT COUNT(*), SUM(amount) FROM march_clustered "
        "WHERE region = 'East'"
    ).fetchone()


def differing_months(conn: sqlite3.Connection) -> int:
    """0: every partition reconciles with the source month it came
    from - same count, same sum, all 12 months."""
    build_partitions(conn)
    differing = 0
    for month, name in enumerate(PARTITIONS, start=1):
        source = conn.execute(
            "SELECT COUNT(*), SUM(amount) FROM fact_events "
            f"WHERE event_month = '2025-{month:02d}'"
        ).fetchone()
        partition = conn.execute(
            f"SELECT COUNT(*), SUM(amount) FROM {name}"
        ).fetchone()
        if source != partition:
            differing += 1
    return differing


def rows_examined_ladder(conn: sqlite3.Connection) -> tuple[int, int, int]:
    """(12000, 1000, 250): rows examined for East-in-March as a full
    scan of the year, inside the March partition, and clustered by
    region. Same 250 rows returned at every step."""
    build_partitions(conn)
    build_clustered_march(conn)
    full = conn.execute("SELECT COUNT(*) FROM fact_events").fetchone()[0]
    partition = conn.execute("SELECT COUNT(*) FROM fact_2025_03").fetchone()[0]
    clustered = conn.execute(
        "SELECT COUNT(*) FROM march_clustered WHERE region = 'East'"
    ).fetchone()[0]
    return full, partition, clustered
