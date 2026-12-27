"""Day 65 tests: Streams, Tasks, MERGE, polling cost, stale
streams - modelled.

No Snowflake account - behaviour modelled from the documented
shape (stream offsets advance only on committed DML, standard
streams record inserts/updates as DELETE+INSERT pairs/deletes,
append-only records inserts only, tasks are created suspended
and chain into DAGs, WHEN SYSTEM$STREAM_HAS_DATA skips empty
runs, streams go stale outside the retention window). Numbers
hand-checked in seed.py.
"""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from problem_01_stream_offset_bookmark import (
    after_consume, after_peek, initial_rows_if_requested,
    pending_rows)
from problem_02_standard_vs_append_only import (
    changed_rows, changes_missed_by_append_only, stream_rows)
from problem_03_merge_from_stream import (
    net_merge_actions, rebuild_vs_merge, table_rows_after_day)
from problem_04_tasks_dag_polling_cost import (
    dag_outcome, empty_wakes, polling)
from problem_05_stale_stream_retention import (
    pending_after_pause, resync_cost, stream_status)
from seed import create_cdc_db


@pytest.fixture()
def conn():
    c = create_cdc_db()
    yield c
    c.close()


# Problem 1: stream offset / bookmark
def test_peek_does_not_move_bookmark(conn):
    assert pending_rows(conn) == 190_000
    assert after_peek(conn) == 190_000


def test_only_committed_dml_advances_offset(conn):
    assert after_consume(conn, committed=True) == 0
    assert after_consume(conn, committed=False) == 190_000


def test_initial_rows_only_when_requested():
    assert initial_rows_if_requested(False) == 0
    assert initial_rows_if_requested(True) == 10_000_000


# Problem 2: standard vs append-only
def test_standard_stream_records_everything(conn):
    # 120k inserts + 30k update pairs (60k) + 10k deletes
    assert stream_rows(conn, "STANDARD") == 190_000
    assert changed_rows(conn) == 160_000


def test_append_only_sees_inserts_only(conn):
    assert stream_rows(conn, "APPEND_ONLY") == 120_000


def test_append_only_misses_updates_and_deletes(conn):
    assert changes_missed_by_append_only(conn) == 40_000


# Problem 3: MERGE from the stream
def test_update_pairs_collapse_to_net_actions(conn):
    assert net_merge_actions(conn) == 160_000


def test_rebuild_is_62_5x_the_merge(conn):
    rebuild, merge, ratio = rebuild_vs_merge(conn)
    assert (rebuild, merge) == (10_000_000, 160_000)
    assert ratio == pytest.approx(62.5)


def test_net_table_growth():
    assert table_rows_after_day() == 10_110_000


# Problem 4: tasks, DAGs, polling cost
def test_unguarded_polling_pays_for_empty_wakes():
    wakes, runs, credits, latency = polling(5)
    assert (wakes, runs) == (288, 288)
    assert credits == pytest.approx(9.6)
    assert latency == pytest.approx(2.5)
    assert empty_wakes(5) == 264


def test_stream_has_data_guard_skips_empty_wakes():
    wakes, runs, credits, latency = polling(5, guarded=True)
    assert (wakes, runs) == (288, 24)
    assert credits == pytest.approx(0.8)
    assert latency == pytest.approx(2.5)
    # Continuous trickle: guard passes every wake, no saving.
    assert polling(5, guarded=True, bursts_per_day=288)[2] == \
        pytest.approx(9.6)


def test_interval_tradeoff_and_dag():
    assert polling(15)[2] == pytest.approx(3.2)    # 96 runs
    assert polling(15)[3] == pytest.approx(7.5)
    assert polling(60)[2] == pytest.approx(0.8)    # 24 runs
    assert polling(60)[3] == pytest.approx(30.0)
    assert dag_outcome(resumed=False) == (0, 0)    # suspended
    assert dag_outcome() == (3, 2)
    assert dag_outcome(fail_at=2) == (1, 0)        # publish held


# Problem 5: stale streams / retention
def test_inside_window_still_readable():
    assert stream_status(1) == "readable"
    assert stream_status(14) == "readable"


def test_past_window_stream_is_stale():
    assert stream_status(15) == "stale"
    assert pending_after_pause(14) == (2_660_000, 2_240_000)
    assert pending_after_pause(7) == (1_330_000, 1_120_000)


def test_stale_means_full_resync():
    rows, daily, ratio = resync_cost()
    assert (rows, daily) == (10_000_000, 160_000)
    assert ratio == pytest.approx(62.5)
