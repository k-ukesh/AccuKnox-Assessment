import csv
import os
import re
import sqlite3
import sys

CSV_FILE = sys.argv[1] if len(sys.argv) > 1 else "people-100.csv"
DB_NAME = "users.db"

EMAIL_PATTERN = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def create_table(conn):
    conn.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id         INTEGER PRIMARY KEY AUTOINCREMENT,
            source_id  TEXT,
            first_name TEXT NOT NULL,
            last_name  TEXT,
            email      TEXT NOT NULL UNIQUE COLLATE NOCASE,
            job_title  TEXT
        )
    """)


def import_csv(conn):
    read = inserted = invalid = 0

    with open(CSV_FILE, newline="", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        for row in reader:
            read += 1
            row = {key.strip(): (value or "").strip() for key, value in row.items() if key}

            try:
                first, last, email = row["First Name"], row["Last Name"], row["Email"]
            except KeyError:
                sys.exit(f"Expected columns 'First Name', 'Last Name', 'Email' but found: {list(row)}")

            if not first or not EMAIL_PATTERN.match(email):
                print(f"Line {reader.line_num}: skipped, missing name or bad email")
                invalid += 1
                continue

            if any(v.startswith(("=", "+", "-", "@")) for v in (first, last, row.get("Job Title", ""))):
                print(f"Line {reader.line_num}: skipped, value looks like a spreadsheet formula")
                invalid += 1
                continue

            cur = conn.execute(
                "INSERT OR IGNORE INTO users (source_id, first_name, last_name, email, job_title) "
                "VALUES (?, ?, ?, ?, ?)",
                (row.get("User Id"), first, last, email, row.get("Job Title") or None),
            )
            inserted += cur.rowcount

    conn.commit()
    return read, inserted, invalid


def show_users(conn):
    print("\nFirst 10 users in the table:")
    rows = conn.execute("SELECT id, first_name, last_name, email, job_title FROM users LIMIT 10")
    for id_, first, last, email, job in rows:
        print(f"{id_:>3}  {first + ' ' + last:<25} {email:<38} {job or '-'}")

    print("\nMost common email domains:")
    rows = conn.execute("""
        SELECT lower(substr(email, instr(email, '@') + 1)) AS domain, COUNT(*) AS total
        FROM users
        GROUP BY domain
        ORDER BY total DESC
        LIMIT 5
    """)
    for domain, total in rows:
        print(f"  {domain:<25} {total}")


if __name__ == "__main__":
    if not os.path.exists(CSV_FILE):
        sys.exit(f"Cannot find {CSV_FILE}. Download people-100.csv from "
                 "https://github.com/datablist/sample-csv-files and put it in this folder.")

    conn = sqlite3.connect(DB_NAME)
    create_table(conn)
    read, inserted, invalid = import_csv(conn)

    duplicates = read - inserted - invalid
    print(f"\nRows read: {read} | inserted: {inserted} | duplicates: {duplicates} | invalid: {invalid}")
    total = conn.execute("SELECT COUNT(*) FROM users").fetchone()[0]
    print(f"{total} users in {DB_NAME}")
    show_users(conn)
    conn.close()
