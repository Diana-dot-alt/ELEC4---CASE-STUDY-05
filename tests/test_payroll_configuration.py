import os
import tempfile
import unittest

from app import create_app
from database.db import get_db
from tests.support import TEST_PASSWORD, create_account, create_employee


class PayrollConfigurationTest(unittest.TestCase):
    def setUp(self):
        self.database = tempfile.mktemp(suffix=".db")
        self.app = create_app({"TESTING": True, "DATABASE": self.database, "SECRET_KEY": "test"})
        self.client = self.app.test_client()
        create_account(self.app, "clerk", "clerk@company.test", "payroll_clerk")
        self.employee_id = create_employee(
            self.app, "EMP-001", "Employee One", "employee@company.test"
        )
        with self.app.app_context():
            db = get_db()
            db.execute(
                """INSERT INTO payroll_periods (name, start_date, end_date)
                   VALUES ('Test period', '2026-01-01', '2026-01-15')"""
            )
            db.execute(
                """INSERT INTO time_records
                   (employee_id, work_date, time_in, time_out, regular_hours, overtime_hours)
                   VALUES (?, '2026-01-02', '09:00', '10:00', '1', '0')""",
                (self.employee_id,),
            )
            db.execute(
                """INSERT INTO payroll_rate_sets (name, effective_from, effective_to, status)
                   VALUES ('Unverified set', '2026-01-01', '2026-12-31', 'Draft')"""
            )
            db.execute(
                """INSERT INTO overtime_rules (rate_set_id, name, multiplier, threshold_hours)
                   VALUES (1, 'Overtime', '1.0', '8')"""
            )
            db.execute(
                """INSERT INTO deduction_rules
                   (rate_set_id, code, name, calculation_method, value)
                   VALUES (1, 'RULE1', 'Rule one', 'fixed', '0')"""
            )
            db.commit()
        csrf = self.client.get("/api/me").get_json()["csrf_token"]
        response = self.client.post(
            "/api/login",
            json={"email": "clerk@company.test", "password": TEST_PASSWORD},
            headers={"X-CSRF-Token": csrf},
        )
        self.csrf = response.get_json()["csrf_token"]

    def tearDown(self):
        if os.path.exists(self.database):
            os.unlink(self.database)

    def test_payroll_run_rejects_unverified_rate_configuration(self):
        response = self.client.post(
            "/api/payroll-runs",
            json={"period_id": 1, "rate_set_id": 1},
            headers={"X-CSRF-Token": self.csrf},
        )
        self.assertEqual(response.status_code, 409)
        self.assertIn("verified", response.get_json()["error"].lower())
        with self.app.app_context():
            self.assertEqual(
                get_db().execute("SELECT COUNT(*) FROM payroll_runs").fetchone()[0],
                0,
            )


if __name__ == "__main__":
    unittest.main()
