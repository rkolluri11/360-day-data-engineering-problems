"""Day 70, problem 3: who pays the compute?

Copy pattern: the provider runs a nightly extract per
partner - 1 hour on Large (8 credits/hour) x 5 partners x
30 nights = 1,200 provider credits/month ($3,600 modelled
at $3/credit), before any partner queries anything.

Share pattern: the provider pays storage once. Each
consumer queries on its own warehouse - modelled 3
hours/day on Medium (4 credits/hour) x 30 days = 360
credits/month per partner, paid by that consumer.
Provider compute for partner queries: 0 credits.
"""
from seed import (CONSUMER_CREDITS_PER_PARTNER,
                  CREDIT_PRICE_USD, EXTRACT_CREDITS_MONTH,
                  PARTNERS)


def provider_extract_credits_month():
    return EXTRACT_CREDITS_MONTH           # 1,200


def provider_extract_usd_month():
    return EXTRACT_CREDITS_MONTH * CREDIT_PRICE_USD  # $3,600


def consumer_credits_per_partner_month():
    return CONSUMER_CREDITS_PER_PARTNER    # 360, consumer-paid


def consumer_credits_all_partners_month():
    return CONSUMER_CREDITS_PER_PARTNER * PARTNERS  # 1,800


def provider_query_credits_month():
    """Partner queries run on consumer warehouses."""
    return 0
