"""Shared seed for Day 62: Snowflake Time Travel, Fail-safe,
UNDROP and zero-copy cloning, modelled.

Honesty first: there is no Snowflake account behind this folder.
Behaviour is MODELLED in Python/SQLite from Snowflake's
documented shape, stated conservatively:

- Time Travel retention is configurable from 0 to 90 days
  depending on edition and table type. Standard edition:
  permanent tables up to 1 day. Transient and temporary tables:
  0-1 day. Longer retention (this day models a 7-day setting,
  and the 90-day ceiling) needs a higher edition.
- Fail-safe is a further 7 days after Time Travel ends, for
  PERMANENT tables only. It is not user-accessible directly:
  recovery in that window goes through Snowflake support.
- UNDROP restores a dropped table only within its Time Travel
  retention window.
- A zero-copy clone shares the source's micro-partitions at
  clone time (no data copied); storage grows only as the clone
  (or source) modifies partitions and they diverge.

Stated assumptions, small enough to check by hand:

- Bad DELETE (problem 1): orders holds 2,400,000 rows; a bad
  DELETE Fri 17:42 removes 184,000 (7.67%), leaving 2,216,000.
  An as-of query 5 minutes before the DELETE sees 2,400,000.
- Retention clock (problem 2): the DELETE is discovered Mon
  09:00, 63.3 hours later. A 1-day retention expired Sat 17:42
  (39.3 hours before discovery); a 7-day retention runs to the
  next Fri 17:42 (104.7 hours still left at discovery).
  Retained-version storage, modelled: a 480 GB table churning
  2%/day keeps 9.6 GB/day of old versions - 67.2 GB at 7 days,
  288 GB at 30 days, 864 GB at 90 days.
- UNDROP (problem 3): customers, 850,000 rows, dropped with a
  7-day retention. UNDROP on day 3 restores all 850,000 rows;
  on day 8 the window has closed. A transient table (max 1 day)
  dropped 2 days ago is already beyond UNDROP.
- Fail-safe boundary (problem 4): permanent with 7-day Time
  Travel = 7 self-service days + 7 Fail-safe days = 14 total;
  standard permanent = 1 + 7 = 8; transient = 1 + 0 = 1.
  Discovered on day 10: permanent is a support recovery with
  4 days of Fail-safe left, transient is gone. Day 15: both gone.
- Zero-copy clone (problem 5): 30,000 micro-partitions modelled
  at 16 MB each = 480 GB. At clone time all 30,000 are shared:
  0 GB extra vs 480 GB for a full copy. After dev modifies 3%
  (900 partitions), extra storage is 14.4 GB, total 494.4 GB -
  465.6 GB (97%) less than a full copy's extra 480 GB.
"""
import sqlite3

SNAPSHOTS = [("before_delete", 2_400_000), ("after_delete", 2_216_000)]
# (policy, time_travel_days, fail_safe_days) - documented shape,
# stated conservatively; 7-day and 90-day need a higher edition.
RETENTION_POLICIES = [
    ("standard_permanent", 1, 7),
    ("permanent_7d", 7, 7),
    ("permanent_90d", 90, 7),
    ("transient", 1, 0),
    ("temporary", 1, 0),
]
PARTITION_COUNT = 30_000
PARTITION_MB = 16
DIVERGED_PARTITIONS = 900  # 3% modified in the clone


def create_time_travel_db() -> sqlite3.Connection:
    conn = sqlite3.connect(":memory:")
    conn.executescript("""
        CREATE TABLE snapshots (
            label TEXT PRIMARY KEY, row_count INTEGER);
        CREATE TABLE retention_policies (
            policy TEXT PRIMARY KEY,
            time_travel_days REAL, fail_safe_days REAL);
        CREATE TABLE micro_partitions (
            partition_id INTEGER PRIMARY KEY,
            size_mb INTEGER, diverged_in_clone INTEGER);
    """)
    conn.executemany("INSERT INTO snapshots VALUES (?, ?)", SNAPSHOTS)
    conn.executemany("INSERT INTO retention_policies VALUES (?, ?, ?)",
                     RETENTION_POLICIES)
    conn.executemany(
        "INSERT INTO micro_partitions VALUES (?, ?, ?)",
        [(i, PARTITION_MB, 1 if i <= DIVERGED_PARTITIONS else 0)
         for i in range(1, PARTITION_COUNT + 1)])
    conn.commit()
    return conn
