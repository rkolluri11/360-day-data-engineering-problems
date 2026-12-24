"""Day 62, problem 3: UNDROP - the DROP you regret, undone.

A dropped table is not gone immediately: within its Time
Travel retention window, UNDROP brings it back with its data.
Modelled: customers (850,000 rows) dropped with a 7-day
retention. UNDROP on day 3 restores all 850,000 rows. On day 8
the window has closed and UNDROP no longer works - whatever
remains is Fail-safe territory (problem 4), not self-service.
A transient table caps at 1 day of retention, so a drop
noticed on day 2 is already beyond UNDROP. The verb is easy;
the clock from problem 2 is the whole game.
"""
from problem_02_retention_window import retention_days

DROPPED_ROWS = 850_000


def undrop(conn, policy="permanent_7d", days_since_drop=3,
           rows=DROPPED_ROWS):
    """(restored?, rows restored) for an UNDROP attempt."""
    if days_since_drop <= retention_days(conn, policy):
        return True, rows
    return False, 0
