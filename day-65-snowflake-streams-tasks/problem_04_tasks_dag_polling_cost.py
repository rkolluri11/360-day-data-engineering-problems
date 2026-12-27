"""Day 65, problem 4: Tasks, DAGs and the cost of polling.

A TASK runs one SQL statement on a schedule - interval or
cron, minimum 1 minute - on a warehouse or serverless
compute, and it is created SUSPENDED: no RESUME, no runs.
Tasks chain into a DAG: the root carries the schedule, each
child runs AFTER its predecessor, and a failed task stops
everything downstream of it. Modelled DAG: merge -> quality
check -> publish; fail the quality check and publish runs
0 times, which is exactly the point.

The polling bill, modelled: changes land in 24 hourly bursts.
A task polling every 5 minutes wakes 288 times a day; 264 of
those wakes find an empty stream. Unguarded, each wake starts
a Small warehouse (2 credits/hour, Day 61) billed the
60-second minimum: 288 x 60 s = 9.6 credits/day, mostly for
finding nothing, at 2.5 minutes average latency. Add the
WHEN SYSTEM$STREAM_HAS_DATA guard and the empty wakes are
skipped without starting the warehouse: 24 real runs,
0.8 credits/day, same 2.5-minute freshness - a 91.7% saving.
Hourly polling costs the same 0.8 credits but at 30 minutes
average latency; every 15 minutes unguarded is 96 runs,
3.2 credits, 7.5 minutes.

Caveat: the guard saves only the empty wakes. If changes
trickle continuously, every poll finds data, the guard passes
288 times, and the bill is 9.6 credits either way - then the
schedule interval itself is the cost decision.
"""
from seed import (BURSTS_PER_DAY, DAG_TASKS,
                  MIN_BILLING_SECONDS, SMALL_CREDITS_PER_HOUR)


def polling(interval_minutes, guarded=False,
            bursts_per_day=BURSTS_PER_DAY):
    """(wakes/day, runs that start a warehouse, credits/day,
    average latency minutes) for a polling task.

    Each real run is billed at least the 60-second minimum;
    a change waits on average half the polling interval. The
    guard skips wakes that find an empty stream.
    """
    wakes = 24 * 60 // interval_minutes
    runs = min(wakes, bursts_per_day) if guarded else wakes
    credits = (runs * MIN_BILLING_SECONDS / 3600
               * SMALL_CREDITS_PER_HOUR)
    return wakes, runs, credits, interval_minutes / 2


def empty_wakes(interval_minutes, bursts_per_day=BURSTS_PER_DAY):
    """Polls a day that find an empty stream (hourly bursts)."""
    wakes = 24 * 60 // interval_minutes
    return wakes - min(wakes, bursts_per_day)


def dag_outcome(resumed=True, fail_at=None):
    """(tasks completed, downstream tasks run) for the DAG.

    Tasks are created suspended: unresumed, nothing runs.
    A failure stops every task after it in the chain.
    """
    if not resumed:
        return 0, 0
    if fail_at is None:
        return DAG_TASKS, DAG_TASKS - 1
    completed = fail_at - 1
    return completed, 0
