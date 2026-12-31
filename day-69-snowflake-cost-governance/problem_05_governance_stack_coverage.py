"""Day 69, problem 5: the full stack, or partial cover.

Modelled 5 needs: cap the month, warn before the cap,
attribute spend to a team, kill a runaway query, isolate
one team's blast radius.

- Monitor only (1 object): caps and warns - 2 of 5. No
  attribution, no runaway kill, shared blast radius.
- Tags only (1 setting): attribution - 1 of 5. You can see
  the bill perfectly while it burns.
- Timeout only (1 setting): kills runaways - 1 of 5.
- Full stack: monitor with notify + suspend triggers,
  query tags, statement timeout, warehouse per team -
  5 of 5, with 4 governed objects (monitor, tag standard,
  timeout parameter, per-team warehouses counted as one
  layout decision).
"""

COVERAGE = {
    "MONITOR_ONLY": (2, 5),
    "TAGS_ONLY": (1, 5),
    "TIMEOUT_ONLY": (1, 5),
    "FULL_STACK": (5, 5),
}

OBJECTS = {
    "MONITOR_ONLY": 1,
    "TAGS_ONLY": 1,
    "TIMEOUT_ONLY": 1,
    "FULL_STACK": 4,
}


def coverage(mode):
    return COVERAGE[mode]


def governed_objects(mode):
    return OBJECTS[mode]
