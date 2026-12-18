"""Day 57, problem 3: clustering - sort order inside the partition.

Pruning gets you to the right month; clustering decides how much
of that month you read. Inside March, region = 'East' is 250 rows
/ $136,250. In the plain March partition the East rows are
scattered through all 1,000 rows, so the plan is SCAN - examine
1,000, keep 250. Store March clustered by region (SQLite spelling:
a WITHOUT ROWID table with PRIMARY KEY (region, event_id), so
rows physically sit sorted by region - the same idea as Snowflake
CLUSTER BY or BigQuery cluster fields) and the plan becomes
SEARCH ... USING PRIMARY KEY (region=?): examine 250, keep 250.
Against the original year that is 12,000 examined down to 250 -
97.9% skipped. The trap: cluster by customer_id instead and the
region query goes straight back to SCAN. Clustering only helps
the column you actually filter on; on the wrong column it is
decoration (customer_id = 42, 10 rows, SEARCHes fine there).
"""

from __future__ import annotations

import sqlite3


def build_clustered_march(conn: sqlite3.Connection) -> None:
    """March stored sorted by region: WITHOUT ROWID + PRIMARY KEY
    (region, event_id) makes region the physical sort order."""
    conn.execute("DROP TABLE IF EXISTS march_clustered")
    conn.execute(
        "CREATE TABLE march_clustered ("
        "region TEXT, event_id INTEGER, event_date TEXT, "
        "customer_id INTEGER, amount INTEGER, "
        "PRIMARY KEY (region, event_id)) WITHOUT ROWID"
    )
    conn.execute(
        "INSERT INTO march_clustered "
        "SELECT region, event_id, event_date, customer_id, amount "
        "FROM fact_events WHERE event_month = '2025-03'"
    )


def build_wrong_clustered_march(conn: sqlite3.Connection) -> None:
    """March clustered by customer_id - a real sort order, just not
    the one the region query needs."""
    conn.execute("DROP TABLE IF EXISTS march_wrong_cluster")
    conn.execute(
        "CREATE TABLE march_wrong_cluster ("
        "customer_id INTEGER, event_id INTEGER, region TEXT, "
        "amount INTEGER, "
        "PRIMARY KEY (customer_id, event_id)) WITHOUT ROWID"
    )
    conn.execute(
        "INSERT INTO march_wrong_cluster "
        "SELECT customer_id, event_id, region, amount "
        "FROM fact_events WHERE event_month = '2025-03'"
    )


def east_totals(conn: sqlite3.Connection, table: str) -> tuple[int, int]:
    """(250, 136250): East in March, whichever layout holds it."""
    return conn.execute(
        f"SELECT COUNT(*), SUM(amount) FROM {table} WHERE region = 'East'"
    ).fetchone()


def east_plan(conn: sqlite3.Connection, table: str) -> list[str]:
    """Plan for the East query on a given March layout: SEARCH on
    the region-clustered table, SCAN on the customer-clustered one."""
    return [
        row[3]
        for row in conn.execute(
            f"EXPLAIN QUERY PLAN SELECT COUNT(*), SUM(amount) "
            f"FROM {table} WHERE region = 'East'"
        )
    ]


def customer_plan(conn: sqlite3.Connection) -> list[str]:
    """customer_id = 42 on the customer-clustered layout SEARCHes -
    clustering works, it was just aimed at a different query."""
    return [
        row[3]
        for row in conn.execute(
            "EXPLAIN QUERY PLAN SELECT COUNT(*) FROM march_wrong_cluster "
            "WHERE customer_id = 42"
        )
    ]
