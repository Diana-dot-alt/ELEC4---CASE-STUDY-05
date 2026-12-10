import os
import tempfile
import unittest
from unittest.mock import patch

from app import create_app
from services.holiday_api_service import HolidayApiService


class ApiTest(unittest.TestCase):
    def setUp(self):
        self.database = tempfile.mktemp(suffix=".db")
        self.app = create_app({"TESTING": True, "DATABASE": self.database, "SECRET_KEY": "test"})
        self.client = self.app.test_client()

    def tearDown(self):
        if os.path.exists(self.database):
            os.unlink(self.database)

    def test_unauthenticated_employee_api(self):
        response = self.client.get("/api/employees")
        self.assertEqual(response.status_code, 401)

    def test_admin_route_redirects_to_universal_login(self):
        response = self.client.get("/admin")
        self.assertEqual(response.status_code, 302)
        self.assertEqual(response.headers["Location"], "/")
        login = self.client.get("/")
        self.assertEqual(login.status_code, 200)
        self.assertIn(b"Sign in to your workspace", login.data)
        self.assertIn(b'<form id="login-form"', login.data)
        self.assertNotIn(b'data-show-login', login.data)

    @patch("services.holiday_api_service.requests.get")
    def test_holiday_api_connection_failure(self, mock_get):
        import requests
        mock_get.side_effect = requests.ConnectionError("offline")
        service = HolidayApiService(cache_dir=tempfile.mkdtemp())
        result = service.get_holidays(2099)
        self.assertIn("error", result)


if __name__ == "__main__":
    unittest.main()
