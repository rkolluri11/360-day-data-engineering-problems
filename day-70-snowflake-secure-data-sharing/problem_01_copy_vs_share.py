"""Day 70, problem 1: copying nightly vs sharing live.

Five partners need the same 2,000 GB dataset. The copy
pattern exports it to every partner every night; a share
lets partners query the provider's live data in place,
read-only, with zero copies made.

- Copies: 5 copies, 10,000 GB duplicated, each copy up to
  24 hours stale before anyone queries it.
- Share: 0 copies, 0 GB duplicated, 0 hours stale - one
  live source of truth for all 5 partners.
"""
from seed import (COPY_DUPLICATED_GB, COPY_MAX_STALENESS_HOURS,
                  DATASET_GB, PARTNERS, SHARE_COPIES,
                  SHARE_DUPLICATED_GB, SHARE_STALENESS_HOURS)


def copies_made(mode):
    if mode == "COPY":
        return PARTNERS                    # one per partner
    return SHARE_COPIES                    # 0


def duplicated_gb(mode):
    if mode == "COPY":
        return COPY_DUPLICATED_GB          # 10,000
    return SHARE_DUPLICATED_GB             # 0


def max_staleness_hours(mode):
    if mode == "COPY":
        return COPY_MAX_STALENESS_HOURS    # 24
    return SHARE_STALENESS_HOURS           # 0, live


def dataset_gb():
    return DATASET_GB                      # 2,000, stored once
