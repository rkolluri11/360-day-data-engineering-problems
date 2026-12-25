# Day 68/90 · Snowflake: RBAC, masking policies and row access — who sees what

Day 68 of the 360-day Data Engineering series (Snowflake block, Days 61–90).

LinkedIn post: (link goes here once published)

**Modelled, not measured:** there is no Snowflake account behind this folder. Behaviour is modelled in Python/SQLite from Snowflake's documented shape, stated conservatively — privileges are granted to roles and roles to users (and to other roles); a masking policy attached to a column rewrites its value at query time by role, raw for an authorised role and a placeholder for everyone else; a row access policy returns a boolean per row and rows that fail it are not returned; policies attach per column or via a tag, so a brand-new sensitive column is unprotected until someone covers it (tag-based masking is the shape that covers new columns on arrival); future grants extend a grant to tables created later; inside a policy, `IS_ROLE_IN_SESSION` checks primary and secondary roles where a bare `CURRENT_ROLE()` check can miss access held through another active role. People, table, region and day counts are stated assumptions in `seed.py` — a model, not a Snowflake quote.

## The ladder

1. **Grant to roles, not people** — privileges go to roles, roles go to users. Modelled: 200 analysts reading the same 40 tables is 8,000 direct grant objects to audit, versus 40 grants to one analyst role + 200 role assignments = 240, 33.3x fewer. Revoking one leaver is 40 revokes direct, 1 role removal role-based. The role is the unit of access; people join and leave roles.
2. **Masking policies hide columns** — the policy rewrites the value at query time by role; the data underneath does not change, what each role sees does. Modelled: 2,000,000 customers × 3 sensitive columns = 6,000,000 sensitive values. Exposure counted as user-value pairs who can read a raw value: unmasked 200 analysts = 1,200,000,000 pairs; masked with 5 privacy officers exempt = 30,000,000 pairs — 40x fewer, a 97.5% reduction, and analysts still query the table seeing placeholders.
3. **Row access policies hide rows** — a boolean per row; failing rows are simply not returned, wherever the table is queried. Modelled: 4 regions of 500,000 in a 2,000,000-row table, so a regional analyst sees 500,000 rows (25%) and 1,500,000 (75%) never return. The copy anti-pattern — a full copy per region team — stores 8,000,000 rows where one governed table stores 2,000,000.
4. **The new column nobody masked** — policies attach per column, so a new sensitive column arrives readable raw by every role that can read the table, and nothing errors. Modelled: `tax_id` added, found at an audit 30 days later — 200 analysts × 2,000,000 values = 400,000,000 user-value pairs over 6,000 user-days of raw access. Tag-based masking would have left only the 5 officers (10,000,000 pairs) from day one. Inside the policy, check `IS_ROLE_IN_SESSION`, not just `CURRENT_ROLE()`.
5. **The full stack, or partial cover** — modelled 5 requirements (revoke in one step, hide sensitive columns, hide other regions, protect new objects automatically, one copy): roles only 2 of 5 (1 object), masking only 2 of 5 (3 policies), secure views per region 3 of 5 (4 views), full stack — roles + future grants + tag-based masking + row access — 5 of 5 with 5 governed objects. Protection by design beats protection by remembering.

## Dialect note

The SQL in the post (`CREATE MASKING POLICY ... -> CASE WHEN IS_ROLE_IN_SESSION(...)`, `ALTER TABLE ... MODIFY COLUMN ... SET MASKING POLICY`, `CREATE ROW ACCESS POLICY ... RETURNS BOOLEAN`, `ADD ROW ACCESS POLICY ... ON (region)`) is Snowflake spelling, shown for shape, not executed. The grant, exposure and row-count arithmetic here is a Python/SQLite model of the documented behaviour, not a benchmark: real policy behaviour depends on the roles and expressions you write — hence modelled numbers, labelled as such.

## Run the tests

```bash
python -m venv .venv && source .venv/bin/activate
pip install pytest
python -m pytest day-68-snowflake-rbac-masking-row-access/tests/ -v
```
