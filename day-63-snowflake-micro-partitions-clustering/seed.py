"""Shared seed for Day 63: Snowflake micro-partitions, clustering
and partition pruning, modelled.

Honesty first: there is no Snowflake account behind this folder.
Behaviour is MODELLED in Python/SQLite from Snowflake's
documented shape, stated conservatively:

- Snowflake stores table data automatically in micro-partitions:
  contiguous units of storage, roughly 50-500 MB of UNCOMPRESSED
  data each, columnar inside, created automatically as data is
  loaded. The user does not declare partitions and there is no
  index to build.
- For each micro-partition Snowflake keeps metadata, including
  the minimum and maximum value of each column in that partition.
  A query predicate can prune (skip) a partition only when the
  metadata proves no row inside can match.
- Data loaded in an order that correlates with a column (the
  classic case: loaded by date, queried by date) is naturally
  clustered: each partition covers a narrow value range and
  pruning works with no clustering key at all.
- A clustering key tells Snowflake to co-locate rows with similar
  key values; automatic clustering then rewrites micro-partitions
  in the background to maintain that order, and that rewriting
  consumes credits. Clustering depth / overlap describe how many
  partitions a given value's rows are spread across
  (SYSTEM$CLUSTERING_INFORMATION reports this in Snowflake; here
  it is computed from the modelled metadata, not measured).

Stated assumptions, small enough to check by hand:

- The table: 1,000 micro-partitions modelled at 100 MB
  uncompressed each (inside the documented 50-500 MB range) =
  100 GB, 500,000 rows per partition = 500,000,000 rows, loaded
  over 1,000 days (day 0 .. day 999).
- Layout "natural": loaded in date order, partition i holds only
  day i (min_day = max_day = i). A last-30-days query scans 30
  partitions (3%), prunes 970 (97%), reads 3 GB of 100 GB, and
  returns 15,000,000 rows (3% of the table).
- Layout "shuffled": the same rows loaded in random order (merged
  sources, backfills). Modelled worst case, labelled as such:
  every partition's min/max spans all 1,000 days, so the same
  30-day query scans all 1,000 partitions (100 GB) to return the
  same 15,000,000 rows.
- Layout "clustered": after a clustering key on the date column
  and reclustering, each partition spans 3 days (imperfect, as
  real clustering is): the 30-day query scans 32 partitions,
  average clustering depth ~3.0, vs 1.0 natural and 1,000 shuffled.
- Predicate shape (problem 2): status is low-cardinality and
  every natural partition contains every status, so
  status = 'REFUNDED' (modelled 2% of rows = 10,000,000) prunes
  nothing and scans 1,000 partitions. Clustered by status
  instead, it would scan 250 (one status of four) - but then a
  date query scans all 1,000. A 365-day date query on the natural
  layout scans 365 partitions (36.5%).
- Reclustering cost (problem 4), modelled assumptions, NOT a
  Snowflake quote: scan time 0.6 s per partition on a Large
  warehouse (8 credits/hour, Day 61), so scanning 968 fewer
  partitions (1,000 -> 32) saves 580.8 s = 1.291 credits per
  query. One-off reclustering of the shuffled table modelled at
  25 credits; break-even is 20 queries. Ongoing automatic
  clustering maintenance modelled at 0.5 credits/day
  (15 credits/month) for this table's churn.
- When not to cluster (problem 5): five scenarios scored as
  monthly credits saved minus maintenance. Big shuffled table
  queried daily: +23.7, cluster. Already natural: -15. Small
  10-partition table: -1.64. Low-cardinality key that does not
  match the query pattern: -15. Write-heavy churn: -21.3.
"""
import sqlite3

PARTITION_COUNT = 1_000
PARTITION_MB = 100          # uncompressed, inside documented 50-500 MB
ROWS_PER_PARTITION = 500_000
DAYS = 1_000                # day 0 .. day 999
STATUSES = ["PAID", "PENDING", "REFUNDED", "CANCELLED"]
REFUNDED_SHARE = 0.02       # modelled share of rows

# Problem 4/5 cost model - stated assumptions, not Snowflake quotes.
SCAN_SECONDS_PER_PARTITION = 0.6
LARGE_CREDITS_PER_HOUR = 8          # Day 61 size ladder
RECLUSTER_ONE_OFF_CREDITS = 25.0    # modelled
MAINTENANCE_CREDITS_PER_DAY = 0.5   # modelled, this table's churn

# (name, partitions, scanned_before, scanned_after,
#  queries_per_month, maintenance_credits_per_month)
CLUSTER_SCENARIOS = [
    ("big_shuffled_daily", 1_000, 1_000, 32, 30, 15.0),
    ("already_natural", 1_000, 30, 30, 30, 15.0),
    ("small_table", 10, 10, 1, 30, 2.0),
    ("low_cardinality_key", 1_000, 1_000, 1_000, 30, 15.0),
    ("write_heavy", 1_000, 1_000, 32, 30, 60.0),
]


def _partitions():
    """(layout, partition_id, min_day, max_day, status)

    status is None when the partition contains every status (so a
    status predicate can never prune it); a single status value
    means only that status lives in the partition.
    """
    rows = []
    for i in range(PARTITION_COUNT):
        rows.append(("natural", i, i, i, None))
        rows.append(("shuffled", i, 0, DAYS - 1, None))
        rows.append(("clustered", i, i, min(i + 2, DAYS + 1), None))
        rows.append(("clustered_by_status", i, 0, DAYS - 1,
                     STATUSES[i % len(STATUSES)]))
    return rows


def create_micro_partition_db() -> sqlite3.Connection:
    conn = sqlite3.connect(":memory:")
    conn.executescript("""
        CREATE TABLE micro_partitions (
            layout TEXT, partition_id INTEGER,
            min_day INTEGER, max_day INTEGER, status TEXT);
        CREATE TABLE cluster_scenarios (
            name TEXT PRIMARY KEY, partitions INTEGER,
            scanned_before INTEGER, scanned_after INTEGER,
            queries_per_month INTEGER,
            maintenance_credits_per_month REAL);
    """)
    conn.executemany("INSERT INTO micro_partitions VALUES (?,?,?,?,?)",
                     _partitions())
    conn.executemany("INSERT INTO cluster_scenarios VALUES (?,?,?,?,?,?)",
                     CLUSTER_SCENARIOS)
    conn.commit()
    return conn
