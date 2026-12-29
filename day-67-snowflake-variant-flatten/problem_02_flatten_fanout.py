"""Day 67, problem 2: FLATTEN fan-out - and who vanishes.

FLATTEN turns the items array inside each event into one row
per element. Modelled: 10,000,000 events, 800,000 (8%) with
an empty or missing items array, the other 9,200,000
averaging exactly 3 items = 27,600,000 item elements.

- Inner FLATTEN (the default): 27,600,000 rows out - and the
  800,000 empty-array events produce zero rows each, so 8%
  of orders vanish from the result with no error and no
  warning. Row count goes UP while orders go missing.
- OUTER => TRUE: 28,400,000 rows - the 27,600,000 item rows
  plus one NULL-item row per empty event. Nothing vanishes;
  downstream code must handle the NULLs it asked for.
"""
from seed import (EMPTY_ITEMS_EVENTS, EVENTS, ITEM_ELEMENTS)


def flatten_rows(outer=False):
    """(rows out, events represented, events vanished)."""
    if outer:
        return (ITEM_ELEMENTS + EMPTY_ITEMS_EVENTS,
                EVENTS, 0)
    return (ITEM_ELEMENTS,
            EVENTS - EMPTY_ITEMS_EVENTS,
            EMPTY_ITEMS_EVENTS)


def fanout():
    """Item rows per event overall: 27.6M / 10M = 2.76."""
    return ITEM_ELEMENTS / EVENTS
