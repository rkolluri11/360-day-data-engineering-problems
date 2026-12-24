"""Day 62 tests: Time Travel, Fail-safe, UNDROP, cloning, modelled.

No Snowflake account - behaviour modelled from the documented
shape (retention 0-90 days by edition/table type, standard
permanent up to 1 day, transient/temp 0-1 day, Fail-safe 7 days
after Time Travel for permanent tables only and not directly
user-accessible, UNDROP within retention, clones share
micro-partitions until modified). Numbers hand-checked in seed.
"""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from problem_01_time_travel_as_of import missing_rows, recovery_report
from problem_02_retention_window import (
    can_time_travel, hours_remaining, retained_version_gb)
from problem_03_undrop import undrop
from problem_04_fail_safe_boundary import (
    fail_safe_days_left, protection_window, recovery_route)
from problem_05_zero_copy_clone import (
    clone_report, clone_saving, full_copy_extra_gb)
from seed import create_time_travel_db


@pytest.fixture()
def conn():
    c = create_time_travel_db()
    yield c
    c.close()


# Problem 1: Time Travel as-of query
def test_bad_delete_missing_rows(conn):
    assert missing_rows(conn) == 184_000


def test_recovery_report_counts(conn):
    before, after, missing, pct = recovery_report(conn)
    assert (before, after, missing) == (2_400_000, 2_216_000, 184_000)
    assert pct == pytest.approx(7.67, abs=0.01)


def test_as_of_before_delete_sees_everything(conn):
    before, after, _, _ = recovery_report(conn)
    assert before - after == 184_000  # restorable from the old version
    assert after / before == pytest.approx(0.9233, abs=0.0001)


# Problem 2: retention window math
def test_one_day_retention_expires_before_monday(conn):
    assert not can_time_travel(conn, "standard_permanent")
    assert hours_remaining(conn, "standard_permanent") == pytest.approx(-39.3)


def test_seven_day_retention_saves_the_weekend(conn):
    assert can_time_travel(conn, "permanent_7d")
    assert hours_remaining(conn, "permanent_7d") == pytest.approx(104.7)


def test_retained_version_storage(conn):
    assert retained_version_gb(7) == pytest.approx(67.2)
    assert retained_version_gb(30) == pytest.approx(288)
    assert retained_version_gb(90) == pytest.approx(864)


# Problem 3: UNDROP within vs after retention
def test_undrop_within_retention(conn):
    assert undrop(conn, days_since_drop=3) == (True, 850_000)


def test_undrop_after_retention_fails(conn):
    assert undrop(conn, days_since_drop=8) == (False, 0)


def test_undrop_transient_too_late_on_day_two(conn):
    assert undrop(conn, policy="transient", days_since_drop=2) == (False, 0)
    assert undrop(conn, policy="transient", days_since_drop=1) == (True, 850_000)


# Problem 4: Fail-safe boundary
def test_protection_windows(conn):
    assert protection_window(conn, "permanent_7d") == (7, 7, 14)
    assert protection_window(conn, "standard_permanent") == (1, 7, 8)
    assert protection_window(conn, "transient") == (1, 0, 1)


def test_day_ten_permanent_vs_transient(conn):
    assert recovery_route(conn, "permanent_7d", 10) == "fail_safe_support"
    assert fail_safe_days_left(conn, "permanent_7d", 10) == 4
    assert recovery_route(conn, "transient", 10) == "gone"


def test_day_fifteen_both_gone(conn):
    assert recovery_route(conn, "permanent_7d", 15) == "gone"
    assert recovery_route(conn, "permanent_7d", 5) == "time_travel"
    assert fail_safe_days_left(conn, "permanent_7d", 15) == 0


# Problem 5: zero-copy clone storage math
def test_clone_shares_partitions(conn):
    partitions, shared, diverged, extra, total = clone_report(conn)
    assert (partitions, shared, diverged) == (30_000, 29_100, 900)
    assert extra == pytest.approx(14.4)
    assert total == pytest.approx(494.4)


def test_clone_vs_full_copy(conn):
    assert full_copy_extra_gb(conn) == pytest.approx(480)
    saved, pct = clone_saving(conn)
    assert saved == pytest.approx(465.6)
    assert pct == pytest.approx(97)


def test_clone_extra_is_only_the_diverged_share(conn):
    _, _, diverged, extra, _ = clone_report(conn)
    assert diverged / 30_000 == pytest.approx(0.03)  # 3% modified
    assert extra / full_copy_extra_gb(conn) == pytest.approx(0.03)
