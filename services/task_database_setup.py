import sqlite3
from utils.db import get_db
import random
from datetime import datetime, timedelta

conn = get_db()
cursor = conn.cursor()

cursor.execute("""
SELECT project_id, company_id, project_name
FROM projects
""")

projects = cursor.fetchall()

# Get all employee IDs
cursor.execute("""
SELECT employee_id
FROM employees
""")
employees = [row[0] for row in cursor.fetchall()]

task_names = [
    "Requirement Analysis",
    "UI Design",
    "Backend Development",
    "Frontend Development",
    "API Integration",
    "Database Design",
    "Testing",
    "Bug Fixing",
    "Deployment",
    "Documentation",
    "Performance Optimization",
    "Security Review",
    "Code Review",
    "Client Meeting",
    "Final Release"
]

statuses = [
    "Pending",
    "In Progress",
    "Completed"
]

priorities = [
    "Low",
    "Medium",
    "High"
]

count = 0

# Generate tasks
for project in projects:

    project_id = project[0]
    company_id = project[1]

    for i in range(20):

        cursor.execute("""
        INSERT INTO tasks
        (company_id, project_id, employee_id, task_name, priority, status, due_date)
        VALUES (?, ?, ?, ?, ?, ?, ?)
        """, (
            company_id,
            project_id,
            random.choice(employees),
            random.choice(task_names),
            random.choice(priorities),
            random.choice(statuses),
            (datetime.now() + timedelta(days=random.randint(1, 90))).strftime("%Y-%m-%d")
        ))

        count += 1

conn.commit()
conn.close()

print("=" * 50)
print("AURA Task Setup")
print(f"{count} Tasks Added Successfully")
print("Database Updated")
print("=" * 50)
