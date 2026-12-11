import os
import sqlite3
import tempfile
import unittest

from app import create_app
from database.db import SCHEMA_PATH, get_db
from werkzeug.security import check_password_hash


class RoleMigrationTest(unittest.TestCase):
    def setUp(self):
        self.database = tempfile.mktemp(suffix=".db")

    def tearDown(self):
        if os.path.exists(self.database):
            os.unlink(self.database)

    def test_new_schema_allows_only_hr_and_employee_roles(self):
        app = create_app({"TESTING": True, "DATABASE": self.database, "SECRET_KEY": "test"})
        with app.app_context():
            db = get_db()
            schema = db.execute(
                "SELECT sql FROM sqlite_master WHERE type='table' AND name='users'"
            ).fetchone()["sql"]
            self.assertNotIn("'office_head'", schema)
            with self.assertRaises(sqlite3.IntegrityError):
                db.execute(
                    """INSERT INTO users (username, email, password_hash, role)
                       VALUES ('head', 'head@example.test', 'hash', 'office_head')"""
                )

    def test_legacy_office_head_role_migrates_without_losing_linked_history(self):
        legacy_schema = SCHEMA_PATH.read_text(encoding="utf-8").replace(
            "CHECK(role IN ('payroll_clerk','employee'))",
            "CHECK(role IN ('payroll_clerk','office_head','employee'))",
        )
        connection = sqlite3.connect(self.database)
        connection.execute("PRAGMA foreign_keys=ON")
        connection.executescript(legacy_schema)
        employee_id = connection.execute(
            """INSERT INTO employees
               (employee_number, full_name, email, department, position, hourly_rate)
               VALUES ('EMP-001', 'Employee One', 'employee@example.test', 'HR', 'Assistant', '20.00')"""
        ).lastrowid
        head_id = connection.execute(
            """INSERT INTO users (username, email, password_hash, role)
               VALUES ('legacy-head', 'head@example.test', 'saved-hash', 'office_head')"""
        ).lastrowid
        clerk_id = connection.execute(
            """INSERT INTO users (username, email, password_hash, role)
               VALUES ('clerk', 'clerk@example.test', 'clerk-hash', 'payroll_clerk')"""
        ).lastrowid
        employee_user_id = connection.execute(
            """INSERT INTO users (username, email, password_hash, role, employee_id)
               VALUES ('employee', 'employee@example.test', 'employee-hash', 'employee', ?)""",
            (employee_id,),
        ).lastrowid
        period_id = connection.execute(
            """INSERT INTO payroll_periods (name, start_date, end_date)
               VALUES ('Legacy period', '2026-12-01', '2026-12-15')"""
        ).lastrowid
        rate_set_id = connection.execute(
            """INSERT INTO payroll_rate_sets
               (name, effective_from, status, verified, verified_by)
               VALUES ('Legacy rates', '2026-01-01', 'Active', 1, ?)""",
            (head_id,),
        ).lastrowid
        run_id = connection.execute(
            """INSERT INTO payroll_runs
               (run_number, period_id, rate_set_id, status, created_by, reviewed_by)
               VALUES ('LEGACY-1', ?, ?, 'Approved', ?, ?)""",
            (period_id, rate_set_id, clerk_id, head_id),
        ).lastrowid
        connection.execute(
            """INSERT INTO audit_logs (user_id, action, entity_type, entity_id, details)
               VALUES (?, 'legacy_review', 'payroll_run', ?, 'Preserve this history')""",
            (head_id, run_id),
        )
        connection.commit()
        connection.close()

        app = create_app({"TESTING": True, "DATABASE": self.database, "SECRET_KEY": "test"})
        with app.app_context():
            db = get_db()
            users = db.execute("SELECT id, role FROM users ORDER BY id").fetchall()
            self.assertEqual(
                [(user["id"], user["role"]) for user in users],
                [
                    (head_id, "payroll_clerk"),
                    (clerk_id, "payroll_clerk"),
                    (employee_user_id, "employee"),
                ],
            )
            self.assertEqual(
                db.execute("SELECT verified_by FROM payroll_rate_sets WHERE id=?", (rate_set_id,)).fetchone()[0],
                head_id,
            )
            self.assertEqual(
                db.execute("SELECT reviewed_by FROM payroll_runs WHERE id=?", (run_id,)).fetchone()[0],
                head_id,
            )
            self.assertEqual(
                db.execute("SELECT COUNT(*) FROM audit_logs WHERE user_id=?", (head_id,)).fetchone()[0],
                1,
            )
            self.assertEqual(db.execute("PRAGMA foreign_key_check").fetchall(), [])

    def test_old_office_head_creation_command_is_removed(self):
        app = create_app({"TESTING": True, "DATABASE": self.database, "SECRET_KEY": "test"})
        result = app.test_cli_runner().invoke(args=["create-office-head"])
        self.assertNotEqual(result.exit_code, 0)
        self.assertIn("No such command", result.output)


class HrAdminCliTest(unittest.TestCase):
    def setUp(self):
        self.database = tempfile.mktemp(suffix=".db")
        self.app = create_app({"TESTING": True, "DATABASE": self.database, "SECRET_KEY": "test"})
        self.runner = self.app.test_cli_runner()

    def tearDown(self):
        if os.path.exists(self.database):
            os.unlink(self.database)

    def test_create_admin_creates_hr_payroll_clerk_with_hashed_password(self):
        result = self.runner.invoke(
            args=["create-admin"],
            input="hr@example.test\nDemoPassword123!\nDemoPassword123!\n",
        )
        self.assertEqual(result.exit_code, 0, result.output)
        with self.app.app_context():
            user = get_db().execute(
                "SELECT role, password_hash FROM users WHERE email=?",
                ("hr@example.test",),
            ).fetchone()
            self.assertEqual(user["role"], "payroll_clerk")
            self.assertTrue(check_password_hash(user["password_hash"], "DemoPassword123!"))


if __name__ == "__main__":
    unittest.main()
