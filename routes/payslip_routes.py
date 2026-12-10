import io
import os
from decimal import Decimal
from html import escape

import reportlab
from flask import Blueprint, jsonify, send_file
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_RIGHT
from reportlab.lib.pagesizes import letter
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib.styles import ParagraphStyle
from reportlab.platypus import Flowable, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from database.db import get_db
from routes.auth_routes import audit, login_required


payslip_bp = Blueprint("payslips", __name__, url_prefix="/api/payslips")

_font_dir = os.path.join(os.path.dirname(reportlab.__file__), "fonts")
pdfmetrics.registerFont(TTFont("PayslipVera", os.path.join(_font_dir, "Vera.ttf")))
pdfmetrics.registerFont(TTFont("PayslipVera-Bold", os.path.join(_font_dir, "VeraBd.ttf")))


class PayslipReceiptFooter(Flowable):
    def __init__(self):
        super().__init__()
        self.height = 54

    def wrap(self, available_width, available_height):
        self.width = available_width
        return self.width, self.height

    def draw(self):
        canvas = self.canv
        canvas.saveState()
        canvas.setStrokeColor(colors.HexColor("#dfe6da"))
        canvas.setLineWidth(1)
        canvas.setDash(3, 3)
        canvas.line(0, self.height - 1, self.width, self.height - 1)
        canvas.setDash()

        canvas.setFillColor(colors.HexColor("#405848"))
        canvas.setFont("PayslipVera-Bold", 8)
        canvas.drawString(2, self.height - 18, "PSU Payroll System")
        canvas.setFillColor(colors.HexColor("#7d8b80"))
        canvas.setFont("PayslipVera", 7)
        canvas.drawString(2, self.height - 31, "Computer-generated pay statement")

        canvas.saveState()
        canvas.translate(self.width - 48, 20)
        canvas.rotate(-4)
        canvas.setStrokeColor(colors.HexColor("#769981"))
        canvas.setFillColor(colors.HexColor("#55785f"))
        canvas.setLineWidth(1.5)
        canvas.ellipse(-44, -14, 44, 14, stroke=1, fill=0)
        canvas.setFont("PayslipVera-Bold", 7)
        canvas.drawCentredString(0, 2, "APPROVED")
        canvas.setFont("PayslipVera", 6)
        canvas.drawCentredString(0, -7, "Payroll Office")
        canvas.restoreState()
        canvas.restoreState()


def _payslip_styles():
    return {
        "eyebrow": ParagraphStyle(
            "PayslipEyebrow", fontName="PayslipVera-Bold", fontSize=7,
            leading=9, textColor=colors.HexColor("#8290a4"),
        ),
        "period": ParagraphStyle(
            "PayslipPeriod", fontName="PayslipVera-Bold", fontSize=17,
            leading=21, textColor=colors.HexColor("#25364e"),
        ),
        "date": ParagraphStyle(
            "PayslipDate", fontName="PayslipVera", fontSize=8,
            leading=10, textColor=colors.HexColor("#718097"),
        ),
        "run": ParagraphStyle(
            "PayslipRun", fontName="PayslipVera-Bold", fontSize=8,
            leading=10, alignment=TA_CENTER, textColor=colors.HexColor("#4a9a70"),
        ),
        "field_label": ParagraphStyle(
            "PayslipFieldLabel", fontName="PayslipVera", fontSize=7,
            leading=9, textColor=colors.HexColor("#8d99a9"),
        ),
        "field_value": ParagraphStyle(
            "PayslipFieldValue", fontName="PayslipVera-Bold", fontSize=9,
            leading=12, textColor=colors.HexColor("#44536a"),
        ),
        "section": ParagraphStyle(
            "PayslipSection", fontName="PayslipVera-Bold", fontSize=9,
            leading=12, textColor=colors.HexColor("#35465e"),
        ),
        "currency_label": ParagraphStyle(
            "PayslipCurrencyLabel", fontName="PayslipVera-Bold", fontSize=7,
            leading=9, alignment=TA_RIGHT, textColor=colors.HexColor("#8b97a8"),
        ),
        "line_label": ParagraphStyle(
            "PayslipLineLabel", fontName="PayslipVera", fontSize=8,
            leading=11, textColor=colors.HexColor("#65748a"),
        ),
        "deduction_label": ParagraphStyle(
            "PayslipDeductionLabel", fontName="PayslipVera", fontSize=8,
            leading=11, textColor=colors.HexColor("#8793a4"),
        ),
        "amount": ParagraphStyle(
            "PayslipAmount", fontName="PayslipVera-Bold", fontSize=8,
            leading=11, alignment=TA_RIGHT, textColor=colors.HexColor("#44536a"),
        ),
        "total_label": ParagraphStyle(
            "PayslipTotalLabel", fontName="PayslipVera-Bold", fontSize=8,
            leading=11, textColor=colors.HexColor("#65748a"),
        ),
        "net_label": ParagraphStyle(
            "PayslipNetLabel", fontName="PayslipVera-Bold", fontSize=8,
            leading=11, textColor=colors.HexColor("#31533e"),
        ),
        "net_amount": ParagraphStyle(
            "PayslipNetAmount", fontName="PayslipVera-Bold", fontSize=16,
            leading=20, alignment=TA_RIGHT, textColor=colors.HexColor("#244a38"),
        ),
    }


