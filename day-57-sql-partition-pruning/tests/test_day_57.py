"""Day 57 tests: partition pruning and clustering.

Same company database as Days 35-56, plus fact_events: 12 months
x 1,000 rows = 12,000 rows / $6,579,600, every month the same
shape ($548,300; regions 250 each; customers 10 rows each). All
expected numbers and plan strings were verified against SQLite
3.45.1 in a prototype first: March full scan SCAN 12,000 examined
for 1,000 returned; partition/index 1,000 examined, 91.7%
skipped; region-clustered East SEARCH 250 examined, 97.9% of the
year skipped, wrong-cluster SCAN; killers strftime/OR/LIKE
'%ast' all SCAN, wrong-format 202503 SEARCHes to 0 rows;
fingerprints identical on every path, zero differing months.
Costs are rows-examined proxies and plan strings, never timings.
"""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from problem_01_full_scan import (
    march_plan,
    march_totals,
    scan_waste,
    table_totals,
)
from problem_02_partition_pruning import (
    build_partitions,
    march_plan_with_index,
    march_via_partition,
    partition_sizes,
    q1_via_partitions,
)
from problem_03_clustering import (
    build_clustered_march,
    build_wrong_clustered_march,
    customer_plan,
    east_plan,
    east_totals,
)
from problem_04_pruning_killers import (
    bare_column,
    function_on_column,
    leading_wildcard,
    or_across_columns,
    wrong_format,
)
from problem_05_proving_pruning import (
    differing_months,
    east_fingerprint_clustered,
    march_fingerprint_full_scan,
    march_fingerprint_indexed,
    march_fingerprint_partition,
    rows_examined_ladder,
)
from seed import create_company_db


@pytest.fixture()
def conn():
    c = create_company_db()
    yield c
    c.close()


def test_table_shape(conn):
    assert table_totals(conn) == (12000, 6579600)
    assert march_totals(conn) == (1000, 548300)


def test_full_scan_plan_and_waste(conn):
    assert march_plan(conn) == ["SCAN fact_events"]
    assert scan_waste(conn) == (12000, 1000, 11000)


def test_partitions_split_the_year(conn):
    build_partitions(conn)
    assert partition_sizes(conn) == [1000] * 12


def test_march_via_partition_same_answer(conn):
    build_partitions(conn)
    assert march_via_partition(conn) == (1000, 548300)
    assert march_via_partition(conn) == march_totals(conn)


def test_q1_range_prunes_to_three_partitions(conn):
    build_partitions(conn)
    assert q1_via_partitions(conn) == (3000, 1644900)


def test_index_flips_scan_to_search(conn):
    plan = march_plan_with_index(conn)
    assert plan == ["SEARCH fact_events USING INDEX idx_fact_month (event_month=?)"]


def test_clustered_east_searches(conn):
    build_clustered_march(conn)
    assert east_totals(conn, "march_clustered") == (250, 136250)
    assert east_plan(conn, "march_clustered") == [
        "SEARCH march_clustered USING PRIMARY KEY (region=?)"
    ]


def test_wrong_cluster_scans_for_region(conn):
    build_wrong_clustered_march(conn)
    assert east_totals(conn, "march_wrong_cluster") == (250, 136250)
    assert east_plan(conn, "march_wrong_cluster") == ["SCAN march_wrong_cluster"]


def test_wrong_cluster_still_serves_its_own_column(conn):
    build_wrong_clustered_march(conn)
    assert customer_plan(conn) == [
        "SEARCH march_wrong_cluster USING PRIMARY KEY (customer_id=?)"
    ]


def test_bare_column_searches(conn):
    plan, count = bare_column(conn)
    assert count == 1000
    assert any(p.startswith("SEARCH") for p in plan)


def test_function_on_column_kills_pruning(conn):
    plan, count = function_on_column(conn)
    assert count == 1000  # same answer
    assert plan == ["SCAN fact_events"]  # 12x the rows examined


def test_or_and_leading_wildcard_scan(conn):
    plan, count = or_across_columns(conn)
    assert (plan, count) == (["SCAN fact_events"], 3750)
    plan, count = leading_wildcard(conn)
    assert (plan, count) == (["SCAN fact_events"], 3000)


def test_wrong_format_prunes_to_nothing(conn):
    plan, count = wrong_format(conn)
    assert count == 0  # silent wrong answer, no error
    assert any(p.startswith("SEARCH") for p in plan)


def test_fingerprints_identical_on_every_path(conn):
    expected = (1000, 548300, 1372416000)
    assert march_fingerprint_full_scan(conn) == expected
    assert march_fingerprint_partition(conn) == expected
    assert march_fingerprint_indexed(conn) == expected
    assert east_fingerprint_clustered(conn) == (250, 136250)


def test_reconciliation_and_rows_examined_ladder(conn):
    assert differing_months(conn) == 0
    assert rows_examined_ladder(conn) == (12000, 1000, 250)
