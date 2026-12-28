"""Day 66 tests: Dynamic Tables vs Streams+Tasks - target
lag, incremental vs full refresh, refresh modes, lag
propagation, when streams+tasks win - modelled.

No Snowflake account - behaviour modelled from the documented
shape (a dynamic table is one declarative SELECT with a
TARGET_LAG freshness contract and managed refreshes that skip
no-change checks; REFRESH_MODE AUTO picks INCREMENTAL or FULL
by query shape, forcing INCREMENTAL can fail creation; lags
sum down a chain unless upstream uses DOWNSTREAM; procedural
steps still belong to Streams+Tasks). Numbers hand-checked
in seed.py, carried over from Day 65.
"""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from problem_01_target_lag_contract import (
    plumbing_objects, refreshes)
from problem_02_incremental_vs_full import (
    daily_credits, daily_touches, full_vs_incremental,
    touches_per_refresh)
from problem_03_refresh_modes import chosen_mode
from problem_04_lag_propagation import (
    downstream_chain, end_to_end_lag, naive_chain)
from problem_05_when_streams_tasks_win import coverage, objects
from seed import create_dynamic_db


@pytest.fixture()
def conn():
    c = create_dynamic_db()
    yield c
    c.close()


# Problem 1: target lag contract
def test_no_change_checks_do_no_work(conn):
    # Seed sanity: Day 65 table, 5-minute lag, AUTO mode.
    row = conn.execute(
        "SELECT target_lag_minutes, refresh_mode FROM "
        "dynamic_table_state").fetchone()
    assert row == (5, "AUTO")
    checks, runs, credits, worst = refreshes(5)
    assert (checks, runs) == (288, 24)     # hourly bursts
    assert credits == pytest.approx(0.8)
    assert worst == 5


def test_continuous_trickle_makes_lag_the_cost():
    # Every check finds changes: 288 refreshes, 9.6 credits.
    checks, runs, credits, _ = refreshes(5, bursts_per_day=288)
    assert (checks, runs) == (288, 288)
    assert credits == pytest.approx(9.6)
    assert refreshes(60)[2] == pytest.approx(0.8)   # 24 runs


def test_one_object_replaces_the_plumbing():
    assert plumbing_objects("DYNAMIC_TABLE") == 1
    assert plumbing_objects("STREAMS_TASKS") == 3
    assert plumbing_objects("STREAMS_TASKS_DAG") == 5


# Problem 2: incremental vs full refresh
def test_incremental_touches_only_changes():
    assert daily_touches("INCREMENTAL") == 160_000
    assert touches_per_refresh("INCREMENTAL") < 6_700


def test_full_refresh_rereads_everything():
    assert touches_per_refresh("FULL") == 10_000_000
    assert daily_touches("FULL") == 240_000_000


def test_full_is_1500x_the_touches_10x_the_credits():
    full, incr, ratio = full_vs_incremental()
    assert (full, incr) == (240_000_000, 160_000)
    assert ratio == pytest.approx(1500.0)
    assert daily_credits("INCREMENTAL") == pytest.approx(0.8)
    assert daily_credits("FULL") == pytest.approx(8.0)


# Problem 3: refresh modes
def test_auto_picks_incremental_for_friendly_shapes():
    assert chosen_mode("filter_join_aggregate") == "INCREMENTAL"
    assert chosen_mode("plain_projection") == "INCREMENTAL"


def test_auto_quietly_falls_back_to_full():
    assert chosen_mode("non_deterministic_function") == "FULL"
    assert chosen_mode("unsupported_construct") == "FULL"


def test_forcing_incremental_fails_fast():
    assert chosen_mode("non_deterministic_function",
                       "INCREMENTAL") == "CREATE_FAILS"
    assert chosen_mode("filter_join_aggregate",
                       "INCREMENTAL") == "INCREMENTAL"
    assert chosen_mode("filter_join_aggregate",
                       "FULL") == "FULL"


# Problem 4: lag propagation
def test_lags_sum_down_the_chain():
    assert naive_chain() == (15, 7.5)       # 5 + 5 + 5


def test_downstream_schedules_to_the_final_lag():
    assert downstream_chain() == (5, 2.5)


def test_longer_chain_longer_sum():
    assert end_to_end_lag([10, 10, 10, 10]) == (40, 20.0)
    assert end_to_end_lag([5]) == (5, 2.5)


# Problem 5: when streams+tasks win
def test_dynamic_table_covers_the_declarative_half():
    assert coverage("DYNAMIC_TABLE") == (2, 5)


def test_streams_tasks_cover_everything_at_a_price():
    assert coverage("STREAMS_TASKS_DAG") == (5, 5)
    assert objects("STREAMS_TASKS_DAG") == 5


def test_hybrid_covers_all_with_two_objects():
    assert coverage("HYBRID") == (5, 5)
    assert objects("HYBRID") == 2
    assert objects("DYNAMIC_TABLE") == 1
