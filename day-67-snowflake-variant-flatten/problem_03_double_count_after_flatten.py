"""Day 67, problem 3: summing a header after FLATTEN.

After flattening, header fields (the order total) repeat on
every item row. Sum the header total over flattened rows
and each order is counted once per item.

Modelled: average header total $50, 10,000,000 events, so
the true header sum is $500,000,000. After an inner
FLATTEN there are 27,600,000 rows, each carrying its
event's $50 header: the sum reads $1,380,000,000 - 2.76x
the truth, with the 800,000 empty orders missing entirely
and still the number is nearly triple. No error anywhere;
the dashboard just reports a great quarter.

Fixes: aggregate the header BEFORE flattening (or in a
separate CTE at event grain), sum item-level amounts after
flattening, and never mix grains in one SUM.
"""
from seed import (AVG_HEADER_TOTAL, FLATTENED_HEADER_SUM,
                  ITEM_ELEMENTS, TRUE_HEADER_SUM)


def header_sum(grain):
    """SUM(src:total) at 'event' grain vs after 'flatten'."""
    if grain == "event":
        return TRUE_HEADER_SUM
    if grain == "flatten":
        return ITEM_ELEMENTS * AVG_HEADER_TOTAL
    raise ValueError(grain)


def overstatement():
    """Flattened sum / true sum: 1,380M / 500M = 2.76x."""
    return FLATTENED_HEADER_SUM / TRUE_HEADER_SUM
