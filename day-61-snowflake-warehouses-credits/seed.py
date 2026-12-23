"""Shared seed for Day 61: Snowflake warehouse economics, modelled.

Honesty first: there is no Snowflake account behind this folder.
Credits are MODELLED in Python/SQLite from Snowflake's published
billing shape - warehouse sizes doubling credits per hour
(XS 1, S 2, M 4, L 8, XL 16), per-second billing with a 60-second
minimum each time a warehouse starts/resumes, and zero compute
credits while suspended (storage is billed separately and is not
modelled here). Runtimes, concurrency (8 queries per cluster) and
daily burn are stated assumptions, small enough to check by hand:

- Sizes (problem 1): one query runs 960s XS / 480s S / 300s M /
  240s L. Credits: 0.267 / 0.267 / 0.333 / 0.533. XS->L is 4x
  faster at 8x the rate, so it costs 2x the credits - resize
  only pays when speedup beats the size multiplier.
- Idle burn (problem 2): a Large (8 cr/hr) left running Fri 18:00
  to Mon 06:00 is 60 idle hours = 480 credits, zero queries.
  AUTO_SUSPEND = 300 bills 0.667 credits instead: 479.333 saved
  (99.86%). A Medium left on 24h burns 96; billed 3.5h with
  auto-suspend it burns 14.
- Minimum billing (problem 3): 120 separate 5-second queries,
  each resuming a Medium, bill 60s each = 8 credits for 0.667
  credits of compute (12x). Batched 10-per-run (12 runs of 50s,
  billed 60s) they cost 0.8 credits - 90% less.
- Resize vs multi-cluster (problem 4): 32 queries x 60s, 8
  concurrent per cluster (model assumption). One Medium cluster:
  240s elapsed, 0.267 credits, 90s average queue wait. Four
  Medium clusters: 60s elapsed, same 0.267 credits, no wait.
  Resize to Large (each query 30s): 120s elapsed, same credits.
  Multi-cluster fixes queues; resize speeds a single query -
  one 240s query on Medium gains nothing from extra clusters.
- Forecast (problem 5): 720 credits used in 12 days (60/day
  average), 1,500-credit month, 18 days left. Forecast 1,800 -
  300 over budget; the cap hits in 13 days (day 25), the 80%
  alert (1,200) in 8 days (day 20). Cutting 20 credits/day of
  idle burn brings the forecast to 1,440, under budget.
"""
import sqlite3

SIZES = [("X-SMALL", 1), ("SMALL", 2), ("MEDIUM", 4),
         ("LARGE", 8), ("X-LARGE", 16)]
QUERY_RUNTIMES = [("X-SMALL", 960), ("SMALL", 480),
                  ("MEDIUM", 300), ("LARGE", 240)]
DAILY_BURN = [58, 62, 60, 64, 56, 60, 62, 58, 60, 64, 56, 60]  # sum 720


def create_warehouse_db() -> sqlite3.Connection:
    conn = sqlite3.connect(":memory:")
    conn.executescript("""
        CREATE TABLE warehouse_sizes (
            size TEXT PRIMARY KEY, credits_per_hour REAL);
        CREATE TABLE query_runtimes (
            size TEXT PRIMARY KEY, runtime_seconds INTEGER);
        CREATE TABLE daily_burn (
            day INTEGER PRIMARY KEY, credits REAL);
    """)
    conn.executemany("INSERT INTO warehouse_sizes VALUES (?, ?)", SIZES)
    conn.executemany("INSERT INTO query_runtimes VALUES (?, ?)",
                     QUERY_RUNTIMES)
    conn.executemany("INSERT INTO daily_burn VALUES (?, ?)",
                     list(enumerate(DAILY_BURN, start=1)))
    conn.commit()
    return conn
