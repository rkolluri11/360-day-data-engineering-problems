"""Day 61, problem 1: storage and compute are separate; sizes double.

Data sits in storage whether or not any warehouse runs - a
suspended warehouse burns 0 compute credits. A running warehouse
bills by size: XS 1, S 2, M 4, L 8, XL 16 credits/hour, doubling
each step. Bigger is faster but not automatically cheaper: the
seed query goes 960s (XS, 0.267 cr) to 240s (L, 0.533 cr) - 4x
faster, 8x the rate, 2x the credits. Resize pays in credits
only when the speedup beats the size multiplier; otherwise you
are buying time, which is sometimes right - but say so.
"""
import sqlite3


def credits_per_hour(conn, size):
    return conn.execute(
        "SELECT credits_per_hour FROM warehouse_sizes WHERE size = ?",
        (size,)).fetchone()[0]


def credits_for(conn, size, seconds):
    """Credits for running `size` for `seconds` (0 if suspended)."""
    if seconds <= 0:
        return 0.0
    return credits_per_hour(conn, size) * seconds / 3600


def size_ladder(conn):
    """[(size, rate, runtime_s, credits)] for the seed query."""
    rows = conn.execute("""
        SELECT s.size, s.credits_per_hour, q.runtime_seconds
        FROM warehouse_sizes s JOIN query_runtimes q USING (size)
        ORDER BY s.credits_per_hour""").fetchall()
    return [(s, r, t, r * t / 3600) for s, r, t in rows]
