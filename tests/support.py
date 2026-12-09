from werkzeug.security import generate_password_hash

from database.db import get_db


TEST_PASSWORD = "LocalTestPassword123!"


def create_account(app, username, email, role, employee_id=None):
    with app.app_context():
        db = get_db()
        cursor = db.execute(
            """INSERT INTO users (username, email, password_hash, role, employee_id)
               VALUES (?, ?, ?, ?, ?)""",
            (username, email, generate_password_hash(TEST_PASSWORD), role, employee_id),
        )
        db.commit()
        return cursor.lastrowid


def create_employee(app, number, name, email, status="Active"):
    with app.app_context():
        db = get_db()
        cursor = db.execute(
            """INSERT INTO employees
               (employee_number, full_name, email, department, position, hourly_rate, status)
               VALUES (?, ?, ?, 'Operations', 'Assistant', '0.00', ?)""",
            (number, name, email, status),
        )
        db.commit()
        return cursor.lastrowid


def create_user_with_employee(app, username, account_email, role, employee_id):
    return create_account(app, username, account_email, role, employee_id)
