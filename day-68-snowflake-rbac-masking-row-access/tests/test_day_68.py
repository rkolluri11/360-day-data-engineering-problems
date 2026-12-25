"""Day 68 tests: Snowflake access control - RBAC roles,
masking policies, row access policies, the unmasked new
column, access-stack coverage - modelled.

No Snowflake account - behaviour modelled from the documented
shape (privileges granted to roles, roles to users; masking
policies rewrite column values at query time by role; row
access policies filter rows per role; policies attach per
column or via tag, so a new sensitive column is unprotected
until covered; future grants cover tables created later).
Numbers hand-checked in seed.py.
"""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from problem_01_roles_not_people import (
    grant_objects, grant_ratio, revoke_leaver)
from problem_02_masking_policy_columns import (
    exposure_pairs, exposure_reduction, raw_values_seen)
from problem_03_row_access_policy import (
    rows_visible, stored_rows, visible_share)
from problem_04_new_column_trap import (
    exposure_ratio, new_column_exposure, user_days_of_access)
from problem_05_access_stack_coverage import (
    coverage, governed_objects)
from seed import create_rbac_db


@pytest.fixture()
def conn():
    c = create_rbac_db()
    yield c
    c.close()


# Problem 1: roles, not people
def test_seed_state(conn):
    row = conn.execute(
        "SELECT customers, sensitive_columns, regions, "
        "analysts FROM customers_state").fetchone()
    assert row == (2_000_000, 3, 4, 200)


def test_grant_objects_direct_vs_role():
    assert grant_objects("DIRECT") == 8_000     # 200 x 40
    assert grant_objects("ROLE") == 240         # 40 + 200
    assert grant_ratio() == pytest.approx(33.333, rel=1e-3)


def test_revoke_leaver():
    assert revoke_leaver("DIRECT") == 40
    assert revoke_leaver("ROLE") == 1


# Problem 2: masking policies
def test_masking_exposure_pairs():
    assert exposure_pairs(masked=False) == 1_200_000_000
    assert exposure_pairs(masked=True) == 30_000_000


def test_masking_reduction():
    ratio, percent = exposure_reduction()
    assert ratio == pytest.approx(40.0)
    assert percent == pytest.approx(97.5)


def test_raw_values_by_role():
    assert raw_values_seen("ANALYST") == 0
    assert raw_values_seen("PRIVACY_OFFICER") == 6_000_000


# Problem 3: row access policies
def test_regional_analyst_visibility():
    assert rows_visible("REGIONAL_ANALYST") == (500_000, 1_500_000)
    assert rows_visible("ADMIN") == (2_000_000, 0)


def test_visible_share():
    assert visible_share() == pytest.approx(0.25)


def test_one_table_vs_full_copies():
    assert stored_rows("ONE_TABLE") == 2_000_000
    assert stored_rows("FULL_COPIES") == 8_000_000


# Problem 4: the new column trap
def test_new_column_exposure_untagged():
    assert new_column_exposure(tag_based=False) == 400_000_000


def test_new_column_exposure_tag_based():
    assert new_column_exposure(tag_based=True) == 10_000_000
    assert exposure_ratio() == pytest.approx(40.0)


def test_user_days_before_audit():
    assert user_days_of_access() == 6_000       # 200 x 30 days


# Problem 5: access-stack coverage
def test_roles_only_and_masking_only_coverage():
    assert coverage("ROLES_ONLY") == (2, 5)
    assert governed_objects("ROLES_ONLY") == 1
    assert coverage("MASKING_ONLY") == (2, 5)
    assert governed_objects("MASKING_ONLY") == 3


def test_secure_views_coverage():
    assert coverage("SECURE_VIEWS") == (3, 5)
    assert governed_objects("SECURE_VIEWS") == 4


def test_full_stack_covers_all():
    assert coverage("FULL_STACK") == (5, 5)
    assert governed_objects("FULL_STACK") == 5
