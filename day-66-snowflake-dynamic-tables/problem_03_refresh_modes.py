"""Day 66, problem 3: AUTO, INCREMENTAL, FULL - who decides.

REFRESH_MODE defaults to AUTO: Snowflake inspects the query
and picks INCREMENTAL when the shape allows it, FULL when it
does not. Filters, joins and aggregates over the base tables
are the incremental-friendly shape; non-deterministic
functions (CURRENT_TIMESTAMP, RANDOM) and unsupported
constructs push AUTO to FULL. Nothing fails - the table just
quietly re-reads 10,000,000 rows a refresh (problem 2:
240,000,000 touches and 8.0 credits a day instead of
160,000 and 0.8).

Forcing the mode flips the failure style. REFRESH_MODE =
INCREMENTAL on a query that cannot do it fails at creation -
loud, immediate, free. REFRESH_MODE = FULL always works and
always pays full price. So the rule: let AUTO choose, then
read the chosen mode back before the first bill; or force
INCREMENTAL when incremental is the whole point, and let
creation fail fast instead of the invoice surprising you.
"""

# Modelled query shapes: (shape, incremental-capable).
QUERY_SHAPES = [
    ("filter_join_aggregate", True),
    ("non_deterministic_function", False),
    ("unsupported_construct", False),
    ("plain_projection", True),
]


def incremental_capable(shape):
    """Whether the modelled query shape can refresh
    incrementally."""
    return dict(QUERY_SHAPES)[shape]


def chosen_mode(shape, requested="AUTO"):
    """Refresh mode that results, or 'CREATE_FAILS'.

    AUTO picks by shape; forcing INCREMENTAL on an incapable
    shape fails creation; forcing FULL always lands FULL.
    """
    if requested == "FULL":
        return "FULL"
    if requested == "INCREMENTAL":
        return ("INCREMENTAL" if incremental_capable(shape)
                else "CREATE_FAILS")
    return ("INCREMENTAL" if incremental_capable(shape)
            else "FULL")
