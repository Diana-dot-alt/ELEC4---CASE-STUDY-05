import sqlite3
from pathlib import Path

from flask import current_app, g


SCHEMA_PATH = Path(__file__).with_name("schema.sql")


def get_db():
    if "db" not in g:
        g.db = sqlite3.connect(str(current_app.config["DATABASE"]), timeout=10)
        g.db.row_factory = sqlite3.Row
        g.db.execute("PRAGMA foreign_keys = ON")
        g.db.execute("PRAGMA busy_timeout = 5000")
    return g.db


def close_db(error=None):
    db = g.pop("db", None)
    if db is not None:
        db.close()


def migrate_user_roles(db):
    table = db.execute(
        "SELECT sql FROM sqlite_master WHERE type='table' AND name='users'"
    ).fetchone()
    if not table:
        return

    if "'office_head'" not in table["sql"]:
        db.execute("UPDATE users SET role='payroll_clerk' WHERE role='office_head'")
        db.commit()
        return

    db.execute("PRAGMA foreign_keys=OFF")
    try:
        db.execute("BEGIN IMMEDIATE")
        previous_sequence = db.execute(
            "SELECT seq FROM sqlite_sequence WHERE name='users'"
        ).fetchone()
        db.execute(
            """CREATE TABLE users_new (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT NOT NULL UNIQUE,
                email TEXT NOT NULL UNIQUE,
                password_hash TEXT NOT NULL,
                role TEXT NOT NULL CHECK(role IN ('payroll_clerk','employee')),
                employee_id INTEGER,
                is_active INTEGER NOT NULL DEFAULT 1 CHECK(is_active IN (0,1)),
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY(employee_id) REFERENCES employees(id) ON DELETE SET NULL
            )"""
        )
        db.execute(
            """INSERT INTO users_new
               (id, username, email, password_hash, role, employee_id, is_active, created_at, updated_at)
               SELECT id, username, email, password_hash,
                      CASE role WHEN 'office_head' THEN 'payroll_clerk' ELSE role END,
                      employee_id, is_active, created_at, updated_at
               FROM users"""
        )
        db.execute("DROP TABLE users")
        db.execute("ALTER TABLE users_new RENAME TO users")
        db.execute("CREATE INDEX IF NOT EXISTS idx_users_role ON users(role)")

        current_sequence = db.execute(
            "SELECT seq FROM sqlite_sequence WHERE name='users'"
        ).fetchone()
        sequence = max(
            previous_sequence["seq"] if previous_sequence else 0,
            current_sequence["seq"] if current_sequence else 0,
        )
        db.execute("DELETE FROM sqlite_sequence WHERE name='users'")
        db.execute("INSERT INTO sqlite_sequence (name, seq) VALUES ('users', ?)", (sequence,))

        violations = db.execute("PRAGMA foreign_key_check").fetchall()
        if violations:
            raise RuntimeError(f"User role migration found foreign-key violations: {violations}")
        db.commit()
    except Exception:
        db.rollback()
        raise
    finally:
        db.execute("PRAGMA foreign_keys=ON")


def init_db(app):
    database = Path(app.config["DATABASE"])
    database.parent.mkdir(parents=True, exist_ok=True)
    if not database.exists():
        database.touch()
    with app.app_context():
        db = get_db()
        db.executescript(SCHEMA_PATH.read_text(encoding="utf-8"))
        db.commit()
        migrate_user_roles(db)
