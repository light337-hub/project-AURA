import csv
import os
import secrets
from pathlib import Path

from werkzeug.security import generate_password_hash
from utils.db import get_db

conn = get_db()
cursor = conn.cursor()

employees = cursor.execute("""
SELECT employee_id, company_id, employee_name, email
FROM employees
ORDER BY employee_id
""").fetchall()

credentials_path = Path("instance/initial_credentials.csv")
credentials_path.parent.mkdir(parents=True, exist_ok=True)
credentials = []

count = 0
for employee_id, company_id, employee_name, email in employees:
    existing = cursor.execute(
        "SELECT user_id FROM users WHERE email = ?",
        (email,),
    ).fetchone()
    if existing:
        continue

    username = f"employee{employee_id}"
    temporary_password = secrets.token_urlsafe(16)
    cursor.execute("""
        INSERT INTO users
            (company_id, full_name, email, username, password, role, status)
        VALUES (?, ?, ?, ?, ?, ?, ?)
    """, (
        company_id,
        employee_name,
        email,
        username,
        generate_password_hash(temporary_password),
        "Employee",
        "Active",
    ))
    user_id = cursor.lastrowid
    cursor.execute(
        "UPDATE employees SET user_id = ? WHERE employee_id = ?",
        (user_id, employee_id),
    )
    credentials.append((username, email, temporary_password))
    count += 1

conn.commit()
conn.close()

if credentials:
    write_header = not credentials_path.exists()
    with credentials_path.open("a", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        if write_header:
            writer.writerow(["username", "email", "temporary_password"])
        writer.writerows(credentials)
    try:
        os.chmod(credentials_path, 0o600)
    except OSError:
        pass

print(f"Employee accounts created: {count}")
if credentials:
    print(f"Temporary onboarding credentials saved locally to: {credentials_path}")
    print("Do not commit or share this file in an insecure channel.")
