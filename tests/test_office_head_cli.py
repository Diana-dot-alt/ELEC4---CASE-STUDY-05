import os
import tempfile
import unittest

from app import create_app
from database.db import get_db
from werkzeug.security import check_password_hash


class OfficeHeadCliTest(unittest.TestCase):
    def setUp(self):
        self.database = tempfile.mktemp(suffix=".db")
        self.app = create_app({"TESTING": True, "DATABASE": self.database, "SECRET_KEY": "test"})
        self.runner = self.app.test_cli_runner()

    def tearDown(self):
        if os.path.exists(self.database):
            os.unlink(self.database)

    def test_create_office_head_prompts_and_hashes_password(self):
        result = self.runner.invoke(
            args=["create-office-head"],
            input="officehead@email.com\nDemoPassword123!\nDemoPassword123!\n",
        )
        self.assertEqual(result.exit_code, 0, result.output)
        with self.app.app_context():
            db = get_db()
            user = db.execute(
                "SELECT email, role, password_hash FROM users WHERE email=?",
                ("officehead@email.com",),
            ).fetchone()
            self.assertEqual(user["role"], "office_head")
            self.assertTrue(check_password_hash(user["password_hash"], "DemoPassword123!"))
            audit = db.execute(
                "SELECT action FROM audit_logs WHERE entity_type='user' AND entity_id=?",
                (db.execute("SELECT id FROM users WHERE email=?", ("officehead@email.com",)).fetchone()["id"],),
            ).fetchone()
            self.assertEqual(audit["action"], "office_head_created_via_cli")

    def test_create_office_head_rejects_duplicate_email(self):
        with self.app.app_context():
            db = get_db()
            db.execute(
                "INSERT INTO users (username, email, password_hash, role) VALUES (?, ?, ?, ?)",
                ("existing", "officehead@email.com", "hash", "office_head"),
            )
            db.commit()
        result = self.runner.invoke(
            args=["create-office-head"],
            input="officehead@email.com\n",
        )
        self.assertNotEqual(result.exit_code, 0)
        self.assertIn("already uses this email", result.output)


if __name__ == "__main__":
    unittest.main()
