"""Shared seed for Day 66: Snowflake Dynamic Tables vs
Streams+Tasks - the declarative pipeline decision - modelled.

Honesty first: there is no Snowflake account behind this folder.
Behaviour is MODELLED in Python/SQLite from Snowflake's
documented shape, stated conservatively:

- A DYNAMIC TABLE is declarative: you write one SELECT and a
  TARGET_LAG (how stale the result may get, e.g. '5 minutes',
  or DOWNSTREAM), and Snowflake schedules and runs the
  refreshes itself. There is no stream to consume, no task to
  resume, no MERGE to write - the pipeline plumbing Day 65
  built by hand is managed for you. A refresh that finds no
  changes in the base tables does no warehouse work.
- REFRESH_MODE is AUTO by default: Snowflake picks INCREMENTAL
  refresh (process only the rows that changed) when the query
  shape allows it, and FULL refresh (re-execute the whole
  query over the whole base) when it does not - for example
  non-deterministic functions or unsupported constructs. You
  can force INCREMENTAL (creation fails if the query cannot
  do it) or FULL. The mode is visible after creation; AUTO
  choosing FULL is the expensive surprise.
- Dynamic tables CHAIN: a dynamic table can read another.
  Each table's target lag is its own staleness bound, so a
  chain's end-to-end staleness is the sum of its lags unless
  the upstream tables use TARGET_LAG = DOWNSTREAM, which
  means "only as fresh as the downstream table needs".
- What a dynamic table cannot do is anything procedural: it
  is one declarative SELECT. No multi-statement logic, no
  branching quality gate that holds a publish, no custom
  MERGE semantics, no side effects (alerts, calls, writes to
  other tables). Those still belong to Streams+Tasks (Day 65)
  - or to a hybrid: dynamic table for the transform, a task
  for the gate and the alert.

Stated assumptions, small enough to check by hand, carried
over from Day 65 so the two days compare like with like:

- The table: 10,000,000 orders. One modelled day of change:
  120,000 inserts, 30,000 updates, 10,000 deletes = 160,000
  net changed rows, landing in 24 hourly bursts.
- Small warehouse 2 credits/hour (Day 61 ladder) with the
  60-second minimum billing. An incremental refresh of one
  hourly burst (~6,667 changed rows) is modelled inside that
  60-second minimum; a FULL refresh re-reading 10,000,000
  rows is modelled at 10 minutes of Small warehouse time.
  Both runtimes are stated assumptions, not measurements.
- Chain model: 3 dynamic tables in a row (bronze -> silver
  -> gold), each TARGET_LAG 5 minutes, vs the same chain
  with DOWNSTREAM upstream and 5 minutes on the final table.
"""
import sqlite3

TABLE_ROWS = 10_000_000       # orders, as Day 65
INSERTS_PER_DAY = 120_000
UPDATES_PER_DAY = 30_000
DELETES_PER_DAY = 10_000
NET_CHANGES_PER_DAY = (INSERTS_PER_DAY + UPDATES_PER_DAY
                       + DELETES_PER_DAY)          # 160,000
BURSTS_PER_DAY = 24           # changes land hourly, as Day 65

SMALL_CREDITS_PER_HOUR = 2    # Day 61 size ladder
MIN_BILLING_SECONDS = 60      # Day 61: 60-second minimum
FULL_REFRESH_MINUTES = 10     # modelled runtime, stated above

CHAIN_TABLES = 3              # bronze -> silver -> gold
CHAIN_LAG_MINUTES = 5         # each, in the naive chain


def _daily_changes():
    """(action, events) for one modelled day, as Day 65."""
    return [
        ("INSERT", INSERTS_PER_DAY),
        ("UPDATE", UPDATES_PER_DAY),
        ("DELETE", DELETES_PER_DAY),
    ]


def create_dynamic_db() -> sqlite3.Connection:
    conn = sqlite3.connect(":memory:")
    conn.executescript("""
        CREATE TABLE source_table (
            table_name TEXT PRIMARY KEY, rows INTEGER);
        CREATE TABLE daily_changes (
            action TEXT PRIMARY KEY, events INTEGER);
        CREATE TABLE dynamic_table_state (
            table_name TEXT PRIMARY KEY,
            target_lag_minutes INTEGER, refresh_mode TEXT);
    """)
    conn.execute("INSERT INTO source_table VALUES ('orders', ?)",
                 (TABLE_ROWS,))
    conn.executemany("INSERT INTO daily_changes VALUES (?,?)",
                     _daily_changes())
    conn.execute("INSERT INTO dynamic_table_state VALUES "
                 "('orders_mart', 5, 'AUTO')")
    conn.commit()
    return conn
