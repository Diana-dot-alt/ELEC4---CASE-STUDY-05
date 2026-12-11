import secrets

from flask import Blueprint, jsonify, request, session
from werkzeug.security import check_password_hash, generate_password_hash

from database.db import get_db


auth_bp = Blueprint("auth", __name__, url_prefix="/api")


def json_error(message, status=400):
    return jsonify({"success": False, "error": message}), status


def audit(db, action, entity_type=None, entity_id=None, details=None):
    db.execute(
        "INSERT INTO audit_logs (user_id, action, entity_type, entity_id, details, ip_address) VALUES (?, ?, ?, ?, ?, ?)",
        (session.get("user_id"), action, entity_type, entity_id, details,
         request.remote_addr if request else None),
    )
    db.commit()


def csrf_required(view):
    from functools import wraps

    @wraps(view)
    def wrapped(*args, **kwargs):
        if request.method in {"POST", "PUT", "PATCH", "DELETE"}:
            supplied = request.headers.get("X-CSRF-Token") or request.form.get("csrf_token")
            if not supplied or supplied != session.get("csrf_token"):
                return json_error("Invalid or missing CSRF token", 403)
        return view(*args, **kwargs)
    return wrapped


def login_required(view):
    from functools import wraps

    @wraps(view)
    def wrapped(*args, **kwargs):
        if not session.get("user_id"):
            return json_error("Authentication required", 401)
        user = get_db().execute(
            "SELECT role, employee_id, is_active FROM users WHERE id = ?",
            (session["user_id"],),
        ).fetchone()
        if not user or not user["is_active"]:
            session.clear()
            return json_error("Authentication required", 401)
        session["role"] = user["role"]
        session["employee_id"] = user["employee_id"]
        return view(*args, **kwargs)
    return wrapped


def role_required(*roles):
    def decorator(view):
        from functools import wraps

        @wraps(view)
        def wrapped(*args, **kwargs):
            if not session.get("user_id"):
                return json_error("Authentication required", 401)
            if session.get("role") not in roles:
                return json_error("You do not have permission to perform this action", 403)
            return view(*args, **kwargs)
        return wrapped
    return decorator


@auth_bp.get("/me")
def me():
    if not session.get("user_id"):
        return jsonify({
            "success": True,
            "authenticated": False,
            "csrf_token": session["csrf_token"],
            "user": None,
        })
    db = get_db()
    user = db.execute(
        "SELECT id, username, email, role, employee_id, is_active FROM users WHERE id = ?",
        (session["user_id"],),
    ).fetchone()
    if not user or not user["is_active"]:
        session.clear()
        return jsonify({"success": True, "authenticated": False, "user": None})
    session["role"] = user["role"]
    session["employee_id"] = user["employee_id"]
    user_data = dict(user)
    user_data.pop("is_active", None)
    employee = None
    if user["role"] == "employee" and user["employee_id"]:
        employee_row = db.execute(
            """SELECT employee_number, full_name, email, department, position,
                      hourly_rate, status
               FROM employees WHERE id=?""",
            (user["employee_id"],),
        ).fetchone()
        if employee_row:
            employee = dict(employee_row)
    return jsonify({
        "success": True,
        "authenticated": True,
        "csrf_token": session["csrf_token"],
        "user": user_data,
        "employee": employee,
    })


@auth_bp.post("/login")
@csrf_required
def login():
    data = request.get_json(silent=True) or request.form
    email = str(data.get("email", "")).strip().lower()
    password = str(data.get("password", ""))
    if not email or not password:
        return json_error("Email and password are required", 400)
    if "@" not in email:
        return json_error("Enter a valid email address", 400)

    db = get_db()
    user = db.execute(
        "SELECT * FROM users WHERE LOWER(email) = ? AND is_active = 1",
        (email,),
    ).fetchone()
    if not user or not check_password_hash(user["password_hash"], password):
        audit(db, "login_failed", details=f"Email: {email}")
        return json_error("Invalid email or password", 401)

    if data.get("admin_login") and user["role"] != "payroll_clerk":
        audit(db, "login_denied", details=f"Admin login attempted by {email}")
        return json_error("This account cannot access employee management", 403)

    session.clear()
    session["csrf_token"] = secrets.token_hex(32)
    session.permanent = str((request.get_json(silent=True) or {}).get("remember", False)).lower() == "true"
    session["user_id"] = user["id"]
    session["role"] = user["role"]
    session["username"] = user["username"]
    session["employee_id"] = user["employee_id"]
    audit(db, "login_success")
    return jsonify({
        "success": True,
        "csrf_token": session["csrf_token"],
        "user": {
            "id": user["id"],
            "username": user["username"],
            "email": user["email"],
            "role": user["role"],
            "employee_id": user["employee_id"],
        },
    })


@auth_bp.post("/account/password")
@login_required
@csrf_required
def change_password():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return json_error("A valid JSON request is required", 400)

    current_password = data.get("current_password")
    new_password = data.get("new_password")
    confirm_password = data.get("confirm_password")
    if not all(isinstance(value, str) for value in (current_password, new_password, confirm_password)):
        return json_error("Current password, new password, and confirmation are required", 400)
    if not current_password or not new_password or not confirm_password:
        return json_error("Current password, new password, and confirmation are required", 400)
    if len(new_password) < 12 or len(new_password) > 128:
        return json_error("New password must be between 12 and 128 characters", 400)
    if new_password != confirm_password:
        return json_error("New password and confirmation do not match", 400)
    if new_password == current_password:
        return json_error("New password must be different from the current password", 400)

    db = get_db()
    user = db.execute(
        "SELECT password_hash FROM users WHERE id = ? AND is_active = 1",
        (session["user_id"],),
    ).fetchone()
    if not user:
        session.clear()
        return json_error("Authentication required", 401)
    if not check_password_hash(user["password_hash"], current_password):
        return json_error("Current password is incorrect", 400)

    db.execute(
        "UPDATE users SET password_hash = ? WHERE id = ?",
        (generate_password_hash(new_password), session["user_id"]),
    )
    audit(db, "password_changed", "user", session["user_id"])
    return jsonify({"success": True, "message": "Password updated successfully"})


@auth_bp.post("/logout")
def logout():
    if session.get("user_id"):
        audit(get_db(), "logout")
    session.clear()
    return jsonify({"success": True, "message": "Logged out"})
