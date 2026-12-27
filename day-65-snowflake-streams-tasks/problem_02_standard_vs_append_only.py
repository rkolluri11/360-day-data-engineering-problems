"""Day 65, problem 2: standard vs append-only streams.

Two stream flavours, one modelled day on a 10,000,000-row
orders table: 120,000 inserts, 30,000 updates, 10,000 deletes.

A STANDARD stream records everything: 120,000 INSERT rows,
each of the 30,000 updates as a DELETE+INSERT pair flagged
METADATA$ISUPDATE (60,000 rows), and 10,000 DELETE rows -
190,000 change rows in total. Nothing that happened to the
table is invisible.

An APPEND-ONLY stream records inserts only: 120,000 rows,
and it is blind to the other 40,000 changes - every update
and every delete. That is the right trade for an insert-only
event log feeding a downstream table, and silent corruption
for a mirror that must reflect corrections and removals:
the target would keep 30,000 stale versions and 10,000 rows
that no longer exist.

The rule: append-only only when the source truly never
updates or deletes - or when nobody downstream cares.
"""


def stream_rows(conn, flavour):
    """Change rows one modelled day puts in each stream type."""
    if flavour == "STANDARD":
        return conn.execute(
            "SELECT SUM(standard_stream_rows) "
            "FROM daily_changes").fetchone()[0]
    if flavour == "APPEND_ONLY":
        return conn.execute(
            "SELECT events FROM daily_changes "
            "WHERE action = 'INSERT'").fetchone()[0]
    raise ValueError(flavour)


def changes_missed_by_append_only(conn):
    """Update + delete events an append-only stream never sees."""
    return conn.execute(
        "SELECT SUM(events) FROM daily_changes "
        "WHERE action != 'INSERT'").fetchone()[0]


def changed_rows(conn):
    """Distinct source rows that changed: 120k + 30k + 10k."""
    return conn.execute(
        "SELECT SUM(events) FROM daily_changes").fetchone()[0]
