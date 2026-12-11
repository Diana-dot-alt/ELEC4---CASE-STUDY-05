PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    username TEXT NOT NULL UNIQUE,
    email TEXT NOT NULL UNIQUE,
    password_hash TEXT NOT NULL,
    role TEXT NOT NULL CHECK(role IN ('payroll_clerk','office_head','employee')),
    employee_id INTEGER,
    is_active INTEGER NOT NULL DEFAULT 1 CHECK(is_active IN (0,1)),
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY(employee_id) REFERENCES employees(id) ON DELETE SET NULL
);

CREATE TABLE IF NOT EXISTS employees (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    employee_number TEXT NOT NULL UNIQUE,
    full_name TEXT NOT NULL,
    email TEXT NOT NULL UNIQUE,
    department TEXT NOT NULL,
    position TEXT NOT NULL,
    hourly_rate TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'Active' CHECK(status IN ('Active','Inactive')),
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS payroll_periods (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    start_date TEXT NOT NULL,
    end_date TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'Open' CHECK(status IN ('Open','Closed')),
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    UNIQUE(start_date, end_date)
);

CREATE TABLE IF NOT EXISTS time_records (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    employee_id INTEGER NOT NULL,
    work_date TEXT NOT NULL,
    time_in TEXT NOT NULL,
    time_out TEXT NOT NULL,
    break_minutes INTEGER NOT NULL DEFAULT 0 CHECK(break_minutes >= 0),
    regular_hours TEXT NOT NULL DEFAULT '0',
    overtime_hours TEXT NOT NULL DEFAULT '0',
    status TEXT NOT NULL DEFAULT 'Accepted' CHECK(status IN ('Accepted','Rejected')),
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY(employee_id) REFERENCES employees(id),
    UNIQUE(employee_id, work_date, time_in, time_out)
);

CREATE TABLE IF NOT EXISTS csv_imports (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    original_filename TEXT NOT NULL,
    uploaded_by INTEGER,
    accepted_rows INTEGER NOT NULL DEFAULT 0,
    rejected_rows INTEGER NOT NULL DEFAULT 0,
    status TEXT NOT NULL DEFAULT 'Completed',
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY(uploaded_by) REFERENCES users(id)
);

CREATE TABLE IF NOT EXISTS import_errors (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    import_id INTEGER NOT NULL,
    row_number INTEGER NOT NULL,
    row_data TEXT,
    error_message TEXT NOT NULL,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY(import_id) REFERENCES csv_imports(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS payroll_rate_sets (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL UNIQUE,
    effective_from TEXT NOT NULL,
    effective_to TEXT,
    status TEXT NOT NULL DEFAULT 'Draft' CHECK(status IN ('Draft','Active','Scheduled','Archived')),
    verified INTEGER NOT NULL DEFAULT 0 CHECK(verified IN (0,1)),
    verified_by INTEGER,
    verified_at TEXT,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY(verified_by) REFERENCES users(id)
);

CREATE TABLE IF NOT EXISTS overtime_rules (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    rate_set_id INTEGER NOT NULL,
    name TEXT NOT NULL,
    multiplier TEXT NOT NULL,
    threshold_hours TEXT NOT NULL,
    verified INTEGER NOT NULL DEFAULT 0,
    FOREIGN KEY(rate_set_id) REFERENCES payroll_rate_sets(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS deduction_rules (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    rate_set_id INTEGER NOT NULL,
    code TEXT NOT NULL,
    name TEXT NOT NULL,
    calculation_method TEXT NOT NULL,
    value TEXT NOT NULL,
    threshold TEXT NOT NULL DEFAULT '0',
    cap TEXT,
    verified INTEGER NOT NULL DEFAULT 0,
    FOREIGN KEY(rate_set_id) REFERENCES payroll_rate_sets(id) ON DELETE CASCADE,
    UNIQUE(rate_set_id, code)
);

CREATE TABLE IF NOT EXISTS payroll_runs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    run_number TEXT NOT NULL UNIQUE,
    period_id INTEGER NOT NULL,
    rate_set_id INTEGER NOT NULL,
    status TEXT NOT NULL DEFAULT 'Draft' CHECK(status IN ('Draft','Submitted','Approved','Rejected','Reversed')),
    total_gross TEXT NOT NULL DEFAULT '0',
    total_deductions TEXT NOT NULL DEFAULT '0',
    total_net TEXT NOT NULL DEFAULT '0',
    calculation_snapshot TEXT,
    created_by INTEGER NOT NULL,
    reviewed_by INTEGER,
    submitted_at TEXT,
    decided_at TEXT,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY(period_id) REFERENCES payroll_periods(id),
    FOREIGN KEY(rate_set_id) REFERENCES payroll_rate_sets(id),
    FOREIGN KEY(created_by) REFERENCES users(id),
    FOREIGN KEY(reviewed_by) REFERENCES users(id)
);

CREATE TABLE IF NOT EXISTS payroll_items (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    payroll_run_id INTEGER NOT NULL,
    employee_id INTEGER NOT NULL,
    regular_hours TEXT NOT NULL,
    overtime_hours TEXT NOT NULL,
    hourly_rate TEXT NOT NULL,
    regular_pay TEXT NOT NULL,
    overtime_pay TEXT NOT NULL,
    other_earnings TEXT NOT NULL DEFAULT '0',
    gross_pay TEXT NOT NULL,
    total_deductions TEXT NOT NULL,
    net_pay TEXT NOT NULL,
    calculation_breakdown TEXT,
    FOREIGN KEY(payroll_run_id) REFERENCES payroll_runs(id) ON DELETE CASCADE,
    FOREIGN KEY(employee_id) REFERENCES employees(id),
    UNIQUE(payroll_run_id, employee_id)
);

CREATE TABLE IF NOT EXISTS payroll_deductions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    payroll_item_id INTEGER NOT NULL,
    code TEXT NOT NULL,
    name TEXT NOT NULL,
    amount TEXT NOT NULL,
    FOREIGN KEY(payroll_item_id) REFERENCES payroll_items(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS audit_logs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER,
    action TEXT NOT NULL,
    entity_type TEXT,
    entity_id INTEGER,
    details TEXT,
    ip_address TEXT,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY(user_id) REFERENCES users(id)
);

CREATE TABLE IF NOT EXISTS pipeline_runs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    pipeline_type TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'Running',
    records_received INTEGER NOT NULL DEFAULT 0,
    records_processed INTEGER NOT NULL DEFAULT 0,
    error_count INTEGER NOT NULL DEFAULT 0,
    started_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    completed_at TEXT
);

CREATE TABLE IF NOT EXISTS pipeline_stage_logs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    pipeline_run_id INTEGER NOT NULL,
    stage_name TEXT NOT NULL,
    status TEXT NOT NULL,
    records_received INTEGER NOT NULL DEFAULT 0,
    records_processed INTEGER NOT NULL DEFAULT 0,
    error_count INTEGER NOT NULL DEFAULT 0,
    duration_ms INTEGER NOT NULL DEFAULT 0,
    error_messages TEXT,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY(pipeline_run_id) REFERENCES pipeline_runs(id) ON DELETE CASCADE
);

CREATE INDEX IF NOT EXISTS idx_users_role ON users(role);
CREATE INDEX IF NOT EXISTS idx_employees_number ON employees(employee_number);
CREATE INDEX IF NOT EXISTS idx_employees_status ON employees(status);
CREATE INDEX IF NOT EXISTS idx_time_records_employee_date ON time_records(employee_id, work_date);
CREATE INDEX IF NOT EXISTS idx_payroll_runs_status ON payroll_runs(status);
CREATE INDEX IF NOT EXISTS idx_audit_logs_created ON audit_logs(created_at);

-- Xendit payouts
CREATE TABLE IF NOT EXISTS employee_payout_accounts (
    employee_id INTEGER PRIMARY KEY,
    channel_code TEXT NOT NULL,
    account_holder_name TEXT NOT NULL,
    account_number TEXT NOT NULL,
    updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY(employee_id) REFERENCES employees(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS payslip_payouts (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    payroll_item_id INTEGER NOT NULL,
    reference_id TEXT NOT NULL UNIQUE,
    xendit_id TEXT,
    channel_code TEXT NOT NULL,
    account_holder_name TEXT NOT NULL,
    account_number TEXT NOT NULL,
    amount TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'PENDING',
    failure_reason TEXT,
    created_by INTEGER NOT NULL,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY(payroll_item_id) REFERENCES payroll_items(id),
    FOREIGN KEY(created_by) REFERENCES users(id)
);

-- One active payment per payslip, so a double click cannot pay twice.
CREATE UNIQUE INDEX IF NOT EXISTS idx_payouts_one_active ON payslip_payouts(payroll_item_id)
    WHERE status NOT IN ('FAILED','CANCELLED','REVERSED','REJECTED','COMPLIANCE_REJECTED');
