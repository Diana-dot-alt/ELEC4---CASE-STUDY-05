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
        self.clerk_id = create_account(self.app, "clerk", "clerk@company.test", "payroll_clerk")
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

    def test_signed_in_user_can_change_their_password(self):
        self.login("clerk@company.test")
        csrf_token = self.client.get("/api/me").get_json()["csrf_token"]
        new_password = "ReplacementPassword123!"
        response = self.client.post(
            "/api/account/password",
            json={
                "current_password": TEST_PASSWORD,
                "new_password": new_password,
                "confirm_password": new_password,
            },
            headers={"X-CSRF-Token": csrf_token},
        )
        self.assertEqual(response.status_code, 200)

        with self.app.app_context():
            audit_entry = get_db().execute(
                "SELECT details FROM audit_logs WHERE action='password_changed'"
            ).fetchone()
            self.assertIsNone(audit_entry["details"])

        fresh_client = self.app.test_client()
        csrf_token = fresh_client.get("/api/me").get_json()["csrf_token"]
        old_password_login = fresh_client.post(
            "/api/login",
            json={"email": "clerk@company.test", "password": TEST_PASSWORD},
            headers={"X-CSRF-Token": csrf_token},
        )
        self.assertEqual(old_password_login.status_code, 401)

        csrf_token = fresh_client.get("/api/me").get_json()["csrf_token"]
        new_password_login = fresh_client.post(
            "/api/login",
            json={"email": "clerk@company.test", "password": new_password},
            headers={"X-CSRF-Token": csrf_token},
        )
        self.assertEqual(new_password_login.status_code, 200)

    def test_password_change_rejects_invalid_password_inputs(self):
        self.login("employee1@company.test")
        csrf_token = self.client.get("/api/me").get_json()["csrf_token"]
        invalid_payloads = [
            {
                "current_password": "incorrect",
                "new_password": "ReplacementPassword123!",
                "confirm_password": "ReplacementPassword123!",
            },
            {
                "current_password": TEST_PASSWORD,
                "new_password": "short",
                "confirm_password": "short",
            },
            {
                "current_password": TEST_PASSWORD,
                "new_password": "ReplacementPassword123!",
                "confirm_password": "DifferentPassword123!",
            },
        ]
        for payload in invalid_payloads:
            with self.subTest(payload=payload):
                response = self.client.post(
                    "/api/account/password",
                    json=payload,
                    headers={"X-CSRF-Token": csrf_token},
                )
                self.assertEqual(response.status_code, 400)

        fresh_client = self.app.test_client()
        csrf_token = fresh_client.get("/api/me").get_json()["csrf_token"]
        original_password_login = fresh_client.post(
            "/api/login",
            json={"email": "employee1@company.test", "password": TEST_PASSWORD},
            headers={"X-CSRF-Token": csrf_token},
        )
        self.assertEqual(original_password_login.status_code, 200)

    def test_password_change_requires_login_and_csrf(self):
        response = self.client.post("/api/account/password", json={})
        self.assertEqual(response.status_code, 401)

        self.login("clerk@company.test")
        response = self.client.post("/api/account/password", json={})
        self.assertEqual(response.status_code, 403)

    def create_submitted_run(self):
        with self.app.app_context():
            db = get_db()
            period_id = db.execute(
                """INSERT INTO payroll_periods (name, start_date, end_date)
                   VALUES ('Approval period', '2026-12-01', '2026-12-15')"""
            ).lastrowid
            rate_set_id = db.execute(
                """INSERT INTO payroll_rate_sets (name, effective_from, status, verified)
                   VALUES ('Approval rates', '2026-01-01', 'Active', 1)"""
            ).lastrowid
            run_id = db.execute(
                """INSERT INTO payroll_runs
                   (run_number, period_id, rate_set_id, status, created_by)
                   VALUES ('APPROVAL-1', ?, ?, 'Submitted', ?)""",
                (period_id, rate_set_id, self.clerk_id),
            ).lastrowid
            db.commit()
            return run_id

    def test_hr_can_approve_payroll(self):
        run_id = self.create_submitted_run()
        self.login("clerk@company.test")
        me = self.client.get("/api/me").get_json()
        response = self.client.post(f"/api/payroll-runs/{run_id}/approve",
                                    headers={"X-CSRF-Token": me["csrf_token"]})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.get_json()["payroll_run"]["status"], "Approved")
        with self.app.app_context():
            reviewed_by = get_db().execute(
                "SELECT reviewed_by FROM payroll_runs WHERE id=?", (run_id,)
            ).fetchone()["reviewed_by"]
            self.assertEqual(reviewed_by, self.clerk_id)

    def test_employee_cannot_approve_payroll(self):
        run_id = self.create_submitted_run()
        self.login("employee1@company.test")
        me = self.client.get("/api/me").get_json()
        response = self.client.post(
            f"/api/payroll-runs/{run_id}/approve",
            headers={"X-CSRF-Token": me["csrf_token"]},
        )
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
        pdf_response = self.client.get(f"/api/payslips/{item_ids[0]}/pdf")
        self.assertEqual(pdf_response.status_code, 200)
        self.assertEqual(pdf_response.mimetype, "application/pdf")
        self.assertTrue(pdf_response.data.startswith(b"%PDF-"))
        self.assertIn("payslip-EMP-001-TEST-RUN-1.pdf", pdf_response.headers["Content-Disposition"])

    def test_employee_management_redirects_to_admin_login(self):
        response = self.client.get("/employees/index.html")
        self.assertEqual(response.status_code, 302)
        self.assertIn("/admin", response.headers["Location"])

    def test_staff_login_rejects_employee_and_accepts_hr_account(self):
        csrf = self.client.get("/api/me").get_json()["csrf_token"]
        employee = self.client.post(
            "/api/login",
            json={"email": "employee1@company.test", "password": TEST_PASSWORD, "admin_login": True},
            headers={"X-CSRF-Token": csrf},
        )
        self.assertEqual(employee.status_code, 403)
        self.assertEqual(employee.get_json()["error"], "This account cannot access employee management")
        self.assertIsNone(self.client.get("/api/me").get_json()["user"])

        csrf = self.client.get("/api/me").get_json()["csrf_token"]
        hr = self.client.post(
            "/api/login",
            json={"email": "clerk@company.test", "password": TEST_PASSWORD, "admin_login": True},
            headers={"X-CSRF-Token": csrf},
        )
        self.assertEqual(hr.status_code, 200)
        self.assertEqual(self.client.get("/employees/index.html").status_code, 200)

    def test_hr_can_verify_rate_configuration(self):
        with self.app.app_context():
            db = get_db()
            rate_set_id = db.execute(
                """INSERT INTO payroll_rate_sets (name, effective_from)
                   VALUES ('HR verified rates', '2026-12-01')"""
            ).lastrowid
            db.execute(
                """INSERT INTO overtime_rules (rate_set_id, name, multiplier, threshold_hours)
                   VALUES (?, 'Overtime', '1.5', '8')""",
                (rate_set_id,),
            )
            db.execute(
                """INSERT INTO deduction_rules
                   (rate_set_id, code, name, calculation_method, value)
                   VALUES (?, 'TAX', 'Tax', 'percent', '5')""",
                (rate_set_id,),
            )
            db.commit()
        self.login("clerk@company.test")
        self.assertEqual(self.client.get("/rates/index.html").status_code, 200)
        me = self.client.get("/api/me").get_json()
        response = self.client.post(
            f"/api/payroll-config/{rate_set_id}/verify",
            headers={"X-CSRF-Token": me["csrf_token"]},
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.get_json()["rate_set"]["verified"], 1)

    def test_employee_cannot_access_staff_only_apis(self):
        self.login("employee1@company.test")
        for path in (
            "/api/dashboard",
            "/api/payroll-runs",
            "/api/payroll-config",
            "/api/pipeline/runs",
            "/api/pipeline/runs/1",
            "/api/reports/audit-logs",
        ):
            with self.subTest(path=path):
                self.assertEqual(self.client.get(path).status_code, 403)

    def test_hr_can_render_all_staff_workspace_pages(self):
        self.login("clerk@company.test")
        for path in (
            "/dashboard.html",
            "/employees/index.html",
            "/time_records/index.html",
            "/rates/index.html",
            "/payroll/index.html",
            "/payroll/review.html",
            "/payroll/payslips.html",
            "/reports/index.html",
        ):
            with self.subTest(path=path):
                response = self.client.get(path)
                self.assertEqual(response.status_code, 200)
                self.assertIn(b"HR / Payroll Clerk", response.data)
                self.assertNotIn(b"#audit-logs", response.data)
        reports = self.client.get("/reports/index.html")
        self.assertIn(b'id="audit-logs-tab"', reports.data)

    def test_employee_portal_has_only_employee_navigation(self):
        self.login("employee1@company.test")
        response = self.client.get("/portal/index.html")
        self.assertEqual(response.status_code, 200)
        self.assertIn(b"Time records", response.data)
        self.assertIn(b"Payslips", response.data)
        self.assertIn(b"Profile", response.data)
        self.assertNotIn(b"Rate configuration", response.data)
        self.assertNotIn(b"Review &amp; approval", response.data)

    def test_employee_portal_sections_open_as_separate_pages(self):
        self.login("employee1@company.test")
        sections = {
            "/portal/index.html": "overview",
            "/portal/time-records.html": "time-records",
            "/portal/payslips.html": "payslips",
            "/portal/profile.html": "profile",
        }
        for path, section in sections.items():
            with self.subTest(path=path):
                response = self.client.get(path)
                self.assertEqual(response.status_code, 200)
                page = response.get_data(as_text=True)
                self.assertIn(f'data-portal-nav="{section}" aria-current="page"', page)
                for panel in sections.values():
                    marker = f'data-portal-panel="{panel}"'
                    if panel == section:
                        self.assertIn(marker, page)
                        self.assertNotIn(f'{marker} hidden', page)
                    else:
                        self.assertIn(f'{marker} hidden', page)
        self.assertNotIn(b'role="tablist"', self.client.get("/portal/index.html").data)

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
