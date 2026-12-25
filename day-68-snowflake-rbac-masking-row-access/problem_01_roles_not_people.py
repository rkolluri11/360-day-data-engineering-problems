"""Day 68, problem 1: grant to roles, not people.

Snowflake privileges go to roles; roles go to users (and to
other roles). Modelled: 200 analysts all read the same
40 tables.

- Direct grants: 200 users x 40 tables = 8,000 grant objects
  to audit - and 40 revokes when one person leaves.
- Role-based: 40 grants to one analyst role + 200 role
  assignments = 240 objects, 33.3x fewer. One leaver = remove
  one role assignment; their access ends everywhere at once.

The role is the unit of access. People join and leave roles;
the grants themselves stay put.
"""
from seed import ANALYSTS, DIRECT_GRANTS, ROLE_GRANTS, TABLES


def grant_objects(mode, analysts=ANALYSTS, tables=TABLES):
    """Grant/assignment objects to audit, by approach."""
    if mode == "DIRECT":
        return analysts * tables
    if mode == "ROLE":
        return tables + analysts
    raise ValueError(mode)


def grant_ratio():
    """How many times fewer objects the role design carries."""
    return DIRECT_GRANTS / ROLE_GRANTS


def revoke_leaver(mode, tables=TABLES):
    """Revoke operations to cut off one departing analyst."""
    if mode == "DIRECT":
        return tables       # one per table they could read
    if mode == "ROLE":
        return 1            # remove the role assignment
    raise ValueError(mode)
