"""Day 51 tests: SQL views, stored procedures & triggers.

Same company database as Days 35-50, unchanged (orders 8 rows
$81,000 with order 7 NULL, employees 13, accounts David 5,000 /
Frank 3,000 / Irene 8,000, transfer_log starts empty). The view,
the audit table and the triggers are created by the problems
themselves. All expected numbers were verified against SQLite
3.45.1 in a prototype first: the view has 6 rows totalling
$81,000 (David/West is 1 row with a NULL total - the pending
quote); order 9 moves David/East to 3 rows / $31,000 and the
total to $92,000; calling the view as a function fails with 'no
such function'; CREATE PROCEDURE fails with a syntax error; the
transfer function commits {7,000, 3,000, 6,000} and rolls the
$8,000 overdraft back; the audit trigger logs 1 row per insert
(3 after a two-row INSERT) and ignores UPDATE/DELETE; recursive
triggers are OFF (0) and a self-logging trigger fires exactly
once (2 audit rows, not forever).
"""
import sqlite3
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from problem_01_create_view import (
    create_seller_region_sales_view,
    view_exists,
    view_row_count,
    view_rows,
    view_total,
)
from problem_02_view_freshness import (
    call_view_as_function,
    david_east,
    filter_view,
    insert_order,
)
from problem_03_procedure import (
    balances,
    create_procedure_fails,
    log_count,
    total_balance,
    transfer_funds,
)
from problem_04_audit_trigger import (
    audit_count,
    audit_rows,
    create_audit_table,
    create_order_audit_trigger,
    insert_orders,
)
from problem_05_trigger_guardrails import (
    audit_trail_is_inescapable,
    create_self_log_trigger,
    recursive_triggers_setting,
)
from seed import create_company_db


@pytest.fixture
def conn():
    connection = create_company_db()
    yield connection
    connection.close()


@pytest.fixture
def viewed(conn):
    """Fresh db with the seller_region_sales view created."""
    create_seller_region_sales_view(conn)
    return conn


@pytest.fixture
def audited(conn):
    """Fresh db with the audit table and orders trigger created."""
    create_audit_table(conn)
    create_order_audit_trigger(conn)
    return conn


def test_seed_matches_days_35_to_50(conn):
    assert conn.execute("SELECT COUNT(*) FROM orders").fetchone()[0] == 8
    assert conn.execute("SELECT SUM(amount) FROM orders").fetchone()[0] == 81000
    assert conn.execute("SELECT COUNT(*) FROM employees").fetchone()[0] == 13
    assert balances(conn) == {1: 5000, 2: 3000, 3: 8000}
    assert log_count(conn) == 0


def test_view_has_six_rows_totalling_81000(viewed):
    assert view_exists(viewed) is True
    assert view_row_count(viewed) == 6
    assert view_rows(viewed) == [
        ("David Kim", "East", 2, 20000),
        ("David Kim", "West", 1, None),
        ("Frank Lopez", "East", 1, 9000),
        ("Frank Lopez", "West", 2, 20000),
        ("Irene Novak", "East", 1, 25000),
        ("Irene Novak", "West", 1, 7000),
    ]
    assert view_total(viewed) == 81000


def test_view_moves_when_order_inserted(viewed):
    insert_order(viewed, 9, 6, "East", 11000, "2026-03-05")
    assert david_east(viewed) == (3, 31000)
    assert view_total(viewed) == 92000
    assert view_row_count(viewed) == 6


def test_view_takes_no_parameters(viewed):
    with pytest.raises(
        sqlite3.OperationalError, match="no such function: seller_region_sales"
    ):
        call_view_as_function(viewed, "East")
    assert filter_view(viewed, "East") == [
        ("David Kim", 2, 20000),
        ("Frank Lopez", 1, 9000),
        ("Irene Novak", 1, 25000),
    ]


def test_create_procedure_is_a_syntax_error(conn):
    with pytest.raises(
        sqlite3.OperationalError, match='near "PROCEDURE": syntax error'
    ):
        create_procedure_fails(conn)


def test_transfer_funds_commits(conn):
    assert transfer_funds(conn, 3, 1, 2000) is True
    assert balances(conn) == {1: 7000, 2: 3000, 3: 6000}
    assert total_balance(conn) == 16000
    assert log_count(conn) == 1


def test_transfer_funds_overdraft_rolls_back(conn):
    assert transfer_funds(conn, 1, 2, 8000) is False
    assert balances(conn) == {1: 5000, 2: 3000, 3: 8000}
    assert log_count(conn) == 0


def test_audit_starts_empty_and_logs_one_insert(audited):
    assert audit_count(audited) == 0
    insert_order(audited, 10, 6, "East", 4000, "2026-03-10")
    assert audit_count(audited) == 1
    assert audit_rows(audited) == [(10, "INSERT")]


def test_two_row_insert_logs_two_rows(audited):
    insert_order(audited, 10, 6, "East", 4000, "2026-03-10")
    insert_orders(
        audited,
        [
            (11, 7, "West", 6000, "2026-03-06"),
            (12, 8, "East", 13000, "2026-03-07"),
        ],
    )
    assert audit_count(audited) == 3
    assert audit_rows(audited) == [(10, "INSERT"), (11, "INSERT"), (12, "INSERT")]


def test_update_and_delete_do_not_log(audited):
    insert_order(audited, 10, 6, "East", 4000, "2026-03-10")
    insert_orders(
        audited,
        [
            (11, 7, "West", 6000, "2026-03-06"),
            (12, 8, "East", 13000, "2026-03-07"),
        ],
    )
    audited.execute("UPDATE orders SET amount = 4500 WHERE order_id = 10")
    audited.execute("DELETE FROM orders WHERE order_id = 11")
    audited.commit()
    assert audit_count(audited) == 3


def test_recursive_triggers_off_by_default(conn):
    assert recursive_triggers_setting(conn) == 0


def test_self_log_trigger_fires_once(audited):
    create_self_log_trigger(audited)
    insert_order(audited, 10, 6, "East", 4000, "2026-03-10")
    assert audit_count(audited) == 2
    assert [action for _, action in audit_rows(audited)] == ["INSERT", "SELF-LOG"]


def test_audit_trail_is_inescapable(audited):
    assert audit_trail_is_inescapable(audited) is True
    assert audit_count(audited) == 1
