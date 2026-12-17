"""Day 56, problem 3: MERGE/upsert on a natural key.

When the target is keyed by an entity (one row per customer), the
idempotent load is a MERGE: matched keys update, unmatched keys
insert. SQLite has no MERGE statement - INSERT ... ON CONFLICT
(customer_id) DO UPDATE is its spelling of the same pattern, and
the shape ports to MERGE in Postgres 15+/SQL Server/Snowflake.

The trap is in the source, not the target: stg_customer_updates
has 6 rows but only 5 distinct customer_ids - Frank appears twice,
Houston (2026-03-04) and the older Dallas (2026-03-03). A MERGE
fed duplicate source keys errors in some engines ("multiple
matches") and silently picks a winner by processing order in
others - either way it is not a load you can rerun with
confidence. Dedupe first (newest updated_at per key, ROW_NUMBER),
then upsert: 2 changed (Frank -> Houston, Irene -> churned), 1
unchanged (Carol), 2 inserted (Henry, Maya). Dim goes 5 -> 7
rows, and a rerun changes nothing.
"""

from __future__ import annotations

import sqlite3

DEDUPE_SQL = """
SELECT customer_id, name, city, status FROM (
    SELECT *, ROW_NUMBER() OVER (
        PARTITION BY customer_id ORDER BY updated_at DESC
    ) AS rn
    FROM stg_customer_updates
) WHERE rn = 1
"""


def staging_shape(conn: sqlite3.Connection) -> tuple[int, int]:
    """(6, 5): staging rows vs distinct keys - the duplicate trap."""
    return conn.execute(
        "SELECT COUNT(*), COUNT(DISTINCT customer_id) "
        "FROM stg_customer_updates"
    ).fetchone()


def deduped_updates(conn: sqlite3.Connection) -> list[tuple]:
    """One row per key, newest wins: Frank is Houston, not Dallas."""
    return conn.execute(DEDUPE_SQL + " ORDER BY customer_id").fetchall()


def upsert_customers(conn: sqlite3.Connection) -> None:
    """Dedupe, then INSERT ... ON CONFLICT DO UPDATE into
    dim_customer. Idempotent: rerunning lands the same 7 rows."""
    conn.execute(
        "INSERT INTO dim_customer (customer_id, name, city, status) "
        + DEDUPE_SQL
        + " ON CONFLICT(customer_id) DO UPDATE SET "
          "name = excluded.name, city = excluded.city, "
          "status = excluded.status"
    )


def dim_snapshot(conn: sqlite3.Connection) -> list[tuple]:
    """The whole dimension, ordered by key - compare across runs."""
    return conn.execute(
        "SELECT customer_id, name, city, status FROM dim_customer "
        "ORDER BY customer_id"
    ).fetchall()
