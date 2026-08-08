import sqlite3
import pandas as pd

DATABASE = "database.db"
CSV_FILE = "datasets/master/employees_master.csv"

conn = sqlite3.connect(DATABASE)
cursor = conn.cursor()

employees = pd.read_csv(CSV_FILE)

count = 0

# -------------------------------
# Default Manager Account
# -------------------------------
cursor.execute("""
INSERT OR IGNORE INTO users
(company_id, full_name, email, password, role)
VALUES (?, ?, ?, ?, ?)
""", (
    1,
    "System Administrator",
    "admin@aura.com",
    "julie",
    "Manager"
))

# -------------------------------
# Employee Accounts
# -------------------------------
for _, row in employees.iterrows():

    email = str(row["EmployeeName"]).lower().replace(" ", ".") + "@aura.com"

    cursor.execute("""
    INSERT OR IGNORE INTO users
    (
        company_id,
        full_name,
        email,
        password,
        role
    )
    VALUES (?, ?, ?, ?, ?)
    """, (
        1,
        row["EmployeeName"],
        email,
        "123456",
        "Employee"
    ))

    count += 1

conn.commit()
conn.close()

print("=" * 50)
print("AURA USER IMPORT")
print("=" * 50)
print(f"Manager Account Created")
print(f"{count} Employee Accounts Created")
print("Database Updated")
print("=" * 50)