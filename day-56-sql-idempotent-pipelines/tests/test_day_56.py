"""Day 56 tests: idempotent SQL pipelines - MERGE and insert-overwrite.

Same company database as Days 35-55, plus src_sales (9 orders,
$98,000 over 2026-03-01..03), the corrected Mar 2 batch (4 rows,
$24,500), dim_customer (5) with stg_customer_updates (6 rows, 5
distinct keys - Frank duplicated), and src_payments (6 rows, one
$3,000 late row dated Mar 2, arrived Mar 5). All expected numbers
were verified against SQLite 3.45.1 in a prototype first: naive
double load 18 rows / $196,000; insert-overwrite 10 rows /
$102,500 and stable on rerun; upsert 5 -> 7 customers and stable;
watermark load $65,000 -> $68,000 after the late row, stable on
reload, untouched by a failed load; fingerprints identical after
one and two runs, zero differing dates on reconciliation.
"""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from problem_01_rerun_problem import (
    naive_load,
    naive_totals,
    source_totals,
    totals_after_two_naive_runs,
)
from problem_02_insert_overwrite import (
    fact_totals,
    initial_load,
    overwrite_mar02,
    totals_by_date,
)
from problem_03_merge_upsert import (
    deduped_updates,
    dim_snapshot,
    staging_shape,
    upsert_customers,
)
from problem_04_watermark_late_data import (
    load_window,
    mart_snapshot,
    watermark,
)
from problem_05_proving_idempotency import (
    differing_dates,
    fingerprint,
    fingerprint_after_runs,
)
from seed import create_company_db


@pytest.fixture()
def conn():
    c = create_company_db()
    yield c
    c.close()


def test_source_shape(conn):
    assert source_totals(conn) == (9, 98000)


def test_naive_load_doubles_on_rerun(conn):
    assert totals_after_two_naive_runs(conn) == (18, 196000)


def test_naive_single_load_matches_source(conn):
    conn.execute("DROP TABLE IF EXISTS fact_sales_naive")
    naive_load(conn)
    assert naive_totals(conn) == (9, 98000)


def test_insert_overwrite_replaces_one_slice(conn):
    initial_load(conn)
    assert fact_totals(conn) == (9, 98000)
    overwrite_mar02(conn)
    assert fact_totals(conn) == (10, 102500)
    assert totals_by_date(conn) == {
        "2026-03-01": (3, 52000),   # untouched
        "2026-03-02": (4, 24500),   # corrected slice
        "2026-03-03": (3, 26000),   # untouched
    }


def test_insert_overwrite_rerun_is_noop(conn):
    initial_load(conn)
    overwrite_mar02(conn)
    first = totals_by_date(conn)
    overwrite_mar02(conn)
    overwrite_mar02(conn)
    assert fact_totals(conn) == (10, 102500)
    assert totals_by_date(conn) == first


def test_staging_has_duplicate_key_trap(conn):
    assert staging_shape(conn) == (6, 5)
    deduped = deduped_updates(conn)
    assert len(deduped) == 5
    frank = [r for r in deduped if r[0] == 2][0]
    assert frank[2] == "Houston"  # newest wins, not the older Dallas


def test_upsert_matched_and_new(conn):
    assert len(dim_snapshot(conn)) == 5
    upsert_customers(conn)
    snap = dim_snapshot(conn)
    assert len(snap) == 7
    by_id = {r[0]: r for r in snap}
    assert by_id[2][2] == "Houston"     # matched, changed
    assert by_id[3][3] == "churned"     # matched, changed
    assert by_id[4] == (4, "Carol Davis", "Denver", "active")  # unchanged
    assert by_id[6][1] == "Henry Park"  # inserted
    assert by_id[7][1] == "Maya Chen"   # inserted
    assert by_id[1][2] == "Austin"      # not in batch, untouched
    assert by_id[5][3] == "churned"     # not in batch, untouched


def test_upsert_rerun_is_noop(conn):
    upsert_customers(conn)
    first = dim_snapshot(conn)
    upsert_customers(conn)
    assert dim_snapshot(conn) == first
    assert len(dim_snapshot(conn)) == 7


def test_watermark_initial_load(conn):
    assert watermark(conn) is None
    load_window(conn, "2026-03-01", "2026-03-03", as_of="2026-03-03")
    assert mart_snapshot(conn) == {
        "2026-03-01": 30000,
        "2026-03-02": 15000,
        "2026-03-03": 20000,
    }
    assert sum(mart_snapshot(conn).values()) == 65000
    assert watermark(conn) == "2026-03-03"


def test_late_data_window_reload(conn):
    load_window(conn, "2026-03-01", "2026-03-03", as_of="2026-03-03")
    # $3,000 dated Mar 2 arrives Mar 5; reload the window.
    load_window(conn, "2026-03-01", "2026-03-03", as_of="2026-03-05")
    assert mart_snapshot(conn)["2026-03-02"] == 18000
    assert sum(mart_snapshot(conn).values()) == 68000
    assert watermark(conn) == "2026-03-05"
    # Reload again: idempotent, no double-count of the late row.
    load_window(conn, "2026-03-01", "2026-03-03", as_of="2026-03-05")
    assert sum(mart_snapshot(conn).values()) == 68000


def test_failed_load_leaves_mart_and_watermark(conn):
    load_window(conn, "2026-03-01", "2026-03-03", as_of="2026-03-03")
    before = mart_snapshot(conn)
    with pytest.raises(RuntimeError):
        load_window(conn, "2026-03-01", "2026-03-03",
                    as_of="2026-03-05", fail=True)
    assert mart_snapshot(conn) == before
    assert watermark(conn) == "2026-03-03"


def test_fingerprint_identical_after_one_and_two_runs(conn):
    one = fingerprint_after_runs(conn, runs=1)
    two = fingerprint_after_runs(conn, runs=2)
    assert one == two
    assert one[0] == 10 and one[1] == 102500


def test_reconciliation_zero_differing_dates(conn):
    initial_load(conn)
    overwrite_mar02(conn)
    assert differing_dates(conn) == []
    overwrite_mar02(conn)
    assert differing_dates(conn) == []


def test_naive_double_insert_fails_fingerprint(conn):
    totals_after_two_naive_runs(conn)
    naive_fp = fingerprint(conn, "fact_sales_naive")
    assert naive_fp[0] == 18 and naive_fp[1] == 196000
    assert naive_fp != fingerprint_after_runs(conn, runs=1)
