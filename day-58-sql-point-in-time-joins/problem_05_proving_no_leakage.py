"""Day 58, problem 5: proving no leakage - audit, don't eyeball.

A point-in-time join is a claim, and claims get audited. Three
checks, all cheap enough to run on every training-set build:
(1) leakage audit - count joined rows where feature_ts > event_ts
OR ingested_ts > event_ts; it must be 0 (the naive latest join
scores 5). (2) No fan-out, no silent drops - rows out equals
events in and distinct event_ids equals rows out: 8 = 8 = 8 (the
plain customer join scores 24). (3) Fingerprint - SUM(event_id *
lifetime_spend) is 9,100 under both the correlated-subquery and
ROW_NUMBER() spellings, so refactoring the join cannot quietly
change the training set. If any check moves, the build fails
before the model trains on the future.
"""

from __future__ import annotations

import sqlite3

from problem_02_asof_join import ASOF_JOIN, ASOF_ROW_NUMBER

ASOF_FULL = """
SELECT e.event_id, e.event_ts, f.lifetime_spend,
       f.feature_ts, f.ingested_ts
FROM training_events e
LEFT JOIN customer_features f ON f.version_id = (
    SELECT version_id FROM customer_features
    WHERE customer_id = e.customer_id
      AND feature_ts <= e.event_ts
      AND ingested_ts <= e.event_ts
    ORDER BY feature_ts DESC, ingested_ts DESC, version_id DESC
    LIMIT 1)
"""


def leakage_audit(conn: sqlite3.Connection) -> int:
    """0: no joined row uses a value that became true, or became
    known, after its event. This is the number that must stay 0."""
    return conn.execute(
        f"SELECT COALESCE(SUM(feature_ts > event_ts "
        f"OR ingested_ts > event_ts), 0) FROM ({ASOF_FULL})"
    ).fetchone()[0]


def naive_leakage_audit(conn: sqlite3.Connection) -> int:
    """5: the same audit on the naive latest-value join - 5 of 8
    events trained on their own future. The audit catches what
    eyeballing the SQL did not."""
    return conn.execute(
        "SELECT SUM(f.feature_ts > e.event_ts "
        "OR f.ingested_ts > e.event_ts) "
        "FROM training_events e "
        "JOIN customer_features f ON f.customer_id = e.customer_id "
        "WHERE f.version_id = ("
        "    SELECT version_id FROM customer_features"
        "    WHERE customer_id = e.customer_id"
        "    ORDER BY feature_ts DESC, ingested_ts DESC, version_id DESC"
        "    LIMIT 1)"
    ).fetchone()[0]


def row_reconciliation(conn: sqlite3.Connection) -> tuple[int, int, int]:
    """(8, 8, 8): events in, rows out, distinct event_ids out.
    Equal means no fan-out and no dropped events - one training
    row per event, exactly."""
    events_in = conn.execute("SELECT COUNT(*) FROM training_events").fetchone()[0]
    rows_out, distinct_out = conn.execute(
        f"SELECT COUNT(*), COUNT(DISTINCT event_id) FROM ({ASOF_FULL})"
    ).fetchone()
    return events_in, rows_out, distinct_out


def checksums(conn: sqlite3.Connection) -> tuple[int, int]:
    """(9100, 9100): SUM(event_id * lifetime_spend) under the
    correlated-subquery spelling and the ROW_NUMBER() spelling.
    Same fingerprint, same training set."""
    correlated = conn.execute(
        f"SELECT SUM(event_id * lifetime_spend) FROM ({ASOF_JOIN})"
    ).fetchone()[0]
    windowed = conn.execute(
        f"SELECT SUM(event_id * lifetime_spend) FROM ({ASOF_ROW_NUMBER})"
    ).fetchone()[0]
    return correlated, windowed
