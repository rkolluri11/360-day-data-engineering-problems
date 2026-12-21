# Day 62/90 · Snowflake: Time Travel, Fail-safe, UNDROP and zero-copy cloning — recovering from the DELETE/DROP you regret

Day 62 of the 360-day Data Engineering series (Snowflake block, Days 61–90).

LinkedIn post: (link goes here once published)

**Modelled, not measured:** there is no Snowflake account behind this folder. Behaviour is modelled in Python/SQLite from Snowflake's documented shape, stated conservatively — Time Travel retention 0–90 days depending on edition and table type (standard edition: permanent tables up to 1 day; transient/temporary tables 0–1 day; longer settings need a higher edition), Fail-safe a further 7 days after Time Travel for permanent tables only and not user-accessible directly (recovery goes through Snowflake support), UNDROP within the retention window, and zero-copy clones sharing micro-partitions until modified. Incident numbers, churn and partition size are stated assumptions in `seed.py`, small enough to check by hand.

## The ladder

1. **Time Travel as-of query** — orders holds 2,400,000 rows; a bad DELETE Fri 17:42 removes 184,000 (7.67%), leaving 2,216,000. Querying as of 17:37 still sees all 2,400,000, so the missing rows can be identified and restored.
2. **Retention is a clock** — discovered Mon 09:00, the DELETE is 63.3 hours old. A 1-day retention expired Sat 17:42, 39.3 hours before discovery; a 7-day retention still has 104.7 hours left. Retention storage, modelled: 480 GB table at 2% daily churn keeps 9.6 GB/day of old versions — 67.2 GB at 7 days, 288 GB at 30, 864 GB at 90.
3. **UNDROP** — customers (850,000 rows) dropped with 7-day retention: UNDROP on day 3 restores all 850,000; on day 8 the window has closed. A transient table (max 1 day) noticed on day 2 is already beyond UNDROP.
4. **Fail-safe boundary** — permanent with 7-day Time Travel: 7 + 7 = 14 days total, but days 8–14 are support recovery, not self-service. Standard permanent: 1 + 7 = 8. Transient: 1 + 0 = 1. Discovered day 10: permanent is a support case with 4 Fail-safe days left, transient is gone. Day 15: both gone.
5. **Zero-copy clone** — 30,000 micro-partitions modelled at 16 MB = 480 GB. At clone time all are shared: 0 GB extra vs 480 GB for a full copy. After dev modifies 3% (900 partitions): 14.4 GB extra, 494.4 GB total — 465.6 GB (97%) less extra than a full copy. Divergence is the bill.

## Dialect note

The SQL in the post (`AT (TIMESTAMP => ...)`, `UNDROP TABLE`, `CREATE TABLE ... CLONE`, `DATA_RETENTION_TIME_IN_DAYS`) is Snowflake spelling, shown for shape, not executed. The recovery arithmetic here is a Python/SQLite model of the documented behaviour, not a benchmark: real retention limits depend on edition and table type, Fail-safe recovery is a support process rather than a command, and real partition sizes and churn vary — hence modelled numbers, labelled as such.

## Run the tests

```bash
python -m venv .venv && source .venv/bin/activate
pip install pytest
python -m pytest day-62-snowflake-time-travel-cloning/tests/ -v
```
