"""
Problem Statement 1 - Task 3: CSV Data Import to a SQLite Database

Assumptions:
- Input CSV has columns `name`, `email`, and an optional `role`.
- Email addresses are normalized to lowercase and enforced as UNIQUE.
- Security validation rejects malformed emails, empty names, and potential
  CSV formula injection payloads (fields starting with =, +, -, or @).
- Rejected or duplicate rows are logged to `outputs/rejected_users.csv` instead
  of silently failing or aborting the entire batch.
"""

from __future__ import annotations

import csv
import re
from contextlib import closing
import sqlite3
from pathlib import Path

DEFAULT_CSV = Path(__file__).parent / "sample_data" / "users.csv"
DEFAULT_DB = Path(__file__).parent / "outputs" / "users.db"
DEFAULT_REJECTED = Path(__file__).parent / "outputs" / "rejected_users.csv"

EMAIL_RE = re.compile(r"^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$")
FORMULA_PREFIXES = ("=", "+", "-", "@")


def init_users_db(conn: sqlite3.Connection) -> None:
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            email TEXT NOT NULL UNIQUE,
            role TEXT NOT NULL DEFAULT 'user'
        )
        """
    )


def has_formula_injection(value: str) -> bool:
    return bool(value) and value[0] in FORMULA_PREFIXES


def import_csv_to_sqlite(
    csv_path: Path = DEFAULT_CSV,
    db_path: Path = DEFAULT_DB,
    rejected_path: Path = DEFAULT_REJECTED,
) -> dict[str, int]:
    db_path.parent.mkdir(parents=True, exist_ok=True)
    rejected_path.parent.mkdir(parents=True, exist_ok=True)

    inserted = 0
    rejected_rows: list[dict[str, str]] = []

    with closing(sqlite3.connect(db_path)) as conn:
        init_users_db(conn)

        with csv_path.open("r", encoding="utf-8-sig", newline="") as f:
            reader = csv.DictReader(f)
            if not reader.fieldnames or not {"name", "email"}.issubset(set(reader.fieldnames)):
                raise ValueError("CSV must contain at least 'name' and 'email' headers.")

            with conn:
                for line_no, row in enumerate(reader, start=2):
                    name = (row.get("name") or "").strip()
                    email = (row.get("email") or "").strip().lower()
                    role = (row.get("role") or "user").strip().lower() or "user"

                    if not name:
                        rejected_rows.append({"line": str(line_no), "name": name, "email": email, "reason": "empty_name"})
                        continue
                    if has_formula_injection(name) or has_formula_injection(email) or has_formula_injection(role):
                        rejected_rows.append(
                            {"line": str(line_no), "name": name, "email": email, "reason": "potential_csv_formula_injection"}
                        )
                        continue
                    if not EMAIL_RE.match(email):
                        rejected_rows.append({"line": str(line_no), "name": name, "email": email, "reason": "invalid_email"})
                        continue

                    try:
                        conn.execute(
                            "INSERT INTO users (name, email, role) VALUES (?, ?, ?)",
                            (name, email, role),
                        )
                        inserted += 1
                    except sqlite3.IntegrityError:
                        rejected_rows.append({"line": str(line_no), "name": name, "email": email, "reason": "duplicate_email"})

        total_in_db = conn.execute("SELECT COUNT(*) FROM users").fetchone()[0]

    with rejected_path.open("w", encoding="utf-8", newline="") as rf:
        writer = csv.DictWriter(rf, fieldnames=["line", "name", "email", "reason"])
        writer.writeheader()
        writer.writerows(rejected_rows)

    return {
        "inserted": inserted,
        "rejected": len(rejected_rows),
        "total_in_db": total_in_db,
    }


def display_users(db_path: Path = DEFAULT_DB) -> None:
    with closing(sqlite3.connect(db_path)) as conn:
        rows = conn.execute("SELECT id, name, email, role FROM users ORDER BY id ASC").fetchall()

    print(f"\n{'ID':<4} | {'Name':<20} | {'Email':<30} | {'Role':<14}")
    print("-" * 77)
    for uid, name, email, role in rows:
        print(f"{uid:<4} | {name:<20} | {email:<30} | {role:<14}")


def main() -> None:
    summary = import_csv_to_sqlite()
    print(
        f"Import complete -> Inserted: {summary['inserted']} | "
        f"Rejected: {summary['rejected']} | Total in DB: {summary['total_in_db']}"
    )
    print(f"Audit log for rejected rows: {DEFAULT_REJECTED}")
    display_users()


if __name__ == "__main__":
    main()
