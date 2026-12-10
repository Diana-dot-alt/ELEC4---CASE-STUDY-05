import os
import tempfile
import unittest

from app import create_app
from database.db import get_db
from tests.support import TEST_PASSWORD, create_account, create_employee


class PermissionTest(unittest.TestCase):
    def setUp(self):
        self.database = tempfile.mktemp(suffix=".db")
        self.app = create_app({"TESTING": True, "DATABASE": self.database, "SECRET_KEY": "test"})
        self.client = self.app.test_client()
        create_account(self.app, "clerk", "clerk@company.test", "payroll_clerk")
        create_account(self.app, "head", "head@company.test", "office_head")
        self.first_employee = create_employee(self.app, "EMP-001", "Employee One", "employee1@company.test")
        create_account(self.app, "employee1", "employee1@company.test", "employee", self.first_employee)
        self.second_employee = create_employee(self.app, "EMP-002", "Employee Two", "employee2@company.test")
        create_account(self.app, "employee2", "employee2@company.test", "employee", self.second_employee)

    def tearDown(self):
        if os.path.exists(self.database):
            os.unlink(self.database)

    def login(self, email):
        me = self.client.get("/api/me").get_json()
        return self.client.post("/api/login", json={"email": email, "password": TEST_PASSWORD},
                                headers={"X-CSRF-Token": me["csrf_token"]})

    def test_clerk_cannot_approve(self):
        self.login("clerk@company.test")
        me = self.client.get("/api/me").get_json()
        response = self.client.post("/api/payroll-runs/1/approve",
                                    headers={"X-CSRF-Token": me["csrf_token"]})
        self.assertEqual(response.status_code, 403)

    def test_employee_cannot_access_other_profile(self):
        self.login("employee1@company.test")
        me = self.client.get("/api/me").get_json()
        response = self.client.get("/api/employees/2")
        self.assertEqual(response.status_code, 403)

    def test_employee_portal_returns_own_profile_and_time_records(self):
        with self.app.app_context():
            db = get_db()
            db.executemany(
                """INSERT INTO time_records
                   (employee_id, work_date, time_in, time_out, regular_hours)
                   VALUES (?, ?, ?, ?, ?)""",
                [
                    (self.first_employee, "2026-12-01", "08:00", "12:00", "4"),
                    (self.second_employee, "2026-12-01", "09:00", "13:00", "4"),
                ],
            )
            db.commit()

        self.login("employee1@company.test")
        account = self.client.get("/api/me").get_json()
        self.assertEqual(account["employee"]["employee_number"], "EMP-001")
        records = self.client.get("/api/time-records").get_json()["time_records"]
        self.assertEqual([record["employee_number"] for record in records], ["EMP-001"])

    def test_employee_can_only_list_and_download_own_approved_payslips(self):
        with self.app.app_context():
            db = get_db()
            period_id = db.execute(
                """INSERT INTO payroll_periods (name, start_date, end_date)
                   VALUES ('Test period', '2026-12-01', '2026-12-15')"""
            ).lastrowid
            rate_set_id = db.execute(
                """INSERT INTO payroll_rate_sets (name, effective_from, status, verified)
                   VALUES ('Test rates', '2026-01-01', 'Active', 1)"""
            ).lastrowid
            clerk_id = db.execute(
                "SELECT id FROM users WHERE email='clerk@company.test'"
            ).fetchone()["id"]
            run_id = db.execute(
                """INSERT INTO payroll_runs
                   (run_number, period_id, rate_set_id, status, created_by)
                   VALUES ('TEST-RUN-1', ?, ?, 'Approved', ?)""",
                (period_id, rate_set_id, clerk_id),
            ).lastrowid
            item_ids = []
            for employee_id in (self.first_employee, self.second_employee):
                item_id = db.execute(
                    """INSERT INTO payroll_items
                       (payroll_run_id, employee_id, regular_hours, overtime_hours,
                        hourly_rate, regular_pay, overtime_pay, other_earnings,
                        gross_pay, total_deductions, net_pay)
                       VALUES (?, ?, '1', '0', '10', '10', '0', '0', '10', '0', '10')""",
                    (run_id, employee_id),
                ).lastrowid
                item_ids.append(item_id)
            db.commit()

        self.login("employee1@company.test")
        payslips = self.client.get("/api/payslips").get_json()["payslips"]
        self.assertEqual([slip["id"] for slip in payslips], [item_ids[0]])
        self.assertEqual(self.client.get(f"/api/payslips/{item_ids[1]}").status_code, 403)
        self.assertEqual(self.client.get(f"/api/payslips/{item_ids[1]}/pdf").status_code, 403)

    def test_employee_management_redirects_to_admin_login(self):
        response = self.client.get("/employees/index.html")
        self.assertEqual(response.status_code, 302)
        self.assertIn("/admin", response.headers["Location"])

    def test_admin_login_accepts_clerk_and_rejects_other_roles(self):
        csrf = self.client.get("/api/me").get_json()["csrf_token"]
        rejected = self.client.post(
            "/api/login",
            json={"email": "head@company.test", "password": TEST_PASSWORD, "admin_login": True},
            headers={"X-CSRF-Token": csrf},
        )
        self.assertEqual(rejected.status_code, 403)

        csrf = self.client.get("/api/me").get_json()["csrf_token"]
        accepted = self.client.post(
            "/api/login",
            json={"email": "clerk@company.test", "password": TEST_PASSWORD, "admin_login": True},
            headers={"X-CSRF-Token": csrf},
        )
        self.assertEqual(accepted.status_code, 200)
        self.assertEqual(self.client.get("/employees/index.html").status_code, 200)

    def test_office_head_can_access_rate_configuration_to_verify_rules(self):
        self.login("head@company.test")
        self.assertEqual(self.client.get("/rates/index.html").status_code, 200)

    def test_employee_portal_requires_employee_login(self):
        response = self.client.get("/portal/index.html")
        self.assertEqual(response.status_code, 302)
        self.assertEqual(response.headers["Location"], "/")

        self.login("employee1@company.test")
        self.assertEqual(self.client.get("/portal/index.html").status_code, 200)
        self.assertEqual(self.client.get("/dashboard.html").headers["Location"], "/portal/index.html")

    def test_staff_dashboard_requires_login(self):
        response = self.client.get("/dashboard.html")
        self.assertEqual(response.status_code, 302)
        self.assertEqual(response.headers["Location"], "/")


if __name__ == "__main__":
    unittest.main()
