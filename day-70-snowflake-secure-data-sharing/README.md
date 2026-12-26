# Day 70/90 · Snowflake: secure data sharing — shares, secure views, reader accounts and revocation

Day 70 of the 360-day Data Engineering series (Snowflake block, Days 61–90).

LinkedIn post: (link goes here once published)

**Modelled, not measured:** there is no Snowflake account behind this folder. Behaviour is modelled in Python/SQLite from Snowflake's documented shape, stated conservatively — a share is a named set of grants (USAGE on a database and schema, SELECT on specific tables/views) given to other Snowflake accounts, whose users query the provider's live data in place, read-only, with no copy made; only granted objects are visible, and sharing a secure view instead of a base table filters rows/columns per partner; the provider pays storage once and each consumer with its own account pays for its own warehouse compute, while a reader (managed) account is created and paid for by the provider for partners with no Snowflake account; a listing packages a share for discovery by many consumers; removing an account from a share (or dropping the share) ends future access but cannot recall data already extracted. Credit price ($3), partner count, dataset size, extract/query hours and reader usage are stated assumptions in `seed.py` — a model, not a Snowflake quote. Day 68 covered who may see what inside one account (RBAC, masking, row access); this day is the same question across account boundaries.

## The ladder

1. **Copying nightly vs sharing live** — 5 partners, one 2,000 GB dataset. Nightly copies duplicate 10,000 GB and are up to 24 hours stale before anyone queries them. A share makes 0 copies, duplicates 0 GB, and partners query the live source: 0 hours stale, one source of truth.
2. **A share grants objects, not the database** — explicit grants only. Modelled: 12 tables in the database, the share grants 3 objects (25%), 9 stay invisible. The shared secure view holds 1,000,000 rows; one partner's slice is 180,000 rows (18%), and the other 820,000 are never visible to it.
3. **Who pays the compute** — copy pattern: a nightly extract per partner, 1 hour on Large (8 credits/hour) × 5 partners × 30 nights = 1,200 provider credits/month ($3,600 modelled), before any partner queries anything. Share pattern: each consumer queries on its own warehouse, modelled 3 hours/day on Medium (4 credits/hour) × 30 days = 360 credits/month per partner, paid by that consumer; provider compute for partner queries is 0.
4. **Reader accounts and listings** — 3 of 5 partners have their own Snowflake account and pay their own compute; 2 have none, so the provider creates reader accounts and pays that compute: modelled 100 credits/month each, 200 credits/month ($600 modelled) — the exception to "consumer pays". Beyond known partners, a listing packages the share for discovery: modelled 20 interested consumers, 1 listing to maintain instead of 20 bespoke shares.
5. **Revocation and the full stack** — revoking copies means chasing 5 partner copies and trusting deletion confirmations; revoking a share is 1 REMOVE per partner or 1 DROP SHARE for all 5, and future access ends at once (past extracts are not recalled — the honest limit). Modelled 5 needs (live freshness, row-level filtering, consumer-pays compute, partner without Snowflake, instant revocation): copy pipeline 1 of 5, share only 3 of 5, secure view only 1 of 5, full stack — share + secure view + reader accounts/listing + revocation runbook — 5 of 5 with 4 governed objects.

## Dialect note

The SQL in the post (`CREATE SHARE`, `GRANT USAGE ... TO SHARE`, `GRANT SELECT ON VIEW ... TO SHARE`, `ALTER SHARE ... ADD ACCOUNTS`, `REMOVE ACCOUNTS`) is Snowflake spelling, shown for shape, not executed. The sharing arithmetic here is a Python/SQLite model of the documented behaviour, not a benchmark: real credit prices vary by edition, cloud and region — hence modelled numbers, labelled as such.

## Run the tests

```bash
python -m venv .venv && source .venv/bin/activate
pip install pytest
python -m pytest day-70-snowflake-secure-data-sharing/tests/ -v
```
