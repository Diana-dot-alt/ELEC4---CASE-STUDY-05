"""Cancel payouts stuck in "Processing" (local DB) so you can press Pay again.
Run from the project root with XENDIT_DEMO=1 set:  python fix_stuck_payout.py
Only touches payouts that are not final (SUCCEEDED / DEMO_SUCCEEDED / failed). A backup is made first.
"""
import shutil
import sqlite3
from datetime import datetime

from config import Config

path = str(Config.DATABASE)
db = sqlite3.connect(path)
rows = db.execute(
    """SELECT id, status, xendit_id FROM payslip_payouts
       WHERE status NOT IN ('SUCCEEDED','DEMO_SUCCEEDED','FAILED','CANCELLED','REVERSED','REJECTED','COMPLIANCE_REJECTED')"""
).fetchall()
if not rows:
    raise SystemExit("No stuck payouts found.")
for r in rows:
    print(f"payout #{r[0]}: status={r[1]} xendit_id={r[2]}")
if any(r[2] for r in rows):
    print("! Some of these were really sent to Xendit (xendit_id set). Cancelling only changes YOUR database.")
shutil.copy2(path, f"{path}.{datetime.now():%Y%m%d-%H%M%S}.bak")
n = db.execute(
    """UPDATE payslip_payouts SET status='CANCELLED', updated_at=CURRENT_TIMESTAMP
       WHERE status NOT IN ('SUCCEEDED','DEMO_SUCCEEDED','FAILED','CANCELLED','REVERSED','REJECTED','COMPLIANCE_REJECTED')"""
).rowcount
db.commit()
print(f"Cancelled {n} stuck payout(s). Now press Pay again on the payslip.")
