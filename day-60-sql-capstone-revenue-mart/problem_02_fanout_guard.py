"""Day 60, problem 2: the join fan-out guard - pre-aggregate first.

Orders 1 and 5 were paid in split tender: two payment rows each,
8 payment rows for 6 deduped completed orders. Join orders to
payments and sum the ORDER amount and those two orders are counted
twice - revenue becomes 660 instead of 440, with no error and no
warning. The guard is boring on purpose: aggregate payments to
one row per order BEFORE joining, so the join is one-to-one and
cannot multiply anything. Pre-aggregated, the total is 440 again,
and payments reconcile to order amounts order by order (0
mismatches) - which is also the check that catches a missing or
duplicated payment file later.
"""

from __future__ import annotations

import sqlite3

from problem_01_grain_and_dedupe import LATEST_SQL

DEDUPED = (
    "(" + LATEST_SQL.replace("ORDER BY order_id", "") + ")"
)


def fanout_total(conn: sqlite3.Connection) -> int:
    """660: deduped orders joined to payments, order amount summed.

    Orders 1 (100) and 5 (120) each appear on two payment rows, so
    each is counted twice: 440 + 100 + 120 = 660. The join is
    correct SQL and a wrong number - fan-out never raises.
    """
    return conn.execute(
        f"SELECT SUM(o.amount) FROM {DEDUPED} o "
        "JOIN payments p ON p.order_id = o.order_id "
        "WHERE o.status = 'completed'",
        {"as_of": None},
    ).fetchone()[0]


def preaggregated_total(conn: sqlite3.Connection) -> int:
    """440: payments collapsed to one row per order, then joined.

    One row per order on both sides means the join cannot fan out.
    This pre-aggregate-then-join shape is the one the mart build
    (problem 4) uses.
    """
    return conn.execute(
        f"WITH paid AS ("
        "  SELECT order_id, SUM(amount) AS paid FROM payments "
        "  GROUP BY order_id) "
        f"SELECT SUM(o.amount) FROM {DEDUPED} o "
        "JOIN paid ON paid.order_id = o.order_id "
        "WHERE o.status = 'completed'",
        {"as_of": None},
    ).fetchone()[0]


def payment_mismatches(conn: sqlite3.Connection) -> list[tuple]:
    """[]: every deduped completed order's payments sum to its amount.

    An empty list is the reconciliation: no order is underpaid,
    overpaid, or missing payments. A non-empty row here is a
    build-stopping quality failure in problem 4's terms.
    """
    return conn.execute(
        f"WITH paid AS ("
        "  SELECT order_id, SUM(amount) AS paid FROM payments "
        "  GROUP BY order_id) "
        f"SELECT o.order_id, o.amount, paid.paid FROM {DEDUPED} o "
        "LEFT JOIN paid ON paid.order_id = o.order_id "
        "WHERE o.status = 'completed' "
        "AND (paid.paid IS NULL OR paid.paid <> o.amount) "
        "ORDER BY o.order_id",
        {"as_of": None},
    ).fetchall()
