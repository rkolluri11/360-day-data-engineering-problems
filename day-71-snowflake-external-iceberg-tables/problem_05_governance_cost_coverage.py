"""Day 71, problem 5: governance + cost, and the full stack.

Honest cost first: query-in-place still burns warehouse
credits. Modelled query workload is equal either way -
2 hours/day on Medium (4 credits/hour) x 30 days = 240
credits/month ($720 at the modelled $3/credit).

- Copy-in total: nightly load 480 credits/month ($1,440)
  + queries 240 = 720 credits/month ($2,160).
- Iceberg total: queries 240 + modelled maintenance
  (compaction, snapshot expiry) 30 credits/month ($90)
  = 270 credits/month ($810). Modelled saving 450
  credits/month ($1,350) - before any real query-speed
  difference, which this model does not claim.

Modelled 5 needs: no duplicated storage, freshness within
15 minutes, rollback/time travel, multi-engine with no
lock-in, governed access (Day 68 policies layer).

- Copy-in native (1 pipeline): rollback (Day 62) +
  governed - 2 of 5. Duplicated, nightly-stale, locked in.
- External table only (1 object): query-in-place - 1 of 5.
  Refresh-stale, no snapshots, Snowflake-shaped metadata.
- Iceberg only (1 object): in-place, fresh, rollback,
  multi-engine - 4 of 5. Governance is not in the format.
- Full stack: Iceberg table + external catalog + governed
  access policies + maintenance/refresh runbook - 5 of 5,
  4 governed objects.
"""
from seed import (CREDIT_PRICE_USD, LOAD_CREDITS_MONTH,
                  MAINTENANCE_CREDITS_MONTH, QUERY_CREDITS_MONTH)

COVERAGE = {
    "COPY_IN": (2, 5),
    "EXTERNAL_ONLY": (1, 5),
    "ICEBERG_ONLY": (4, 5),
    "FULL_STACK": (5, 5),
}

OBJECTS = {
    "COPY_IN": 1,
    "EXTERNAL_ONLY": 1,
    "ICEBERG_ONLY": 1,
    "FULL_STACK": 4,
}


def monthly_credits(mode):
    if mode == "COPY_IN":
        return LOAD_CREDITS_MONTH + QUERY_CREDITS_MONTH  # 720
    return QUERY_CREDITS_MONTH + MAINTENANCE_CREDITS_MONTH  # 270


def monthly_usd(mode):
    return monthly_credits(mode) * CREDIT_PRICE_USD


def monthly_saving_credits():
    return monthly_credits("COPY_IN") - monthly_credits("ICEBERG")


def coverage(mode):
    return COVERAGE[mode]


def governed_objects(mode):
    return OBJECTS[mode]
