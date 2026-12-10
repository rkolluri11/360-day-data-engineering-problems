"""Day 54 tests: the median in SQL.

Same company database as Days 35-53, unchanged (employees 13,
departments 5 rows - Engineering, Sales, Data, HR, Operations -
orders 8 rows $81,000 with order 7 NULL). All expected numbers
were verified against SQLite 3.45.1 in a prototype first: 13
salaries sorted 75000 to 190000, median $112,000 (Carol Davis,
6 below / 6 above); per-department medians Data 140000.0,
Engineering 112000.0, HR 90000.0, Legal 125000.0, Sales 98000.0
- the naive single-middle-row form gives Data 120000 and HR
75000 instead; mean $124,615.38 vs median $112,000, gap
$12,615.38; without Grace Liu the mean falls to $119,166.67
while the median moves only to $111,000; Grace is 11.7% of the
$1,620,000 payroll; nearest-rank quartiles P25 105000, P50
112000, P75 145000, IQR 40000; NTILE(4) splits 4/3/3/3 (Q1
75000-105000, Q2 110000-112000, Q3 120000-145000, Q4
160000-190000); median order amount $9,000 with the NULL
excluded, $8,500 when the NULL is counted in n; the median of
the 12 DISTINCT salaries is $116,000 (middle two distinct
$112,000 and $120,000) while the naive form returns $112,000
and the self-join definition returns nothing; nearest-rank
percentiles P25 105000, P50 112000, P75 145000, P90 175000.
"""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from problem_01_company_median import (
    count_below_above_median,
    median_earner,
    median_salary_offset,
    median_salary_row_number,
    median_salary_self_join,
)
from problem_02_median_per_department import (
    even_count_departments,
    median_by_department,
    median_by_department_naive,
)
from problem_03_mean_vs_median import (
    mean_salary,
    mean_vs_median,
    mean_without_top_earner,
    median_without_top_earner,
    top_earner_payroll_share,
)
from problem_04_quartiles import (
    interquartile_range,
    median_order_amount,
    median_order_amount_null_counted,
    ntile_quartiles,
    quartiles_nearest_rank,
)
from problem_05_portable_median import (
    distinct_middle_two,
    median_distinct_salaries,
    median_distinct_salaries_naive,
    percentile_nearest_rank,
    self_join_median_distinct,
)
from seed import create_company_db


@pytest.fixture
def conn():
    connection = create_company_db()
    yield connection
    connection.close()


def test_company_median_all_three_forms_agree(conn):
    assert median_salary_offset(conn) == 112000
    assert median_salary_row_number(conn) == 112000
    assert median_salary_self_join(conn) == 112000


def test_median_earner_is_carol_davis(conn):
    assert median_earner(conn) == ("Carol Davis", 112000)
    assert count_below_above_median(conn) == (6, 1, 6)


def test_median_per_department(conn):
    assert median_by_department(conn) == {
        "Data": 140000.0,
        "Engineering": 112000.0,
        "HR": 90000.0,
        "Legal": 125000.0,
        "Sales": 98000.0,
    }


def test_naive_median_wrong_for_even_departments(conn):
    naive = median_by_department_naive(conn)
    assert naive["Data"] == 120000  # should be 140000
    assert naive["HR"] == 75000  # should be 90000
    assert naive["Engineering"] == 112000
    assert naive["Sales"] == 98000
    assert naive["Legal"] == 125000
    assert even_count_departments(conn) == ["Data", "HR"]


def test_mean_vs_median_gap(conn):
    mean, median, gap = mean_vs_median(conn)
    assert mean == pytest.approx(124615.38461538461)
    assert median == 112000
    assert gap == pytest.approx(12615.38461538461)
    assert mean_salary(conn) == pytest.approx(1620000 / 13)


def test_removing_top_earner_moves_mean_not_median(conn):
    assert mean_without_top_earner(conn) == pytest.approx(119166.66666666667)
    assert median_without_top_earner(conn) == pytest.approx(111000.0)
    # Mean fell $5,448.72; median moved only $1,000.
    assert mean_salary(conn) - mean_without_top_earner(conn) == pytest.approx(
        5448.717948717949
    )
    assert top_earner_payroll_share(conn) == pytest.approx(190000 / 1620000)


def test_quartiles_and_iqr(conn):
    assert quartiles_nearest_rank(conn) == (105000, 112000, 145000)
    assert interquartile_range(conn) == 40000


def test_ntile_quartiles(conn):
    assert ntile_quartiles(conn) == [
        (1, 4, 75000, 105000),
        (2, 3, 110000, 112000),
        (3, 3, 120000, 145000),
        (4, 3, 160000, 190000),
    ]


def test_median_order_amount_null_trap(conn):
    assert median_order_amount(conn) == pytest.approx(9000.0)
    assert median_order_amount_null_counted(conn) == pytest.approx(8500.0)


def test_median_of_distinct_salaries(conn):
    assert median_distinct_salaries(conn) == pytest.approx(116000.0)
    assert distinct_middle_two(conn) == (112000, 120000)


def test_distinct_median_traps(conn):
    # Naive single middle row returns the company median by
    # coincidence and hides the dedup error.
    assert median_distinct_salaries_naive(conn) == 112000
    # The self-join definition has no answer for an even count.
    assert self_join_median_distinct(conn) is None


def test_portable_percentile(conn):
    assert percentile_nearest_rank(conn, 0.25) == 105000
    assert percentile_nearest_rank(conn, 0.5) == 112000
    assert percentile_nearest_rank(conn, 0.75) == 145000
    assert percentile_nearest_rank(conn, 0.9) == 175000
