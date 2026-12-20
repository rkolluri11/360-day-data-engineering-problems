"""Day 61 tests: Snowflake warehouse economics, modelled.

No Snowflake account - credits modelled from the published
billing shape (sizes doubling 1/2/4/8/16 credits/hour, per-second
billing, 60s minimum per resume, 0 while suspended). Expected
numbers hand-checked in the seed docstring.
"""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from problem_01_storage_compute_sizes import credits_for, size_ladder
from problem_02_idle_burn_auto_suspend import (
    daily_burn, idle_weekend, weekend_saving)
from problem_03_minimum_billing import batched, billed_seconds, resume_thrash
from problem_04_resize_vs_multi_cluster import queue_report, single_query
from problem_05_credit_forecast_alert import burn_summary, days_until, forecast
from seed import create_warehouse_db


@pytest.fixture()
def conn():
    c = create_warehouse_db()
    yield c
    c.close()


# Problem 1: separation + size ladder
def test_suspended_burns_zero(conn):
    assert credits_for(conn, "LARGE", 0) == 0.0


def test_size_ladder_credits(conn):
    ladder = size_ladder(conn)
    assert [r[0] for r in ladder] == ["X-SMALL", "SMALL", "MEDIUM", "LARGE"]
    assert [round(r[3], 3) for r in ladder] == [0.267, 0.267, 0.333, 0.533]


def test_bigger_not_cheaper(conn):
    ladder = size_ladder(conn)
    xs, large = ladder[0], ladder[-1]
    assert xs[2] / large[2] == 4        # 4x faster
    assert large[3] / xs[3] == pytest.approx(2)  # 2x the credits


# Problem 2: idle burn + auto-suspend
def test_idle_weekend_large(conn):
    assert idle_weekend(conn) == 480     # 60h x 8 credits/hour


def test_auto_suspend_weekend(conn):
    assert idle_weekend(conn, auto_suspend_seconds=300) == pytest.approx(0.667, abs=0.001)
    saved, pct = weekend_saving(conn)
    assert saved == pytest.approx(479.333, abs=0.001)
    assert pct == pytest.approx(99.86, abs=0.01)


def test_medium_around_the_clock(conn):
    assert daily_burn(conn) == 96
    assert daily_burn(conn, billed_hours=3.5) == 14


# Problem 3: 60-second minimum
def test_billed_seconds_floor():
    assert billed_seconds(5) == 60
    assert billed_seconds(90) == 90


def test_resume_thrash(conn):
    billed, compute = resume_thrash(conn)
    assert billed == 8
    assert compute == pytest.approx(0.667, abs=0.001)
    assert billed / compute == pytest.approx(12)


def test_batching_and_tiny_query_size(conn):
    assert batched(conn) == pytest.approx(0.8)
    xl = credits_for(conn, "X-LARGE", billed_seconds(5))
    xs = credits_for(conn, "X-SMALL", billed_seconds(5))
    assert xl == pytest.approx(0.267, abs=0.001)
    assert xl / xs == pytest.approx(16)


# Problem 4: resize vs multi-cluster
def test_single_cluster_queue(conn):
    elapsed, wait, credits = queue_report(conn)
    assert (elapsed, wait) == (240, 90)
    assert credits == pytest.approx(0.267, abs=0.001)


def test_multi_cluster_same_credits(conn):
    elapsed, wait, credits = queue_report(conn, clusters=4)
    assert (elapsed, wait) == (60, 0)
    assert credits == pytest.approx(0.267, abs=0.001)


def test_resize_and_single_query(conn):
    elapsed, wait, credits = queue_report(conn, size="LARGE", query_seconds=30)
    assert (elapsed, wait) == (120, 45)
    assert credits == pytest.approx(0.267, abs=0.001)
    seconds, credits = single_query(conn, clusters=4)
    assert seconds == 240  # extra clusters do not help one query
    assert credits == pytest.approx(0.267, abs=0.001)


# Problem 5: forecast + alert
def test_burn_summary(conn):
    assert burn_summary(conn) == (12, 720, 60)


def test_forecast_over_budget(conn):
    projected, over = forecast(conn)
    assert (projected, over) == (1800, 300)
    assert days_until(conn, 1500) == 13   # cap on day 25
    assert days_until(conn, 1200) == 8    # 80% alert on day 20


def test_cutting_idle_burn_fixes_forecast(conn):
    projected, over = forecast(conn, cut_per_day=20)
    assert projected == 1440
    assert over == -60  # under budget
