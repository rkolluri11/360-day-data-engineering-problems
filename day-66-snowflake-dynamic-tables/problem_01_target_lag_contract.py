"""Day 66, problem 1: target lag is a freshness contract.

Day 65 built freshness by hand: a stream bookmark, a task
polling every 5 minutes, a WHEN guard so empty wakes cost
nothing, a MERGE to apply the changes. A dynamic table asks
for the outcome instead: TARGET_LAG = '5 minutes' means "this
result may be at most 5 minutes stale" and Snowflake decides
when to refresh. One object replaces the stream + task +
MERGE plumbing, and a refresh that finds no base-table
changes does no warehouse work - the guard is built in.

Model (Day 65 numbers: changes in 24 hourly bursts, Small
warehouse 2 credits/hour, 60-second minimum): a 5-minute
target lag checks 288 times a day but only 24 checks find
changes, so 24 refreshes run: 24 x 60 s = 0.8 credits/day,
worst-case staleness 5 minutes. Day 65's unguarded 5-minute
task paid 9.6 credits for the same freshness; the guarded
task also paid 0.8, but you built and babysit the guard.
Under a continuous trickle every check finds changes: 288
refreshes, 9.6 credits - then the lag itself is the cost
decision, exactly as the polling interval was.
"""
from seed import (BURSTS_PER_DAY, MIN_BILLING_SECONDS,
                  SMALL_CREDITS_PER_HOUR)


def refreshes(target_lag_minutes, bursts_per_day=BURSTS_PER_DAY):
    """(checks/day, refreshes that do work, credits/day,
    worst-case staleness minutes) for a target lag.

    Snowflake checks often enough to honour the lag; a check
    that finds no base-table changes refreshes nothing and
    bills no warehouse time. Each real refresh is billed at
    least the 60-second minimum.
    """
    checks = 24 * 60 // target_lag_minutes
    runs = min(checks, bursts_per_day)
    credits = (runs * MIN_BILLING_SECONDS / 3600
               * SMALL_CREDITS_PER_HOUR)
    return checks, runs, credits, target_lag_minutes


def plumbing_objects(approach):
    """Objects you create and babysit, by approach.

    Dynamic table: the table itself, refresh managed.
    Streams+Tasks: stream + task + MERGE target, and the
    Day 65 DAG shape adds quality-check and publish tasks.
    """
    return {"DYNAMIC_TABLE": 1,
            "STREAMS_TASKS": 3,
            "STREAMS_TASKS_DAG": 5}[approach]
