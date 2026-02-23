import os
import sqlite3
import datetime
from typing import Iterable, Dict, Optional

import bcrypt

DB_FILE = "ebms.db"


def get_connection() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_FILE)
    conn.row_factory = sqlite3.Row
    return conn


def init_db() -> None:
    with get_connection() as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS users (
                username TEXT PRIMARY KEY,
                password_hash TEXT NOT NULL,
                role TEXT NOT NULL,
                created_at TEXT NOT NULL
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS customers (
                customer_id TEXT PRIMARY KEY,
                name TEXT NOT NULL,
                address TEXT NOT NULL,
                phone TEXT NOT NULL,
                email TEXT NOT NULL
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS bills (
                bill_id INTEGER PRIMARY KEY AUTOINCREMENT,
                customer_id TEXT NOT NULL,
                units REAL NOT NULL,
                amount REAL NOT NULL,
                bill_date TEXT NOT NULL,
                status TEXT NOT NULL DEFAULT 'UNPAID',
                FOREIGN KEY (customer_id) REFERENCES customers (customer_id)
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS receipts (
                receipt_id INTEGER PRIMARY KEY AUTOINCREMENT,
                bill_id INTEGER,
                customer_id TEXT NOT NULL,
                amount REAL NOT NULL,
                receipt_date TEXT NOT NULL,
                FOREIGN KEY (customer_id) REFERENCES customers (customer_id)
            )
            """
        )

        ensure_receipts_schema(conn)
        ensure_default_admin(conn)


def ensure_default_admin(conn: sqlite3.Connection) -> None:
    cur = conn.execute("SELECT 1 FROM users LIMIT 1")
    if cur.fetchone() is not None:
        return

    default_username = "admin"
    default_password = "password"
    password_hash = hash_password(default_password)
    created_at = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    conn.execute(
        """
        INSERT INTO users (username, password_hash, role, created_at)
        VALUES (?, ?, 'admin', ?)
        """,
        (default_username, password_hash, created_at),
    )


def ensure_receipts_schema(conn: sqlite3.Connection) -> None:
    cur = conn.execute("PRAGMA table_info(receipts)")
    columns = {row["name"] for row in cur.fetchall()}
    if "bill_id" not in columns:
        conn.execute("ALTER TABLE receipts ADD COLUMN bill_id INTEGER")


def hash_password(password: str) -> str:
    return bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")


def verify_password(password: str, password_hash: str) -> bool:
    return bcrypt.checkpw(password.encode("utf-8"), password_hash.encode("utf-8"))


def migrate_from_legacy_text_files(
    customer_file: str,
    bill_file: str,
    receipt_file: str,
) -> None:
    if not os.path.exists(customer_file):
        return

    with get_connection() as conn:
        # Migrate customers
        with open(customer_file, "r") as f:
            for line in f:
                if not line.strip():
                    continue
                parts = line.strip().split("|")
                if len(parts) != 5:
                    continue
                customer_id, name, address, phone, email = parts
                conn.execute(
                    """
                    INSERT OR IGNORE INTO customers
                    (customer_id, name, address, phone, email)
                    VALUES (?, ?, ?, ?, ?)
                    """,
                    (customer_id, name, address, phone, email),
                )

        # Migrate bills
        if os.path.exists(bill_file):
            with open(bill_file, "r") as f:
                for line in f:
                    if not line.strip():
                        continue
                    parts = line.strip().split("|")
                    if len(parts) != 4:
                        continue
                    customer_id, units, amount, bill_date = parts
                    conn.execute(
                        """
                        INSERT INTO bills
                        (customer_id, units, amount, bill_date, status)
                        VALUES (?, ?, ?, ?, 'UNPAID')
                        """,
                        (customer_id, float(units), float(amount), bill_date),
                    )

        # Migrate receipts
        if os.path.exists(receipt_file):
            with open(receipt_file, "r") as f:
                for line in f:
                    if not line.strip():
                        continue
                    parts = line.strip().split("|")
                    if len(parts) != 3:
                        continue
                    customer_id, amount, receipt_date = parts
                    conn.execute(
                        """
                        INSERT INTO receipts
                        (customer_id, amount, receipt_date)
                        VALUES (?, ?, ?)
                        """,
                        (customer_id, float(amount), receipt_date),
                    )


def add_customer(customer: Dict[str, str]) -> None:
    with get_connection() as conn:
        conn.execute(
            """
            INSERT INTO customers (customer_id, name, address, phone, email)
            VALUES (?, ?, ?, ?, ?)
            """,
            (
                customer["customer_id"],
                customer["name"],
                customer["address"],
                customer["phone"],
                customer["email"],
            ),
        )

        # Initialize bill and receipt with zero values (same behavior as txt files)
        today = datetime.datetime.now().strftime("%Y-%m-%d")
        conn.execute(
            """
            INSERT INTO bills (customer_id, units, amount, bill_date, status)
            VALUES (?, 0, 0, ?, 'UNPAID')
            """,
            (customer["customer_id"], today),
        )
        conn.execute(
            """
            INSERT INTO receipts (customer_id, amount, receipt_date)
            VALUES (?, 0, ?)
            """,
            (customer["customer_id"], today),
        )


def customer_exists(customer_id: str) -> bool:
    with get_connection() as conn:
        cur = conn.execute(
            "SELECT 1 FROM customers WHERE customer_id = ? LIMIT 1", (customer_id,)
        )
        return cur.fetchone() is not None


def list_customers() -> Iterable[sqlite3.Row]:
    with get_connection() as conn:
        cur = conn.execute(
            "SELECT customer_id, name, address, phone, email FROM customers"
        )
        return cur.fetchall()


def get_customer(customer_id: str) -> Optional[sqlite3.Row]:
    with get_connection() as conn:
        cur = conn.execute(
            "SELECT customer_id, name, address, phone, email FROM customers WHERE customer_id = ?",
            (customer_id,),
        )
        return cur.fetchone()


def authenticate_user(username: str, password: str) -> bool:
    with get_connection() as conn:
        cur = conn.execute(
            "SELECT password_hash FROM users WHERE username = ?", (username,)
        )
        row = cur.fetchone()
        if row is None:
            return False
        return verify_password(password, row["password_hash"])


def update_user_password(username: str, new_password: str) -> bool:
    with get_connection() as conn:
        cur = conn.execute(
            "SELECT 1 FROM users WHERE username = ? LIMIT 1", (username,)
        )
        if cur.fetchone() is None:
            return False
        new_hash = hash_password(new_password)
        conn.execute(
            "UPDATE users SET password_hash = ? WHERE username = ?",
            (new_hash, username),
        )
        return True


def add_bill(customer_id: str, units: float, amount: float, bill_date: str) -> None:
    with get_connection() as conn:
        conn.execute(
            """
            INSERT INTO bills (customer_id, units, amount, bill_date, status)
            VALUES (?, ?, ?, ?, 'UNPAID')
            """,
            (customer_id, units, amount, bill_date),
        )


def get_bill(bill_id: int) -> Optional[sqlite3.Row]:
    with get_connection() as conn:
        cur = conn.execute(
            """
            SELECT b.bill_id, b.customer_id, c.name, b.units, b.amount,
                   b.bill_date, b.status
            FROM bills b
            JOIN customers c ON c.customer_id = b.customer_id
            WHERE b.bill_id = ?
            """,
            (bill_id,),
        )
        return cur.fetchone()


def mark_bill_paid(bill_id: int) -> None:
    with get_connection() as conn:
        conn.execute("UPDATE bills SET status = 'PAID' WHERE bill_id = ?", (bill_id,))


def add_receipt(
    bill_id: int,
    customer_id: str,
    amount: float,
    receipt_date: str,
) -> int:
    with get_connection() as conn:
        cur = conn.execute(
            """
            INSERT INTO receipts (bill_id, customer_id, amount, receipt_date)
            VALUES (?, ?, ?, ?)
            """,
            (bill_id, customer_id, amount, receipt_date),
        )
        return int(cur.lastrowid)


def list_bills(customer_id: Optional[str] = None) -> Iterable[sqlite3.Row]:
    with get_connection() as conn:
        if customer_id:
            cur = conn.execute(
                """
                SELECT b.bill_id, b.customer_id, c.name, b.units, b.amount,
                       b.bill_date, b.status
                FROM bills b
                JOIN customers c ON c.customer_id = b.customer_id
                WHERE b.customer_id = ?
                ORDER BY b.bill_date DESC, b.bill_id DESC
                """,
                (customer_id,),
            )
        else:
            cur = conn.execute(
                """
                SELECT b.bill_id, b.customer_id, c.name, b.units, b.amount,
                       b.bill_date, b.status
                FROM bills b
                JOIN customers c ON c.customer_id = b.customer_id
                ORDER BY b.bill_date DESC, b.bill_id DESC
                """
            )
        return cur.fetchall()
