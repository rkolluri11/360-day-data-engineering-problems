"""Day 58, problem 2: the as-of join - latest version at or before the event.

The fix is one idea: for each event, take the newest feature
version that already existed at event time. Two clocks must both
be at or before the event - feature_ts (when the value became
true) and ingested_ts (when the system learned it; problem 3 shows
why the second clock matters) - and version_id breaks any remaining
tie deterministically. LEFT JOIN, not JOIN: an event with no prior
version keeps its row with NULL (problem 4) instead of vanishing.
Result: 100, 500, 450, 900, 200, 275, NULL, 50 - sum 2,475, not
the naive 4,250. Two spellings, correlated subquery and
ROW_NUMBER(), return identical rows; use whichever your engine
optimizes better, but keep the ordering total.
"""

from __future__ import annotations

import sqlite3

# Correlated-subquery spelling: pick the winning version_id per event.
ASOF_JOIN = """
SELECT e.event_id, f.lifetime_spend, f.feature_ts, f.ingested_ts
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

# Window spelling: rank every candidate version per event, keep rn = 1.
# The LEFT JOIN keeps event 7 (no candidate) as one NULL row.
ASOF_ROW_NUMBER = """
SELECT event_id, lifetime_spend, feature_ts, ingested_ts FROM (
    SELECT e.event_id, f.lifetime_spend, f.feature_ts, f.ingested_ts,
           ROW_NUMBER() OVER (
               PARTITION BY e.event_id
               ORDER BY f.feature_ts DESC, f.ingested_ts DESC,
                        f.version_id DESC) AS rn
    FROM training_events e
    LEFT JOIN customer_features f
      ON f.customer_id = e.customer_id
     AND f.feature_ts <= e.event_ts
     AND f.ingested_ts <= e.event_ts)
WHERE rn = 1
ORDER BY event_id
"""


def asof_rows(conn: sqlite3.Connection) -> list[tuple]:
    """The point-in-time-correct training set: (event_id,
    lifetime_spend, feature_ts, ingested_ts) - 100, 500, 450, 900,
    200, 275, NULL (event 7 predates any feature), 50."""
    return conn.execute(ASOF_JOIN).fetchall()


def asof_summary(conn: sqlite3.Connection) -> tuple[int, int, int]:
    """(8, 7, 2475): 8 events out (no fan-out, none dropped), 7 with
    a feature value, summing to 2,475 - the naive join's 4,250 was
    1,775 of future."""
    return conn.execute(
        f"SELECT COUNT(*), COUNT(lifetime_spend), SUM(lifetime_spend) "
        f"FROM ({ASOF_JOIN})"
    ).fetchone()


def asof_rows_row_number(conn: sqlite3.Connection) -> list[tuple]:
    """Identical rows via ROW_NUMBER(): the pattern ports to engines
    where correlated subqueries are slow or unavailable."""
    return conn.execute(ASOF_ROW_NUMBER).fetchall()
