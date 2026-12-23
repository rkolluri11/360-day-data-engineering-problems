"""Shared seed for Day 65: Snowflake Streams and Tasks -
change data capture without a pipeline babysitter - modelled.

Honesty first: there is no Snowflake account behind this folder.
Behaviour is MODELLED in Python/SQLite from Snowflake's
documented shape, stated conservatively:

- A STREAM on a table is change data capture with a bookmark
  (its offset): it records inserts, updates and deletes made
  after the stream was created (SHOW_INITIAL_ROWS = TRUE also
  surfaces the existing rows as inserts). Merely SELECTing from
  a stream does not move the bookmark; using the stream in a
  DML statement (typically a MERGE) that commits advances the
  offset past the changes that statement consumed. A failed /
  rolled-back statement consumes nothing.
- A STANDARD stream records all DML: inserts as INSERT rows,
  deletes as DELETE rows, and each update as a DELETE+INSERT
  pair flagged METADATA$ISUPDATE. An APPEND-ONLY stream records
  inserts only - cheaper, and blind to updates and deletes.
- The usual consumer is MERGE INTO target USING stream: the
  update pair collapses to one net action per changed key, so
  the target is touched once per changed row, not rebuilt.
- A TASK runs one SQL statement on a schedule (interval or
  cron, minimum 1 minute) on a warehouse or serverless compute.
  Tasks are created SUSPENDED and must be resumed. Tasks chain
  into a DAG: a root task carries the schedule, child tasks run
  AFTER their predecessors, and a failed task stops its
  downstream. A WHEN SYSTEM$STREAM_HAS_DATA('<stream>') guard
  skips the run when the stream is empty, so an eager schedule
  does not start a warehouse just to find nothing.
- A stream goes STALE when its offset falls outside the source
  table's data-retention window: the changes it points at can
  no longer be read, so it must be recreated and the target
  resynced. Consuming regularly is what keeps a stream alive;
  a long pause is the classic way to kill one.

Stated assumptions, small enough to check by hand:

- The table: 10,000,000 orders. One modelled day of change:
  120,000 inserts, 30,000 updates, 10,000 deletes = 160,000
  changed rows, net table growth +110,000.
- Standard stream rows that day: 120,000 inserts + 30,000
  update pairs (60,000 rows) + 10,000 deletes = 190,000 rows.
  Append-only sees the 120,000 inserts and misses 40,000
  changes (the updates and deletes).
- Tasks (problem 4): changes land in 24 hourly bursts; a task
  polling every 5 minutes wakes 288 times a day, 264 of them
  to an empty stream. Small warehouse 2 credits/hour with the
  60-second minimum billing from Day 61.
- Stale (problem 5): modelled 14-day safety window between
  consumes; day 14 still readable, day 15 stale. The real
  window depends on the table's retention setting - the model
  states its assumption instead of promising a number.
"""
import sqlite3

TABLE_ROWS = 10_000_000       # orders before the modelled day
INSERTS_PER_DAY = 120_000
UPDATES_PER_DAY = 30_000
DELETES_PER_DAY = 10_000

# Problem 4 task / polling model - stated assumptions.
BURSTS_PER_DAY = 24           # changes land hourly
SMALL_CREDITS_PER_HOUR = 2    # Day 61 size ladder
MIN_BILLING_SECONDS = 60      # Day 61: 60-second minimum
DAG_TASKS = 3                 # merge -> quality check -> publish

# Problem 5 stale-stream model - stated assumption, see docstring.
MODELLED_RETENTION_WINDOW_DAYS = 14


def _daily_changes():
    """(action, events, standard_stream_rows) for one day."""
    return [
        ("INSERT", INSERTS_PER_DAY, INSERTS_PER_DAY),
        # Each update is a DELETE+INSERT pair in a standard stream.
        ("UPDATE", UPDATES_PER_DAY, 2 * UPDATES_PER_DAY),
        ("DELETE", DELETES_PER_DAY, DELETES_PER_DAY),
    ]


def create_cdc_db() -> sqlite3.Connection:
    conn = sqlite3.connect(":memory:")
    conn.executescript("""
        CREATE TABLE source_table (
            table_name TEXT PRIMARY KEY, rows INTEGER);
        CREATE TABLE daily_changes (
            action TEXT PRIMARY KEY, events INTEGER,
            standard_stream_rows INTEGER);
        CREATE TABLE stream_state (
            stream_name TEXT PRIMARY KEY, pending_rows INTEGER,
            days_since_consume INTEGER);
    """)
    conn.execute("INSERT INTO source_table VALUES ('orders', ?)",
                 (TABLE_ROWS,))
    conn.executemany("INSERT INTO daily_changes VALUES (?,?,?)",
                     _daily_changes())
    pending = sum(r for _, _, r in _daily_changes())
    conn.execute("INSERT INTO stream_state VALUES "
                 "('orders_stream', ?, 0)", (pending,))
    conn.commit()
    return conn
