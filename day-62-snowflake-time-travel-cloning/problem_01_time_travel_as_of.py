"""Day 62, problem 1: query the table as it was, before the DELETE.

Time Travel lets you query a table as of a past timestamp
(AT / BEFORE in Snowflake spelling) while the old version is
inside the retention window. Modelled incident: orders holds
2,400,000 rows; a bad DELETE Fri 17:42 removes 184,000 of them
(7.67%), leaving 2,216,000. An as-of query at 17:37 - five
minutes before - still sees all 2,400,000, so the missing
184,000 can be identified and restored. No backup restore, no
replay: the old version was never thrown away yet.
"""


def row_count_at(conn, label):
    return conn.execute(
        "SELECT row_count FROM snapshots WHERE label = ?",
        (label,)).fetchone()[0]


def missing_rows(conn):
    """Rows the bad DELETE removed, by comparing the snapshots."""
    return row_count_at(conn, "before_delete") - row_count_at(
        conn, "after_delete")


def recovery_report(conn):
    """(before, after, missing, percent missing)."""
    before = row_count_at(conn, "before_delete")
    after = row_count_at(conn, "after_delete")
    missing = before - after
    return before, after, missing, missing / before * 100
