"""Day 67, problem 4: schema drift fails silently.

The producer ships v2: user_id renamed to userId, total
moved under payment.total. The old extraction paths do not
error - a missing path is NULL - so every v2 document
extracts NULLs and aggregates quietly undercount.

Modelled drift day: 1,500,000 of 10,000,000 events (15%)
arrive in v2 shape. Revenue extracted via the old path
misses 1,500,000 x $50 = $75,000,000 of $500,000,000 -
a 15% drop with zero errors, zero failed loads, and a
dashboard that looks like a bad week instead of a bug.

Fixes: COALESCE across known paths
(COALESCE(src:total, src:payment:total)) so both shapes
extract, and monitor the NULL rate per extracted field -
a null rate jumping from ~0% to 15% is the alarm the
schema never raises.
"""
from seed import (AVG_HEADER_TOTAL, DRIFT_EVENTS, EVENTS,
                  TRUE_HEADER_SUM)


def drift_impact(drift_events=DRIFT_EVENTS):
    """(NULL extractions, revenue missing $, errors raised).

    The third number is the point: it is always 0.
    """
    return (drift_events,
            drift_events * AVG_HEADER_TOTAL,
            0)


def null_rate(drift_events=DRIFT_EVENTS, events=EVENTS):
    """Extracted-field NULL rate on the drift day: 15%."""
    return drift_events / events


def revenue_with_coalesce(drift_events=DRIFT_EVENTS):
    """COALESCE(old path, new path) recovers all of it."""
    missing = drift_events * AVG_HEADER_TOTAL
    return TRUE_HEADER_SUM - missing + missing
