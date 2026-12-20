"""Day 61, problem 2: an idle warehouse still burns money.

Billing follows the warehouse being UP, not queries running.
A Large (8 credits/hour) forgotten from Friday 18:00 to Monday
06:00 idles 60 hours = 480 credits for zero queries. With
AUTO_SUSPEND = 300 (suspend after 5 idle minutes) the same
weekend bills 300 seconds = 0.667 credits. A Medium left on
around the clock burns 96 credits/day; if queries plus suspend
tails bill only 3.5 hours, it burns 14. Auto-suspend is the
cheapest performance tuning there is: it tunes the bill.
"""
from problem_01_storage_compute_sizes import credits_for

WEEKEND_IDLE_HOURS = 60  # Fri 18:00 -> Mon 06:00


def idle_weekend(conn, size="LARGE", auto_suspend_seconds=None):
    """Credits for the idle weekend, with/without auto-suspend."""
    if auto_suspend_seconds is None:
        return credits_for(conn, size, WEEKEND_IDLE_HOURS * 3600)
    return credits_for(conn, size, auto_suspend_seconds)


def weekend_saving(conn, size="LARGE", auto_suspend_seconds=300):
    """(credits saved, percent saved) from auto-suspend."""
    full = idle_weekend(conn, size)
    saved = full - idle_weekend(conn, size, auto_suspend_seconds)
    return saved, saved / full * 100


def daily_burn(conn, size="MEDIUM", billed_hours=24):
    return credits_for(conn, size, billed_hours * 3600)
