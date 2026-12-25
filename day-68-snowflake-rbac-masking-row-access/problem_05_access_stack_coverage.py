"""Day 68, problem 5: which access stack covers the needs?

Modelled requirement list for the customers table: revoke a
leaver in one step, hide sensitive columns, hide other
regions' rows, protect new tables/columns automatically,
keep one copy of the data.

- Roles only (1 role, no policies, no future grants):
  one-step revoke and one copy - 2 of 5. Everyone with the
  role sees every column and every region.
- Masking only (3 column policies, direct grants): columns
  hidden, one copy - 2 of 5. Revoking a leaver is still
  40 operations and regions are wide open.
- Secure views per region (4 views): columns omitted,
  regions filtered, one copy - 3 of 5. But the base table
  grant must stay locked down, and every new column means
  editing views by hand.
- Full stack (roles + future grants + tag-based masking +
  row access, 5 governed objects): 5 of 5. New tables and
  tagged columns arrive protected by design.
"""

REQUIREMENTS = ("revoke_one_step", "hide_sensitive_columns",
                "hide_other_regions", "protect_new_objects",
                "one_copy")

_COVERAGE = {
    "ROLES_ONLY": {"revoke_one_step", "one_copy"},
    "MASKING_ONLY": {"hide_sensitive_columns", "one_copy"},
    "SECURE_VIEWS": {"hide_sensitive_columns",
                     "hide_other_regions", "one_copy"},
    "FULL_STACK": set(REQUIREMENTS),
}

_OBJECTS = {"ROLES_ONLY": 1, "MASKING_ONLY": 3,
            "SECURE_VIEWS": 4, "FULL_STACK": 5}


def coverage(approach):
    """(requirements covered, of 5) by approach."""
    return len(_COVERAGE[approach]), len(REQUIREMENTS)


def governed_objects(approach):
    """Roles/policies/views you create and babysit."""
    return _OBJECTS[approach]
