import re
import sqlite3
import uuid
from decimal import Decimal

from flask import Blueprint, current_app, jsonify, request, session

from database.db import get_db
from routes.auth_routes import audit, csrf_required, json_error, login_required, role_required
from services import xendit_service
from services.xendit_service import XenditError


payout_bp = Blueprint("payouts", __name__, url_prefix="/api/payouts")

CHANNELS = {
    "PH_GCASH": "GCash",
    "PH_PAYMAYA": "Maya",
    "PH_BDO": "BDO",
    "PH_BPI": "BPI",
    "PH_MET": "Metrobank",
    "PH_UBP": "UnionBank",
    "PH_LBP": "Landbank",
}
# A payment in one of these states did not (or no longer does) move money.
DEAD_STATUSES = ("FAILED", "CANCELLED", "REVERSED", "REJECTED", "COMPLIANCE_REJECTED")
DEAD_SQL = ",".join(f"'{status}'" for status in DEAD_STATUSES)
# Statuses that will not change any more, so there is nothing to ask Xendit about.
FINAL_STATUSES = ("SUCCEEDED", "DEMO_SUCCEEDED") + DEAD_STATUSES


def xendit_mode():
    if current_app.config.get("XENDIT_DEMO"):
        return "demo"
    key = current_app.config.get("XENDIT_SECRET_KEY", "")
    if not key:
        return "off"
    if key.startswith("xnd_development_"):
        return "test"
    return "live" if current_app.config.get("XENDIT_ALLOW_LIVE") else "off"


def find_item(db, item_id):
    return db.execute(
        """SELECT pi.id, pi.employee_id, pi.net_pay, pr.status, pr.run_number, pr.period_id,
                  e.full_name
           FROM payroll_items pi
           JOIN payroll_runs pr ON pr.id=pi.payroll_run_id
           JOIN employees e ON e.id=pi.employee_id
           WHERE pi.id=?""",
        (item_id,),
    ).fetchone()


def latest_payout(db, item_id):
    row = db.execute(
        "SELECT * FROM payslip_payouts WHERE payroll_item_id=? ORDER BY id DESC LIMIT 1",
        (item_id,),
    ).fetchone()
    return dict(row) if row else None


def save_result(db, payout_id, result):
    db.execute(
        """UPDATE payslip_payouts SET xendit_id=?, status=?, failure_reason=?,
           updated_at=CURRENT_TIMESTAMP WHERE id=?""",
        (result.get("id"), result.get("status", "UNKNOWN"), result.get("failure_code"), payout_id),
    )
    db.commit()


def save_error(db, payout_id, error):
    db.execute(
        """UPDATE payslip_payouts SET status=?, failure_reason=?,
           updated_at=CURRENT_TIMESTAMP WHERE id=?""",
        ("FAILED" if error.definitive else "UNKNOWN", str(error), payout_id),
    )
    db.commit()


def sync_from_xendit(db, payout):
    """Ask Xendit for the current state of a payout and store it. Returns the result or None."""
    secret = current_app.config["XENDIT_SECRET_KEY"]
    if payout["xendit_id"]:
        result = xendit_service.get_payout(secret, payout["xendit_id"])
    else:
        result = xendit_service.find_payout(secret, payout["reference_id"])
    current_app.logger.warning(
        "Xendit sync payout %s (db status %s) -> %s",
        payout["xendit_id"] or payout["reference_id"], payout["status"],
        {k: result.get(k) for k in ("id", "status", "failure_code")} if result else None,
    )
    if result:
        save_result(db, payout["id"], result)
    return result


@payout_bp.get("/payslips/<int:item_id>")
@login_required
@role_required("payroll_clerk")
def payout_details(item_id):
    db = get_db()
    item = find_item(db, item_id)
    if not item:
        return json_error("Payslip not found", 404)
    account = db.execute(
        """SELECT channel_code, account_holder_name, account_number
           FROM employee_payout_accounts WHERE employee_id=?""",
        (item["employee_id"],),
    ).fetchone()
    payout = latest_payout(db, item_id)
    # Opening the dialog also refreshes a payment that is still in progress, so the
    # status does not stay "Processing" until someone clicks Check status.
    if payout and payout["status"] not in FINAL_STATUSES and xendit_mode() in ("test", "live"):
        try:
            sync_from_xendit(db, payout)
            payout = latest_payout(db, item_id)
        except XenditError:
            pass  # Keep the last known status; Check status will show the error.
    return jsonify({
        "success": True,
        "mode": xendit_mode(),
        "channels": CHANNELS,
        "employee_name": item["full_name"],
        "amount": item["net_pay"],
        "account": dict(account) if account else None,
        "payout": payout,
    })


