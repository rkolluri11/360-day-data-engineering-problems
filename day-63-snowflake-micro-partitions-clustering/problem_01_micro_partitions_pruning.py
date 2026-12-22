"""Day 63, problem 1: automatic micro-partitions and pruning.

Snowflake splits a table into micro-partitions automatically as
data loads - roughly 50-500 MB uncompressed each, columnar
inside, no partition DDL, no index to build. For each partition
it keeps metadata: the min and max of every column. A query
prunes a partition when that metadata proves nothing inside can
match.

Model: 1,000 partitions x 100 MB = 100 GB, 500,000,000 rows over
1,000 days. Loaded in date order ("natural"), a last-30-days
query scans 30 partitions (3%), prunes 970 (97%), reads 3 GB.
The same rows loaded shuffled: every partition spans all 1,000
days, so the same query scans all 1,000 partitions, 100 GB, to
return the same 15,000,000 rows. Load order decided it.
"""
from seed import PARTITION_COUNT, PARTITION_MB, ROWS_PER_PARTITION


def scanned_for_date_range(conn, layout, first_day, last_day):
    """Partitions whose [min_day, max_day] overlaps the query range.

    This is the pruning rule: metadata proves a partition cannot
    match only when its whole range sits outside the predicate.
    """
    return conn.execute(
        """SELECT COUNT(*) FROM micro_partitions
           WHERE layout = ? AND min_day <= ? AND max_day >= ?""",
        (layout, last_day, first_day)).fetchone()[0]


def pruning_report(conn, layout, first_day, last_day):
    """(scanned, pruned, percent scanned, GB scanned)."""
    scanned = scanned_for_date_range(conn, layout, first_day, last_day)
    return (scanned, PARTITION_COUNT - scanned,
            scanned / PARTITION_COUNT * 100,
            scanned * PARTITION_MB / 1000)


def table_totals():
    """(partitions, GB uncompressed, rows) for the modelled table."""
    return (PARTITION_COUNT, PARTITION_COUNT * PARTITION_MB / 1000,
            PARTITION_COUNT * ROWS_PER_PARTITION)


def rows_returned(days):
    """Rows in a date range: one partition-day is 500,000 rows."""
    return days * ROWS_PER_PARTITION
