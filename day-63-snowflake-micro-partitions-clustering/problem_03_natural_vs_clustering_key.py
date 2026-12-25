"""Day 63, problem 3: natural clustering vs a clustering key.

If load order already correlates with the query column, the
table is naturally clustered and a clustering key buys nothing.
Clustering depth says how spread out one value's rows are: the
average number of partitions covering a given day. Modelled
from the metadata (SYSTEM$CLUSTERING_INFORMATION reports the
real thing in Snowflake; this is computed, not measured):

- natural (loaded by date): depth 1.0, each partition spans
  1 day, 30-day query scans 30 partitions.
- shuffled (merged sources, backfills): depth 1,000, every
  partition spans all 1,000 days, query scans 1,000.
- clustered (CLUSTER BY the date column, automatic clustering
  rewrites partitions): depth ~3.0, each partition spans 3 days,
  query scans 32. Near-natural, not perfect - real clustering
  overlaps, and the rewriting is not free (problem 4).
"""
from problem_01_micro_partitions_pruning import scanned_for_date_range
from seed import DAYS


def average_depth(conn, layout):
    """Average partitions covering one day value, over all days."""
    total = 0
    for day in range(DAYS):
        total += conn.execute(
            """SELECT COUNT(*) FROM micro_partitions
               WHERE layout = ? AND min_day <= ? AND max_day >= ?""",
            (layout, day, day)).fetchone()[0]
    return total / DAYS


def average_span_days(conn, layout):
    """Average [min_day, max_day] width of a partition, in days."""
    return conn.execute(
        """SELECT AVG(max_day - min_day + 1) FROM micro_partitions
           WHERE layout = ?""", (layout,)).fetchone()[0]


def layout_report(conn, layout):
    """(depth, span days, partitions scanned by a 30-day query)."""
    return (average_depth(conn, layout), average_span_days(conn, layout),
            scanned_for_date_range(conn, layout, DAYS - 30, DAYS - 1))
