"""Day 68, problem 2: masking policies hide columns.

A masking policy attached to a column rewrites the value at
query time by role: raw for the authorised role, '***' for
everyone else. Same table, same query, different sight.

Modelled: 2,000,000 customers x 3 sensitive columns (email,
phone, tax_id) = 6,000,000 sensitive values. Count exposure
as user-value pairs who can read a raw value:

- No masking: 200 analysts x 6,000,000 = 1,200,000,000 pairs.
- Masked, 5 privacy officers exempt: 30,000,000 pairs.
  40x fewer - a 97.5% reduction - and analysts still query
  the table; they just see placeholders where raw values were.
"""
from seed import (ANALYSTS, MASKED_PAIRS, PRIVACY_OFFICERS,
                  SENSITIVE_VALUES, UNMASKED_PAIRS)


def exposure_pairs(masked, analysts=ANALYSTS,
                   officers=PRIVACY_OFFICERS,
                   values=SENSITIVE_VALUES):
    """User-value pairs able to read a raw sensitive value."""
    viewers = officers if masked else analysts
    return viewers * values


def exposure_reduction():
    """(times fewer pairs, percent reduction) from masking."""
    ratio = UNMASKED_PAIRS / MASKED_PAIRS
    percent = 100 * (1 - MASKED_PAIRS / UNMASKED_PAIRS)
    return ratio, percent


def raw_values_seen(role):
    """Raw sensitive values visible to one person, by role."""
    if role == "PRIVACY_OFFICER":
        return SENSITIVE_VALUES
    if role == "ANALYST":
        return 0            # placeholders, not raw values
    raise ValueError(role)
