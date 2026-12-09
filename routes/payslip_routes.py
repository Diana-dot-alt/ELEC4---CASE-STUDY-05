import io

from flask import Blueprint, jsonify, request, send_file
from reportlab.lib.pagesizes import letter
from reportlab.pdfgen import canvas

from database.db import get_db
from routes.auth_routes import audit, login_required


payslip_bp = Blueprint("payslips", __name__, url_prefix="/api/payslips")


@payslip_bp.get("")
@login_required
def list_payslips():
    from flask import session
    db = get_db()
    if session["role"] == "employee":
        employee_id = session.get("employee_id")
        rows = db.execute(
            """SELECT pi.*, pr.id run_id, pr.run_number, pr.status, pp.name period_name,
                      pp.start_date, pp.end_date,
                      e.employee_number, e.full_name, e.department
               FROM payroll_items pi
               JOIN payroll_runs pr ON pr.id=pi.payroll_run_id
               JOIN payroll_periods pp ON pp.id=pr.period_id
               JOIN employees e ON e.id=pi.employee_id
               WHERE pi.employee_id=? AND pr.status='Approved'
               ORDER BY pr.id DESC""",
            (employee_id,),
        ).fetchall()
    else:
        rows = db.execute(
            """SELECT pi.*, pr.id run_id, pr.run_number, pr.status, pp.name period_name,
                      pp.start_date, pp.end_date,
                      e.employee_number, e.full_name, e.department
               FROM payroll_items pi
               JOIN payroll_runs pr ON pr.id=pi.payroll_run_id
               JOIN payroll_periods pp ON pp.id=pr.period_id
               JOIN employees e ON e.id=pi.employee_id
               WHERE pr.status='Approved'
               ORDER BY pr.id DESC""",
        ).fetchall()
    return jsonify({"success": True, "payslips": [dict(row) for row in rows]})


@payslip_bp.get("/<int:item_id>")
@login_required
def get_payslip(item_id):
    from flask import session
    db = get_db()
    row = db.execute(
        """SELECT pi.*, pr.run_number, pr.status, pp.name period_name,
                  pp.start_date, pp.end_date, e.employee_number, e.full_name, e.department
           FROM payroll_items pi
           JOIN payroll_runs pr ON pr.id=pi.payroll_run_id
           JOIN payroll_periods pp ON pp.id=pr.period_id
           JOIN employees e ON e.id=pi.employee_id
           WHERE pi.id=?""",
        (item_id,),
    ).fetchone()
    if not row:
        return jsonify({"success": False, "error": "Payslip not found"}), 404
    if row["status"] != "Approved":
        return jsonify({"success": False, "error": "Payslip is not finalized"}), 403
    if session["role"] == "employee" and session.get("employee_id") != row["employee_id"]:
        return jsonify({"success": False, "error": "You can only download your own payslip"}), 403

    deductions = db.execute(
        "SELECT code, name, amount FROM payroll_deductions WHERE payroll_item_id=?",
        (item_id,),
    ).fetchall()
    return jsonify({"success": True, "payslip": dict(row), "deductions": [dict(d) for d in deductions]})


@payslip_bp.get("/<int:item_id>/pdf")
@login_required
def payslip_pdf(item_id):
    from flask import session
    db = get_db()
    row = db.execute(
        """SELECT pi.*, pr.run_number, pr.status, pp.name period_name,
                  pp.start_date, pp.end_date, e.employee_number, e.full_name, e.department
           FROM payroll_items pi
           JOIN payroll_runs pr ON pr.id=pi.payroll_run_id
           JOIN payroll_periods pp ON pp.id=pr.period_id
           JOIN employees e ON e.id=pi.employee_id
           WHERE pi.id=?""",
        (item_id,),
    ).fetchone()
    if not row:
        return jsonify({"success": False, "error": "Payslip not found"}), 404
    if row["status"] != "Approved":
        return jsonify({"success": False, "error": "Payslip is not finalized"}), 403
    if session["role"] == "employee" and session.get("employee_id") != row["employee_id"]:
        return jsonify({"success": False, "error": "You can only download your own payslip"}), 403

    deductions = db.execute(
        "SELECT name, amount FROM payroll_deductions WHERE payroll_item_id=?",
        (item_id,),
    ).fetchall()
    buffer = io.BytesIO()
    pdf = canvas.Canvas(buffer, pagesize=letter)
    pdf.setTitle(f"Payslip {row['run_number']} - {row['employee_number']}")
    pdf.drawString(72, 750, "PSU Part-Time Staff Payroll")
    pdf.drawString(72, 732, "Approved payroll statement")
    pdf.drawString(72, 700, f"Employee: {row['full_name']} ({row['employee_number']})")
    pdf.drawString(72, 682, f"Department: {row['department']}")
    pdf.drawString(72, 664, f"Payroll period: {row['period_name']} ({row['start_date']} to {row['end_date']})")
    y = 630
    pdf.drawString(72, y, f"Regular hours: {row['regular_hours']}")
    pdf.drawString(300, y, f"Overtime hours: {row['overtime_hours']}")
    y -= 22
    pdf.drawString(72, y, f"Hourly rate: PHP {row['hourly_rate']}")
    pdf.drawString(300, y, f"Regular pay: PHP {row['regular_pay']}")
    y -= 22
    pdf.drawString(72, y, f"Overtime pay: PHP {row['overtime_pay']}")
    pdf.drawString(300, y, f"Other earnings: PHP {row['other_earnings']}")
    y -= 22
    pdf.drawString(72, y, f"Gross pay: PHP {row['gross_pay']}")
    y -= 35
    pdf.drawString(72, y, "Deductions")
    y -= 20
    for deduction in deductions:
        pdf.drawString(92, y, f"{deduction['name']}: PHP {deduction['amount']}")
        y -= 18
    y -= 10
    pdf.drawString(72, y, f"Total deductions: PHP {row['total_deductions']}")
    y -= 22
    pdf.setFont("Helvetica-Bold", 12)
    pdf.drawString(72, y, f"Net pay: PHP {row['net_pay']}")
    pdf.save()
    buffer.seek(0)
    audit(db, "payslip_downloaded", "payroll_item", item_id)
    return send_file(
        buffer,
        mimetype="application/pdf",
        as_attachment=True,
        download_name=f"payslip-{row['employee_number']}-{row['run_number']}.pdf",
    )
