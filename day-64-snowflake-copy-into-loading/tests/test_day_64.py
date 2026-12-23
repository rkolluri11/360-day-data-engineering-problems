"""Day 64 tests: stages, COPY INTO, ON_ERROR, load history,
Snowpipe - modelled.

No Snowflake account - behaviour modelled from the documented
shape (internal/external stages, named file formats, COPY
parallelism bounded by file count with ~100-250 MB compressed
files recommended, ON_ERROR ABORT_STATEMENT/SKIP_FILE/CONTINUE,
VALIDATION_MODE dry runs, 64-day COPY load history with FORCE
override, Snowpipe continuous serverless loading with its own
14-day history). Numbers hand-checked in seed.py.
"""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from problem_01_stages_file_formats import (
    batch_totals, files_matching, stage_listing)
from problem_02_copy_parallelism_file_size import (
    credits_for_load, load_seconds, three_shapes)
from problem_03_on_error_validation import (
    good_rows_lost_to_skip_file, load_outcome)
from problem_04_load_history_idempotency import (
    rerun_outcome, table_rows_if_forced)
from problem_05_snowpipe_vs_scheduled_copy import (
    comparison, scheduled_copy, snowpipe)
from seed import create_loading_db


@pytest.fixture()
def conn():
    c = create_loading_db()
    yield c
    c.close()


# Problem 1: stages and file formats
def test_staged_batch_totals(conn):
    assert stage_listing(conn) == (100, 10_000, 100_000_000)
    assert batch_totals() == (100, 10_000, 100_000_000)


def test_pattern_picks_files_from_stage(conn):
    assert files_matching(conn, "orders_0%.csv.gz") == 100
    assert files_matching(conn, "orders_00%.csv.gz") == 10


def test_file_size_in_recommended_band(conn):
    sizes = {r[0] for r in conn.execute(
        "SELECT DISTINCT size_mb FROM stage_files")}
    assert sizes == {100}  # documented ~100-250 MB compressed


# Problem 2: COPY parallelism and file size
def test_right_sized_files_load_fastest():
    assert load_seconds(100) == pytest.approx(14.0)   # 7 waves x 2 s


def test_one_giant_file_uses_one_thread():
    assert load_seconds(1) == pytest.approx(200.0)    # 10,000/50


def test_tiny_files_overhead_dominates():
    seconds = load_seconds(10_000, overhead_seconds=0.5)
    assert seconds == pytest.approx(325.0)            # 625 x 0.52
    shapes = {s[0]: s for s in three_shapes()}
    assert shapes["right_sized_100x100mb"][3] == pytest.approx(0.133, abs=0.001)
    assert shapes["one_giant_file"][3] == pytest.approx(0.444, abs=0.001)
    assert shapes["tiny_10000x1mb"][3] == pytest.approx(0.722, abs=0.001)
    assert credits_for_load(14) == pytest.approx(0.133, abs=0.001)


# Problem 3: ON_ERROR and validation
def test_abort_statement_loads_nothing(conn):
    assert load_outcome(conn, "ABORT_STATEMENT") == (0, 300, 0)


def test_skip_file_loses_good_rows(conn):
    assert load_outcome(conn, "SKIP_FILE") == (97_000_000, 3_000_000, 97)
    assert good_rows_lost_to_skip_file(conn) == 2_999_700


def test_continue_and_validation_mode(conn):
    assert load_outcome(conn, "CONTINUE") == (99_999_700, 300, 100)
    assert load_outcome(conn, "VALIDATION_MODE") == (0, 300, 0)


# Problem 4: load history and idempotency
def test_plain_rerun_is_idempotent(conn):
    assert rerun_outcome(conn, day=1) == (0, 0, 100_000_000)
    assert rerun_outcome(conn, day=64) == (0, 0, 100_000_000)


def test_force_doubles_the_table(conn):
    assert rerun_outcome(conn, day=1, force=True) == (
        100, 100_000_000, 200_000_000)
    assert table_rows_if_forced(conn) == 200_000_000


def test_renamed_or_expired_history_reloads(conn):
    assert rerun_outcome(conn, day=1, renamed=True)[1] == 100_000_000
    assert rerun_outcome(conn, day=65)[1] == 100_000_000


# Problem 5: Snowpipe vs scheduled COPY
def test_hourly_copy_cost_and_latency():
    credits, latency = scheduled_copy(24)
    assert credits == pytest.approx(0.8)
    assert latency == pytest.approx(30.0)


def test_frequent_copy_pays_minimum_billing():
    credits, latency = scheduled_copy(96)
    assert credits == pytest.approx(3.2)
    assert latency == pytest.approx(7.5)
    daily_credits, daily_latency = scheduled_copy(1)
    assert daily_credits == pytest.approx(0.033, abs=0.001)
    assert daily_latency == pytest.approx(720.0)


def test_snowpipe_minute_latency_near_hourly_cost():
    credits, latency = snowpipe()
    assert credits == pytest.approx(0.96)
    assert latency == pytest.approx(1.0)
    rows = {r[0]: r for r in comparison()}
    assert rows["snowpipe"][1] < rows["copy_every_15_min"][1]
    assert rows["snowpipe"][2] < rows["copy_hourly"][2]
