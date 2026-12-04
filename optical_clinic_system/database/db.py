import sqlite3
from pathlib import Path
from contextlib import contextmanager

DB_PATH = Path(__file__).resolve().parent / "optical_clinic.db"

SCHEMA = """
PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS patients (
    patient_id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    age INTEGER NOT NULL CHECK(age BETWEEN 0 AND 120),
    phone TEXT NOT NULL,
    gender TEXT DEFAULT '',
    address TEXT DEFAULT '',
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS prescriptions (
    rx_id INTEGER PRIMARY KEY AUTOINCREMENT,
    patient_id INTEGER NOT NULL,
    exam_date TEXT NOT NULL,
    re_sph REAL NOT NULL,
    re_cyl REAL NOT NULL,
    re_axis INTEGER NOT NULL CHECK(re_axis BETWEEN 0 AND 180),
    le_sph REAL NOT NULL,
    le_cyl REAL NOT NULL,
    le_axis INTEGER NOT NULL CHECK(le_axis BETWEEN 0 AND 180),
    optometrist TEXT NOT NULL,
    notes TEXT DEFAULT '',
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY(patient_id) REFERENCES patients(patient_id) ON DELETE RESTRICT
);

CREATE TABLE IF NOT EXISTS orders (
    order_id INTEGER PRIMARY KEY AUTOINCREMENT,
    rx_id INTEGER NOT NULL,
    frame_model TEXT NOT NULL,
    lens_type TEXT NOT NULL,
    total_cost REAL NOT NULL CHECK(total_cost >= 0),
    advance_paid REAL NOT NULL DEFAULT 0 CHECK(advance_paid >= 0),
    balance_due REAL NOT NULL CHECK(balance_due >= 0),
    delivery_status TEXT NOT NULL DEFAULT 'Pending',
    order_date TEXT NOT NULL,
    expected_delivery TEXT DEFAULT '',
    notes TEXT DEFAULT '',
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY(rx_id) REFERENCES prescriptions(rx_id) ON DELETE RESTRICT
);

CREATE TABLE IF NOT EXISTS payments (
    payment_id INTEGER PRIMARY KEY AUTOINCREMENT,
    order_id INTEGER NOT NULL,
    amount REAL NOT NULL CHECK(amount > 0),
    payment_date TEXT NOT NULL,
    payment_method TEXT NOT NULL DEFAULT 'Cash',
    notes TEXT DEFAULT '',
    FOREIGN KEY(order_id) REFERENCES orders(order_id) ON DELETE RESTRICT
);
"""

@contextmanager
def get_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()

def initialize_database():
    with get_connection() as conn:
        conn.executescript(SCHEMA)
        # Repair older project databases: record any original advance that was
        # stored on an order but never inserted into the payments ledger.
        conn.execute("""
            INSERT INTO payments(order_id, amount, payment_date, payment_method, notes)
            SELECT o.order_id,
                   ROUND(o.advance_paid - COALESCE(
                       (SELECT SUM(p.amount) FROM payments p WHERE p.order_id=o.order_id), 0
                   ), 2),
                   o.order_date, 'Cash', 'Migrated initial advance payment'
            FROM orders o
            WHERE o.advance_paid - COALESCE(
                (SELECT SUM(p.amount) FROM payments p WHERE p.order_id=o.order_id), 0
            ) > 0.009
        """)
