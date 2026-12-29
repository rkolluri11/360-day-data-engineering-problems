"""Shared seed for Day 67: Snowflake semi-structured data -
VARIANT, path extraction, FLATTEN and schema drift - modelled.

Honesty first: there is no Snowflake account behind this folder.
Behaviour is MODELLED in Python/SQLite from Snowflake's
documented shape, stated conservatively:

- A VARIANT column holds a whole JSON document (object, array,
  or scalar) in one column, so raw events land with no schema
  declared up front. Fields are read back with path extraction
  (src:user_id) and a cast (src:total::number). A path that
  does not exist in a document returns NULL - it does not
  error. A strict cast of a wrongly-typed value errors and
  fails the whole query; a TRY_ cast returns NULL instead.
- FLATTEN turns an array inside a document into one row per
  element (LATERAL FLATTEN). An empty or missing array
  produces ZERO rows by default, so those events vanish from
  the result silently; OUTER => TRUE keeps one row with a
  NULL element instead. After flattening, header-level fields
  repeat on every item row, so summing a header total after
  the flatten counts it once per item.
- Schema drift is silent for the same reason missing paths
  are: if the producer renames a field (user_id -> userId),
  the old path simply returns NULL for every new document.
  Nothing errors; aggregates quietly undercount until someone
  notices the null rate.
- The usual landing shape is hybrid: keep the raw VARIANT
  (replay, audit, drift tolerance) and shred the hot fields
  into typed columns / a flattened item table for joins and
  BI. Raw-only and shred-only each miss requirements the
  hybrid covers.

Stated assumptions, small enough to check by hand:

- The table: 10,000,000 raw order events in one VARIANT
  column. 800,000 (8%) have an empty or missing items array;
  the other 9,200,000 average exactly 3 items, so there are
  27,600,000 item elements in total (2.76 per event overall).
- Average header total $50 per event: true header sum over
  all events is $500,000,000. Summed after an inner FLATTEN
  (each non-empty event repeated once per item, empty events
  gone) it reads 9,200,000 x 3 x $50 = $1,380,000,000.
- Cast trap: 200,000 events (2%) carry total as a string
  that a strict ::number cast rejects in this model.
- Drift day: 1,500,000 events (15%) arrive in a v2 shape
  where user_id was renamed to userId and total moved under
  payment.total; the old paths return NULL for all of them,
  undercounting revenue by 15% ($75,000,000 of $500,000,000)
  with zero errors.
"""
import sqlite3

EVENTS = 10_000_000
EMPTY_ITEMS_EVENTS = 800_000            # 8%: empty/missing items
NONEMPTY_EVENTS = EVENTS - EMPTY_ITEMS_EVENTS   # 9,200,000
ITEMS_PER_NONEMPTY = 3                  # modelled average, exact
ITEM_ELEMENTS = NONEMPTY_EVENTS * ITEMS_PER_NONEMPTY  # 27,600,000

AVG_HEADER_TOTAL = 50                   # dollars per event
TRUE_HEADER_SUM = EVENTS * AVG_HEADER_TOTAL           # $500,000,000
FLATTENED_HEADER_SUM = ITEM_ELEMENTS * AVG_HEADER_TOTAL  # $1,380,000,000

STRING_TOTAL_EVENTS = 200_000           # 2%: strict cast rejects
DRIFT_EVENTS = 1_500_000                # 15%: v2 shape, old path NULL
DRIFT_REVENUE_MISSING = DRIFT_EVENTS * AVG_HEADER_TOTAL  # $75,000,000


def create_variant_db() -> sqlite3.Connection:
    conn = sqlite3.connect(":memory:")
    conn.execute(
        "CREATE TABLE raw_events_state ("
        "events INTEGER, variant_column TEXT, "
        "empty_items_events INTEGER, item_elements INTEGER)")
    conn.execute(
        "INSERT INTO raw_events_state VALUES (?, 'src', ?, ?)",
        (EVENTS, EMPTY_ITEMS_EVENTS, ITEM_ELEMENTS))
    conn.commit()
    return conn
