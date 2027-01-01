"""Shared seed for Day 70: Snowflake secure data sharing -
shares, secure views, reader accounts, listings and
revocation - modelled.

Honesty first: there is no Snowflake account behind this
folder. Behaviour is MODELLED in Python/SQLite from
Snowflake's documented shape, stated conservatively:

- A SHARE is a named set of grants (USAGE on a database and
  schema, SELECT on specific tables/views) given to other
  Snowflake accounts. Consumers query the provider's live
  data in place, read-only - no copy is made or moved.
- Only granted objects are visible. Sharing a SECURE VIEW
  instead of a base table filters rows/columns per partner,
  so one share can show each partner only its own slice.
- Who pays: the provider pays storage once. A consumer with
  its own Snowflake account pays for its own warehouse
  compute when it queries. A READER (managed) account is
  created and paid for by the provider, for partners with
  no Snowflake account of their own.
- A LISTING packages a share for discovery/request by many
  consumers instead of one bespoke share per partner.
- Revocation: removing an account from a share (or dropping
  the share) ends future access. It cannot recall data a
  consumer already extracted while access was live.

Stated assumptions, small enough to check by hand:

- Money: 1 credit = $3 modelled (real prices vary by
  edition, cloud and region - a stated assumption, not a
  quote). Warehouse rates modelled from Day 61's ladder:
  Medium 4 credits/hour, Large 8 credits/hour.
- Copy vs share: 5 partners, one 2,000 GB dataset. Nightly
  copies duplicate 5 x 2,000 = 10,000 GB and are up to 24
  hours stale. A share makes 0 copies, 0 GB duplicated,
  0 hours stale - partners query the live source.
- Least privilege: the database holds 12 tables; the share
  grants 3 objects (25%), 9 stay invisible. The shared
  secure view holds 1,000,000 rows; one partner's slice is
  180,000 rows (18%), 820,000 rows never visible to it.
- Who pays compute: a nightly extract per partner runs 1
  hour on Large (8 credits) x 5 partners x 30 nights =
  1,200 provider credits/month ($3,600 modelled). With a
  share, each partner queries 3 hours/day on its own
  Medium (4 credits/hour) x 30 days = 360 credits/month
  per partner, paid by the consumer; provider compute for
  partner queries is 0.
- Reader accounts + listings: of 5 partners, 3 have their
  own Snowflake account (pay their own compute), 2 need
  reader accounts at a modelled 100 credits/month each =
  200 provider credits/month ($600 modelled). A listing
  scenario: 20 interested consumers, 1 listing to maintain
  instead of 20 bespoke shares.
- Revocation: copies mean 5 partner copies to delete and
  confirm (downstream copies unknowable). A share means 1
  REMOVE per partner, or 1 DROP SHARE for all 5 - future
  access ends, past extracts are not recalled.
"""
import sqlite3

CREDIT_PRICE_USD = 3                      # modelled, stated

PARTNERS = 5
DATASET_GB = 2_000
COPY_DUPLICATED_GB = PARTNERS * DATASET_GB     # 10,000
COPY_MAX_STALENESS_HOURS = 24
SHARE_COPIES = 0
SHARE_DUPLICATED_GB = 0
SHARE_STALENESS_HOURS = 0

TABLES_IN_DB = 12
SHARED_OBJECTS = 3
TOTAL_ROWS = 1_000_000
PARTNER_ROWS = 180_000

LARGE_CREDITS_PER_HOUR = 8
EXTRACT_HOURS_PER_NIGHT = 1
NIGHTS_PER_MONTH = 30
EXTRACT_CREDITS_MONTH = (LARGE_CREDITS_PER_HOUR
                         * EXTRACT_HOURS_PER_NIGHT
                         * PARTNERS * NIGHTS_PER_MONTH)  # 1,200

MEDIUM_CREDITS_PER_HOUR = 4
CONSUMER_HOURS_PER_DAY = 3
DAYS_PER_MONTH = 30
CONSUMER_CREDITS_PER_PARTNER = (MEDIUM_CREDITS_PER_HOUR
                                * CONSUMER_HOURS_PER_DAY
                                * DAYS_PER_MONTH)        # 360

PARTNERS_OWN_ACCOUNT = 3
READER_ACCOUNTS = 2
READER_CREDITS_EACH_MONTH = 100
LISTING_CONSUMERS = 20


def create_sharing_db() -> sqlite3.Connection:
    conn = sqlite3.connect(":memory:")
    conn.execute(
        "CREATE TABLE sharing_state ("
        "partners INTEGER, dataset_gb INTEGER, "
        "credit_price INTEGER, reader_accounts INTEGER)")
    conn.execute(
        "INSERT INTO sharing_state VALUES (?, ?, ?, ?)",
        (PARTNERS, DATASET_GB, CREDIT_PRICE_USD,
         READER_ACCOUNTS))
    conn.commit()
    return conn
