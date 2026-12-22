"""Day 60 tests: SQL capstone - one trustworthy daily revenue mart.

Same company database as Days 35-59, plus order_versions (10 raw
versions, 8 orders), payments (8 rows, two split-tender orders),
finance_totals (150 / 200 / 60) and daily_revenue_mart (starts
empty). All expected numbers were verified against SQLite 3.45.1
in a prototype first: naive completed sum 730 vs deduped 440
(6 orders); fan-out join 660 vs pre-aggregated 440, 0 payment
mismatches; as-of Mar 3 mart 290, final 410 with Mar 2 restated
80 -> 200, quarantined order 8 (30, 19 days late); reconciliation
differences all 0, payments 440 - mart 410 = quarantined 30,
tampered finance raises and leaves the mart untouched; two builds
identical (3 rows, 410), naive append doubles to 820.
"""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from problem_01_grain_and_dedupe import (
    deduped_completed, naive_completed_total, table_counts)
from problem_02_fanout_guard import (
    fanout_total, payment_mismatches, preaggregated_total)
from problem_03_late_arriving import mart_rows, quarantined
from problem_04_reconciliation_quality import (
    build_mart, quality_report, reconciliation)
from problem_05_idempotent_rerun import (
    mart_snapshot, naive_append_total, rerun_report)
from seed import create_company_db

FINAL = [("2026-03-01", 2, 150), ("2026-03-02", 2, 200),
         ("2026-03-03", 1, 60)]


@pytest.fixture()
def conn():
    c = create_company_db()
    yield c
    c.close()


# Problem 1: grain + dedupe
def test_raw_grain_counts(conn):
    assert table_counts(conn) == (10, 8)  # versions, distinct orders


def test_naive_sum_overstates(conn):
    assert naive_completed_total(conn) == 730  # 90+100, refunded 200


def test_deduped_completed(conn):
    rows = deduped_completed(conn)
    assert rows == [(1, "2026-03-01", 100), (2, "2026-03-01", 50),
                    (4, "2026-03-02", 80), (5, "2026-03-02", 120),
                    (6, "2026-03-03", 60), (8, "2026-03-01", 30)]
    assert sum(r[2] for r in rows) == 440


# Problem 2: fan-out guard
def test_fanout_join_double_counts(conn):
    assert fanout_total(conn) == 660  # orders 1 and 5 counted twice


def test_preaggregate_before_joining(conn):
    assert preaggregated_total(conn) == 440


def test_payments_reconcile_per_order(conn):
    assert payment_mismatches(conn) == []


# Problem 3: late-arriving data
def test_mart_as_of_before_late_order(conn):
    rows = mart_rows(conn, as_of="2026-03-03")
    assert rows == [("2026-03-01", 2, 150), ("2026-03-02", 1, 80),
                    ("2026-03-03", 1, 60)]
    assert sum(r[2] for r in rows) == 290


def test_restatement_inside_window(conn):
    assert mart_rows(conn) == FINAL  # Mar 2 restated 80 -> 200


def test_outside_window_is_quarantined(conn):
    assert quarantined(conn) == [(8, 30, 19)]  # id, amount, days late


# Problem 4: reconciliation + quality gate
def test_reconciliation_matches_finance(conn):
    assert reconciliation(conn) == [
        ("2026-03-01", 150, 150, 0), ("2026-03-02", 200, 200, 0),
        ("2026-03-03", 60, 60, 0)]


def test_quality_report_explains_every_dollar(conn):
    assert quality_report(conn) == {
        "recon_diff_total": 0, "payment_mismatches": 0,
        "negative_rows": 0, "mart_total": 410,
        "payments_total": 440, "quarantined_total": 30}


def test_tampered_finance_fails_the_build(conn):
    build_mart(conn)
    conn.execute("UPDATE finance_totals SET revenue = revenue + 1 "
                 "WHERE business_date = '2026-03-01'")
    with pytest.raises(ValueError, match="reconciliation diff 1"):
        build_mart(conn)
    assert mart_snapshot(conn) == FINAL  # old mart untouched


# Problem 5: idempotent rerun
def test_second_run_is_a_noop(conn):
    first, second = rerun_report(conn)
    assert first == second == FINAL
    assert sum(r[2] for r in second) == 410


def test_naive_append_doubles_revenue(conn):
    assert naive_append_total(conn) == 820


def test_restate_then_rerun_moves_nothing(conn):
    build_mart(conn, as_of="2026-03-03", check=False)
    assert mart_snapshot(conn)[1] == ("2026-03-02", 1, 80)
    build_mart(conn)  # late order 5 restates Mar 2 only
    assert mart_snapshot(conn) == FINAL
    build_mart(conn)  # and again: no-op
    assert mart_snapshot(conn) == FINAL
