"""Day 67, problem 1: VARIANT and path extraction.

One VARIANT column holds the whole JSON event - no schema
declared at load, so a producer adding a field breaks
nothing. You read fields back by path and cast:
src:user_id::string, src:total::number.

Two quiet traps, modelled on 10,000,000 events:

- A missing path returns NULL, not an error. Ask for a field
  that is not there and every row answers NULL; the query
  still succeeds.
- A strict cast of a wrongly-typed value fails the WHOLE
  query: 200,000 events (2%) carry total as a string the
  strict cast rejects, so 10,000,000 rows in, 0 rows out.
  TRY_CAST flips it: the query succeeds and those 200,000
  totals silently become NULL. Neither is free - one is
  loud and total, the other quiet and partial.
"""
from seed import EVENTS, STRING_TOTAL_EVENTS


def extract(path_exists, events=EVENTS):
    """(rows out, NULLs) for extracting one path from VARIANT.

    Missing path: every document answers NULL, no error.
    """
    if path_exists:
        return events, 0
    return events, events


def cast_total(mode, events=EVENTS,
               string_totals=STRING_TOTAL_EVENTS):
    """(rows out, NULL totals) for casting src:total.

    STRICT: one bad value fails the whole query - 0 rows.
    TRY: query succeeds, bad values become NULL.
    """
    if mode == "STRICT":
        return (0, 0) if string_totals else (events, 0)
    if mode == "TRY":
        return events, string_totals
    raise ValueError(mode)
