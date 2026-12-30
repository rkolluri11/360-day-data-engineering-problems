"""Shared seed for Day 68: Snowflake access control - RBAC,
masking policies and row access policies - modelled.

Honesty first: there is no Snowflake account behind this folder.
Behaviour is MODELLED in Python/SQLite from Snowflake's
documented shape, stated conservatively:

- Privileges are granted to ROLES, and roles are granted to
  users (and to other roles, forming a hierarchy). Granting
  table access person by person multiplies the grant objects
  you must audit and revoke; granting it once to a role and
  assigning the role does not.
- A MASKING POLICY attached to a column rewrites the value at
  query time based on who is asking - raw for an authorised
  role, a placeholder like '***' for everyone else. The data
  underneath does not change; what each role SEES does.
  Policies attach per column (or via a tag), so a brand-new
  sensitive column has no policy until someone adds one -
  tag-based masking is the shape that covers new columns.
- A ROW ACCESS POLICY attached to a table returns a boolean
  per row; rows that fail it are simply not returned, so one
  table can serve every region while each analyst sees only
  their own. It applies wherever the table is queried, unlike
  a filter someone must remember to add.
- FUTURE GRANTS extend a grant to tables created later in a
  schema, so tomorrow's table is protected (and usable) by
  design instead of by someone remembering.
- Inside a policy, IS_ROLE_IN_SESSION checks the primary and
  secondary roles in the session; a bare CURRENT_ROLE() check
  can miss access a user holds through another active role.

Stated assumptions, small enough to check by hand:

- People and tables: 200 analysts, 40 tables they all read.
  Direct grants = 200 x 40 = 8,000 grant objects. Role-based
  = 40 grants to one analyst role + 200 role assignments
  = 240. Revoking one leaver: 40 revokes direct, 1 role-based.
- The customers table: 2,000,000 rows, 3 sensitive columns
  (email, phone, tax_id) = 6,000,000 sensitive values, and
  4 regions of exactly 500,000 rows each.
- Masking exposure, counted as user-value pairs who can read
  a raw value: unmasked, all 200 analysts = 1,200,000,000
  pairs. Masked with 5 privacy officers exempt = 30,000,000
  pairs - 40x fewer, a 97.5% reduction.
- Row access: a regional analyst sees 500,000 of 2,000,000
  rows (25%); 1,500,000 rows (75%) never return. The copy
  anti-pattern - a full table copy per region team - stores
  8,000,000 rows where one governed table stores 2,000,000.
- The new-column trap: tax_id is added with no masking policy
  and found at an audit 30 days later. Modelled exposure:
  200 analysts x 2,000,000 values = 400,000,000 user-value
  pairs, over 200 x 30 = 6,000 user-days of raw access.
  Tag-based masking would have left 5 officers x 2,000,000
  = 10,000,000 pairs from day one.
"""
import sqlite3

ANALYSTS = 200
TABLES = 40
DIRECT_GRANTS = ANALYSTS * TABLES                 # 8,000
ROLE_GRANTS = TABLES + ANALYSTS                   # 240

CUSTOMERS = 2_000_000
SENSITIVE_COLUMNS = 3                             # email, phone, tax_id
SENSITIVE_VALUES = CUSTOMERS * SENSITIVE_COLUMNS  # 6,000,000
PRIVACY_OFFICERS = 5
UNMASKED_PAIRS = ANALYSTS * SENSITIVE_VALUES      # 1,200,000,000
MASKED_PAIRS = PRIVACY_OFFICERS * SENSITIVE_VALUES  # 30,000,000

REGIONS = 4
ROWS_PER_REGION = CUSTOMERS // REGIONS            # 500,000
HIDDEN_ROWS = CUSTOMERS - ROWS_PER_REGION         # 1,500,000
FULL_COPIES_ROWS = REGIONS * CUSTOMERS            # 8,000,000

NEW_COLUMN_VALUES = CUSTOMERS                     # tax_id, 2,000,000
DAYS_TO_AUDIT = 30
NEW_COLUMN_PAIRS = ANALYSTS * NEW_COLUMN_VALUES   # 400,000,000
NEW_COLUMN_USER_DAYS = ANALYSTS * DAYS_TO_AUDIT   # 6,000
TAGGED_PAIRS = PRIVACY_OFFICERS * NEW_COLUMN_VALUES  # 10,000,000


def create_rbac_db() -> sqlite3.Connection:
    conn = sqlite3.connect(":memory:")
    conn.execute(
        "CREATE TABLE customers_state ("
        "customers INTEGER, sensitive_columns INTEGER, "
        "regions INTEGER, analysts INTEGER)")
    conn.execute(
        "INSERT INTO customers_state VALUES (?, ?, ?, ?)",
        (CUSTOMERS, SENSITIVE_COLUMNS, REGIONS, ANALYSTS))
    conn.commit()
    return conn
