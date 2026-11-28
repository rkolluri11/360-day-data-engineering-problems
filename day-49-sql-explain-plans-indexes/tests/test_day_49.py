"""Day 49 tests: SQL EXPLAIN plans and indexes.

Same company database as Days 35-48, plus page_views (10,000 rows,
generated deterministically: 500 users x 20 rows, 5 pages x 2,000,
5 countries x 2,000, purchase 3,333). All expected plans and counts
were verified against SQLite 3.45.1 with no ANALYZE run: no index
scans; a single index searches; a composite index serves both
columns but not the second alone; a covering index answers from
the index until SELECT * breaks it; LIKE and UPPER() cannot use
an index even when one exists.
"""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from problem_01_read_the_plan import (
    explain_plan,
    lookup_plan,
    lookup_row_count,
    plan_uses_scan,
    plan_uses_search,
)
from problem_02_single_index import (
    create_user_index,
    index_exists,
    lookup_plan_after_index,
    lookup_rows_after_index,
)
from problem_03_composite_index import (
    create_user_page_index,
    plan_page_only,
    plan_user_and_page,
    rows_page_only,
    rows_user_and_page,
)
from problem_04_covering_index import (
    create_covering_index,
    covered_row_count,
    is_covering,
    plan_covered_select,
    plan_star_select,
)
from problem_05_when_indexes_dont_help import (
    create_country_index,
    create_page_index,
    plan_like_prefix,
    plan_like_search,
    plan_plain_country,
    plan_upper_country,
    rows_like_search,
    rows_upper_country,
)
from seed import create_company_db


@pytest.fixture
def conn():
    connection = create_company_db()
    yield connection
    connection.close()


def test_seed_has_ten_thousand_page_views(conn):
    assert conn.execute("SELECT COUNT(*) FROM page_views").fetchone()[0] == 10000
    assert lookup_row_count(conn, 42) == 20
    assert conn.execute(
        "SELECT COUNT(*) FROM page_views WHERE event_type = 'purchase'"
    ).fetchone()[0] == 3333


def test_lookup_scans_without_index(conn):
    plan = lookup_plan(conn, 42)
    assert plan == ["SCAN page_views"]
    assert plan_uses_scan(plan) is True
    assert plan_uses_search(plan) is False
    assert lookup_row_count(conn, 42) == 20


def test_single_index_turns_scan_into_search(conn):
    create_user_index(conn)
    assert index_exists(conn) is True
    plan = lookup_plan_after_index(conn, 42)
    assert plan == ["SEARCH page_views USING INDEX idx_page_views_user (user_id=?)"]
    assert plan_uses_search(plan) is True
    assert plan_uses_scan(plan) is False
    assert lookup_rows_after_index(conn, 42) == 20


def test_composite_index_serves_both_columns(conn):
    create_user_page_index(conn)
    plan = plan_user_and_page(conn, 1, "home")
    assert plan == [
        "SEARCH page_views USING INDEX idx_page_views_user_page (user_id=? AND page=?)"
    ]
    assert rows_user_and_page(conn, 1, "home") == 20


def test_composite_index_cannot_serve_second_column_alone(conn):
    create_user_page_index(conn)
    plan = plan_page_only(conn, "home")
    assert plan == ["SCAN page_views"]
    assert plan_uses_scan(plan) is True
    assert rows_page_only(conn, "home") == 2000


def test_covering_index_answers_from_index(conn):
    create_covering_index(conn)
    plan = plan_covered_select(conn, 42)
    assert plan == [
        "SEARCH page_views USING COVERING INDEX idx_page_views_cover (user_id=?)"
    ]
    assert is_covering(plan) is True
    assert covered_row_count(conn, 42) == 20


def test_select_star_breaks_the_cover(conn):
    create_covering_index(conn)
    plan = plan_star_select(conn, 42)
    assert plan == ["SEARCH page_views USING INDEX idx_page_views_cover (user_id=?)"]
    assert is_covering(plan) is False
    assert plan_uses_search(plan) is True


def test_leading_wildcard_like_cannot_use_index(conn):
    create_page_index(conn)
    plan = plan_like_search(conn, "%check%")
    assert plan == ["SCAN page_views"]
    assert rows_like_search(conn, "%check%") == 2000


def test_prefix_like_still_scans_without_nocase(conn):
    create_page_index(conn)
    plan = plan_like_prefix(conn, "check%")
    assert plan == ["SCAN page_views"]
    assert rows_like_search(conn, "check%") == 2000


def test_function_on_indexed_column_cannot_use_index(conn):
    create_country_index(conn)
    plan = plan_upper_country(conn, "US")
    assert plan == ["SCAN page_views"]
    assert rows_upper_country(conn, "US") == 2000


def test_plain_equality_uses_the_same_index(conn):
    create_country_index(conn)
    plan = plan_plain_country(conn, "US")
    assert plan == [
        "SEARCH page_views USING INDEX idx_page_views_country (country=?)"
    ]
    assert plan_uses_search(plan) is True


def test_indexes_change_plans_never_results(conn):
    before_user = lookup_row_count(conn, 42)
    before_page = rows_page_only(conn, "home")
    create_user_index(conn)
    create_user_page_index(conn)
    create_covering_index(conn)
    assert lookup_row_count(conn, 42) == before_user == 20
    assert rows_page_only(conn, "home") == before_page == 2000
    assert explain_plan(conn, "SELECT * FROM page_views WHERE user_id = 42") != [
        "SCAN page_views"
    ]
