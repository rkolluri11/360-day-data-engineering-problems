"""Day 58 tests: SQL for feature stores and point-in-time-correct joins.

Same company database as Days 35-57, plus training_events (8 events,
3 customers) and customer_features (8 versions of lifetime_spend,
each with feature_ts and ingested_ts). All expected numbers were
verified against SQLite 3.45.1 in a prototype first: naive latest
join leaks on 5 of 8 events (sum 4,250; event 1 taught 900 vs true
100), plain join fans out 8 -> 24; as-of join values 100, 500, 450,
900, 200, 275, NULL, 50 (7 matched, sum 2,475); late correction
450 effective Feb 1 ingested Feb 3 (event 2 sees 500 two-clock,
450 feature_ts-only; event 3 sees 450); same-ts tie 260 vs 275
resolved to 275 by version_id; event 7 NULL (no feature yet),
event 8 age 111 days (30-day TTL: 6 matched, sum 2,425); audit 0
leaked rows, reconciliation 8 = 8 = 8, checksum 9,100 both spellings.
"""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from problem_01_leakage_problem import (
    event_one_contrast,
    naive_latest_rows,
    naive_summary,
    plain_join_fanout,
    table_counts,
)
from problem_02_asof_join import asof_rows, asof_rows_row_number, asof_summary
from problem_03_ties_and_corrections import (
    event_three_two_clocks,
    event_two_feature_ts_only,
    event_two_two_clocks,
    tie_candidates,
    tie_winner,
)
from problem_04_no_feature_yet import (
    asof_with_age,
    null_and_stale_counts,
    ttl_summary,
)
from problem_05_proving_no_leakage import (
    checksums,
    leakage_audit,
    naive_leakage_audit,
    row_reconciliation,
)
from seed import create_company_db


@pytest.fixture()
def conn():
    c = create_company_db()
    yield c
    c.close()


def test_seed_shape(conn):
    assert table_counts(conn) == (8, 8)


def test_plain_join_fans_out(conn):
    assert plain_join_fanout(conn) == 24  # 8 events, 4+3+1 versions


def test_naive_latest_teaches_today(conn):
    rows = naive_latest_rows(conn)
    assert [r[1] for r in rows] == [900, 900, 900, 900, 275, 275, 50, 50]


def test_naive_summary_leaks_five_of_eight(conn):
    assert naive_summary(conn) == (8, 4250, 5)


def test_event_one_nine_times_overstated(conn):
    assert event_one_contrast(conn) == (900, 100)


def test_asof_values(conn):
    rows = asof_rows(conn)
    assert [r[1] for r in rows] == [100, 500, 450, 900, 200, 275, None, 50]


def test_asof_summary(conn):
    assert asof_summary(conn) == (8, 7, 2475)


def test_row_number_spelling_identical(conn):
    assert asof_rows_row_number(conn) == asof_rows(conn)


def test_late_correction_needs_second_clock(conn):
    assert event_two_feature_ts_only(conn) == 450  # correction from the future
    assert event_two_two_clocks(conn) == 500  # what serving actually saw
    assert event_three_two_clocks(conn) == 450  # known by Feb 10


def test_same_timestamp_tie_is_deterministic(conn):
    assert tie_candidates(conn) == [(6, 260), (7, 275)]
    assert tie_winner(conn) == 275


def test_no_feature_yet_is_null_not_future(conn):
    rows = asof_with_age(conn)
    assert rows[6] == (7, None, None)  # Jan 5 event, first feature Feb 10
    assert rows[7] == (8, 50, 111)  # matched, but 111 days old


def test_null_and_stale_counts(conn):
    assert null_and_stale_counts(conn) == (1, 1)


def test_ttl_turns_stale_into_null(conn):
    assert ttl_summary(conn, ttl_days=30) == (8, 6, 2425)


def test_leakage_audit_zero_vs_naive_five(conn):
    assert leakage_audit(conn) == 0
    assert naive_leakage_audit(conn) == 5


def test_reconciliation_and_checksum(conn):
    assert row_reconciliation(conn) == (8, 8, 8)
    assert checksums(conn) == (9100, 9100)
