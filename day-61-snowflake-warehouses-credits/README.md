# Day 61/90 · Snowflake: storage and compute are separate — virtual warehouses, credits, and why an idle warehouse still burns money

Day 61 of the 360-day Data Engineering series (Snowflake block opener, Days 61–90).

LinkedIn post: (link goes here once published)

**Modelled, not measured:** there is no Snowflake account behind this folder. Credits are modelled in Python/SQLite from Snowflake's published billing shape — warehouse sizes doubling credits per hour (XS 1, S 2, M 4, L 8, XL 16), per-second billing with a 60-second minimum each time a warehouse starts/resumes, zero compute credits while suspended. Storage is billed separately and is not modelled. Runtimes, concurrency (8 queries per cluster) and daily burn are stated assumptions in `seed.py`, small enough to check by hand.

## The ladder

1. **Storage ≠ compute; sizes double** — data sits in storage whether or not a warehouse runs; a suspended warehouse burns 0 compute credits. The seed query: 960s on XS (0.267 credits), 480s on S (0.267), 300s on M (0.333), 240s on L (0.533). XS→L is 4x faster at 8x the rate = 2x the credits. Resize pays in credits only when speedup beats the size multiplier.
2. **Idle burn + auto-suspend** — billing follows the warehouse being up, not queries running. A Large (8 credits/hour) left on Fri 18:00 → Mon 06:00 idles 60 hours = 480 credits, zero queries. `AUTO_SUSPEND = 300` bills 0.667 credits instead (479.333 saved, 99.86%). A Medium on 24h burns 96 credits/day; billed 3.5h it burns 14.
3. **Per-second billing, 60-second minimum** — 120 five-second queries each resuming a Medium bill 60s each: 8 credits for 0.667 credits of compute (12x). Batched 10 per run: 0.8 credits, 90% less. A 5-second query on X-Large bills 0.267 credits, 16x the X-Small's 0.017.
4. **Resize vs multi-cluster** — 32 queries × 60s, 8 concurrent per cluster (model assumption). One Medium cluster: 240s elapsed, 90s average wait, 0.267 credits. Four Medium clusters: 60s, no wait, same 0.267 credits. Resize to Large (30s queries): 120s, same credits. One single 240s query gains nothing from extra clusters — multi-cluster fixes queues, resize speeds a single query.
5. **Forecast + alert** — 720 credits in 12 days (60/day) against a 1,500-credit month, 18 days left: forecast 1,800, 300 over; cap hit in 13 days (day 25), 80% alert (1,200) in 8 days (day 20). Cutting 20 credits/day of idle burn → 1,440, under budget.

## Dialect note

The DDL in the post (`CREATE WAREHOUSE ... AUTO_SUSPEND = 60`) is Snowflake spelling, shown for shape, not executed. The economics here are a Python/SQLite model of the billing rules, not a benchmark: real runtimes do not scale as cleanly as the seed's, real concurrency depends on query memory and the warehouse's concurrency level, and credit prices vary by edition/region/contract — which is why this folder counts credits, never dollars.

## Run the tests

```bash
python -m venv .venv && source .venv/bin/activate
pip install pytest
python -m pytest day-61-snowflake-warehouses-credits/tests/ -v
```
