# Day 60/60 · SQL capstone: one trustworthy daily revenue mart, end to end

Day 60 of the 360-day Data Engineering series (SQL block finale, Days 31–60).

LinkedIn post: (link goes here once published)

## The ladder

1. **Grain + dedupe to the latest version** — the mart grain is one row per `business_date`; the raw feed's grain is one row per `(order_id, version)`: 10 raw rows, 8 orders. Summing every completed version gives 730 (order 1 at both 90 and its corrected 100, refunded order 3 at its old completed 200). Latest version per order, completed only: 6 orders, 440.
2. **Join fan-out guard** — orders 1 and 5 were paid in split tender (8 payment rows). Joining deduped orders to payments and summing the order amount counts them twice: 660. Pre-aggregate payments to one row per order before joining and the total is 440, with 0 per-order payment mismatches.
3. **Late-arriving data / restatement window** — as of 2026-03-03 the mart totals 290 (150 + 80 + 60). Order 5 (120 of Mar 2 revenue) lands Mar 5, 3 days late, inside the 7-day window: Mar 2 restates 80 → 200, total 410. Order 8 (30, Mar 1) lands Mar 20, 19 days late, outside the window: quarantined and reported (1 order, 30), never silently dropped or silently included.
4. **Reconciliation + quality checks that fail the build** — finance's totals (150 / 200 / 60) match the mart date by date, difference 0. Payments total 440, mart 410, and the 30 gap is exactly the quarantined order. Tamper with finance by 1 and the build raises, leaving the old mart untouched.
5. **Idempotent rerun** — the build replaces the window keyed by `business_date`, so running it twice leaves the mart identical: 3 rows, 410. A naive append build doubles revenue to 820 on its second run.

## Dialect note

SQLite here; the ideas are portable, the spellings are not. `ROW_NUMBER()` dedupe, `julianday()` date arithmetic, and delete + insert in one transaction are the SQLite spellings — Postgres/Snowflake use `QUALIFY` or a lateral latest-row join, `DATEDIFF`/`DATEADD`, and `MERGE INTO ... WHEN MATCHED` (or insert-overwrite of a partition) for the same three ideas. The 7-day restatement window and the quarantine rule are policy agreed with finance, not SQL features; the SQL just enforces them identically every run. Amounts are whole dollars to keep the arithmetic checkable by hand; production money is integer cents or `DECIMAL`, never float.

## Run the tests

```bash
python -m venv .venv && source .venv/bin/activate
pip install pytest
python -m pytest day-60-sql-capstone-revenue-mart/tests/ -v
```
