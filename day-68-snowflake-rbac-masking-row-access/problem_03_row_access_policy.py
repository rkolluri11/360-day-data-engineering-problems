"""Day 68, problem 3: row access policies hide rows.

A row access policy returns a boolean per row; rows that fail
it are not returned at all. Attach one keyed on region and a
single customers table serves every regional team.

Modelled: 2,000,000 customers, 4 regions of 500,000 each.

- A regional analyst sees 500,000 rows (25%); 1,500,000 rows
  (75%) never return - no filter to remember, no view to
  route through, the table itself enforces it.
- The copy anti-pattern - a full table copy per region team,
  filtered later - stores 8,000,000 rows where one governed
  table stores 2,000,000, and every copy is another place
  access can drift.
"""
from seed import (CUSTOMERS, FULL_COPIES_ROWS, HIDDEN_ROWS,
                  ROWS_PER_REGION)


def rows_visible(role, customers=CUSTOMERS,
                 per_region=ROWS_PER_REGION):
    """(rows returned, rows hidden) for one querying role."""
    if role == "REGIONAL_ANALYST":
        return per_region, customers - per_region
    if role == "ADMIN":
        return customers, 0
    raise ValueError(role)


def visible_share():
    """Share of the table a regional analyst can see."""
    return ROWS_PER_REGION / CUSTOMERS


def stored_rows(mode, customers=CUSTOMERS):
    """Rows stored: one governed table vs a copy per team."""
    if mode == "ONE_TABLE":
        return customers
    if mode == "FULL_COPIES":
        return FULL_COPIES_ROWS
    raise ValueError(mode)
