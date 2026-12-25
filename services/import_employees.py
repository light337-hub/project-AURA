import sqlite3
import pandas as pd
from utils.db import get_db

DATABASE = None
CSV_FILE = "datasets/master/employees_master.csv"

conn = get_db()
cursor = conn.cursor()

employees = pd.read_csv(CSV_FILE)

count = 0

for _, row in employees.iterrows():
    cursor.execute("""
    INSERT INTO employees (
        employee_name,
        company_id,
        department_id,
        designation,
        salary,
        status
    )
    VALUES (?, ?, ?, ?, ?, ?)
    """, (
        row["EmployeeName"],
        1,
        1,
        row["Designation"],
        row["MonthlyIncome"],
        "Active"
    ))

    count += 1

conn.commit()
conn.close()

print("=" * 50)
print("AURA Employee Import")
print(f"{count} Employees Imported Successfully")
print("Database Updated")
print("=" * 50)