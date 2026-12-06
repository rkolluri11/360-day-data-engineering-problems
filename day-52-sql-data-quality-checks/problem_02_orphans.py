"""Day 52, problem 2: orphans - the join that does not fail.

Every order's employee_id must exist in employees. The check is a
LEFT JOIN with WHERE e.id IS NULL: rows that survive the join are
orphans - children pointing at a parent that is not there. Orders
to employees returns 0. Assignments to employees returns 0, and
assignments to projects returns 0. Clean.

Then employees to departments: 1 orphan. Nina Patel sits in
Legal, and departments has no Legal row. The join did not fail -
an inner join would have silently dropped her, and a LEFT JOIN
kept her with a NULL department. The data is not corrupt; the
dimension is missing. That is exactly what the check is for:
it finds the row a dashboard would quietly lose, and names the
person, not just the count.
"""

from __future__ import annotations

import sqlite3

ORPHAN_CHECKS: dict[str, str] = {
    "orders_to_employees": """SELECT COUNT(*) FROM orders o
        LEFT JOIN employees e ON o.employee_id = e.id
        WHERE e.id IS NULL""",
    "assignments_to_employees": """SELECT COUNT(*) FROM assignments a
        LEFT JOIN employees e ON a.employee_id = e.id
        WHERE e.id IS NULL""",
    "assignments_to_projects": """SELECT COUNT(*) FROM assignments a
        LEFT JOIN projects p ON a.project_id = p.project_id
        WHERE p.project_id IS NULL""",
    "employees_to_departments": """SELECT COUNT(*) FROM employees e
        LEFT JOIN departments d ON e.department = d.dept_name
        WHERE d.dept_name IS NULL""",
}


def orphan_counts(conn: sqlite3.Connection) -> dict[str, int]:
    """Orphan counts for each foreign-key-style join: 0, 0, 0, 1."""
    return {
        name: conn.execute(sql).fetchone()[0]
        for name, sql in ORPHAN_CHECKS.items()
    }


def find_employee_orphans(conn: sqlite3.Connection) -> list[tuple[str, str]]:
    """Employees whose department has no row in departments.

    One row: Nina Patel, Legal.
    """
    rows = conn.execute(
        "SELECT e.name, e.department FROM employees e "
        "LEFT JOIN departments d ON e.department = d.dept_name "
        "WHERE d.dept_name IS NULL ORDER BY e.name"
    ).fetchall()
    return [tuple(r) for r in rows]


def check_referential_integrity(conn: sqlite3.Connection) -> dict[str, str]:
    """One verdict per join: PASS when it has 0 orphans, else FAIL.

    Orders and assignments pass; employees to departments fails
    on the single Legal orphan.
    """
    return {
        name: ("PASS" if count == 0 else "FAIL")
        for name, count in orphan_counts(conn).items()
    }
