"""Day 67 tests: Snowflake semi-structured data - VARIANT
path extraction, FLATTEN fan-out, double-counting after
flatten, schema drift, shred vs keep - modelled.

No Snowflake account - behaviour modelled from the documented
shape (VARIANT holds the whole JSON document, missing paths
return NULL, strict casts fail the query while TRY casts
return NULL, FLATTEN emits one row per array element and
zero rows for empty arrays unless OUTER, header fields
repeat after flattening, renamed producer fields extract
NULL silently). Numbers hand-checked in seed.py.
"""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from problem_01_variant_path_extraction import cast_total, extract
from problem_02_flatten_fanout import fanout, flatten_rows
from problem_03_double_count_after_flatten import (
    header_sum, overstatement)
from problem_04_schema_drift_nulls import (
    drift_impact, null_rate, revenue_with_coalesce)
from problem_05_shred_vs_keep_hybrid import coverage, tables
from seed import create_variant_db


@pytest.fixture()
def conn():
    c = create_variant_db()
    yield c
    c.close()


# Problem 1: VARIANT path extraction
def test_seed_state(conn):
    row = conn.execute(
        "SELECT events, variant_column, empty_items_events, "
        "item_elements FROM raw_events_state").fetchone()
    assert row == (10_000_000, "src", 800_000, 27_600_000)


def test_missing_path_is_null_not_error():
    assert extract(path_exists=True) == (10_000_000, 0)
    # Missing path: query succeeds, every row NULL.
    assert extract(path_exists=False) == (10_000_000, 10_000_000)


def test_strict_cast_fails_whole_query_try_cast_nulls():
    # 200,000 string totals: strict -> 0 rows out at all.
    assert cast_total("STRICT") == (0, 0)
    # TRY -> all rows out, 200,000 totals silently NULL.
    assert cast_total("TRY") == (10_000_000, 200_000)


# Problem 2: FLATTEN fan-out
def test_inner_flatten_rows_and_vanished():
    rows, represented, vanished = flatten_rows(outer=False)
    assert rows == 27_600_000
    assert represented == 9_200_000
    assert vanished == 800_000          # 8% of orders, silently


def test_outer_flatten_keeps_every_event():
    rows, represented, vanished = flatten_rows(outer=True)
    assert rows == 28_400_000           # +800k NULL-item rows
    assert represented == 10_000_000
    assert vanished == 0


def test_fanout_ratio():
    assert fanout() == pytest.approx(2.76)


# Problem 3: double-count after flatten
def test_header_sum_at_event_grain():
    assert header_sum("event") == 500_000_000


def test_header_sum_after_flatten():
    assert header_sum("flatten") == 1_380_000_000


def test_overstatement_factor():
    assert overstatement() == pytest.approx(2.76)


# Problem 4: schema drift
def test_drift_nulls_and_missing_revenue():
    nulls, missing, errors = drift_impact()
    assert nulls == 1_500_000
    assert missing == 75_000_000
    assert errors == 0                  # the point: no alarm


def test_drift_null_rate():
    assert null_rate() == pytest.approx(0.15)


def test_coalesce_recovers_revenue():
    assert revenue_with_coalesce() == 500_000_000


# Problem 5: shred vs keep vs hybrid
def test_raw_only_coverage():
    assert coverage("RAW_ONLY") == (3, 5)
    assert tables("RAW_ONLY") == 1


def test_shred_only_coverage():
    assert coverage("SHRED_ONLY") == (2, 5)
    assert tables("SHRED_ONLY") == 1


def test_hybrid_covers_all():
    assert coverage("HYBRID") == (5, 5)
    assert tables("HYBRID") == 2
