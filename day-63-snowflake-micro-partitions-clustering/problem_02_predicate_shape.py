"""Day 63, problem 2: the predicate shape decides pruning.

Pruning works only when the filtered column's per-partition
min/max can rule partitions out. A 30-day date filter on the
natural layout scans 30 partitions; widen it to 365 days and it
scans 365 (36.5%) - pruning follows the range width. But
status = 'REFUNDED' scans all 1,000: status is low-cardinality
and every partition contains every status, so no partition's
metadata can rule it out, even though REFUNDED is modelled at
only 2% of rows (10,000,000 of 500,000,000). Scanned is not
returned. Cluster by status instead and the status query scans
250 partitions (one status of four) - while the date query now
scans all 1,000. You prune on the column you organised by.
"""
from problem_01_micro_partitions_pruning import scanned_for_date_range
from seed import PARTITION_COUNT, ROWS_PER_PARTITION, REFUNDED_SHARE


def scanned_for_status(conn, layout, status):
    """Partitions that may contain the status (status NULL = all)."""
    return conn.execute(
        """SELECT COUNT(*) FROM micro_partitions
           WHERE layout = ? AND (status IS NULL OR status = ?)""",
        (layout, status)).fetchone()[0]


def scanned_for_date_and_status(conn, layout, first_day, last_day, status):
    """Both predicates: a partition must survive both to be scanned."""
    return conn.execute(
        """SELECT COUNT(*) FROM micro_partitions
           WHERE layout = ? AND min_day <= ? AND max_day >= ?
             AND (status IS NULL OR status = ?)""",
        (layout, last_day, first_day, status)).fetchone()[0]


def refunded_rows():
    """Modelled REFUNDED rows: 2% of 500,000,000."""
    return int(PARTITION_COUNT * ROWS_PER_PARTITION * REFUNDED_SHARE)


def date_scan_percent(conn, layout, first_day, last_day):
    scanned = scanned_for_date_range(conn, layout, first_day, last_day)
    return scanned / PARTITION_COUNT * 100
