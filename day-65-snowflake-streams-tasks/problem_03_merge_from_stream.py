"""Day 65, problem 3: MERGE from the stream, not a rebuild.

The consumer pattern: MERGE INTO target USING stream ON key,
insert the new, update the changed, delete the removed. The
190,000 standard-stream rows collapse to 160,000 net actions -
each update's DELETE+INSERT pair is one changed key, not two
touches - against a 10,000,000-row table. Rebuilding the
target from scratch to catch the same day reprocesses all
10,000,000 rows: 62.5x the rows touched, for the same result.
Stream + MERGE touches 1.6% of the table; the rebuild touches
100% of it, every day, forever.

Net effect on the table itself: +120,000 inserts - 10,000
deletes = +110,000 rows (updates change rows, not counts),
so 10,000,000 becomes 10,110,000.

The rule: if only 160,000 rows changed, only 160,000 rows
should move. A nightly full rebuild is a stream consumer
that throws its bookmark away.
"""
from seed import DELETES_PER_DAY, INSERTS_PER_DAY, TABLE_ROWS


def net_merge_actions(conn):
    """Keys the MERGE touches: update pairs collapse to one."""
    return conn.execute(
        "SELECT SUM(events) FROM daily_changes").fetchone()[0]


def rebuild_vs_merge(conn):
    """(rows a full rebuild touches, rows the MERGE touches,
    ratio) for the same modelled day."""
    actions = net_merge_actions(conn)
    return TABLE_ROWS, actions, TABLE_ROWS / actions


def table_rows_after_day():
    """10,000,000 + 120,000 inserts - 10,000 deletes."""
    return TABLE_ROWS + INSERTS_PER_DAY - DELETES_PER_DAY
