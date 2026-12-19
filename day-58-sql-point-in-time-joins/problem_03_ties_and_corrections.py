"""Day 58, problem 3: ties and late-arriving corrections - the second clock.

Every feature version has two timestamps: feature_ts, when the
value became true, and ingested_ts, when the system learned it.
Customer 1's Feb 1 lifetime_spend was ingested as 500 on Feb 1,
then corrected to 450 - effective Feb 1, but only ingested Feb 3.
Event 2 happened Feb 2: at serving time the model saw 500, so
training must say 500. A join that checks only feature_ts hands
event 2 the 450 correction - knowledge from its future, leakage
in a subtler costume. Event 3 (Feb 10) correctly gets 450: by
then the correction was known. Ties are the other trap: customer 2
has two versions at the identical feature_ts and ingested_ts
(Feb 15: 260 and 275). Without a final tie-break the winner is
whatever the engine feels like; ORDER BY ... version_id DESC
makes 275 the deterministic answer every run.
"""

from __future__ import annotations

import sqlite3


def _value_at(conn, customer_id, event_ts, check_ingested):
    ingested = "AND ingested_ts <= ? " if check_ingested else ""
    params = (customer_id, event_ts, event_ts) if check_ingested else (customer_id, event_ts)
    return conn.execute(
        "SELECT lifetime_spend FROM customer_features "
        "WHERE customer_id = ? AND feature_ts <= ? " + ingested +
        "ORDER BY feature_ts DESC, ingested_ts DESC, version_id DESC LIMIT 1",
        params,
    ).fetchone()[0]


def event_two_feature_ts_only(conn: sqlite3.Connection) -> int:
    """450: checking only feature_ts, event 2 (Feb 2) gets the
    correction that was not ingested until Feb 3 - a value nobody
    could have served on Feb 2."""
    return _value_at(conn, 1, "2026-02-02", check_ingested=False)


def event_two_two_clocks(conn: sqlite3.Connection) -> int:
    """500: with ingested_ts <= event_ts too, event 2 gets the value
    actually known on Feb 2. Training now matches serving."""
    return _value_at(conn, 1, "2026-02-02", check_ingested=True)


def event_three_two_clocks(conn: sqlite3.Connection) -> int:
    """450: by event 3 (Feb 10) the Feb 3 correction is known, so
    the two-clock join serves the corrected value. Corrections are
    not banned - they are dated."""
    return _value_at(conn, 1, "2026-02-10", check_ingested=True)


def tie_candidates(conn: sqlite3.Connection) -> list[tuple]:
    """[(6, 260), (7, 275)]: customer 2's two Feb 15 versions share
    feature_ts and ingested_ts exactly. Any ORDER BY that stops
    there leaves the winner to chance."""
    return conn.execute(
        "SELECT version_id, lifetime_spend FROM customer_features "
        "WHERE customer_id = 2 AND feature_ts = '2026-02-15' "
        "ORDER BY version_id"
    ).fetchall()


def tie_winner(conn: sqlite3.Connection) -> int:
    """275: version_id DESC as the final tie-break picks the later
    version, deterministically, on every run and every engine."""
    return _value_at(conn, 2, "2026-02-20", check_ingested=True)
