"""Day 69, problem 4: one warehouse per team shrinks the
blast radius.

A resource monitor suspends the warehouses it guards. On
one shared warehouse, one team's runaway spend suspends
everyone: modelled 4 teams x 15 analysts = 60 people
blocked. One warehouse (and monitor) per team: 15 blocked,
a quarter of the blast radius, and the other three teams
never notice.
"""
from seed import ANALYSTS_PER_TEAM, TEAMS


def analysts_blocked(layout):
    if layout == "SHARED":
        return TEAMS * ANALYSTS_PER_TEAM        # 60
    if layout == "PER_TEAM":
        return ANALYSTS_PER_TEAM                # 15
    raise ValueError(layout)


def blast_radius_share(layout):
    return analysts_blocked(layout) / (TEAMS * ANALYSTS_PER_TEAM)
