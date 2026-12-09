from decimal import Decimal, InvalidOperation
import re

from flask import Blueprint, jsonify, request, session
from werkzeug.security import generate_password_hash

from database.db import get_db
from routes.auth_routes import audit, csrf_required, login_required, role_required


employee_bp = Blueprint("employees", __name__, url_prefix="/api/employees")


def employee_dict(row):
    return {
        "id": row["id"],
        "number": row["employee_number"],
        "name": row["full_name"],
        "email": row["email"],
        "department": row["department"],
        "role": row["position"],
        "rate": row["hourly_rate"],
        "status": row["status"],
    }


@employee_bp.get("")
@login_required
@role_required("payroll_clerk", "office_head")
def list_employees():
    db = get_db()
    query = request.args.get("q", "").strip().lower()
    department = request.args.get("department", "").strip()
    status = request.args.get("status", "").strip()
    sql = "SELECT * FROM employees WHERE 1=1"
    params = []
    if query:
        sql += " AND (LOWER(full_name) LIKE ? OR LOWER(employee_number) LIKE ? OR LOWER(email) LIKE ?)"
        params.extend([f"%{query}%"] * 3)
    if department:
        sql += " AND department = ?"
        params.append(department)
    if status:
        sql += " AND status = ?"
        params.append(status)
    sql += " ORDER BY full_name"
    rows = db.execute(sql, params).fetchall()
    return jsonify({"success": True, "employees": [employee_dict(row) for row in rows]})


@employee_bp.post("")
@login_required
@role_required("payroll_clerk")
@csrf_required
def create_employee():
    data = request.get_json(silent=True) or {}
    number = str(data.get("number", "")).strip()
    name = str(data.get("name", "")).strip()
    email = str(data.get("email", "")).strip()
    department = str(data.get("department", "")).strip()
    position = str(data.get("role", "")).strip()
    status = str(data.get("status", "Active")).strip()
    password = str(data.get("password", ""))
    if not all((number, name, email, department, position, password)):
        return jsonify({"success": False, "error": "All employee fields and an initial password are required"}), 400
    if not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", email):
        return jsonify({"success": False, "error": "Enter a valid email address"}), 400
    if len(password) < 8 or len(password) > 128:
        return jsonify({"success": False, "error": "Initial password must be between 8 and 128 characters"}), 400
    if status not in ("Active", "Inactive"):
        return jsonify({"success": False, "error": "Status must be Active or Inactive"}), 400
    try:
        rate = Decimal(str(data.get("rate", "")))
        if not rate.is_finite() or rate <= 0 or rate > Decimal("10000"):
            raise InvalidOperation
    except (InvalidOperation, ValueError):
        return jsonify({"success": False, "error": "Hourly rate must be between 0.01 and 10000"}), 400

    db = get_db()
    if db.execute("SELECT 1 FROM employees WHERE employee_number = ? COLLATE NOCASE", (number,)).fetchone():
        return jsonify({"success": False, "error": "Employee number already exists"}), 409
    if db.execute("SELECT 1 FROM employees WHERE email = ? COLLATE NOCASE", (email,)).fetchone():
        return jsonify({"success": False, "error": "Email already exists"}), 409
    if db.execute("SELECT 1 FROM users WHERE email = ? COLLATE NOCASE", (email,)).fetchone():
        return jsonify({"success": False, "error": "An account with that email already exists"}), 409
    if db.execute("SELECT 1 FROM users WHERE username = ? COLLATE NOCASE", (number.lower(),)).fetchone():
        return jsonify({"success": False, "error": "A login account already uses this employee number"}), 409
    with db:
        cursor = db.execute(
            """INSERT INTO employees
               (employee_number, full_name, email, department, position, hourly_rate, status)
               VALUES (?, ?, ?, ?, ?, ?, ?)""",
            (number, name, email, department, position, str(rate.quantize(Decimal("0.01"))), status),
        )
        employee_id = cursor.lastrowid
        db.execute(
            """INSERT INTO users (username, email, password_hash, role, employee_id, is_active)
               VALUES (?, ?, ?, 'employee', ?, ?)""",
            (number.lower(), email, generate_password_hash(password), employee_id, int(status == "Active")),
        )
    audit(db, "employee_created", "employee", employee_id, f"Created {name} and linked login account")
    row = db.execute("SELECT * FROM employees WHERE id = ?", (employee_id,)).fetchone()
    return jsonify({"success": True, "employee": employee_dict(row)}), 201


@employee_bp.get("/<int:employee_id>")
@login_required
def get_employee(employee_id):
    db = get_db()
    if session["role"] == "employee" and session.get("employee_id") != employee_id:
        return jsonify({"success": False, "error": "You can only access your own employee profile"}), 403
    if session["role"] not in ("employee", "payroll_clerk", "office_head"):
        return jsonify({"success": False, "error": "Forbidden"}), 403
    row = db.execute("SELECT * FROM employees WHERE id = ?", (employee_id,)).fetchone()
    if not row:
        return jsonify({"success": False, "error": "Employee not found"}), 404
    return jsonify({"success": True, "employee": employee_dict(row)})


