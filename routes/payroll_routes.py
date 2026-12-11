import json
from decimal import Decimal

from flask import Blueprint, jsonify, request

from database.db import get_db
from routes.auth_routes import audit, csrf_required, login_required, role_required
from services.payroll_calculator import (
    FixedPayrollRule,
    PayrollCalculator,
    PercentagePayrollRule,
)
from services.deduction_service import ConfiguredDeductionRule


payroll_bp = Blueprint("payroll", __name__, url_prefix="/api/payroll-runs")


@payroll_bp.get("")
@login_required
@role_required("payroll_clerk", "office_head")
def list_runs():
    db = get_db()
    rows = db.execute(
        """SELECT pr.*, pp.name period_name, pp.start_date, pp.end_date,
                  rs.name rate_set_name, creator.username created_by_username,
                  (SELECT COUNT(*) FROM payroll_items pi WHERE pi.payroll_run_id=pr.id) employee_count
           FROM payroll_runs pr
           JOIN payroll_periods pp ON pp.id = pr.period_id
           JOIN payroll_rate_sets rs ON rs.id = pr.rate_set_id
           JOIN users creator ON creator.id = pr.created_by
           ORDER BY pr.id DESC"""
    ).fetchall()
    return jsonify({"success": True, "payroll_runs": [dict(row) for row in rows]})