@payout_bp.post("/payslips/<int:item_id>")
@login_required
@role_required("payroll_clerk")
@csrf_required
def pay_payslip(item_id):
    mode = xendit_mode()
    if mode == "off":
        return json_error("Xendit is not set up. Set XENDIT_SECRET_KEY and restart the server.", 503)
    data = request.get_json(silent=True) or {}
    channel = str(data.get("channel_code", "")).strip()
    holder = str(data.get("account_holder_name", "")).strip()
    number = re.sub(r"[\s-]", "", str(data.get("account_number", "")))
    if channel not in CHANNELS:
        return json_error("Choose a bank or e-wallet")
    if not 2 <= len(holder) <= 100:
        return json_error("Enter the account holder name")
    if not re.fullmatch(r"[0-9]{6,20}", number):
        return json_error("Account number must be 6 to 20 digits")

    secret = current_app.config.get("XENDIT_SECRET_KEY", "")
    db = get_db()
    # Lock the database so two requests cannot both pass the duplicate check.
    db.execute("BEGIN IMMEDIATE")
    item = find_item(db, item_id)
    if not item:
        db.rollback()
        return json_error("Payslip not found", 404)
    if item["status"] != "Approved":
        db.rollback()
        return json_error("Only approved payslips can be paid", 409)
    amount = Decimal(item["net_pay"]).quantize(Decimal("0.01"))
    if amount <= 0:
        db.rollback()
        return json_error("Net pay must be greater than zero", 409)

    # Simulated payments never block a real one.
    if mode != "demo":
        db.execute(
            "UPDATE payslip_payouts SET status='CANCELLED' WHERE status='DEMO_SUCCEEDED'"
        )

    # Also block a second payment for the same period through another payroll run.
    existing = db.execute(
        f"""SELECT pp.* FROM payslip_payouts pp
            JOIN payroll_items pi ON pi.id=pp.payroll_item_id
            JOIN payroll_runs pr ON pr.id=pi.payroll_run_id
            WHERE pi.employee_id=? AND pr.period_id=? AND pp.status NOT IN ({DEAD_SQL})""",
        (item["employee_id"], item["period_id"]),
    ).fetchone()

    if existing:
        if mode == "demo" or existing["payroll_item_id"] != item_id or existing["xendit_id"]:
            db.rollback()
            return json_error("This employee already has a payment for this pay period", 409)
        # An earlier attempt has no confirmed result: look it up, then resend the
        # exact same request with the same idempotency key.
        payout_id = existing["id"]
        reference = existing["reference_id"]
        channel, holder, number = (
            existing["channel_code"], existing["account_holder_name"], existing["account_number"]
        )
        amount = Decimal(existing["amount"])
        db.commit()
        retry = True
    else:
        reference = f"payslip-{item_id}-{uuid.uuid4().hex[:12]}"
        try:
            payout_id = db.execute(
                """INSERT INTO payslip_payouts (payroll_item_id, reference_id, channel_code,
                   account_holder_name, account_number, amount, created_by)
                   VALUES (?, ?, ?, ?, ?, ?, ?)""",
                (item_id, reference, channel, holder, number, str(amount), session["user_id"]),
            ).lastrowid
        except sqlite3.IntegrityError:
            db.rollback()
            return json_error("This payslip already has a payment", 409)
        db.execute(
            """INSERT INTO employee_payout_accounts
               (employee_id, channel_code, account_holder_name, account_number)
               VALUES (?, ?, ?, ?)
               ON CONFLICT(employee_id) DO UPDATE SET channel_code=excluded.channel_code,
                   account_holder_name=excluded.account_holder_name,
                   account_number=excluded.account_number, updated_at=CURRENT_TIMESTAMP""",
            (item["employee_id"], channel, holder, number),
        )
        db.commit()  # Record the attempt BEFORE any money can move.
        retry = False

    if mode == "demo":
        save_result(db, payout_id, {"status": "DEMO_SUCCEEDED"})
        audit(db, "payout_simulated", "payroll_item", item_id, f"demo payout PHP {amount}")
        return jsonify({"success": True, "payout": latest_payout(db, item_id)}), 201

    try:
        result = xendit_service.find_payout(secret, reference) if retry else None
    except XenditError as error:
        return json_error(str(error), 502)
    try:
        if result is None:
            result = xendit_service.create_payout(
                secret, reference, channel, holder, number, float(amount),
                f"Salary {item['run_number']}",
            )
    except XenditError as error:
        save_error(db, payout_id, error)
        audit(db, "payout_error", "payroll_item", item_id, str(error))
        return json_error(str(error), 502)

    save_result(db, payout_id, result)
    audit(db, "payout_sent", "payroll_item", item_id, f"{mode} payout {reference} PHP {amount}")
    return jsonify({"success": True, "payout": latest_payout(db, item_id)}), 201


@payout_bp.post("/payslips/<int:item_id>/refresh")
@login_required
@role_required("payroll_clerk")
@csrf_required
def refresh_payout(item_id):
    if xendit_mode() in ("off", "demo"):
        return json_error("Xendit is not set up", 503)
    db = get_db()
    payout = latest_payout(db, item_id)
    if not payout:
        return json_error("No payment to check", 404)
    try:
        sync_from_xendit(db, payout)
    except XenditError as error:
        return json_error(str(error), 502)
    return jsonify({"success": True, "payout": latest_payout(db, item_id)})