"""Day 53 tests: SQL interview day - classic SQL problems.

Same company database as Days 35-52, unchanged (employees 13,
departments 5 rows - Engineering, Sales, Data, HR, Operations -
orders 8 rows $81,000). All expected numbers were verified against
SQLite 3.45.1 in a prototype first: 13 employees, 12 distinct
salaries (190,000 down to 75,000); 2nd highest $175,000 (Irene
Novak); Nth highest N=1 190000, N=3 160000 (Karen White), N=9
105000 (Mia Brown), N=12 75000, N=13 NULL; without DISTINCT the
9th raw row is $110,000; on a one-salary table LIMIT/OFFSET
returns zero rows while the scalar form returns NULL; top 3 per
department is 11 rows (Engineering 3, Sales 3, Data 2, HR 2,
Legal 1); the $110,000 tie splits 4/5 under ROW_NUMBER and shares
4th under RANK and DENSE_RANK; top 4 in Engineering keeps 4 names
under ROW_NUMBER and 5 under DENSE_RANK; company-wide Mia Brown
is RANK 10, DENSE_RANK 9, and Nina Patel is 5th under both;
INNER JOIN to departments returns 12 rows (Nina dropped), LEFT
JOIN 13; the top-3 list has 10 names via INNER JOIN and 11 via
LEFT JOIN; Operations has no employees; the correlated-subquery
Nth highest gives N=3 $160,000 (Karen White).
"""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from problem_01_second_highest_salary import (
    second_highest_earner,
    second_highest_rows,
    second_highest_salary,
    second_highest_salary_scalar,
)
from problem_02_nth_highest_salary import (
    nth_highest_earner,
    nth_highest_salary,
    nth_highest_salary_raw,
)
from problem_03_top_3_per_department import top_3_per_department, top_n_per_department
from problem_04_ranking_functions import (
    company_rank,
    engineering_rankings,
    top_n_count,
)
from problem_05_join_trap import (
    departments_without_employees,
    inner_join_count,
    left_join_count,
    nth_highest_correlated,
    top_3_names,
)
from seed import create_company_db


@pytest.fixture
def conn():
    connection = create_company_db()
    yield connection
    connection.close()


def test_seed_matches_days_35_to_52(conn):
    assert conn.execute("SELECT COUNT(*) FROM employees").fetchone()[0] == 13
    assert conn.execute("SELECT COUNT(DISTINCT salary) FROM employees").fetchone()[0] == 12
    assert conn.execute("SELECT COUNT(*) FROM departments").fetchone()[0] == 5
    assert conn.execute("SELECT COUNT(*) FROM orders").fetchone()[0] == 8
    assert conn.execute("SELECT SUM(amount) FROM orders").fetchone()[0] == 81000


def test_second_highest_is_irene_175000(conn):
    assert second_highest_salary(conn) == 175000
    assert second_highest_rows(conn) == [(175000,)]
    assert second_highest_salary_scalar(conn) == 175000
    assert second_highest_earner(conn) == ("Irene Novak", 175000)


def test_limit_offset_returns_no_row_scalar_returns_null(conn):
    conn.execute("CREATE TEMP TABLE one_salary (salary INTEGER)")
    conn.execute("INSERT INTO one_salary VALUES (50000)")
    assert second_highest_rows(conn, "one_salary") == []
    assert second_highest_salary(conn, "one_salary") is None
    assert second_highest_salary_scalar(conn, "one_salary") is None


def test_nth_highest_any_n(conn):
    assert nth_highest_salary(conn, 1) == 190000
    assert nth_highest_salary(conn, 2) == 175000
    assert nth_highest_salary(conn, 3) == 160000
    assert nth_highest_salary(conn, 9) == 105000
    assert nth_highest_salary(conn, 12) == 75000
    assert nth_highest_salary(conn, 13) is None
    assert nth_highest_earner(conn, 3) == ("Karen White", 160000)
    assert nth_highest_earner(conn, 13) is None


def test_nth_highest_without_distinct_gets_the_tie_wrong(conn):
    assert nth_highest_salary(conn, 9) == 105000
    assert nth_highest_salary_raw(conn, 9) == 110000


def test_top_3_per_department_eleven_rows(conn):
    assert top_3_per_department(conn) == [
        ("Karen White", "Data", 160000, 1),
        ("Jack Thompson", "Data", 120000, 2),
        ("Grace Liu", "Engineering", 190000, 1),
        ("Alice Chen", "Engineering", 145000, 2),
        ("Carol Davis", "Engineering", 112000, 3),
        ("Mia Brown", "HR", 105000, 1),
        ("Leo Garcia", "HR", 75000, 2),
        ("Nina Patel", "Legal", 125000, 1),
        ("Irene Novak", "Sales", 175000, 1),
        ("Frank Lopez", "Sales", 98000, 2),
        ("David Kim", "Sales", 95000, 3),
    ]


def test_top_2_per_department_nine_rows(conn):
    assert len(top_n_per_department(conn, 2)) == 9


def test_row_number_splits_the_tie(conn):
    rows = engineering_rankings(conn)
    assert rows[:3] == [
        ("Grace Liu", 190000, 1, 1, 1),
        ("Alice Chen", 145000, 2, 2, 2),
        ("Carol Davis", 112000, 3, 3, 3),
    ]
    tied = rows[3:]
    assert {name for name, _, _, _, _ in tied} == {"Bob Martinez", "Henry Wong"}
    assert {rn for _, _, rn, _, _ in tied} == {4, 5}


def test_rank_and_dense_rank_share_the_tie(conn):
    rows = engineering_rankings(conn)
    tied = rows[3:]
    assert {rk for _, _, _, rk, _ in tied} == {4}
    assert {dr for _, _, _, _, dr in tied} == {4}


def test_top_4_row_number_keeps_4_dense_rank_keeps_5(conn):
    assert top_n_count(conn, "ROW_NUMBER", 4) == 4
    assert top_n_count(conn, "DENSE_RANK", 4) == 5
    assert top_n_count(conn, "RANK", 4) == 5


def test_rank_vs_dense_rank_after_the_tie(conn):
    assert company_rank(conn, "Mia Brown") == (10, 9)
    assert company_rank(conn, "Nina Patel") == (5, 5)
    assert company_rank(conn, "Grace Liu") == (1, 1)


def test_inner_join_drops_nina_left_join_keeps_her(conn):
    assert inner_join_count(conn) == 12
    assert left_join_count(conn) == 13
    assert departments_without_employees(conn) == ["Operations"]
    inner_names = top_3_names(conn, "INNER")
    left_names = top_3_names(conn, "LEFT")
    assert len(inner_names) == 10
    assert len(left_names) == 11
    assert "Nina Patel" not in inner_names
    assert "Nina Patel" in left_names


def test_correlated_subquery_nth_highest(conn):
    assert nth_highest_correlated(conn, 1) == ("Grace Liu", 190000)
    assert nth_highest_correlated(conn, 2) == ("Irene Novak", 175000)
    assert nth_highest_correlated(conn, 3) == ("Karen White", 160000)
    assert nth_highest_correlated(conn, 13) is None
