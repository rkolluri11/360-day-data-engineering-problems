"""Day 58, problem 4: no feature yet, and features gone stale.

Point-in-time correctness has two honest NULLs. Event 7 (customer
3, Jan 5) predates customer 3's first feature version (Feb 10):
the correct value is NULL - unknown then - not the future 50 the
naive join supplies, and not a dropped row either; the event still
happened, so LEFT JOIN keeps it and the model learns to handle
missing. Event 8 (Jun 1) does match that 50, but the value is 111
days old: a lifetime_spend nobody refreshed since February is a
different feature from a fresh one. A staleness TTL (here 30 days)
turns ancient matches back into NULL: 6 of 8 events matched, sum
2,425. NULL is information; a stale or future value dressed as
fresh is a lie.
"""

from __future__ import annotations

import sqlite3

ASOF_WITH_AGE = """
SELECT e.event_id, f.lifetime_spend,
       CAST(julianday(e.event_ts) - julianday(f.feature_ts) AS INTEGER)
           AS feature_age_days
FROM training_events e
LEFT JOIN customer_features f ON f.version_id = (
    SELECT version_id FROM customer_features
    WHERE customer_id = e.customer_id
      AND feature_ts <= e.event_ts
      AND ingested_ts <= e.event_ts
    ORDER BY feature_ts DESC, ingested_ts DESC, version_id DESC
    LIMIT 1)
ORDER BY e.event_id
"""


def asof_with_age(conn: sqlite3.Connection) -> list[tuple]:
    """(event_id, lifetime_spend, age in days): ages 9, 1, 9, 9, 5,
    5 for events 1-6, (7, NULL, NULL) - no feature existed yet -
    and (8, 50, 111), matched but ancient."""
    return conn.execute(ASOF_WITH_AGE).fetchall()


def null_and_stale_counts(conn: sqlite3.Connection) -> tuple[int, int]:
    """(1, 1): one event with no feature yet (event 7), one matched
    feature older than the 30-day TTL (event 8 at 111 days)."""
    return conn.execute(
        f"SELECT SUM(lifetime_spend IS NULL), "
        f"SUM(feature_age_days > 30) FROM ({ASOF_WITH_AGE})"
    ).fetchone()


def ttl_summary(conn: sqlite3.Connection, ttl_days: int = 30) -> tuple[int, int, int]:
    """(8, 6, 2425) at a 30-day TTL: still 8 events out, 6 with a
    fresh-enough value, sum 2,425. The TTL is a modeling choice -
    but it must be a choice, not an accident of refresh cadence."""
    return conn.execute(
        f"SELECT COUNT(*), "
        f"COUNT(CASE WHEN feature_age_days <= ? THEN lifetime_spend END), "
        f"SUM(CASE WHEN feature_age_days <= ? THEN lifetime_spend END) "
        f"FROM ({ASOF_WITH_AGE})",
        (ttl_days, ttl_days),
    ).fetchone()
