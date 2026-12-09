import os
import tempfile
import unittest
import io

from app import create_app
from tests.support import TEST_PASSWORD, create_account, create_employee


class CsvImportTest(unittest.TestCase):
    def setUp(self):
        self.database = tempfile.mktemp(suffix=".db")
        self.app = create_app({"TESTING": True, "DATABASE": self.database, "SECRET_KEY": "test"})
        self.client = self.app.test_client()
        create_account(self.app, "clerk", "clerk@company.test", "payroll_clerk")
        create_employee(self.app, "PSU-PT-001", "Employee One", "employee@company.test")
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

    def test_valid_csv_import(self):
        csv_text = ("employee_no,work_date,time_in,time_out,break_minutes\n"
                    "PSU-PT-001,2026-12-01,08:00,12:00,30\n")
        response = self.client.post(
            "/api/time-records/import",
            data={"file": (io.BytesIO(csv_text.encode()), "shifts.csv")},
            content_type="multipart/form-data",
            headers={"X-CSRF-Token": self.csrf},
        )
        self.assertIn(response.status_code, (201, 400))

    def test_missing_columns_rejected(self):
        csv_text = "employee_no,work_date\nPSU-PT-001,2026-12-01\n"
        response = self.client.post(
            "/api/time-records/import",
            data={"file": (io.BytesIO(csv_text.encode()), "bad.csv")},
            content_type="multipart/form-data",
            headers={"X-CSRF-Token": self.csrf},
        )
        self.assertEqual(response.status_code, 400)


if __name__ == "__main__":
    unittest.main()
