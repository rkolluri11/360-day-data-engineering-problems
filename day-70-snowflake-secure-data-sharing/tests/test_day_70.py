"""Day 70 tests: Snowflake secure data sharing - shares,
secure views, who pays compute, reader accounts, listings,
revocation and governance-stack coverage - modelled.

No Snowflake account - behaviour modelled from the
documented shape (a share grants named objects to other
accounts, read-only and live, with no copy; consumers pay
their own warehouse compute; reader accounts are created
and paid for by the provider; removing an account from a
share ends future access). Numbers hand-checked in seed.py.
"""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from problem_01_copy_vs_share import (
    copies_made, dataset_gb, duplicated_gb,
    max_staleness_hours)
from problem_02_share_grants_secure_view import (
    exposure_share, objects_exposed, objects_hidden,
    partner_hidden_rows, partner_row_share,
    partner_visible_rows)
from problem_03_who_pays_compute import (
    consumer_credits_all_partners_month,
    consumer_credits_per_partner_month,
    provider_extract_credits_month, provider_extract_usd_month,
    provider_query_credits_month)
from problem_04_reader_accounts_listings import (
    partners_paying_own_compute, provider_reader_credits_month,
    provider_reader_usd_month, reader_account_count,
    shares_to_maintain)
from problem_05_revocation_governance import (
    coverage, governed_objects, revocation_actions)
from seed import create_sharing_db


@pytest.fixture()
def conn():
    c = create_sharing_db()
    yield c
    c.close()


# Problem 1: copy vs share
def test_seed_state(conn):
    row = conn.execute(
        "SELECT partners, dataset_gb, credit_price, "
        "reader_accounts FROM sharing_state").fetchone()
    assert row == (5, 2_000, 3, 2)


def test_copies_duplicate_and_go_stale():
    assert copies_made("COPY") == 5
    assert duplicated_gb("COPY") == 10_000     # 5 x 2,000 GB
    assert max_staleness_hours("COPY") == 24


def test_share_is_live_with_zero_copies():
    assert copies_made("SHARE") == 0
    assert duplicated_gb("SHARE") == 0
    assert max_staleness_hours("SHARE") == 0
    assert dataset_gb() == 2_000               # stored once


# Problem 2: share grants + secure view
def test_share_exposes_only_granted_objects():
    assert objects_exposed() == 3
    assert objects_hidden() == 9
    assert exposure_share() == pytest.approx(0.25)


def test_secure_view_filters_partner_rows():
    assert partner_visible_rows() == 180_000
    assert partner_hidden_rows() == 820_000
    assert partner_row_share() == pytest.approx(0.18)


# Problem 3: who pays compute
def test_provider_pays_for_nightly_extracts():
    assert provider_extract_credits_month() == 1_200
    assert provider_extract_usd_month() == 3_600


def test_consumers_pay_for_their_own_queries():
    assert consumer_credits_per_partner_month() == 360
    assert consumer_credits_all_partners_month() == 1_800
    assert provider_query_credits_month() == 0


# Problem 4: reader accounts + listings
def test_reader_accounts_are_provider_paid():
    assert partners_paying_own_compute() == 3
    assert reader_account_count() == 2
    assert provider_reader_credits_month() == 200
    assert provider_reader_usd_month() == 600


def test_listing_scales_beyond_bespoke_shares():
    assert shares_to_maintain("LISTING") == 1
    assert shares_to_maintain("BESPOKE") == 20


# Problem 5: revocation + governance stack
def test_revocation_actions():
    assert revocation_actions("COPY") == 5
    assert revocation_actions("SHARE") == 1


def test_partial_patterns_partial_cover():
    assert coverage("COPY_PIPELINE") == (1, 5)
    assert coverage("SHARE_ONLY") == (3, 5)
    assert coverage("SECURE_VIEW_ONLY") == (1, 5)


def test_full_stack_covers_all():
    assert coverage("FULL_STACK") == (5, 5)
    assert governed_objects("FULL_STACK") == 4


def test_governed_object_counts():
    assert governed_objects("COPY_PIPELINE") == 1
    assert governed_objects("SHARE_ONLY") == 1
    assert governed_objects("SECURE_VIEW_ONLY") == 1


def test_consumer_monthly_cost_modelled():
    # 360 credits at the modelled $3/credit = $1,080 each.
    assert consumer_credits_per_partner_month() * 3 == 1_080


def test_extract_cost_per_partner_month():
    # 1,200 provider credits across 5 partners = 240 each.
    assert provider_extract_credits_month() // 5 == 240
