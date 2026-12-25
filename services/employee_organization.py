import sqlite3
from utils.db import get_db
import random
conn = get_db()
cursor = conn.cursor()
cursor.execute("SELECT employee_id FROM employees")
employees = cursor.fetchall()
DESIGNATIONS = [
    "Software Engineer",
    "Senior Software Engineer",
    "Team Lead",
    "Project Manager",
    "HR Executive",
    "HR Manager",
    "Marketing Executive",
    "Marketing Manager",
    "Sales Executive",
    "Sales Manager",
    "Business Analyst",
    "Data Analyst",
    "AI Engineer",
    "Finance Executive",
    "Operations Manager"
]
for emp in employees:

    designation = random.choice(DESIGNATIONS)

    cursor.execute("""
        UPDATE employees
        SET designation = ?
        WHERE employee_id = ?
    """, (designation, emp[0]))
    conn.commit()
conn.close()

print("=" * 50)
print("AURA Employee Organization Setup")
print(f"{len(employees)} Employees Updated Successfully")
print("Database Updated")
print("=" * 50)
