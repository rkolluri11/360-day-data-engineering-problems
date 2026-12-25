"""Day 68, problem 4: the new column nobody masked.

Masking policies attach per column. Add a sensitive column
and it arrives with NO policy - readable raw by every role
that can read the table - until someone remembers. Nothing
errors; access is working exactly as granted.

Modelled: tax_id added to the 2,000,000-row customers table,
found at an audit 30 days later.

- Exposure: 200 analysts x 2,000,000 values = 400,000,000
  user-value pairs, across 6,000 user-days of raw access.
- With tag-based masking (policy follows the sensitivity
  tag, so new tagged columns are covered on arrival): only
  the 5 privacy officers, 10,000,000 pairs, from day one.

Same family of trap inside the policy expression: check
IS_ROLE_IN_SESSION, not just CURRENT_ROLE(), so access held
through a secondary role is not missed.
"""
from seed import (ANALYSTS, DAYS_TO_AUDIT, NEW_COLUMN_PAIRS,
                  NEW_COLUMN_USER_DAYS, NEW_COLUMN_VALUES,
                  PRIVACY_OFFICERS, TAGGED_PAIRS)


def new_column_exposure(tag_based, analysts=ANALYSTS,
                        officers=PRIVACY_OFFICERS,
                        values=NEW_COLUMN_VALUES):
    """User-value pairs able to read the new column raw."""
    viewers = officers if tag_based else analysts
    return viewers * values


def user_days_of_access(days=DAYS_TO_AUDIT, analysts=ANALYSTS):
    """Analyst-days with raw access before the audit finds it."""
    return analysts * days


def exposure_ratio():
    """Untagged vs tag-based exposure for the new column."""
    return NEW_COLUMN_PAIRS / TAGGED_PAIRS