@employee_bp.put("/<int:employee_id>")
@login_required
@role_required("payroll_clerk")
@csrf_required
def update_employee(employee_id):
    db = get_db()
    existing = db.execute("SELECT * FROM employees WHERE id = ?", (employee_id,)).fetchone()
    if not existing:
        return jsonify({"success": False, "error": "Employee not found"}), 404
    data = request.get_json(silent=True) or {}
    number = str(data.get("number", existing["employee_number"])).strip()
    name = str(data.get("name", existing["full_name"])).strip()
    email = str(data.get("email", existing["email"])).strip()
    department = str(data.get("department", existing["department"])).strip()
    position = str(data.get("role", existing["position"])).strip()
    status = str(data.get("status", existing["status"])).strip()
    if not all((number, name, email, department, position)):
        return jsonify({"success": False, "error": "All employee fields are required"}), 400
    if status not in ("Active", "Inactive"):
        return jsonify({"success": False, "error": "Status must be Active or Inactive"}), 400
    try:
        rate = Decimal(str(data.get("rate", existing["hourly_rate"])))
        if not rate.is_finite() or rate <= 0 or rate > Decimal("10000"):
            raise InvalidOperation
    except (InvalidOperation, ValueError):
        return jsonify({"success": False, "error": "Hourly rate must be between 0.01 and 10000"}), 400
    if db.execute("SELECT 1 FROM employees WHERE employee_number = ? COLLATE NOCASE AND id != ?", (number, employee_id)).fetchone():
        return jsonify({"success": False, "error": "Employee number already exists"}), 409
    if db.execute("SELECT 1 FROM employees WHERE email = ? COLLATE NOCASE AND id != ?", (email, employee_id)).fetchone():
        return jsonify({"success": False, "error": "Email already exists"}), 409
    if not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", email):
        return jsonify({"success": False, "error": "Enter a valid email address"}), 400
    if db.execute(
        "SELECT 1 FROM users WHERE email = ? COLLATE NOCASE AND (employee_id IS NULL OR employee_id != ?)",
        (email, employee_id),
    ).fetchone():
        return jsonify({"success": False, "error": "An account with that email already exists"}), 409
    if db.execute(
        "SELECT 1 FROM users WHERE username = ? COLLATE NOCASE AND (employee_id IS NULL OR employee_id != ?)",
        (number.lower(), employee_id),
    ).fetchone():
        return jsonify({"success": False, "error": "A login account already uses this employee number"}), 409
    db.execute(
        """UPDATE employees SET employee_number=?, full_name=?, email=?, department=?, position=?,
           hourly_rate=?, status=?, updated_at=CURRENT_TIMESTAMP WHERE id=?""",
        (number, name, email, department, position, str(rate.quantize(Decimal("0.01"))), status, employee_id),
    )
    db.execute(
        """UPDATE users SET email=?, username=?, is_active=?, updated_at=CURRENT_TIMESTAMP
           WHERE employee_id=? AND role='employee'""",
        (email, number.lower(), int(status == "Active"), employee_id),
    )
    db.commit()
    audit(db, "employee_updated", "employee", employee_id, f"Updated {name}")
    row = db.execute("SELECT * FROM employees WHERE id = ?", (employee_id,)).fetchone()
    return jsonify({"success": True, "employee": employee_dict(row)})


@employee_bp.patch("/<int:employee_id>/status")
@login_required
@role_required("payroll_clerk")
@csrf_required
def change_employee_status(employee_id):
    db = get_db()
    data = request.get_json(silent=True) or {}
    status = str(data.get("status", "")).strip()
    if status not in ("Active", "Inactive"):
        return jsonify({"success": False, "error": "Status must be Active or Inactive"}), 400
    row = db.execute("SELECT * FROM employees WHERE id = ?", (employee_id,)).fetchone()
    if not row:
        return jsonify({"success": False, "error": "Employee not found"}), 404
    db.execute("UPDATE employees SET status=?, updated_at=CURRENT_TIMESTAMP WHERE id=?", (status, employee_id))
    db.execute(
        "UPDATE users SET is_active=?, updated_at=CURRENT_TIMESTAMP WHERE employee_id=? AND role='employee'",
        (int(status == "Active"), employee_id),
    )
    db.commit()
    audit(db, "employee_status_changed", "employee", employee_id, f"Status changed to {status}")
    updated = db.execute("SELECT * FROM employees WHERE id = ?", (employee_id,)).fetchone()
    return jsonify({"success": True, "employee": employee_dict(updated)})
