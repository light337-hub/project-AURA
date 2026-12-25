import sqlite3
from utils.db import get_db
import random
from datetime import datetime, timedelta

conn = get_db()
cursor = conn.cursor()

cursor.execute("""
SELECT employee_id, company_id
FROM employees
""")

employees = cursor.fetchall()

statuses = ["Present", "Absent", "Work From Home", "Leave"]

count = 0

for employee_id, company_id in employees:

    for day in range(30):

        attendance_date = (
            datetime.now() - timedelta(days=day)
        ).strftime("%Y-%m-%d")

        status = random.choices(
            statuses,
            weights=[80, 8, 7, 5]
        )[0]

        if status == "Present":
            check_in = f"09:{random.randint(0,30):02d}"
            check_out = f"18:{random.randint(0,30):02d}"
        elif status == "Work From Home":
            check_in = "09:00"
            check_out = "18:00"
        else:
            check_in = None
            check_out = None

        cursor.execute("""
        INSERT INTO attendance
        (company_id, employee_id, attendance_date,
         check_in, check_out, status)
        VALUES (?, ?, ?, ?, ?, ?)
        """, (
            company_id,
            employee_id,
            attendance_date,
            check_in,
            check_out,
            status
        ))

        count += 1

conn.commit()
conn.close()

print("=" * 50)
print("AURA Attendance Setup")
print(f"{count} Attendance Records Added Successfully")
print("Database Updated")
print("=" * 50)