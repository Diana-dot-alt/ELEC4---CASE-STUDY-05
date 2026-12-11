import csv
import io

from flask import Blueprint, jsonify, request, Response

from database.db import get_db
from routes.auth_routes import audit, login_required, role_required


report_bp = Blueprint("reports", __name__, url_prefix="/api/reports")


@report_bp.get("/payroll-register")
@login_required
@role_required("payroll_clerk", "office_head")
def payroll_register():
    db = get_db()
    run_id = request.args.get("run_id", type=int)
    if not run_id:
        return jsonify({"success": False, "error": "run_id is required"}), 400
    run = db.execute(
        """SELECT pr.*, pp.name period_name, pp.start_date, pp.end_date
           FROM payroll_runs pr JOIN payroll_periods pp ON pp.id=pr.period_id
           WHERE pr.id=?""",
        (run_id,),
    ).fetchone()
    if not run:
        return jsonify({"success": False, "error": "Payroll run not found"}), 404
    rows = db.execute(
        """SELECT pi.*, e.employee_number, e.full_name
           FROM payroll_items pi JOIN employees e ON e.id=pi.employee_id
           WHERE pi.payroll_run_id=? ORDER BY e.full_name""",
        (run_id,),
    ).fetchall()

    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(["Payroll Register", run["period_name"], run["start_date"], run["end_date"]])
    writer.writerow(["Employee Number", "Employee Name", "Regular Hours", "Overtime Hours",
                     "Gross Pay", "Total Deductions", "Net Pay"])
    for row in rows:
        writer.writerow([row["employee_number"], row["full_name"], row["regular_hours"],
                         row["overtime_hours"], row["gross_pay"], row["total_deductions"], row["net_pay"]])
    writer.writerow(["Totals", len(rows), "", "", run["total_gross"], run["total_deductions"], run["total_net"]])
    audit(db, "payroll_register_exported", "payroll_run", run_id)
    return Response(
        "\ufeff" + output.getvalue(),
        mimetype="text/csv",
        headers={"Content-Disposition": f"attachment; filename=payroll-register-{run_id}.csv"},
    )


@report_bp.get("/audit-logs")
@login_required
@role_required("payroll_clerk", "office_head")
def audit_logs():
    db = get_db()
    rows = db.execute(
        """SELECT al.*, u.email actor_email
           FROM audit_logs al LEFT JOIN users u ON u.id=al.user_id
           ORDER BY al.id DESC LIMIT 500"""
    ).fetchall()
    return jsonify({"success": True, "audit_logs": [dict(row) for row in rows]})