def _payslip_paragraph(value, style):
    return Paragraph(escape(str(value)), style)


def _payslip_amount(value):
    return f"₱{Decimal(str(value or 0)):,.2f}"


def _draw_payslip_page(canvas, document):
    canvas.saveState()
    canvas.setFillColor(colors.HexColor("#fffef8"))
    canvas.setStrokeColor(colors.HexColor("#dfe5dc"))
    canvas.rect(18, 18, letter[0] - 36, letter[1] - 36, stroke=1, fill=1)
    canvas.restoreState()


def _build_payslip_pdf(row, deductions):
    buffer = io.BytesIO()
    document = SimpleDocTemplate(
        buffer,
        pagesize=letter,
        leftMargin=38,
        rightMargin=38,
        topMargin=38,
        bottomMargin=38,
        title=f"Payslip {row['run_number']} - {row['employee_number']}",
        author="PSU Payroll System",
    )
    styles = _payslip_styles()
    available_width = document.width
    half_width = available_width / 2

    run_badge = Table(
        [[_payslip_paragraph(row["run_number"], styles["run"])]],
        colWidths=[94],
    )
    run_badge.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#eaf7f0")),
        ("BOX", (0, 0), (-1, -1), 0, colors.white),
        ("LEFTPADDING", (0, 0), (-1, -1), 7),
        ("RIGHTPADDING", (0, 0), (-1, -1), 7),
        ("TOPPADDING", (0, 0), (-1, -1), 7),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 7),
    ]))
    period_content = [
        _payslip_paragraph("PAY PERIOD", styles["eyebrow"]),
        Spacer(1, 4),
        _payslip_paragraph(row["period_name"], styles["period"]),
        _payslip_paragraph(
            f"{row['start_date']} – {row['end_date']}",
            styles["date"],
        ),
    ]
    period_table = Table([[period_content, run_badge]], colWidths=[available_width - 102, 102])
    period_table.setStyle(TableStyle([
        ("VALIGN", (0, 0), (-1, -1), "BOTTOM"),
        ("LEFTPADDING", (0, 0), (-1, -1), 0),
        ("RIGHTPADDING", (0, 0), (-1, -1), 0),
        ("TOPPADDING", (0, 0), (-1, -1), 0),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 0),
        ("ALIGN", (1, 0), (1, 0), "RIGHT"),
    ]))

    def employee_card(label, value):
        card = Table(
            [[_payslip_paragraph(label, styles["field_label"])],
             [_payslip_paragraph(value, styles["field_value"])]],
            colWidths=[half_width - 8],
        )
        card.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#fbfcfe")),
            ("BOX", (0, 0), (-1, -1), 0.6, colors.HexColor("#edf0f5")),
            ("LEFTPADDING", (0, 0), (-1, -1), 9),
            ("RIGHTPADDING", (0, 0), (-1, -1), 9),
            ("TOPPADDING", (0, 0), (-1, -1), 7),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 7),
        ]))
        return card

    employee_grid = Table(
        [[employee_card("Employee", row["full_name"]),
          employee_card("Employee ID", row["employee_number"])],
         [employee_card("Position", "Part-time staff"),
          employee_card("Hourly rate", _payslip_amount(row["hourly_rate"]))]],
        colWidths=[half_width, half_width],
    )
    employee_grid.setStyle(TableStyle([
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LEFTPADDING", (0, 0), (-1, -1), 0),
        ("RIGHTPADDING", (0, 0), (-1, -1), 0),
        ("TOPPADDING", (0, 0), (-1, -1), 0),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 7),
    ]))

    line_rows = [[
        _payslip_paragraph("Earnings and deductions", styles["section"]),
        _payslip_paragraph("PHP", styles["currency_label"]),
    ]]
    line_rows.extend([
        [_payslip_paragraph("Regular hours", styles["line_label"]),
         _payslip_paragraph(f"{Decimal(str(row['regular_hours'] or 0)):,.2f}", styles["amount"])],
        [_payslip_paragraph("Overtime hours", styles["line_label"]),
         _payslip_paragraph(f"{Decimal(str(row['overtime_hours'] or 0)):,.2f}", styles["amount"])],
        [_payslip_paragraph("Gross pay", styles["line_label"]),
         _payslip_paragraph(_payslip_amount(row["gross_pay"]), styles["amount"])],
    ])
    if deductions:
        line_rows.extend([
            [_payslip_paragraph(item["name"], styles["deduction_label"]),
             _payslip_paragraph(_payslip_amount(item["amount"]), styles["amount"])]
            for item in deductions
        ])
    else:
        line_rows.append([
            _payslip_paragraph("No deductions", styles["deduction_label"]),
            _payslip_paragraph(_payslip_amount(0), styles["amount"]),
        ])
    line_rows.append([
        _payslip_paragraph("Total deductions", styles["total_label"]),
        _payslip_paragraph(_payslip_amount(row["total_deductions"]), styles["amount"]),
    ])

    earnings_table = Table(
        line_rows,
        colWidths=[available_width - 130, 130],
        repeatRows=1,
    )
    earnings_style = [
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#f8faff")),
        ("BOX", (0, 0), (-1, -1), 0.7, colors.HexColor("#e9edf3")),
        ("LINEBELOW", (0, 0), (-1, 0), 0.6, colors.HexColor("#edf0f5")),
        ("LINEBELOW", (0, 1), (-1, -2), 0.4, colors.HexColor("#f0f2f6")),
        ("BACKGROUND", (0, -1), (-1, -1), colors.HexColor("#fbfcfe")),
        ("LEFTPADDING", (0, 0), (-1, -1), 12),
        ("RIGHTPADDING", (0, 0), (-1, -1), 12),
        ("TOPPADDING", (0, 0), (-1, 0), 9),
        ("BOTTOMPADDING", (0, 0), (-1, 0), 9),
        ("TOPPADDING", (0, 1), (-1, -1), 7),
        ("BOTTOMPADDING", (0, 1), (-1, -1), 7),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
    ]
    earnings_table.setStyle(TableStyle(earnings_style))

    net_pay = Table(
        [[_payslip_paragraph("NET PAY", styles["net_label"]),
          _payslip_paragraph(_payslip_amount(row["net_pay"]), styles["net_amount"])]],
        colWidths=[available_width - 150, 150],
    )
    net_pay.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#edf4ed")),
        ("BOX", (0, 0), (-1, -1), 0.7, colors.HexColor("#cbd9cd")),
        ("LEFTPADDING", (0, 0), (-1, -1), 12),
        ("RIGHTPADDING", (0, 0), (-1, -1), 12),
        ("TOPPADDING", (0, 0), (-1, -1), 9),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 9),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
    ]))

    document.build(
        [
            period_table,
            Spacer(1, 14),
            employee_grid,
            Spacer(1, 2),
            earnings_table,
            Spacer(1, 12),
            net_pay,
            Spacer(1, 12),
            PayslipReceiptFooter(),
        ],
        onFirstPage=_draw_payslip_page,
        onLaterPages=_draw_payslip_page,
    )
    buffer.seek(0)
    return buffer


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
    buffer = _build_payslip_pdf(row, deductions)
    audit(db, "payslip_downloaded", "payroll_item", item_id)
    return send_file(
        buffer,
        mimetype="application/pdf",
        as_attachment=True,
        download_name=f"payslip-{row['employee_number']}-{row['run_number']}.pdf",
    )
