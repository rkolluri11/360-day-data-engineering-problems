"""Day 52 tests: SQL data-quality checks in pure SQL.

Same company database as Days 35-51, unchanged (orders 8 rows
$81,000 with order 7 NULL, employees 13, crm_contacts 8 rows / 4
distinct emails, page_views 10,000 rows, online_orders 4 rows
$57,000, store_orders 4 rows $29,000). A check is a query that
returns PASS or FAIL. All expected numbers were verified against
SQLite 3.45.1 in a prototype first: COUNT(*) 8 vs COUNT(amount)
7, 1 NULL, 12.5% - PASS at a 20% threshold, FAIL at 10%;
orphans 0, 0, 0 and 1 (Nina Patel, Legal); crm 8 rows / 4
distinct emails (David 3, Irene 2, Frank 2, Grace 1), 0 duplicate
order_ids; page_views 10,000 rows, 500 users x 20, 2,000 per page,
3,333 purchases (33.33%), duration 100..4,999, 0 NULLs, 0 out of
range; orders amounts $5,000..$25,000, 0 non-positive; sources
combined 8 rows $86,000 vs orders 8 rows $81,000 - counts match,
totals differ by $5,000, UNION ALL 8 vs UNION 7, the Frank Lopez
$5,000 2026-02-02 row in both files.
"""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from problem_01_count_what_counts import (
    check_null_rate,
    count_summary,
    null_rate_pct,
)
from problem_02_orphans import (
    check_referential_integrity,
    find_employee_orphans,
    orphan_counts,
)
from problem_03_duplicates import (
    check_crm_emails_unique,
    check_order_ids_unique,
    crm_duplicate_summary,
    duplicate_order_ids,
    email_counts,
)
from problem_04_ranges_distributions import (
    check_duration_range,
    check_order_amounts,
    order_amount_range,
    page_view_profile,
)
from problem_05_reconcile_sources import (
    duplicate_source_rows,
    reconcile,
    source_totals,
    union_vs_union_all,
)
from seed import create_company_db


@pytest.fixture
def conn():
    connection = create_company_db()
    yield connection
    connection.close()


def test_seed_matches_days_35_to_51(conn):
    assert conn.execute("SELECT COUNT(*) FROM orders").fetchone()[0] == 8
    assert conn.execute("SELECT SUM(amount) FROM orders").fetchone()[0] == 81000
    assert conn.execute("SELECT COUNT(*) FROM employees").fetchone()[0] == 13
    assert conn.execute("SELECT COUNT(*) FROM crm_contacts").fetchone()[0] == 8
    assert conn.execute("SELECT COUNT(*) FROM page_views").fetchone()[0] == 10000
    assert conn.execute("SELECT COUNT(*) FROM online_orders").fetchone()[0] == 4
    assert conn.execute("SELECT COUNT(*) FROM store_orders").fetchone()[0] == 4


def test_count_star_counts_rows_count_amount_counts_values(conn):
    assert count_summary(conn) == {
        "rows": 8,
        "priced": 7,
        "nulls": 1,
        "pct_null": 12.5,
    }
    assert null_rate_pct(conn) == 12.5


def test_null_rate_check_watches_the_rate_not_the_row(conn):
    assert check_null_rate(conn, 20.0) == "PASS"
    assert check_null_rate(conn, 10.0) == "FAIL"


def test_orphan_counts(conn):
    assert orphan_counts(conn) == {
        "orders_to_employees": 0,
        "assignments_to_employees": 0,
        "assignments_to_projects": 0,
        "employees_to_departments": 1,
    }


def test_employee_orphan_is_nina_patel_in_legal(conn):
    assert find_employee_orphans(conn) == [("Nina Patel", "Legal")]


def test_referential_integrity_verdicts(conn):
    assert check_referential_integrity(conn) == {
        "orders_to_employees": "PASS",
        "assignments_to_employees": "PASS",
        "assignments_to_projects": "PASS",
        "employees_to_departments": "FAIL",
    }


def test_crm_duplicates(conn):
    assert crm_duplicate_summary(conn) == {
        "rows": 8,
        "distinct_emails": 4,
        "duplicate_rows": 4,
    }
    assert email_counts(conn) == [
        ("david@acme.example", 3),
        ("frank@acme.example", 2),
        ("irene@acme.example", 2),
        ("grace@acme.example", 1),
    ]


def test_order_ids_unique_but_crm_emails_are_not(conn):
    assert duplicate_order_ids(conn) == []
    assert check_order_ids_unique(conn) == "PASS"
    assert check_crm_emails_unique(conn) == "FAIL"


def test_page_view_profile(conn):
    assert page_view_profile(conn) == {
        "rows": 10000,
        "distinct_users": 500,
        "duration_min": 100,
        "duration_max": 4999,
        "duration_nulls": 0,
        "duration_out_of_range": 0,
        "purchases": 3333,
        "purchase_pct": 33.33,
        "per_user_min": 20,
        "per_user_max": 20,
        "distinct_pages": 5,
        "per_page_min": 2000,
        "per_page_max": 2000,
    }


def test_duration_range_check_passes(conn):
    assert check_duration_range(conn) == "PASS"


def test_order_amount_range(conn):
    assert order_amount_range(conn) == {"min": 5000, "max": 25000, "non_positive": 0}
    assert check_order_amounts(conn) == "PASS"


def test_reconcile_counts_match_totals_differ(conn):
    assert source_totals(conn) == {
        "online_rows": 4,
        "online_total": 57000,
        "store_rows": 4,
        "store_total": 29000,
        "combined_rows": 8,
        "combined_total": 86000,
        "orders_rows": 8,
        "orders_total": 81000,
    }
    assert reconcile(conn) == {
        "combined_rows": 8,
        "orders_rows": 8,
        "row_diff": 0,
        "combined_total": 86000,
        "orders_total": 81000,
        "total_diff": 5000,
        "verdict": "MISMATCH",
    }


def test_union_all_counts_twice_union_counts_once(conn):
    assert union_vs_union_all(conn) == (8, 7)
    assert duplicate_source_rows(conn) == [("Frank Lopez", 5000, "2026-02-02", 2)]
