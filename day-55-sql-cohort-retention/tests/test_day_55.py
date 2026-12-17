"""Day 55 tests: cohort retention in pure SQL.

Same company database as Days 35-54, plus app_users (33 users in
5 signup cohorts: Dec 4, Jan 10, Feb 8, Mar 6, Apr 5) and
user_activity (63 rows, one per user per active month, through
2026-04). All expected numbers were verified against SQLite
3.45.1 in a prototype first: grid Dec 100/50/0/25%, Jan
100/60/50/40%, Feb 100/50/50%, Mar 100/50%, Apr 100%; January
in April 4 retained - 4/10 = 40% correct, 4/17 = 23.5% by
April actives, 4/5 = 80% by March survivors, 4/33 = 12.1% by
all users; calendar actives 4/12/14/16/17, up 41.7% Jan->Apr
while January decays to 40%; spine 20 cells, 14 observable, 6
future, 1 genuine zero (Dec +2), inner join only 13 rows.
"""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from problem_01_cohort_sizes import (
    cohort_sizes,
    month_zero_retention,
    total_users,
)
from problem_02_retention_grid import cohort_retention, retention_grid
from problem_03_denominator_trap import (
    january_retained_in_april,
    retention_rate_active_month,
    retention_rate_all_users,
    retention_rate_correct,
    retention_rate_previous_month,
)
from problem_04_cohort_vs_calendar import (
    april_actives_who_just_signed_up,
    calendar_active_users,
    calendar_growth_jan_to_apr,
    january_cohort_decay,
)
from problem_05_date_spine import (
    genuine_zero_cells,
    last_data_month,
    not_yet_observable_cells,
    spine_grid,
)
from seed import create_company_db


@pytest.fixture
def conn():
    connection = create_company_db()
    yield connection
    connection.close()


def test_cohort_sizes(conn):
    assert cohort_sizes(conn) == {
        "2025-12": 4,
        "2026-01": 10,
        "2026-02": 8,
        "2026-03": 6,
        "2026-04": 5,
    }
    assert total_users(conn) == 33


def test_month_zero_is_the_starting_line(conn):
    assert month_zero_retention(conn) == {
        "2025-12": 1.0,
        "2026-01": 1.0,
        "2026-02": 1.0,
        "2026-03": 1.0,
        "2026-04": 1.0,
    }


def test_retention_grid(conn):
    grid = retention_grid(conn)
    assert grid[("2026-01", 1)] == (6, pytest.approx(0.6))
    assert grid[("2026-01", 2)] == (5, pytest.approx(0.5))
    assert grid[("2026-01", 3)] == (4, pytest.approx(0.4))
    assert grid[("2026-02", 2)] == (4, pytest.approx(0.5))
    assert grid[("2026-03", 1)] == (3, pytest.approx(0.5))
    assert grid[("2025-12", 1)] == (2, pytest.approx(0.5))
    assert grid[("2025-12", 3)] == (1, pytest.approx(0.25))


def test_inner_join_grid_drops_zero_and_future_alike(conn):
    grid = retention_grid(conn)
    assert len(grid) == 13
    assert ("2025-12", 2) not in grid  # genuine zero, dropped
    assert ("2026-02", 3) not in grid  # future cell, dropped


def test_cohort_retention_left_join_sees_the_zero(conn):
    assert cohort_retention(conn, "2026-01", 3) == (4, 10, pytest.approx(0.4))
    assert cohort_retention(conn, "2025-12", 2) == (0, 4, 0.0)
    # Resurrection: December is back at month +3 and +4.
    assert cohort_retention(conn, "2025-12", 3) == (1, 4, pytest.approx(0.25))
    assert cohort_retention(conn, "2025-12", 4) == (1, 4, pytest.approx(0.25))


def test_denominator_trap(conn):
    assert january_retained_in_april(conn) == 4
    assert retention_rate_correct(conn) == pytest.approx(0.4)
    assert retention_rate_active_month(conn) == pytest.approx(4 / 17)
    assert retention_rate_previous_month(conn) == pytest.approx(0.8)
    assert retention_rate_all_users(conn) == pytest.approx(4 / 33)


def test_calendar_view_grows(conn):
    assert calendar_active_users(conn) == {
        "2025-12": 4,
        "2026-01": 12,
        "2026-02": 14,
        "2026-03": 16,
        "2026-04": 17,
    }
    assert calendar_growth_jan_to_apr(conn) == pytest.approx(5 / 12)


def test_cohort_view_decays_while_calendar_grows(conn):
    assert january_cohort_decay(conn) == [
        pytest.approx(1.0),
        pytest.approx(0.6),
        pytest.approx(0.5),
        pytest.approx(0.4),
    ]
    assert april_actives_who_just_signed_up(conn) == 5


def test_spine_grid_all_twenty_cells(conn):
    cells = spine_grid(conn)
    assert len(cells) == 20
    assert last_data_month(conn) == "2026-04"
    observable = [c for c in cells if c[5]]
    assert len(observable) == 14


def test_spine_zero_is_not_missing(conn):
    assert genuine_zero_cells(conn) == [("2025-12", 2)]
    assert not_yet_observable_cells(conn) == [
        ("2026-02", 3),
        ("2026-03", 2),
        ("2026-03", 3),
        ("2026-04", 1),
        ("2026-04", 2),
        ("2026-04", 3),
    ]
    by_cell = {(cm, k): r for cm, k, n, r, _, _ in spine_grid(conn)}
    assert by_cell[("2025-12", 2)] == 0       # true zero
    assert by_cell[("2026-04", 1)] is None    # not yet observable
    assert by_cell[("2026-01", 3)] == 4


def test_seed_shape(conn):
    # 63 activity rows, one per user per active month, through Apr.
    assert conn.execute("SELECT COUNT(*) FROM user_activity").fetchone()[0] == 63
    assert conn.execute(
        "SELECT COUNT(*) FROM (SELECT DISTINCT user_id, "
        "strftime('%Y-%m', activity_date) FROM user_activity)"
    ).fetchone()[0] == 63


def test_every_cohort_month_zero_in_grid(conn):
    grid = retention_grid(conn)
    for month, size in cohort_sizes(conn).items():
        assert grid[(month, 0)] == (size, pytest.approx(1.0))
