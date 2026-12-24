# Day 67/90 · Snowflake: Semi-structured data — VARIANT, FLATTEN and schema drift

Day 67 of the 360-day Data Engineering series (Snowflake block, Days 61–90).

LinkedIn post: (link goes here once published)

**Modelled, not measured:** there is no Snowflake account behind this folder. Behaviour is modelled in Python/SQLite from Snowflake's documented shape, stated conservatively — a `VARIANT` column holds a whole JSON document with no schema declared at load; fields are read by path extraction (`src:user_id`) plus a cast (`src:total::number`); a missing path returns NULL rather than erroring; a strict cast of a wrongly-typed value fails the whole query while a `TRY_` cast returns NULL; `FLATTEN` emits one row per array element and zero rows for an empty or missing array unless `OUTER => TRUE`; header fields repeat on every flattened row; a producer renaming a field makes the old path extract NULL silently. Table size, empty-array share, items per event, dollar figures and drift share are stated assumptions in `seed.py` — a model, not a Snowflake quote.

## The ladder

1. **VARIANT: land first, schema later** — one column holds the whole JSON event, so a producer adding a field breaks nothing at load; you extract by path and cast at query time. Two quiet traps, modelled on 10,000,000 events: a missing path returns NULL for every row and the query still succeeds; a strict cast fails the whole query when 200,000 events (2%) carry `total` as a string the cast rejects — 10,000,000 rows in, 0 out — while `TRY_CAST` succeeds and turns those 200,000 totals silently NULL. Loud and total, or quiet and partial: pick deliberately.
2. **FLATTEN fan-out — and who vanishes** — `FLATTEN` turns the items array into one row per element. Modelled: 800,000 events (8%) have an empty or missing items array, the other 9,200,000 average exactly 3 items = 27,600,000 item elements. Inner FLATTEN (the default) returns 27,600,000 rows and the 800,000 empty orders vanish — row count goes up while orders go missing. `OUTER => TRUE` returns 28,400,000 rows (27,600,000 item rows + 800,000 NULL-item rows) and nothing vanishes.
3. **Summing a header after FLATTEN** — header fields repeat on every item row, so `SUM(src:total)` after flattening counts each order once per item. Modelled at $50 average header total: true sum $500,000,000; after an inner FLATTEN, $1,380,000,000 — 2.76x the truth, even with 800,000 orders missing entirely. Aggregate headers at event grain, item amounts after flattening, never mix grains in one SUM.
4. **Schema drift fails silently** — the producer renames `user_id` to `userId` and moves `total` under `payment.total`; old paths return NULL, nothing errors. Modelled drift day: 1,500,000 events (15%) in v2 shape, revenue undercounted by $75,000,000 of $500,000,000 — a 15% drop that looks like a bad week, not a bug. Fix: `COALESCE` across known paths, and monitor the NULL rate per extracted field — 0% jumping to 15% is the alarm the schema never raises.
5. **Keep, shred, or hybrid** — modelled 5 requirements (replay raw, audit arrival, tolerate drift, typed item joins, fast BI): raw VARIANT only covers 3 of 5 with 1 table; shred-only covers 2 of 5 with 1 table (27,600,000 typed item rows, no raw receipt); hybrid — raw VARIANT bronze plus shredded silver — covers 5 of 5 with 2 tables. Land everything, shred the hot fields, keep the receipt.

## Dialect note

The SQL in the post (`src:user_id::string`, `LATERAL FLATTEN(input => src:items, outer => true)`) is Snowflake spelling, shown for shape, not executed. The row-count, dollar and null-rate arithmetic here is a Python/SQLite model of the documented behaviour, not a benchmark: real cast behaviour depends on the actual values, and storage/performance vary with document shape — hence modelled numbers, labelled as such.

## Run the tests

```bash
python -m venv .venv && source .venv/bin/activate
pip install pytest
python -m pytest day-67-snowflake-variant-flatten/tests/ -v
```
