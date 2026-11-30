"""Day 50 tests: SQL transactions and isolation levels.

Same company database as Days 35-49, plus accounts (David 5,000,
Frank 3,000, Irene 8,000 - $16,000 total, CHECK balance between 0
and 10,000) and transfer_log (starts empty). Connections run in
autocommit mode, so every problem controls its transactions
explicitly. All expected numbers were verified against SQLite
3.45.1 in a prototype first: atomic transfer commits {7,000,
3,000, 6,000} and conserves $16,000; an overdraft or over-cap
transfer rolls back with balances untouched; the naive autocommit
transfer loses $6,000 (total $10,000); a good payroll commits
{6,000, 4,000, 9,000} while a bad one rolls back entirely; the
savepoint batch keeps the good legs {6,000, 4,000, 8,000}; the WAL
snapshot reader sees 8,000 twice across a committed 9,000; the
shared-cache dirty reader sees the uncommitted 9,000 while a
default reader is refused with 'database table is locked'; and a
timeout=0 writer is refused with 'database is locked' until the
lock holder commits.
"""
import sqlite3
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from problem_01_atomic_transfer import (
    balance,
    balances,
    log_count,
    total_balance,
    transfer,
    transfer_naive,
)
from problem_02_payroll_commit import payroll_log_count, run_payroll
from problem_03_savepoints import run_batch
from problem_04_isolation_levels import (
    begin_uncommitted_write,
    open_shared_connection,
    open_shared_seed,
    open_wal_db,
    read_balance,
)
from problem_05_locking import (
    adjust_balance,
    begin_immediate,
    try_write_nowait,
    write_with_timeout,
)
from seed import create_company_db, create_company_db_file


@pytest.fixture
def conn():
    connection = create_company_db()
    yield connection
    connection.close()


def test_seed_has_three_accounts_and_empty_log(conn):
    assert balances(conn) == {1: 5000, 2: 3000, 3: 8000}
    assert total_balance(conn) == 16000
    assert log_count(conn) == 0


def test_transfer_commits_atomically(conn):
    assert transfer(conn, 3, 1, 2000) is True
    assert balances(conn) == {1: 7000, 2: 3000, 3: 6000}
    assert total_balance(conn) == 16000
    assert log_count(conn) == 1
    row = conn.execute(
        "SELECT from_account, to_account, amount, status FROM transfer_log"
    ).fetchone()
    assert tuple(row) == (3, 1, 2000, "completed")


def test_overdraft_transfer_rolls_back(conn):
    assert transfer(conn, 1, 2, 8000) is False
    assert balances(conn) == {1: 5000, 2: 3000, 3: 8000}
    assert total_balance(conn) == 16000
    assert log_count(conn) == 0


def test_over_cap_transfer_rolls_back(conn):
    assert transfer(conn, 3, 1, 6000) is False
    assert balances(conn) == {1: 5000, 2: 3000, 3: 8000}
    assert log_count(conn) == 0


def test_naive_transfer_loses_money(conn):
    with pytest.raises(sqlite3.IntegrityError):
        transfer_naive(conn, 3, 1, 6000)
    assert balances(conn) == {1: 5000, 2: 3000, 3: 2000}
    assert total_balance(conn) == 10000
    assert log_count(conn) == 0


def test_payroll_commits_together(conn):
    assert run_payroll(conn, [(1, 1000), (2, 1000), (3, 1000)]) is True
    assert balances(conn) == {1: 6000, 2: 4000, 3: 9000}
    assert payroll_log_count(conn) == 3


def test_bad_payroll_rolls_back_entirely(conn):
    assert run_payroll(conn, [(1, 500), (2, 500), (3, 5000)]) is False
    assert balances(conn) == {1: 5000, 2: 3000, 3: 8000}
    assert payroll_log_count(conn) == 0


def test_savepoint_keeps_good_legs_drops_bad(conn):
    assert run_batch(conn, [(1, 1000), (1, 6000), (2, 1000)]) == [
        True,
        False,
        True,
    ]
    assert balances(conn) == {1: 6000, 2: 4000, 3: 8000}


def test_snapshot_stable_inside_one_transaction(tmp_path):
    path = str(tmp_path / "snap.db")
    reader = open_wal_db(path)
    writer = sqlite3.connect(path, isolation_level=None)
    try:
        reader.execute("BEGIN")
        assert read_balance(reader, 3) == 8000
        writer.execute("UPDATE accounts SET balance = 9000 WHERE account_id = 3")
        assert read_balance(reader, 3) == 8000
        reader.execute("COMMIT")
        assert read_balance(reader, 3) == 9000
    finally:
        reader.close()
        writer.close()


def test_dirty_read_shared_cache():
    holder = open_shared_seed("day50_dirty_test")
    writer = open_shared_connection("day50_dirty_test")
    reader = open_shared_connection("day50_dirty_test")
    dirty = open_shared_connection("day50_dirty_test", read_uncommitted=True)
    try:
        begin_uncommitted_write(writer, 3, 9000)
        with pytest.raises(sqlite3.OperationalError, match="database table is locked"):
            read_balance(reader, 3)
        assert read_balance(dirty, 3) == 9000
        writer.execute("ROLLBACK")
        assert read_balance(reader, 3) == 8000
        assert read_balance(dirty, 3) == 8000
    finally:
        writer.close()
        reader.close()
        dirty.close()
        holder.close()


def test_begin_immediate_blocks_second_writer(tmp_path):
    path = str(tmp_path / "lock.db")
    holder = create_company_db_file(path)
    try:
        begin_immediate(holder)
        assert try_write_nowait(path, 1, 1) == "database is locked"
        adjust_balance(holder, 1, 100)
        holder.execute("COMMIT")
        assert write_with_timeout(path, 1, 1, timeout=5) == 5101
        assert balance(holder, 1) == 5101
    finally:
        holder.close()


def test_transfers_conserve_money(conn):
    assert transfer(conn, 3, 1, 2000) is True
    assert transfer(conn, 1, 2, 1000) is True
    assert balances(conn) == {1: 6000, 2: 4000, 3: 6000}
    assert total_balance(conn) == 16000
    assert log_count(conn) == 2


def test_balance_helper_reads_one_account(conn):
    assert balance(conn, 1) == 5000
    assert balance(conn, 2) == 3000
    assert balance(conn, 3) == 8000
