"""Day 71 tests: Snowflake external tables and Apache
Iceberg tables - copy-in vs query-in-place, pruning and
refresh, snapshots/rollback, multi-engine catalog,
governance/cost coverage - modelled.

No Snowflake account - behaviour modelled from the
documented shape (external table = metadata over files in
your storage, refreshed separately; Iceberg = data +
snapshot metadata in your storage, catalog holds the
current pointer; queries still burn warehouse credits).
Numbers hand-checked in seed.py.
"""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from problem_01_copy_in_vs_query_in_place import (
    duplicated_gb as duplicated_gb_1, max_staleness_hours,
    total_stored_gb)
from problem_02_external_table_pruning_refresh import (
    files_read, files_skipped, pruned_share,
    unpruned_multiple, worst_staleness_hours)
from problem_03_iceberg_snapshots_rollback import (
    deleted_share, metadata_share_of_data, rollback_actions,
    rows_after_bad_delete, rows_restored_by_rollback,
    snapshots_retained)
from problem_04_multi_engine_catalog import (
    duplicated_gb as duplicated_gb_4, gb_to_move_on_exit,
    pipelines_to_run, sources_of_truth)
from problem_05_governance_cost_coverage import (
    coverage, governed_objects, monthly_credits, monthly_usd,
    monthly_saving_credits)
from seed import create_lakehouse_db


@pytest.fixture()
def conn():
    c = create_lakehouse_db()
    yield c
    c.close()


# Problem 1: copy-in vs query-in-place
def test_seed_state(conn):
    row = conn.execute(
        "SELECT dataset_gb, total_files, credit_price, "
        "engines FROM lakehouse_state").fetchone()
    assert row == (4_800, 14_600, 3, 3)


def test_copy_in_duplicates_and_goes_stale():
    assert duplicated_gb_1("COPY_IN") == 4_800
    assert total_stored_gb("COPY_IN") == 9_600
    assert max_staleness_hours("COPY_IN") == 24


def test_query_in_place_stores_once_and_stays_fresh():
    assert duplicated_gb_1("IN_PLACE") == 0
    assert total_stored_gb("IN_PLACE") == 4_800
    assert max_staleness_hours("IN_PLACE") == pytest.approx(0.25)


# Problem 2: external-table pruning + refresh trap
def test_partition_pruning_reads_one_percent():
    assert files_read(pruned=True) == 140
    assert files_skipped() == 14_460
    assert pruned_share() == pytest.approx(140 / 14_600)


def test_unpruned_scan_reads_104x_the_files():
    assert files_read(pruned=False) == 14_600
    assert unpruned_multiple() == pytest.approx(104.29, abs=0.01)


def test_refresh_trap_staleness():
    assert worst_staleness_hours() == 6
    assert worst_staleness_hours(refresh_stopped=True) == 72


# Problem 3: Iceberg snapshots + rollback
def test_bad_delete_removes_two_percent():
    assert deleted_share() == pytest.approx(0.02)
    assert rows_after_bad_delete() == 176_400_000


def test_rollback_is_one_pointer_move():
    assert rollback_actions() == 1
    assert rows_restored_by_rollback() == 3_600_000


def test_snapshot_retention_metadata_is_tiny():
    assert snapshots_retained() == 120
    assert metadata_share_of_data() == pytest.approx(0.00025)


# Problem 4: multi-engine + catalog
def test_per_engine_copies_triple_the_duplication():
    assert duplicated_gb_4("PER_ENGINE_COPIES") == 14_400
    assert pipelines_to_run("PER_ENGINE_COPIES") == 3
    assert sources_of_truth("PER_ENGINE_COPIES") == 3


def test_one_catalog_one_truth_no_lock_in():
    assert duplicated_gb_4("ICEBERG") == 0
    assert pipelines_to_run("ICEBERG") == 1
    assert sources_of_truth("ICEBERG") == 1
    assert gb_to_move_on_exit("NATIVE") == 4_800
    assert gb_to_move_on_exit("ICEBERG") == 0


# Problem 5: governance + cost coverage
def test_monthly_cost_copy_in_vs_iceberg():
    assert monthly_credits("COPY_IN") == 720
    assert monthly_usd("COPY_IN") == 2_160
    assert monthly_credits("ICEBERG") == 270
    assert monthly_usd("ICEBERG") == 810


def test_modelled_monthly_saving():
    assert monthly_saving_credits() == 450
    assert monthly_saving_credits() * 3 == 1_350


def test_partial_patterns_partial_cover():
    assert coverage("COPY_IN") == (2, 5)
    assert coverage("EXTERNAL_ONLY") == (1, 5)
    assert coverage("ICEBERG_ONLY") == (4, 5)


def test_full_stack_covers_all():
    assert coverage("FULL_STACK") == (5, 5)
    assert governed_objects("FULL_STACK") == 4
    assert governed_objects("COPY_IN") == 1
    assert governed_objects("EXTERNAL_ONLY") == 1
    assert governed_objects("ICEBERG_ONLY") == 1
