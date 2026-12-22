"""Day 63, problem 4: reclustering costs credits; count payback.

Automatic clustering rewrites micro-partitions in the background
to maintain the key order, and that work consumes credits. So a
clustering key is an investment: one-off reclustering plus
ongoing maintenance, against credits saved per query.

Modelled assumptions, stated in seed.py and NOT a Snowflake
quote: 0.6 s scan per partition on a Large warehouse (8
credits/hour); one-off reclustering of the shuffled table 25
credits; maintenance 0.5 credits/day at this churn. Going from
1,000 scanned partitions to 32 saves 968 partitions = 580.8 s =
1.291 credits per query. Break-even: 25 / 1.291 = 19.4, so 20
queries - 20 days if queried daily, 20 months if monthly.
Maintenance vs saving: queried daily, net +0.791 credits/day;
queried weekly, the saving averages 0.184/day against 0.5/day
maintenance - a slow leak.
"""
import math

from seed import (LARGE_CREDITS_PER_HOUR, MAINTENANCE_CREDITS_PER_DAY,
                  RECLUSTER_ONE_OFF_CREDITS, SCAN_SECONDS_PER_PARTITION)


def credits_per_partition_scan():
    """Large warehouse: 0.6 s at 8 credits/hour."""
    return SCAN_SECONDS_PER_PARTITION / 3600 * LARGE_CREDITS_PER_HOUR


def saving_per_query(scanned_before, scanned_after):
    """(partitions saved, seconds saved, credits saved)."""
    saved = scanned_before - scanned_after
    return (saved, saved * SCAN_SECONDS_PER_PARTITION,
            saved * credits_per_partition_scan())


def break_even_queries(scanned_before, scanned_after,
                       one_off_credits=RECLUSTER_ONE_OFF_CREDITS):
    """Queries needed for savings to repay the one-off recluster."""
    _, _, credits = saving_per_query(scanned_before, scanned_after)
    return math.ceil(one_off_credits / credits)


def net_credits_per_day(scanned_before, scanned_after, queries_per_day,
                        maintenance_per_day=MAINTENANCE_CREDITS_PER_DAY):
    """Daily query saving minus daily clustering maintenance."""
    _, _, credits = saving_per_query(scanned_before, scanned_after)
    return credits * queries_per_day - maintenance_per_day
