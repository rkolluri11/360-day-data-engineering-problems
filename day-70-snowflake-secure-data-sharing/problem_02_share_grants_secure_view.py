"""Day 70, problem 2: a share grants objects, not the
whole database - and a secure view filters the rows.

A share carries explicit grants: USAGE on the database and
schema, SELECT on named tables/views. Everything not
granted is invisible to the consumer.

- Modelled database: 12 tables, share grants 3 objects
  (25% exposed), 9 stay invisible.
- The shared object is a secure view over 1,000,000 rows;
  one partner's slice is 180,000 rows (18%). The other
  820,000 rows are never visible to that partner.
"""
from seed import (PARTNER_ROWS, SHARED_OBJECTS, TABLES_IN_DB,
                  TOTAL_ROWS)


def objects_exposed():
    return SHARED_OBJECTS                  # 3 of 12


def objects_hidden():
    return TABLES_IN_DB - SHARED_OBJECTS   # 9


def exposure_share():
    return SHARED_OBJECTS / TABLES_IN_DB   # 0.25


def partner_visible_rows():
    return PARTNER_ROWS                    # 180,000


def partner_hidden_rows():
    return TOTAL_ROWS - PARTNER_ROWS       # 820,000


def partner_row_share():
    return PARTNER_ROWS / TOTAL_ROWS       # 0.18