@payroll_bp.post("")
@login_required
@role_required("payroll_clerk")
@csrf_required
def create_run():
    data = request.get_json(silent=True) or {}
    period_id = data.get("period_id")
    rate_set_id = data.get("rate_set_id")
    if not period_id or not rate_set_id:
        return jsonify({"success": False, "error": "period_id and rate_set_id are required"}), 400

    db = get_db()
    period = db.execute("SELECT * FROM payroll_periods WHERE id = ?", (period_id,)).fetchone()
    rate_set = db.execute("SELECT * FROM payroll_rate_sets WHERE id = ?", (rate_set_id,)).fetchone()
    if not period or not rate_set:
        return jsonify({"success": False, "error": "Payroll period or rate set not found"}), 404
    if period["status"] != "Open":
        return jsonify({"success": False, "error": "Payroll period is closed"}), 409
    if not rate_set["verified"] or rate_set["status"] != "Active":
        return jsonify({"success": False, "error": "Payroll cannot run without an active, verified rate set"}), 409
    if rate_set["effective_from"] > period["start_date"] or (
        rate_set["effective_to"] and rate_set["effective_to"] < period["end_date"]
    ):
        return jsonify({"success": False, "error": "The verified rate set does not cover the full payroll period"}), 409
    if db.execute("SELECT COUNT(*) FROM time_records WHERE work_date BETWEEN ? AND ?", (period["start_date"], period["end_date"])).fetchone()[0] == 0:
        return jsonify({"success": False, "error": "No time records exist for this payroll period"}), 400

    overtime = db.execute("SELECT * FROM overtime_rules WHERE rate_set_id = ? LIMIT 1", (rate_set_id,)).fetchone()
    if not overtime or not overtime["verified"]:
        return jsonify({"success": False, "error": "A verified overtime rule is required"}), 409
    rule_rows = db.execute(
        "SELECT * FROM deduction_rules WHERE rate_set_id = ?",
        (rate_set_id,),
    ).fetchall()
    if not rule_rows or any(not row["verified"] for row in rule_rows):
        return jsonify({"success": False, "error": "All deduction rules must be verified before payroll can run"}), 409

    rules = []
    for row in rule_rows:
        if row["calculation_method"] == "percent":
            raw_rule = PercentagePayrollRule(row["value"], row["threshold"], row["cap"])
        elif row["calculation_method"] == "fixed":
            raw_rule = FixedPayrollRule(row["value"], row["threshold"], row["cap"])
        else:
            return jsonify({"success": False, "error": "Unsupported deduction calculation method"}), 400
        configured_rule = ConfiguredDeductionRule(row["code"], row["name"], raw_rule)
        configured_rule.code = row["code"]
        configured_rule.name = row["name"]
        rules.append(configured_rule)

    employees = db.execute(
        """SELECT DISTINCT e.* FROM employees e
           JOIN time_records tr ON tr.employee_id = e.id
           WHERE tr.work_date BETWEEN ? AND ? AND e.status='Active'""",
        (period["start_date"], period["end_date"]),
    ).fetchall()
    if not employees:
        return jsonify({"success": False, "error": "No active employees have time records for this payroll period"}), 400

    run_number = f"PR-{period['start_date'][:4]}-{int(db.execute('SELECT COUNT(*) FROM payroll_runs').fetchone()[0]) + 1:03d}"
    from flask import session
    cursor = db.execute(
        "INSERT INTO payroll_runs (run_number, period_id, rate_set_id, status, created_by) VALUES (?, ?, ?, 'Draft', ?)",
        (run_number, period_id, rate_set_id, session["user_id"]),
    )
    run_id = cursor.lastrowid

    calculator = PayrollCalculator(overtime["multiplier"], overtime["threshold_hours"], rules)
    snapshot_items = []
    total_gross = Decimal("0")
    total_deductions = Decimal("0")
    total_net = Decimal("0")
    for employee in employees:
        records = db.execute(
            "SELECT * FROM time_records WHERE employee_id=? AND work_date BETWEEN ? AND ?",
            (employee["id"], period["start_date"], period["end_date"]),
        ).fetchall()
        threshold_hours = Decimal(overtime["threshold_hours"])
        calculation_records = []
        for record in records:
            start_minutes = int(record["time_in"][:2]) * 60 + int(record["time_in"][3:])
            end_minutes = int(record["time_out"][:2]) * 60 + int(record["time_out"][3:])
            duration_minutes = end_minutes - start_minutes - record["break_minutes"]
            if duration_minutes <= 0:
                db.rollback()
                return jsonify({"success": False, "error": "A time record has an invalid shift duration"}), 409
            total_hours = Decimal(duration_minutes) / Decimal("60")
            regular_hours = min(total_hours, threshold_hours)
            overtime_hours = max(total_hours - threshold_hours, Decimal("0"))
            calculation_records.append({
                **dict(record),
                "regular_hours": str(regular_hours),
                "overtime_hours": str(overtime_hours),
            })
        result = calculator.calculate_employee(employee, calculation_records)
        item_cursor = db.execute(
            """INSERT INTO payroll_items
               (payroll_run_id, employee_id, regular_hours, overtime_hours, hourly_rate,
                regular_pay, overtime_pay, other_earnings, gross_pay, total_deductions, net_pay,
                calculation_breakdown)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (run_id, employee["id"], result["regular_hours"], result["overtime_hours"],
             result["hourly_rate"], result["regular_pay"], result["overtime_pay"],
             result["other_earnings"], result["gross_pay"], result["total_deductions"],
             result["net_pay"], json.dumps(result)),
        )
        for deduction in result["deductions"]:
            db.execute(
                "INSERT INTO payroll_deductions (payroll_item_id, code, name, amount) VALUES (?, ?, ?, ?)",
                (item_cursor.lastrowid, deduction["code"], deduction["name"], deduction["amount"]),
            )
        snapshot_items.append({"employee_id": employee["id"], **result})
        total_gross += Decimal(result["gross_pay"])
        total_deductions += Decimal(result["total_deductions"])
        total_net += Decimal(result["net_pay"])

    db.execute(
        """UPDATE payroll_runs SET total_gross=?, total_deductions=?, total_net=?, calculation_snapshot=? WHERE id=?""",
        (str(total_gross), str(total_deductions), str(total_net), json.dumps(snapshot_items), run_id),
    )
    db.commit()
    audit(db, "payroll_run_created", "payroll_run", run_id, run_number)
    return jsonify({"success": True, "payroll_run": get_run_dict(db, run_id)}), 201


def get_run_dict(db, run_id):
    row = db.execute(
        """SELECT pr.*, pp.name period_name, pp.start_date, pp.end_date,
                  rs.name rate_set_name, creator.username created_by_username
           FROM payroll_runs pr
           JOIN payroll_periods pp ON pp.id=pr.period_id
           JOIN payroll_rate_sets rs ON rs.id=pr.rate_set_id
           JOIN users creator ON creator.id=pr.created_by
           WHERE pr.id=?""",
        (run_id,),
    ).fetchone()
    if not row:
        return None
    items = db.execute(
        """SELECT pi.*, e.employee_number, e.full_name, e.department
           FROM payroll_items pi JOIN employees e ON e.id=pi.employee_id
           WHERE pi.payroll_run_id=? ORDER BY e.full_name""",
        (run_id,),
    ).fetchall()
    review_note = db.execute(
        """SELECT details FROM audit_logs
           WHERE entity_type='payroll_run' AND entity_id=? AND action='payroll_rejected'
           ORDER BY id DESC LIMIT 1""",
        (run_id,),
    ).fetchone()
    return {
        **dict(row),
        "items": [dict(item) for item in items],
        "employee_count": len(items),
        "review_note": review_note["details"] if review_note else None,
    }


@payroll_bp.get("/<int:run_id>")
@login_required
@role_required("payroll_clerk", "office_head")
def get_run(run_id):
    db = get_db()
    run = get_run_dict(db, run_id)
    if not run:
        return jsonify({"success": False, "error": "Payroll run not found"}), 404
    return jsonify({"success": True, "payroll_run": run})


@payroll_bp.post("/<int:run_id>/submit")
@login_required
@role_required("payroll_clerk")
@csrf_required
def submit_run(run_id):
    db = get_db()
    row = db.execute("SELECT * FROM payroll_runs WHERE id=?", (run_id,)).fetchone()
    if not row:
        return jsonify({"success": False, "error": "Payroll run not found"}), 404
    if row["status"] != "Draft":
        return jsonify({"success": False, "error": "Only draft runs can be submitted"}), 409
    db.execute("UPDATE payroll_runs SET status='Submitted', submitted_at=CURRENT_TIMESTAMP WHERE id=?", (run_id,))
    db.commit()
    audit(db, "payroll_submitted", "payroll_run", run_id)
    return jsonify({"success": True, "payroll_run": get_run_dict(db, run_id)})


@payroll_bp.post("/<int:run_id>/approve")
@login_required
@role_required("payroll_clerk", "office_head")
@csrf_required
def approve_run(run_id):
    db = get_db()
    row = db.execute("SELECT * FROM payroll_runs WHERE id=?", (run_id,)).fetchone()
    if not row:
        return jsonify({"success": False, "error": "Payroll run not found"}), 404
    if row["status"] != "Submitted":
        return jsonify({"success": False, "error": "Only submitted runs can be approved"}), 409
    from flask import session
    db.execute(
        "UPDATE payroll_runs SET status='Approved', reviewed_by=?, decided_at=CURRENT_TIMESTAMP WHERE id=?",
        (session["user_id"], run_id),
    )
    db.commit()
    audit(db, "payroll_approved", "payroll_run", run_id)
    return jsonify({"success": True, "payroll_run": get_run_dict(db, run_id)})


@payroll_bp.post("/<int:run_id>/reject")
@login_required
@role_required("payroll_clerk", "office_head")
@csrf_required
def reject_run(run_id):
    db = get_db()
    row = db.execute("SELECT * FROM payroll_runs WHERE id=?", (run_id,)).fetchone()
    if not row:
        return jsonify({"success": False, "error": "Payroll run not found"}), 404
    if row["status"] != "Submitted":
        return jsonify({"success": False, "error": "Only submitted runs can be rejected"}), 409
    data = request.get_json(silent=True) or {}
    reason = str(data.get("reason", "")).strip()
    if len(reason) < 10:
        return jsonify({"success": False, "error": "Provide a rejection reason with at least 10 characters"}), 400
    from flask import session
    db.execute(
        "UPDATE payroll_runs SET status='Rejected', reviewed_by=?, decided_at=CURRENT_TIMESTAMP WHERE id=?",
        (session["user_id"], run_id),
    )
    db.commit()
    audit(db, "payroll_rejected", "payroll_run", run_id, reason)
    return jsonify({"success": True, "payroll_run": get_run_dict(db, run_id)})


@payroll_bp.post("/<int:run_id>/reverse")
@login_required
@role_required("payroll_clerk", "office_head")
@csrf_required
def reverse_run(run_id):
    db = get_db()
    db.execute("BEGIN IMMEDIATE")
    row = db.execute("SELECT * FROM payroll_runs WHERE id=?", (run_id,)).fetchone()
    if not row:
        return jsonify({"success": False, "error": "Payroll run not found"}), 404
    if db.execute(
        """SELECT 1 FROM payslip_payouts po JOIN payroll_items pi ON pi.id=po.payroll_item_id
           WHERE pi.payroll_run_id=?
             AND po.status NOT IN ('FAILED','CANCELLED','REVERSED','REJECTED','COMPLIANCE_REJECTED','DEMO_SUCCEEDED')""",
        (run_id,),
    ).fetchone():
        return jsonify({"success": False, "error": "This run already has salary payments and cannot be reversed"}), 409
    if row["status"] != "Approved":
        return jsonify({"success": False, "error": "Only approved runs can be reversed"}), 409
    db.execute("UPDATE payroll_runs SET status='Reversed' WHERE id=?", (run_id,))
    db.commit()
    audit(db, "payroll_reversed", "payroll_run", run_id)
    return jsonify({"success": True, "payroll_run": get_run_dict(db, run_id)})
