import csv
import os
import secrets
from pathlib import Path

import pandas as pd
from werkzeug.security import generate_password_hash
from utils.db import get_db

CSV_FILE = "datasets/master/employees_master.csv"
CREDENTIALS_FILE = Path("instance/initial_credentials.csv")

conn = get_db()
cursor = conn.cursor()
employees = pd.read_csv(CSV_FILE)

CREDENTIALS_FILE.parent.mkdir(parents=True, exist_ok=True)
credentials = []

def create_user(company_id, full_name, email, username, role):
    temporary_password = secrets.token_urlsafe(16)
    cursor.execute("""
        INSERT OR IGNORE INTO users
            (company_id, full_name, email, username, password, role, status)
        VALUES (?, ?, ?, ?, ?, ?, ?)
    """, (
        company_id,
        full_name,
        email,
        username,
        generate_password_hash(temporary_password),
        role,
        "Active",
    ))
    if cursor.rowcount:
        credentials.append((username, email, temporary_password))
        return True
    return False

manager_created = create_user(
    1,
    "System Administrator",
    "admin@aura.com",
    "admin",
    "Manager",
)

employee_count = 0
for index, row in employees.iterrows():
    full_name = str(row["EmployeeName"]).strip()
    email = f"{full_name.lower().replace(' ', '.')}.{index + 1}@aura.com"
    username = f"employee{index + 1}"
    if create_user(1, full_name, email, username, "Employee"):
        employee_count += 1

conn.commit()
conn.close()

if credentials:
    write_header = not CREDENTIALS_FILE.exists()
    with CREDENTIALS_FILE.open("a", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        if write_header:
            writer.writerow(["username", "email", "temporary_password"])
        writer.writerows(credentials)
    try:
        os.chmod(CREDENTIALS_FILE, 0o600)
    except OSError:
        pass

print("AURA account import complete.")
print(f"Manager account created: {manager_created}")
print(f"Employee accounts created: {employee_count}")
if credentials:
    print(f"Temporary onboarding credentials saved locally to: {CREDENTIALS_FILE}")
    print("Do not commit or share this file in an insecure channel.")
