"""Day 69 tests: Snowflake cost governance - resource
monitors, query tags, statement timeouts, warehouse
isolation, governance-stack coverage - modelled.

No Snowflake account - behaviour modelled from the
documented shape (monitors notify/suspend at quota
triggers; query tags label sessions for attribution;
statement timeouts cancel long statements; a monitor
suspends the warehouses it guards). Numbers hand-checked
in seed.py.
"""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from problem_01_resource_monitor_cap import (
    capped_month, day_notify_fires, day_quota_exhausted,
    overrun_credits, overrun_usd, projected_month)
from problem_02_query_tag_attribution import (
    attributed_credits, tagging_coverage, team_credits,
    team_share)
from problem_03_runaway_query_timeout import (
    credits_saved_by_timeout, runaway_credits, runaway_usd,
    saving_percent, share_of_quota)
from problem_04_warehouse_isolation import (
    analysts_blocked, blast_radius_share)
from problem_05_governance_stack_coverage import (
    coverage, governed_objects)
from seed import create_cost_db


@pytest.fixture()
def conn():
    c = create_cost_db()
    yield c
    c.close()


# Problem 1: resource monitor cap
def test_seed_state(conn):
    row = conn.execute(
        "SELECT quota, daily_burn, credit_price, teams "
        "FROM cost_state").fetchone()
    assert row == (3_000, 140, 3, 4)


def test_uncapped_month_overruns():
    assert projected_month() == 4_200           # 140 x 30
    assert overrun_credits() == 1_200
    assert overrun_usd() == 3_600               # at $3 modelled


def test_quota_and_notify_days():
    assert day_quota_exhausted() == pytest.approx(21.43, rel=1e-3)
    assert day_notify_fires() == pytest.approx(16.07, rel=1e-3)


def test_suspend_trigger_caps_month():
    assert capped_month(suspend_trigger=True) == 3_000
    assert capped_month(suspend_trigger=False) == 4_200


# Problem 2: query tag attribution
def test_team_split():
    assert team_credits("ANALYTICS") == 1_650
    assert team_share("ANALYTICS") == pytest.approx(0.55)
    assert team_share("DATA_ENGINEERING") == pytest.approx(0.25)
    assert team_share("MARKETING") == pytest.approx(0.10)


def test_tagging_coverage():
    assert attributed_credits() == 2_700
    assert tagging_coverage() == pytest.approx(0.90)


# Problem 3: runaway query timeout
def test_runaway_weekend_cost():
    assert runaway_credits() == 960             # 16 x 60h
    assert runaway_usd() == 2_880
    assert share_of_quota() == pytest.approx(0.32)


def test_timeout_caps_runaway():
    assert runaway_credits(timeout=True) == 16
    assert credits_saved_by_timeout() == 944
    assert saving_percent() == pytest.approx(98.33, rel=1e-3)


# Problem 4: warehouse isolation
def test_shared_warehouse_blast_radius():
    assert analysts_blocked("SHARED") == 60
    assert blast_radius_share("SHARED") == pytest.approx(1.0)


def test_per_team_blast_radius():
    assert analysts_blocked("PER_TEAM") == 15
    assert blast_radius_share("PER_TEAM") == pytest.approx(0.25)


# Problem 5: governance stack coverage
def test_single_guardrails_partial():
    assert coverage("MONITOR_ONLY") == (2, 5)
    assert coverage("TAGS_ONLY") == (1, 5)
    assert coverage("TIMEOUT_ONLY") == (1, 5)


def test_full_stack_covers_all():
    assert coverage("FULL_STACK") == (5, 5)
    assert governed_objects("FULL_STACK") == 4


def test_governed_object_counts():
    assert governed_objects("MONITOR_ONLY") == 1
    assert governed_objects("TAGS_ONLY") == 1
    assert governed_objects("TIMEOUT_ONLY") == 1


def test_untagged_bucket_has_no_owner():
    assert team_credits("UNTAGGED") == 300
    assert team_share("UNTAGGED") == pytest.approx(0.10)


def test_timeout_cost_and_share():
    assert runaway_usd(timeout=True) == 48      # 16 x $3
    assert share_of_quota(timeout=True) == pytest.approx(
        0.00533, rel=1e-3)
