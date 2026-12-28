"""Day 66, problem 2: incremental vs full refresh.

A refresh can process only the rows that changed since the
last refresh (INCREMENTAL - the stream-MERGE idea, managed)
or re-execute the whole query over the whole base table
(FULL). Same result, wildly different work.

Model (10,000,000 orders, 160,000 net changes a day in 24
hourly bursts, so 24 refreshes a day): incremental touches
the 160,000 changed rows a day, under 6,700 a refresh. Full
touches 10,000,000 rows a refresh, 240,000,000 a day -
1,500x the row-touches for the same table. Credits, with
the stated runtimes (incremental inside the 60-second
minimum, full modelled at 10 minutes on a Small warehouse):
0.8 vs 8.0 credits/day, 10x - the minimum billing hides
most of the touch ratio until the table grows. Either way,
the refresh mode is the bill.
"""
from seed import (BURSTS_PER_DAY, FULL_REFRESH_MINUTES,
                  MIN_BILLING_SECONDS, NET_CHANGES_PER_DAY,
                  SMALL_CREDITS_PER_HOUR, TABLE_ROWS)


def daily_touches(mode):
    """Row-touches a day at 24 refreshes, by refresh mode."""
    if mode == "INCREMENTAL":
        return NET_CHANGES_PER_DAY
    return BURSTS_PER_DAY * TABLE_ROWS     # FULL


def touches_per_refresh(mode):
    """Row-touches in one hourly refresh, by mode."""
    return daily_touches(mode) / BURSTS_PER_DAY


def daily_credits(mode):
    """Credits a day at 24 refreshes, stated runtimes."""
    if mode == "INCREMENTAL":
        seconds = MIN_BILLING_SECONDS
    else:
        seconds = FULL_REFRESH_MINUTES * 60
    return (BURSTS_PER_DAY * seconds / 3600
            * SMALL_CREDITS_PER_HOUR)


def full_vs_incremental():
    """(full touches/day, incremental touches/day, ratio)."""
    full = daily_touches("FULL")
    incr = daily_touches("INCREMENTAL")
    return full, incr, full / incr
