"""Day 56, problem 4: watermark + late data - rerun the window.

A watermark says "loaded through here". Two rules make it safe:
the watermark moves only after the load succeeds, and the load
itself is idempotent, so re-running a window to catch late data
cannot double-count what was already there.

src_payments: loaded as of 2026-03-03, the daily mart reads
Mar 1 $30,000, Mar 2 $15,000, Mar 3 $20,000 ($65,000 total) and
the watermark is 2026-03-03. Then a $3,000 payment dated Mar 2
arrives on Mar 5. Because the window load is delete-then-insert
per date, reloading Mar 1-3 as of Mar 5 simply rebuilds those
three days from source: Mar 2 becomes $18,000, total $68,000.
Reload again: still $68,000. And if the load fails mid-window,
the transaction rolls back - mart and watermark both stay at the
last good state, so the retry starts from truth.
"""

from __future__ import annotations

import sqlite3

PIPELINE = "payment_daily"


def load_window(
    conn: sqlite3.Connection,
    start: str,
    end: str,
    as_of: str,
    fail: bool = False,
) -> None:
    """Rebuild mart_payment_daily for payment_date in [start, end]
    from payments that had arrived by as_of, then advance the
    watermark to as_of - all in one transaction. fail=True raises
    mid-load to prove the rollback leaves no trace."""
    conn.execute("BEGIN")
    try:
        conn.execute(
            "DELETE FROM mart_payment_daily "
            "WHERE payment_date BETWEEN ? AND ?",
            (start, end),
        )
        conn.execute(
            "INSERT INTO mart_payment_daily (payment_date, total) "
            "SELECT payment_date, SUM(amount) FROM src_payments "
            "WHERE payment_date BETWEEN ? AND ? AND arrived_at <= ? "
            "GROUP BY payment_date",
            (start, end, as_of),
        )
        if fail:
            raise RuntimeError("simulated mid-load failure")
        conn.execute(
            "INSERT INTO etl_state (pipeline, watermark) VALUES (?, ?) "
            "ON CONFLICT(pipeline) DO UPDATE SET watermark = excluded.watermark",
            (PIPELINE, as_of),
        )
        conn.execute("COMMIT")
    except Exception:
        conn.execute("ROLLBACK")
        raise


def mart_snapshot(conn: sqlite3.Connection) -> dict[str, int]:
    """{payment_date: total} currently in the mart."""
    return {
        d: total
        for d, total in conn.execute(
            "SELECT payment_date, total FROM mart_payment_daily ORDER BY 1"
        )
    }


def watermark(conn: sqlite3.Connection) -> str | None:
    """The pipeline watermark, or None before the first load."""
    row = conn.execute(
        "SELECT watermark FROM etl_state WHERE pipeline = ?", (PIPELINE,)
    ).fetchone()
    return row[0] if row else None
