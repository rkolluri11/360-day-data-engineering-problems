"""Day 69, problem 1: a resource monitor is the budget
with teeth.

A monitor watches credits against a quota. Notify triggers
warn; only a suspend trigger stops spend. Modelled: quota
3,000 credits/month, burn 140/day.

- Uncapped month: 140 x 30 = 4,200 credits, 1,200 over
  quota (40% over, $3,600 modelled at $3/credit).
- Quota exhausted on day 3000/140 = 21.4 - with no
  monitor, nobody knows until the invoice.
- 75% notify at 2,250 credits fires day 16.1, while there
  is still time to act; 100% suspend caps at 3,000.
"""
from seed import (CREDIT_PRICE_USD, DAILY_BURN, MONTHLY_QUOTA,
                  NOTIFY_AT, OVERRUN, PROJECTED_MONTH)


def projected_month(daily_burn=DAILY_BURN, days=30):
    return daily_burn * days


def overrun_credits():
    return PROJECTED_MONTH - MONTHLY_QUOTA      # 1,200


def overrun_usd():
    return OVERRUN * CREDIT_PRICE_USD           # $3,600


def day_quota_exhausted():
    return MONTHLY_QUOTA / DAILY_BURN           # ~21.4


def day_notify_fires():
    return NOTIFY_AT / DAILY_BURN               # ~16.1


def capped_month(suspend_trigger=True):
    """Month-end credits with or without a suspend trigger."""
    if suspend_trigger:
        return min(PROJECTED_MONTH, MONTHLY_QUOTA)
    return PROJECTED_MONTH
