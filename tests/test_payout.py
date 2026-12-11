import tempfile
import unittest
from pathlib import Path
from unittest import mock

from app import create_app
from database.db import get_db
from services.xendit_service import XenditError
from tests.support import TEST_PASSWORD, create_account, create_employee


class PayoutTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.app = create_app({
            "TESTING": True,
            "DATABASE": Path(self.temp.name) / "test.db",
            "XENDIT_SECRET_KEY": "xnd_development_fake",
        })
        employee = create_employee(self.app, "E-1", "Juan Cruz", "juan@example.com")
        clerk = create_account(self.app, "clerk", "clerk@example.com", "payroll_clerk")
        create_account(self.app, "e-1", "juan@example.com", "employee", employee)
        with self.app.app_context():
            db = get_db()
            db.execute("INSERT INTO payroll_periods (name,start_date,end_date) VALUES ('P','2026-12-01','2026-12-15')")
            db.execute("INSERT INTO payroll_rate_sets (name,effective_from) VALUES ('R','2026-01-01')")
            self.items = []
            for number in ("PR-1", "PR-2"):  # two approved runs for the same period
                run = db.execute(
                    "INSERT INTO payroll_runs (run_number,period_id,rate_set_id,status,created_by) VALUES (?,1,1,'Approved',?)",
                    (number, clerk)).lastrowid
                self.items.append(db.execute(
                    """INSERT INTO payroll_items (payroll_run_id,employee_id,regular_hours,overtime_hours,
                       hourly_rate,regular_pay,overtime_pay,gross_pay,total_deductions,net_pay)
                       VALUES (?,?,'10','0','100','1000','0','1000','0','1000.00')""",
                    (run, employee)).lastrowid)
            db.commit()

    def tearDown(self):
        self.temp.cleanup()

    def login(self, email):
        client = self.app.test_client()
        token = client.get("/api/me").get_json()["csrf_token"]
        response = client.post("/api/login", json={"email": email, "password": TEST_PASSWORD},
                               headers={"X-CSRF-Token": token})
        return client, {"X-CSRF-Token": response.get_json()["csrf_token"]}

    def pay(self, client, headers, item, **extra):
        body = {"channel_code": "PH_GCASH", "account_holder_name": "Juan Cruz",
                "account_number": "09171234567", **extra}
        return client.post(f"/api/payouts/payslips/{item}", json=body, headers=headers)

    @mock.patch("services.xendit_service.create_payout", return_value={"id": "disb-1", "status": "ACCEPTED"})
    def test_pays_net_pay_once_per_period(self, create):
        client, headers = self.login("clerk@example.com")
        self.assertEqual(self.pay(client, headers, self.items[0], amount=999999).status_code, 201)
        self.assertEqual(create.call_args.args[5], 1000.0)  # amount comes from the database
        self.assertEqual(self.pay(client, headers, self.items[0]).status_code, 409)
        self.assertEqual(self.pay(client, headers, self.items[1]).status_code, 409)
        self.assertEqual(create.call_count, 1)

    @mock.patch("services.xendit_service.create_payout", return_value={"id": "disb-1", "status": "ACCEPTED"})
    def test_demo_mode_never_calls_xendit_or_blocks_real_pay(self, create):
        self.app.config.update(XENDIT_DEMO=True, XENDIT_SECRET_KEY="")
        client, headers = self.login("clerk@example.com")
        response = self.pay(client, headers, self.items[0])
        self.assertEqual(response.get_json()["payout"]["status"], "DEMO_SUCCEEDED")
        self.assertEqual(self.pay(client, headers, self.items[0]).status_code, 409)
        create.assert_not_called()
        self.app.config.update(XENDIT_DEMO=False, XENDIT_SECRET_KEY="xnd_development_fake")
        self.assertEqual(self.pay(client, headers, self.items[0]).status_code, 201)

    def test_only_clerk_can_pay(self):
        client, headers = self.login("juan@example.com")
        self.assertEqual(self.pay(client, headers, self.items[0]).status_code, 403)

        anonymous = self.app.test_client()
        token = anonymous.get("/api/me").get_json()["csrf_token"]
        response = self.pay(anonymous, {"X-CSRF-Token": token}, self.items[0])
        self.assertEqual(response.status_code, 401)

    def test_timeout_retry_reuses_reference(self):
        client, headers = self.login("clerk@example.com")
        with mock.patch("services.xendit_service.create_payout",
                        side_effect=XenditError("timeout", False)) as first:
            self.assertEqual(self.pay(client, headers, self.items[0]).status_code, 502)
        with mock.patch("services.xendit_service.find_payout", return_value=None), \
             mock.patch("services.xendit_service.create_payout",
                        return_value={"id": "disb-1", "status": "SUCCEEDED"}) as second:
            self.assertEqual(self.pay(client, headers, self.items[0]).status_code, 201)
        self.assertEqual(first.call_args.args[1], second.call_args.args[1])
        slips = client.get("/api/payslips").get_json()["payslips"]
        self.assertIn("SUCCEEDED", [slip["payout_status"] for slip in slips])

    def test_rejected_payment_can_be_sent_again(self):
        client, headers = self.login("clerk@example.com")
        with mock.patch("services.xendit_service.create_payout",
                        side_effect=XenditError("INSUFFICIENT_BALANCE", True)):
            self.assertEqual(self.pay(client, headers, self.items[0]).status_code, 502)
        with mock.patch("services.xendit_service.create_payout",
                        return_value={"id": "disb-2", "status": "ACCEPTED"}):
            self.assertEqual(self.pay(client, headers, self.items[0]).status_code, 201)

    @mock.patch("services.xendit_service.create_payout", return_value={"id": "disb-1", "status": "ACCEPTED"})
    def test_paid_run_cannot_be_reversed(self, _create):
        client, headers = self.login("clerk@example.com")
        self.pay(client, headers, self.items[0])
        self.assertEqual(client.post("/api/payroll-runs/1/reverse", headers=headers).status_code, 409)
        self.assertEqual(client.post("/api/payroll-runs/2/reverse", headers=headers).status_code, 200)

    def test_employee_portal_pages(self):
        client, _ = self.login("juan@example.com")
        for url in ("index", "time-records", "payslips", "profile"):
            self.assertEqual(client.get(f"/portal/{url}.html").status_code, 200, url)


if __name__ == "__main__":
    unittest.main()
