import os
import tempfile
import unittest

from app import create_app
from database.db import get_db
from tests.support import TEST_PASSWORD, create_account, create_employee


class EmployeeApiTest(unittest.TestCase):
    def setUp(self):
        self.database = tempfile.mktemp(suffix=".db")
        self.app = create_app({
            "TESTING": True,
            "DATABASE": self.database,
            "SECRET_KEY": "test-secret",
        })
        self.client = self.app.test_client()
        create_account(self.app, "clerk", "clerk@company.test", "payroll_clerk")
        me = self.client.get("/api/me").get_json()
        self.csrf = me["csrf_token"]
        login = self.client.post(
            "/api/login",
            json={"email": "clerk@company.test", "password": TEST_PASSWORD},
            headers={"X-CSRF-Token": self.csrf},
        )
        self.csrf = login.get_json()["csrf_token"]

    def tearDown(self):
        if os.path.exists(self.database):
            os.unlink(self.database)

    def test_create_and_list_employee(self):
        response = self.client.post("/api/employees", json={
            "number": "TEST-001",
            "name": "Test Employee",
            "email": "test.employee@example.test",
            "department": "Library Services",
            "role": "Library Assistant",
            "rate": "125.50",
            "status": "Active",
            "password": "EmployeePass123!",
        }, headers={"X-CSRF-Token": self.csrf})
        self.assertEqual(response.status_code, 201)
        listed = self.client.get("/api/employees")
        self.assertEqual(listed.status_code, 200)
        self.assertTrue(any(item["number"] == "TEST-001" for item in listed.get_json()["employees"]))
        employee_client = self.app.test_client()
        csrf = employee_client.get("/api/me").get_json()["csrf_token"]
        login = employee_client.post(
            "/api/login",
            json={"email": "test.employee@example.test", "password": "EmployeePass123!"},
            headers={"X-CSRF-Token": csrf},
        )
        self.assertEqual(login.status_code, 200)
        self.assertEqual(login.get_json()["user"]["role"], "employee")

    def test_duplicate_employee_number(self):
        create_employee(self.app, "PSU-PT-001", "Existing Employee", "existing@company.test")
        response = self.client.post("/api/employees", json={
            "number": "PSU-PT-001",
            "name": "Duplicate",
            "email": "duplicate@example.test",
            "department": "Library Services",
            "role": "Assistant",
            "rate": "100",
            "status": "Active",
            "password": "EmployeePass123!",
        }, headers={"X-CSRF-Token": self.csrf})
        self.assertEqual(response.status_code, 409)

    def test_application_starts_without_provisioned_accounts_or_employees(self):
        with self.app.app_context():
            db = get_db()
            self.assertEqual(db.execute("SELECT COUNT(*) FROM users").fetchone()[0], 1)
            self.assertEqual(db.execute("SELECT COUNT(*) FROM employees").fetchone()[0], 0)


if __name__ == "__main__":
    unittest.main()
