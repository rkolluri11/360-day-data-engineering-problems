"""Day 69, problem 2: query tags say whose bill it is.

Set QUERY_TAG on the session and every query carries the
label into metering history. Modelled 3,000-credit month:
analytics 1,650 (55%), data engineering 750 (25%),
marketing 300 (10%), untagged 300 (10%).

Tagging coverage is 90% - 2,700 of 3,000 credits have an
owner. Without tags the whole 3,000 is one mystery line
and every cost conversation is a guess.
"""
from seed import MONTHLY_QUOTA, TAGGED


def team_credits(team):
    return TAGGED[team]


def team_share(team):
    return TAGGED[team] / MONTHLY_QUOTA


def tagging_coverage():
    """Share of credits carrying a tag (an owner)."""
    return (MONTHLY_QUOTA - TAGGED["UNTAGGED"]) / MONTHLY_QUOTA


def attributed_credits():
    return MONTHLY_QUOTA - TAGGED["UNTAGGED"]   # 2,700
