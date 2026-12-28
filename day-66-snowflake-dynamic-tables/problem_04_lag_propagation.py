"""Day 66, problem 4: lag adds up down a chain.

Dynamic tables chain - bronze feeds silver feeds gold - and
each table's TARGET_LAG bounds only its own staleness
against its inputs. Set every table to 5 minutes and the
gold table can still be 15 minutes behind the source:
5 + 5 + 5, each hop legally inside its own contract. The
freshness the dashboard feels is the sum, not the setting
on the last table.

TARGET_LAG = DOWNSTREAM is the fix: an upstream table
promises only to be as fresh as its downstream consumer
needs, so the chain is scheduled backwards from the final
table's lag. Modelled chain of 3: naive 5-minute lags give
15 minutes worst-case end-to-end (7.5 average, half the
bound per hop); DOWNSTREAM upstream with 5 minutes on gold
gives 5 minutes end-to-end - and upstream tables stop
refreshing more often than the final lag requires.
"""
from seed import CHAIN_LAG_MINUTES, CHAIN_TABLES


def end_to_end_lag(lags):
    """(worst-case, average) staleness minutes for a chain
    given each table's target lag in minutes. Average is
    modelled at half the bound per hop."""
    worst = sum(lags)
    return worst, worst / 2


def naive_chain():
    """Every table TARGET_LAG 5 minutes."""
    return end_to_end_lag([CHAIN_LAG_MINUTES] * CHAIN_TABLES)


def downstream_chain(final_lag=CHAIN_LAG_MINUTES):
    """Upstream DOWNSTREAM, final table carries the lag:
    the chain is scheduled to the final bound alone."""
    return end_to_end_lag([final_lag])
