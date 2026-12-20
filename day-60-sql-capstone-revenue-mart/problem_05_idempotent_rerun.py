"""Day 60, problem 5: idempotent rerun - the second run is a no-op.

Pipelines rerun: retries, backfills, an operator pressing the
button twice at 2 AM. The build here replaces the window keyed
by business_date (delete + insert in one transaction), so
building twice leaves the mart identical - 3 rows, 410, same
bytes. The naive append build doubles revenue to 820 on its
second run and says nothing. Idempotency is also what makes
restatement safe: build the Mar 3 snapshot (290), let order 5
arrive, rebuild, and Mar 2 moves 80 -> 200 while every other
date stands still; rebuild again and nothing moves at all.
Same input, same mart, however many times you ask - that is
the property the whole SQL block was building toward.
"""

from __future__ import annotations

import sqlite3

from problem_04_reconciliation_quality import build_mart


def mart_snapshot(conn: sqlite3.Connection) -> list[tuple]:
    """Current mart contents, date order."""
    return conn.execute(
        "SELECT business_date, order_count, revenue "
        "FROM daily_revenue_mart ORDER BY business_date"
    ).fetchall()


def rerun_report(conn: sqlite3.Connection) -> tuple[list, list]:
    """(first, second) mart snapshots after two full builds.

    Identical on the seed: [('2026-03-01', 2, 150),
    ('2026-03-02', 2, 200), ('2026-03-03', 1, 60)] both times -
    3 rows, 410 total, second run a no-op.
    """
    build_mart(conn)
    first = mart_snapshot(conn)
    build_mart(conn)
    second = mart_snapshot(conn)
    return first, second


def naive_append_total(conn: sqlite3.Connection) -> int:
    """820: what an append-only build reports after two runs.

    Demonstrated on a temp table so the real mart stays clean:
    insert the same candidate rows twice, sum revenue, and the
    business has "doubled" overnight.
    """
    build_mart(conn)
    conn.execute("DROP TABLE IF EXISTS temp.naive_mart")
    conn.execute(
        "CREATE TEMP TABLE naive_mart AS "
        "SELECT * FROM daily_revenue_mart")
    conn.execute("INSERT INTO naive_mart SELECT * FROM daily_revenue_mart")
    total = conn.execute(
        "SELECT SUM(revenue) FROM naive_mart").fetchone()[0]
    conn.execute("DROP TABLE temp.naive_mart")
    return total
