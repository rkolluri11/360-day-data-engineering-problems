"""Day 63 tests: micro-partitions, clustering, pruning, modelled.

No Snowflake account - behaviour modelled from the documented
shape (automatic micro-partitions ~50-500 MB uncompressed,
columnar, per-column min/max metadata, pruning by metadata,
natural clustering from load order, clustering keys with
credit-consuming automatic reclustering, depth/overlap).
Numbers hand-checked in seed.py.
"""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from problem_01_micro_partitions_pruning import (
    pruning_report, rows_returned, table_totals)
from problem_02_predicate_shape import (
    date_scan_percent, refunded_rows, scanned_for_date_and_status,
    scanned_for_status)
from problem_03_natural_vs_clustering_key import layout_report
from problem_04_reclustering_cost import (
    break_even_queries, net_credits_per_day, saving_per_query)
from problem_05_when_not_to_cluster import all_verdicts, scenario_report
from seed import create_micro_partition_db


@pytest.fixture()
def conn():
    c = create_micro_partition_db()
    yield c
    c.close()


# Problem 1: automatic micro-partitions and pruning
def test_modelled_table_totals(conn):
    assert table_totals() == (1_000, 100.0, 500_000_000)
    assert rows_returned(30) == 15_000_000


def test_natural_load_order_prunes_97_percent(conn):
    scanned, pruned, pct, gb = pruning_report(conn, "natural", 970, 999)
    assert (scanned, pruned) == (30, 970)
    assert pct == pytest.approx(3.0)
    assert gb == pytest.approx(3.0)


def test_shuffled_load_order_scans_everything(conn):
    scanned, pruned, pct, gb = pruning_report(conn, "shuffled", 970, 999)
    assert (scanned, pruned) == (1_000, 0)
    assert pct == pytest.approx(100.0)
    assert gb == pytest.approx(100.0)


# Problem 2: predicate shape decides pruning
def test_wider_date_range_scans_proportionally_more(conn):
    scanned, pruned, pct, gb = pruning_report(conn, "natural", 635, 999)
    assert (scanned, pruned) == (365, 635)
    assert pct == pytest.approx(36.5)
    assert date_scan_percent(conn, "natural", 970, 999) == pytest.approx(3.0)


def test_low_cardinality_status_prunes_nothing(conn):
    assert scanned_for_status(conn, "natural", "REFUNDED") == 1_000
    assert refunded_rows() == 10_000_000  # 2% of rows, 100% scanned
    assert scanned_for_date_and_status(
        conn, "natural", 970, 999, "REFUNDED") == 30


def test_cluster_by_status_trades_date_pruning_away(conn):
    assert scanned_for_status(
        conn, "clustered_by_status", "REFUNDED") == 250
    scanned, _, pct, _ = pruning_report(
        conn, "clustered_by_status", 970, 999)
    assert scanned == 1_000
    assert pct == pytest.approx(100.0)


# Problem 3: natural clustering vs clustering key, depth/overlap
def test_natural_depth_is_one(conn):
    depth, span, scanned = layout_report(conn, "natural")
    assert depth == pytest.approx(1.0)
    assert span == pytest.approx(1.0)
    assert scanned == 30


def test_shuffled_depth_is_the_whole_table(conn):
    depth, span, scanned = layout_report(conn, "shuffled")
    assert depth == pytest.approx(1_000.0)
    assert span == pytest.approx(1_000.0)
    assert scanned == 1_000


def test_clustered_depth_near_natural_not_perfect(conn):
    depth, span, scanned = layout_report(conn, "clustered")
    assert depth == pytest.approx(2.997, abs=0.001)
    assert span == pytest.approx(3.0)
    assert scanned == 32


# Problem 4: reclustering cost and payback
def test_saving_per_query(conn):
    saved, seconds, credits = saving_per_query(1_000, 32)
    assert saved == 968
    assert seconds == pytest.approx(580.8)
    assert credits == pytest.approx(1.291, abs=0.001)


def test_break_even_is_twenty_queries(conn):
    assert break_even_queries(1_000, 32) == 20


def test_maintenance_vs_query_frequency(conn):
    assert net_credits_per_day(1_000, 32, 1) == pytest.approx(0.791, abs=0.001)
    assert net_credits_per_day(
        1_000, 32, 1 / 7) == pytest.approx(-0.316, abs=0.001)


# Problem 5: when not to cluster
def test_big_shuffled_daily_is_the_cluster_case(conn):
    saved, maintenance, net, verdict = scenario_report(
        conn, "big_shuffled_daily")
    assert saved == pytest.approx(38.72)
    assert maintenance == pytest.approx(15.0)
    assert net == pytest.approx(23.72)
    assert verdict == "cluster"


def test_natural_small_and_low_cardinality_do_not_cluster(conn):
    assert scenario_report(conn, "already_natural")[2] == pytest.approx(-15.0)
    assert scenario_report(conn, "small_table")[2] == pytest.approx(-1.64)
    assert scenario_report(
        conn, "low_cardinality_key")[2] == pytest.approx(-15.0)


def test_write_heavy_churn_outruns_the_saving(conn):
    saved, maintenance, net, verdict = scenario_report(conn, "write_heavy")
    assert saved == pytest.approx(38.72)
    assert maintenance == pytest.approx(60.0)
    assert net == pytest.approx(-21.28)
    assert verdict == "do_not_cluster"
    verdicts = all_verdicts(conn)
    assert [v[3] for v in verdicts.values()].count("cluster") == 1
