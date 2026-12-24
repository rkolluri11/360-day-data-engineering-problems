"""Day 67, problem 5: keep VARIANT, shred, or hybrid?

Modelled requirement list for the events table:
replay raw payloads, audit what arrived, tolerate producer
drift, typed joins at item grain, fast BI aggregates.

- Raw VARIANT only (1 table, 10,000,000 rows): replay,
  audit and drift tolerance come free; every query re-pays
  path extraction and casting, and item-grain joins mean
  flattening on the fly. Covers 3 of 5.
- Shred only (typed columns, 27,600,000 item rows): joins
  and BI are clean, but the raw payload is gone - no replay
  after a parsing bug, no audit, and the next producer
  field needs a schema change before it can land. 2 of 5.
- Hybrid (raw VARIANT bronze + shredded silver, 2 tables):
  land everything, shred the hot fields, keep the receipt.
  Covers 5 of 5 - the usual answer, at the cost of storing
  the payload twice in two shapes.
"""

REQUIREMENTS = ("replay_raw", "audit_arrival",
                "tolerate_drift", "typed_item_joins",
                "fast_bi")

_COVERAGE = {
    "RAW_ONLY": {"replay_raw", "audit_arrival",
                 "tolerate_drift"},
    "SHRED_ONLY": {"typed_item_joins", "fast_bi"},
    "HYBRID": set(REQUIREMENTS),
}

_TABLES = {"RAW_ONLY": 1, "SHRED_ONLY": 1, "HYBRID": 2}


def coverage(approach):
    """(requirements covered, of 5) by approach."""
    return len(_COVERAGE[approach]), len(REQUIREMENTS)


def tables(approach):
    """Tables you create and babysit, by approach."""
    return _TABLES[approach]
