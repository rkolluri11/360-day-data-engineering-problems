"""Day 70, problem 4: partners without Snowflake, and
sharing beyond five known partners.

- 3 of 5 partners have their own Snowflake account: they
  query the share on their own warehouse and pay their own
  compute (problem 3).
- 2 partners have no account: the provider creates reader
  (managed) accounts for them and pays that compute -
  modelled 100 credits/month each, 200 credits/month
  total ($600 modelled). Reader accounts are the
  exception to "consumer pays".
- Listings package a share for discovery: modelled 20
  interested consumers served by 1 listing to maintain,
  instead of 20 bespoke shares built one by one.
"""
from seed import (CREDIT_PRICE_USD, LISTING_CONSUMERS,
                  PARTNERS_OWN_ACCOUNT, READER_ACCOUNTS,
                  READER_CREDITS_EACH_MONTH)


def partners_paying_own_compute():
    return PARTNERS_OWN_ACCOUNT            # 3 of 5


def reader_account_count():
    return READER_ACCOUNTS                 # 2 of 5


def provider_reader_credits_month():
    return READER_ACCOUNTS * READER_CREDITS_EACH_MONTH  # 200


def provider_reader_usd_month():
    return provider_reader_credits_month() * CREDIT_PRICE_USD


def shares_to_maintain(mode):
    """Modelled 20 consumers: listing vs bespoke shares."""
    if mode == "LISTING":
        return 1
    return LISTING_CONSUMERS               # 20
