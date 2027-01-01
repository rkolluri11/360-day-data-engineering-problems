"""Day 70, problem 5: revocation, and the full stack.

Revoking a copy means chasing 5 partner copies, asking for
deletion, and trusting confirmations - downstream copies
are unknowable. Revoking a share is 1 REMOVE per partner,
or 1 DROP SHARE for all 5: future access ends at once.
Honest limit: neither recalls data already extracted
while access was live.

Modelled 5 needs: live freshness, row-level filtering,
consumer-pays compute, partner without Snowflake, instant
revocation.

- Copy pipeline (1 pipeline): only the no-Snowflake need -
  1 of 5. Stale, provider-paid extracts, copies to chase.
- Share only (1 object): live, consumer-pays, revocable -
  3 of 5. No row filtering, no reader path.
- Secure view only (1 object): row filtering - 1 of 5.
- Full stack: share + secure view + reader accounts /
  listing + revocation runbook - 5 of 5, 4 governed
  objects.
"""
from seed import PARTNERS

COVERAGE = {
    "COPY_PIPELINE": (1, 5),
    "SHARE_ONLY": (3, 5),
    "SECURE_VIEW_ONLY": (1, 5),
    "FULL_STACK": (5, 5),
}

OBJECTS = {
    "COPY_PIPELINE": 1,
    "SHARE_ONLY": 1,
    "SECURE_VIEW_ONLY": 1,
    "FULL_STACK": 4,
}


def revocation_actions(mode):
    """Actions to cut off all partners."""
    if mode == "COPY":
        return PARTNERS       # 5 copies to delete + confirm
    return 1                  # 1 DROP SHARE for all 5


def coverage(mode):
    return COVERAGE[mode]


def governed_objects(mode):
    return OBJECTS[mode]
