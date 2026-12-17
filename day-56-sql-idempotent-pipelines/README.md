# Day 56/60 · SQL: Idempotent SQL pipelines — MERGE and insert-overwrite

Day 56 of the 360-day Data Engineering series (SQL block, Days 31–60).

LinkedIn post: (link goes here once published)

## The ladder

1. **The rerun problem** — `src_sales` has 9 orders / $98,000 (Mar 1: 3 rows $52,000; Mar 2: 3 rows $20,000; Mar 3: 3 rows $26,000). A naive `INSERT INTO ... SELECT` run twice lands 18 rows / $196,000. Idempotent means the second run is a no-op.
2. **Insert-overwrite** — the corrected Mar 2 batch (4 rows / $24,500: Frank $5,000 → $5,500, one late $4,000 order) replaces exactly one slice: `DELETE` the date, `INSERT` the batch, one transaction. Fact goes 9 rows / $98,000 → 10 rows / $102,500; Mar 1 and Mar 3 untouched; rerun changes nothing.
3. **MERGE/upsert** — `dim_customer` 5 rows; the update batch has 6 rows but 5 distinct keys (Frank twice: Houston 2026-03-04, older Dallas 2026-03-03). Dedupe to newest per key, then upsert: 2 changed, 1 unchanged, 2 inserted → 7 rows, stable on rerun. SQLite has no `MERGE` — `INSERT ... ON CONFLICT DO UPDATE` is its spelling of the same pattern.
4. **Watermark + late data** — payments loaded as of Mar 3: daily mart $30,000 / $15,000 / $20,000 = $65,000, watermark 2026-03-03. A $3,000 payment dated Mar 2 arrives Mar 5; reloading the window (delete-then-insert per date) makes Mar 2 $18,000, total $68,000, watermark advances only after success. Reload again: still $68,000. A failed load leaves mart and watermark untouched.
5. **Proving it** — count + `SUM(amount)` + weighted checksum `SUM(order_id * amount)` identical after one run and two — (10, $102,500, 463,500) both times — and per-date source-vs-target reconciliation returns zero differing dates. The naive double-insert fails all three: 18 rows, $196,000, checksum 842,000.

## Run the tests

```bash
python -m venv .venv && source .venv/bin/activate
pip install pytest
python -m pytest day-56-sql-idempotent-pipelines/tests/ -v
```
