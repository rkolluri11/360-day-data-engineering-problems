"""Day 64, problem 5: Snowpipe vs scheduled COPY.

Files arrive continuously: one 100 MB file every 15 minutes =
96 files, 9,600 MB a day. Two ways to load them.

Scheduled COPY on a Small warehouse (2 credits/hour, Day 61,
60-second minimum billing per run): hourly means 24 runs, each
loading 4 files in ~2 s but billed the 60 s minimum -
24 x 60 s = 0.4 hours = 0.8 credits/day, average latency
30 minutes. Every 15 minutes means 96 runs and the minimum
billing bites: 96 x 60 s = 3.2 credits/day for 7.5 minutes of
average latency. Once a day is cheapest of all - one run,
0.033 credits - at 12 hours average latency.

Snowpipe loads each file as it arrives, on Snowflake-managed
serverless compute: no warehouse to size, start or suspend,
latency modelled at ~1 minute (the docs say minutes). At a
modelled 0.1 credits/GB - a stated assumption, not a quote -
9.6 GB/day costs 0.96 credits/day: roughly the hourly COPY
bill, with minute-level latency instead of half an hour.

The rule: batch COPY when hours of latency are fine and files
are big; Snowpipe when files trickle in and freshness matters;
frequent scheduled COPY is the worst of both, because the
60-second minimum charges you for a warehouse that mostly
waits. Snowpipe keeps its own 14-day load history, separate
from COPY's 64 - loading the same files both ways duplicates.
"""
from seed import (FILES_PER_DAY, FILE_MB, MIN_BILLING_SECONDS,
                  SMALL_CREDITS_PER_HOUR, SNOWPIPE_CREDITS_PER_GB,
                  SNOWPIPE_LATENCY_MINUTES)


def scheduled_copy(runs_per_day):
    """(credits/day, average latency minutes) for scheduled COPY.

    Each run is billed at least the 60-second minimum; a file
    waits on average half the interval between runs.
    """
    credits = (runs_per_day * MIN_BILLING_SECONDS / 3600
               * SMALL_CREDITS_PER_HOUR)
    avg_latency = (24 * 60 / runs_per_day) / 2
    return credits, avg_latency


def snowpipe():
    """(credits/day, latency minutes), modelled rate."""
    gb_per_day = FILES_PER_DAY * FILE_MB / 1000
    return gb_per_day * SNOWPIPE_CREDITS_PER_GB, \
        SNOWPIPE_LATENCY_MINUTES


def comparison():
    """(label, credits/day, avg latency minutes), cheapest first
    by latency: daily COPY, hourly COPY, 15-min COPY, Snowpipe.
    """
    return [
        ("copy_daily", *scheduled_copy(1)),
        ("copy_hourly", *scheduled_copy(24)),
        ("copy_every_15_min", *scheduled_copy(96)),
        ("snowpipe", *snowpipe()),
    ]
