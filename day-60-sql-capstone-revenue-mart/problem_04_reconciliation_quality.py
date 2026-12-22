"""Day 60, problem 4: reconciliation and quality checks that fail
the build.

A mart nobody reconciles is an opinion. Finance keeps its own
daily totals (150 / 200 / 60); the build compares its candidate
rows date by date BEFORE publishing, and any difference raises -
the old mart stays untouched, because a half-published wrong
number is worse than yesterday's right one. The checks: revenue
matches finance per date (difference 0), no negative or null
rows, payments reconcile per order (problem 2), and the gap
between total payments (440) and the mart (410) is exactly the
quarantined 30 (problem 3) - explained, not hidden. Tamper with
finance by 1 and build_mart refuses. That refusal is the feature:
checks that only log warnings get ignored at 2 AM.
"""

from __future__ import annotations

import sqlite3

from problem_02_fanout_guard import payment_mismatches
from problem_03_late_arriving import MART_SQL, mart_rows, quarantined


def reconciliation(conn: sqlite3.Connection) -> list[tuple]:
    """Per-date (business_date, mart, finance, difference) rows.

    All differences 0 on the seed: (Mar 1, 150, 150, 0),
    (Mar 2, 200, 200, 0), (Mar 3, 60, 60, 0). Computed against
    the candidate rows, so it can run before anything publishes.
    """
    mart = {d: rev for d, _n, rev in mart_rows(conn)}
    rows = []
    for date, finance in conn.execute(
        "SELECT business_date, revenue FROM finance_totals "
        "ORDER BY business_date"
    ):
        rows.append((date, mart.get(date, 0), finance,
                     mart.get(date, 0) - finance))
    return rows


def quality_report(conn: sqlite3.Connection) -> dict:
    """The build gate, as numbers.

    recon_diff_total 0, payment_mismatches 0, negative_rows 0,
    mart_total 410, payments_total 440, quarantined_total 30 -
    and 440 - 410 = 30, so every excluded dollar is accounted for.
    """
    rows = mart_rows(conn)
    payments_total = conn.execute(
        "SELECT SUM(amount) FROM payments").fetchone()[0]
    return {
        "recon_diff_total": sum(abs(r[3]) for r in reconciliation(conn)),
        "payment_mismatches": len(payment_mismatches(conn)),
        "negative_rows": sum(1 for _d, _n, rev in rows if rev < 0),
        "mart_total": sum(rev for _d, _n, rev in rows),
        "payments_total": payments_total,
        "quarantined_total": sum(amount for _id, amount, _late
                                 in quarantined(conn)),
    }


def build_mart(conn: sqlite3.Connection, as_of: str | None = None,
               check: bool = True) -> list[tuple]:
    """Publish the mart: replace the window, keyed by business_date.

    With check=True (the production path) the quality gate runs
    first and raises ValueError on any failure, leaving the
    existing mart untouched. The write itself is delete + insert
    inside one transaction - problem 5 shows why that makes
    reruns no-ops. as_of/check=False exist only to replay the
    Mar 3 snapshot in problem 5's restatement demo; a snapshot
    that predates late data cannot reconcile to final finance
    totals, and pretending otherwise would be the bug.
    """
    if check:
        report = quality_report(conn)
        failures = []
        if report["recon_diff_total"] != 0:
            failures.append(
                f"reconciliation diff {report['recon_diff_total']}")
        if report["payment_mismatches"] != 0:
            failures.append(
                f"{report['payment_mismatches']} payment mismatches")
        if report["negative_rows"] != 0:
            failures.append(f"{report['negative_rows']} negative rows")
        gap = report["payments_total"] - report["mart_total"]
        if gap != report["quarantined_total"]:
            failures.append(
                f"unexplained payments gap {gap} "
                f"(quarantined {report['quarantined_total']})")
        if failures:
            raise ValueError("mart build failed: " + "; ".join(failures))
    rows = mart_rows(conn, as_of=as_of)
    with conn:
        conn.execute("DELETE FROM daily_revenue_mart")
        conn.executemany(
            "INSERT INTO daily_revenue_mart VALUES (?, ?, ?)", rows)
    return rows
