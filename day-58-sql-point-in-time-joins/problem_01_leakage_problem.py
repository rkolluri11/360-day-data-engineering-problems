"""Day 58, problem 1: the leakage problem - teaching the model the future.

The beginner foothold. A feature store keeps every version of a
customer feature over time; training data joins past events to the
feature values the model would have seen at event time. Join to the
LATEST version instead - the one-line join everyone writes first -
and past events get future values: event 1 (customer 1, Jan 10) is
taught lifetime_spend 900, the March value, when the true Jan 10
value was 100. 5 of 8 events leak this way; the naive sum is 4,250
against the correct 2,475 (problem 2). Offline the model looks
brilliant; online, where the future is unavailable, it collapses.
That gap is leakage, and it is a join bug, not a modeling bug.
"""

from __future__ import annotations

import sqlite3

# The naive "current value" join: each event gets the customer's
# newest feature version, whenever it became true.
NAIVE_LATEST = """
SELECT e.event_id, f.lifetime_spend, f.feature_ts
FROM training_events e
JOIN customer_features f ON f.customer_id = e.customer_id
WHERE f.version_id = (
    SELECT version_id FROM customer_features
    WHERE customer_id = e.customer_id
    ORDER BY feature_ts DESC, ingested_ts DESC, version_id DESC
    LIMIT 1)
ORDER BY e.event_id
"""


def table_counts(conn: sqlite3.Connection) -> tuple[int, int]:
    """(8, 8): 8 training events, 8 feature versions, 3 customers."""
    events = conn.execute("SELECT COUNT(*) FROM training_events").fetchone()[0]
    versions = conn.execute("SELECT COUNT(*) FROM customer_features").fetchone()[0]
    return events, versions


def plain_join_fanout(conn: sqlite3.Connection) -> int:
    """24: a plain join on customer_id multiplies 8 events into 24
    rows - customer 1 has 4 versions, customer 2 has 3, customer 3
    has 1. History is not a lookup table; joining it like one fans
    out before it leaks."""
    return conn.execute(
        "SELECT COUNT(*) FROM training_events e "
        "JOIN customer_features f ON f.customer_id = e.customer_id"
    ).fetchone()[0]


def naive_latest_rows(conn: sqlite3.Connection) -> list[tuple]:
    """Every event with today's value: customer 1's four events all
    read 900 (the Mar 1 value), customer 2's both read 275,
    customer 3's both read 50 - including event 7, which happened
    before customer 3 had any feature at all."""
    return conn.execute(NAIVE_LATEST).fetchall()


def naive_summary(conn: sqlite3.Connection) -> tuple[int, int, int]:
    """(8, 4250, 5): 8 rows out, lifetime_spend summing to 4,250,
    and 5 of the 8 rows carrying a feature_ts after the event -
    5 events taught values from their own future."""
    return conn.execute(
        "SELECT COUNT(*), SUM(f.lifetime_spend), "
        "SUM(f.feature_ts > e.event_ts) "
        "FROM training_events e "
        "JOIN customer_features f ON f.customer_id = e.customer_id "
        "WHERE f.version_id = ("
        "    SELECT version_id FROM customer_features"
        "    WHERE customer_id = e.customer_id"
        "    ORDER BY feature_ts DESC, ingested_ts DESC, version_id DESC"
        "    LIMIT 1)"
    ).fetchone()


def event_one_contrast(conn: sqlite3.Connection) -> tuple[int, int]:
    """(900, 100): what the naive join teaches event 1 (Jan 10) vs
    the value actually true on Jan 10 - a 9x overstatement the model
    will never see at serving time."""
    naive = conn.execute(
        "SELECT lifetime_spend FROM customer_features "
        "WHERE customer_id = 1 "
        "ORDER BY feature_ts DESC, ingested_ts DESC, version_id DESC LIMIT 1"
    ).fetchone()[0]
    true_then = conn.execute(
        "SELECT lifetime_spend FROM customer_features "
        "WHERE customer_id = 1 AND feature_ts <= '2026-01-10' "
        "ORDER BY feature_ts DESC, ingested_ts DESC, version_id DESC LIMIT 1"
    ).fetchone()[0]
    return naive, true_then
