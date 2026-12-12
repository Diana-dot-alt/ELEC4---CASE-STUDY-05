"""Demo seed for PSU Payroll: creates a payroll period, a verified DEMO rate set,
and time records for every Active employee so "Compute payroll" works.

Run from the project root (same folder as app.py):
    python seed_demo.py

Values below are DEMO placeholders only, not real statutory rates.
"""
import sqlite3
from datetime import date, timedelta

from config import Config

PERIOD = ("Dec 1-15, 2026", "2026-12-01", "2026-12-15")
RATE_SET = ("Demo rates 2026", "2026-01-01", "2026-12-31")

db = sqlite3.connect(str(Config.DATABASE))
db.row_factory = sqlite3.Row
db.execute("PRAGMA foreign_keys = ON")

# 1. Payroll period
if not db.execute("SELECT 1 FROM payroll_periods WHERE start_date=? AND end_date=?", PERIOD[1:]).fetchone():
    overlap = db.execute(
        "SELECT 1 FROM payroll_periods WHERE start_date <= ? AND end_date >= ?", (PERIOD[2], PERIOD[1])
    ).fetchone()
    if overlap:
        print("! A period overlapping Dec 1-15, 2026 already exists; skipped creating a new one.")
    else:
        db.execute("INSERT INTO payroll_periods (name, start_date, end_date) VALUES (?, ?, ?)", PERIOD)
        print("+ Payroll period created")

# 2. Verified rate set (overtime + deductions)
overlap = db.execute(
    """SELECT name, status, verified FROM payroll_rate_sets
       WHERE effective_from <= ? AND COALESCE(effective_to,'9999-12-31') >= ? AND status != 'Archived'""",
    (RATE_SET[2], RATE_SET[1]),
).fetchone()
if overlap:
    print(f"! Rate set '{overlap['name']}' already covers 2026 (status={overlap['status']}, verified={overlap['verified']}).")
    print("  If not verified, open Rate configuration and verify it.")
else:
    rid = db.execute(
        "INSERT INTO payroll_rate_sets (name, effective_from, effective_to, status, verified) VALUES (?, ?, ?, 'Active', 1)",
        RATE_SET,
    ).lastrowid
    db.execute(
        "INSERT INTO overtime_rules (rate_set_id, name, multiplier, threshold_hours, verified) VALUES (?, 'Overtime', '1.25', '8', 1)",
        (rid,),
    )
    db.executemany(
        """INSERT INTO deduction_rules (rate_set_id, code, name, calculation_method, value, threshold, cap, verified)
           VALUES (?, ?, ?, ?, ?, '0', NULL, 1)""",
        [(rid, "DEMO1", "Demo percent deduction", "percent", "5"),
         (rid, "DEMO2", "Demo fixed deduction", "fixed", "100")],
    )
    print("+ Verified demo rate set created")

# 3. Time records for Dec 1-11 (weekdays), two overtime days each
employees = db.execute("SELECT id, employee_number FROM employees WHERE status='Active'").fetchall()
if not employees:
    print("! No active employees. Add employees first, then run this again.")
added = 0
day = date(2026, 12, 1)
while day <= date(2026, 12, 11):
    if day.weekday() < 5:
        overtime_day = day.day in (4, 9)
        time_out = "19:00" if overtime_day else "17:00"
        net = (600 if overtime_day else 480)  # minutes after 60-min break
        regular, ot = min(net, 480) / 60, max(net - 480, 0) / 60
        for emp in employees:
            cur = db.execute(
                """INSERT OR IGNORE INTO time_records
                   (employee_id, work_date, time_in, time_out, break_minutes, regular_hours, overtime_hours)
                   VALUES (?, ?, '08:00', ?, 60, ?, ?)""",
                (emp["id"], day.isoformat(), time_out, str(round(regular, 2)), str(round(ot, 2))),
            )
            added += cur.rowcount
    day += timedelta(days=1)
print(f"+ {added} time records added for {len(employees)} active employee(s)")

db.commit()
db.close()
print("Done. Refresh the Payroll page, pick 'Dec 1-15, 2026', then Compute payroll.")
