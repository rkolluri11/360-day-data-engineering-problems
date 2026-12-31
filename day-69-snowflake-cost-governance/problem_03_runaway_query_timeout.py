"""Day 69, problem 3: the runaway query and the timeout.

An accidental cross join on an X-Large warehouse
(16 credits/hour), Friday 6 PM to Monday 6 AM: 60 hours,
960 credits, $2,880 modelled - 32% of the 3,000-credit
monthly quota in a single query nobody was watching.

STATEMENT_TIMEOUT_IN_SECONDS = 3600 cancels it after one
hour: 16 credits. Saving 944 credits, 98.3% of the damage.
The warehouse bills until the statement stops; the timeout
is what stops it.
"""
from seed import (CREDIT_PRICE_USD, MONTHLY_QUOTA,
                  RUNAWAY_CREDITS, TIMEOUT_CREDITS)


def runaway_credits(timeout=False):
    return TIMEOUT_CREDITS if timeout else RUNAWAY_CREDITS


def runaway_usd(timeout=False):
    return runaway_credits(timeout) * CREDIT_PRICE_USD


def share_of_quota(timeout=False):
    return runaway_credits(timeout) / MONTHLY_QUOTA


def credits_saved_by_timeout():
    return RUNAWAY_CREDITS - TIMEOUT_CREDITS    # 944


def saving_percent():
    return credits_saved_by_timeout() / RUNAWAY_CREDITS * 100
