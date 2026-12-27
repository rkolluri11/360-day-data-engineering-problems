"""Day 65, problem 1: a stream is a bookmark, not a copy.

A stream on a table records what changed since its offset -
its bookmark - without copying the table. The bookmark moves
only when a DML statement that uses the stream commits:
SELECTing from the stream to peek at the changes leaves the
offset exactly where it was, and a MERGE that fails and rolls
back consumes nothing, so the same changes are offered again
on the retry. That one rule is what makes stream consumers
safe to retry and dangerous to peek-and-assume.

Model: 10,000,000 orders, one day of change (120,000 inserts,
30,000 updates, 10,000 deletes) = 190,000 standard-stream rows
pending. Peek: still 190,000. Failed MERGE: still 190,000.
Committed MERGE: 0 pending, bookmark at today. Created with
SHOW_INITIAL_ROWS = TRUE, the same stream would instead open
with all 10,000,000 existing rows surfaced as inserts - a
backfill switch, not a default.
"""
from seed import TABLE_ROWS


def pending_rows(conn):
    """Change rows waiting behind the stream's bookmark."""
    return conn.execute(
        "SELECT pending_rows FROM stream_state "
        "WHERE stream_name = 'orders_stream'").fetchone()[0]


def after_peek(conn):
    """SELECT from the stream: the bookmark does not move."""
    return pending_rows(conn)


def after_consume(conn, committed=True):
    """Pending rows after a MERGE that used the stream.

    Only a committed DML statement advances the offset; a
    rolled-back one leaves every change pending for the retry.
    """
    return 0 if committed else pending_rows(conn)


def initial_rows_if_requested(show_initial_rows=False):
    """Rows a new stream opens with, by creation option."""
    return TABLE_ROWS if show_initial_rows else 0
