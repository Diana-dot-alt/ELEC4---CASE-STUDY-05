"""Draws the payslip PDF with the same layout as the on-screen pay statement."""
import io
from decimal import Decimal
from pathlib import Path

from reportlab.lib.colors import HexColor, white
from reportlab.lib.pagesizes import letter
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen import canvas


NAVY, INK, MUTED = HexColor("#12233f"), HexColor("#22344f"), HexColor("#7d8a9e")
LINE, SOFT, EYEBROW = HexColor("#e3e8f0"), HexColor("#f8fafd"), HexColor("#6d84b4")
GREEN, GREEN_BG, GREEN_LINE = HexColor("#2f6a4c"), HexColor("#edf5ee"), HexColor("#cfdfd3")
LEFT, RIGHT = 72, 540


def _fonts():
    """Use a font that has the peso sign; otherwise fall back to 'PHP'."""
    candidates = [
        ("C:/Windows/Fonts/segoeui.ttf", "C:/Windows/Fonts/segoeuib.ttf"),
        ("C:/Windows/Fonts/arial.ttf", "C:/Windows/Fonts/arialbd.ttf"),
        ("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
         "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"),
    ]
    for regular, bold in candidates:
        if Path(regular).exists() and Path(bold).exists():
            font = TTFont("Slip", regular)
            bold_font = TTFont("Slip-Bold", bold)
            if all(0x20B1 in f.face.charToGlyph for f in (font, bold_font)):
                pdfmetrics.registerFont(font)
                pdfmetrics.registerFont(bold_font)
                return "Slip", "Slip-Bold", "\u20b1"
    return "Helvetica", "Helvetica-Bold", "PHP "


def build_payslip_pdf(row, deductions):
    regular, bold, peso = _fonts()
    buffer = io.BytesIO()
    pdf = canvas.Canvas(buffer, pagesize=letter)
    pdf.setTitle(f"Payslip {row['run_number']} - {row['employee_number']}")

    def money(value):
        return f"{peso}{Decimal(value):,.2f}"

    def text(x, y, value, size=10, font=regular, color=INK, width=None, right=False):
        value = str(value)
        while width and size > 6 and pdf.stringWidth(value, font, size) > width:
            size -= 0.5
        pdf.setFont(font, size)
        pdf.setFillColor(color)
        (pdf.drawRightString if right else pdf.drawString)(x, y, value)

    def box(x, y, w, h, fill, stroke, radius=5):
        pdf.setFillColor(fill)
        pdf.setStrokeColor(stroke)
        pdf.roundRect(x, y, w, h, radius, fill=1, stroke=1)

    def rule(y, dashed=False):
        pdf.setStrokeColor(LINE)
        pdf.setLineWidth(1.5 if dashed else 1)
        pdf.setDash(5, 4) if dashed else pdf.setDash()
        pdf.line(LEFT, y, RIGHT, y)
        pdf.setDash()
        pdf.setLineWidth(1)

    # Header
    box(LEFT, 710, 32, 32, NAVY, NAVY, 6)
    text(LEFT + 11, 721, "P", 15, bold, white)
    text(LEFT + 44, 729, "PSU Part-Time Staff Payroll", 12, bold)
    text(LEFT + 44, 713, "Approved employee pay statement", 10, color=MUTED)
    rule(692, dashed=True)

    # Pay period and run number
    text(LEFT, 668, "PAY PERIOD", 9, bold, EYEBROW)
    text(LEFT, 648, row["period_name"], 14, bold, width=360)
    text(LEFT, 632, f"{row['start_date']} \u2013 {row['end_date']}", 10, color=MUTED)
    pill = pdf.stringWidth(row["run_number"], bold, 9) + 18
    box(RIGHT - pill, 638, pill, 20, GREEN_BG, GREEN_BG, 4)
    text(RIGHT - 9, 645, row["run_number"], 9, bold, GREEN, right=True)

    # Employee details
    cells = [
        (LEFT, 578, "Employee", row["full_name"]),
        (310, 578, "Employee ID", row["employee_number"]),
        (LEFT, 532, "Hourly rate", money(row["hourly_rate"])),
    ]
    for x, y, label, value in cells:
        box(x, y, 230, 40, SOFT, LINE)
        text(x + 10, y + 24, label, 9, color=MUTED)
        text(x + 10, y + 9, value, 10, bold, width=210)

    # Earnings and deductions
    lines = [
        ("Regular hours", f"{Decimal(row['regular_hours']):,.2f}"),
        ("Overtime hours", f"{Decimal(row['overtime_hours']):,.2f}"),
        ("Gross pay", money(row["gross_pay"])),
    ] + [(item["name"], money(item["amount"])) for item in deductions]
    lines.append(("Total deductions", money(row["total_deductions"])))

    def section_heading(y):
        box(LEFT, y, RIGHT - LEFT, 30, SOFT, LINE, 0)
        text(LEFT + 10, y + 11, "Earnings and deductions", 11, bold)
        text(RIGHT - 10, y + 11, "PHP", 9, bold, MUTED, right=True)

    section_heading(486)
    y = 486
    for index, (label, value) in enumerate(lines):
        if y - 24 < 60:
            pdf.showPage()
            section_heading(710)
            y = 710
        y -= 24
        last = index == len(lines) - 1
        box(LEFT, y, RIGHT - LEFT, 24, SOFT if last else white, LINE, 0)
        text(LEFT + 10, y + 8, label, 10, bold if last else regular, INK if last else MUTED, width=330)
        text(RIGHT - 10, y + 8, value, 10, bold, right=True)

    if y < 190:
        pdf.showPage()
        y = 730

    # Net pay
    y -= 56
    box(LEFT, y, RIGHT - LEFT, 44, GREEN_BG, GREEN_LINE)
    text(LEFT + 12, y + 17, "NET PAY", 10, bold, GREEN)
    text(RIGHT - 12, y + 14, money(row["net_pay"]), 18, bold, GREEN, right=True)

    # Footer and approval stamp
    y -= 18
    rule(y, dashed=True)
    text(LEFT, y - 30, "PSU Payroll System", 9, bold)
    text(LEFT, y - 45, "Computer-generated pay statement", 9, color=MUTED)
    pdf.saveState()
    pdf.translate(RIGHT - 52, y - 36)
    pdf.rotate(5)
    pdf.setStrokeColor(GREEN)
    pdf.setLineWidth(1.5)
    pdf.ellipse(-46, -22, 46, 22)
    pdf.setFillColor(GREEN)
    pdf.setFont(bold, 10)
    pdf.drawCentredString(0, 2, "APPROVED")
    pdf.setFont(regular, 8)
    pdf.drawCentredString(0, -11, "Payroll Office")
    pdf.restoreState()

    pdf.save()
    buffer.seek(0)
    return buffer
