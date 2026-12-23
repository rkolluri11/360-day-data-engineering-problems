"""Day 65, problem 5: stale streams - the pause that kills.

A stream's bookmark points into the source table's history,
and that history is only retained for a window. Consume
regularly and the offset keeps moving into fresh history;
pause the consumer longer than the window and the stream
goes STALE - the changes behind its offset can no longer be
read. There is no catching up from a stale stream: recreate
it and resync the target.

Modelled, stated assumption (seed.py): a 14-day safety window
between consumes - the real window depends on the table's
retention setting, so the model names its number instead of
promising one. Consume on day 14: still readable, 14 days of
change waiting = 14 x 190,000 = 2,660,000 stream rows.
Come back on day 15: stale. The resync reprocesses the full
10,000,000-row table instead of one day's 160,000 net
changes - the 62.5x rebuild from problem 3, now mandatory,
plus whatever reconciliation proves nothing was lost in
the gap (15 days x 160,000 = 2,400,000 changed rows).

The rule: alert on days-since-consume long before the
window closes, and never pause a stream consumer for a
holiday freeze without checking the retention clock.
"""
from seed import (DELETES_PER_DAY, INSERTS_PER_DAY, TABLE_ROWS,
                  MODELLED_RETENTION_WINDOW_DAYS, UPDATES_PER_DAY)

STREAM_ROWS_PER_DAY = (INSERTS_PER_DAY + 2 * UPDATES_PER_DAY
                       + DELETES_PER_DAY)          # 190,000
NET_CHANGES_PER_DAY = (INSERTS_PER_DAY + UPDATES_PER_DAY
                       + DELETES_PER_DAY)           # 160,000


def stream_status(days_since_consume):
    """'readable' inside the modelled window, else 'stale'."""
    if days_since_consume <= MODELLED_RETENTION_WINDOW_DAYS:
        return "readable"
    return "stale"


def pending_after_pause(days):
    """(stream rows waiting, net changed rows) after a pause,
    while the stream is still readable."""
    return days * STREAM_ROWS_PER_DAY, days * NET_CHANGES_PER_DAY


def resync_cost():
    """(rows a stale-stream resync reprocesses, one day's net
    changes, ratio) - the rebuild, now mandatory."""
    return TABLE_ROWS, NET_CHANGES_PER_DAY, \
        TABLE_ROWS / NET_CHANGES_PER_DAY
