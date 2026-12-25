import sqlite3
from utils.db import get_db
import random
from datetime import datetime, timedelta

conn = get_db()
cursor = conn.cursor()

companies = [1, 2, 3]

departments = [
    "Engineering",
    "Product",
    "Marketing",
    "Sales",
    "HR",
    "Finance",
    "Operations"
]

statuses = [
    "Planning",
    "In Progress",
    "Completed"
]

project_names = [
    "AI Analytics Platform",
    "Employee Portal",
    "Smart Attendance",
    "CRM Upgrade",
    "Finance Dashboard",
    "Mobile Application",
    "Cloud Migration",
    "Customer Support AI",
    "Sales Tracker",
    "HR Automation",
    "Business Intelligence",
    "Inventory System",
    "Payroll System",
    "IoT Monitoring",
    "Security Upgrade",
    "Data Warehouse",
    "Performance Dashboard",
    "Recruitment Portal",
    "Document Management",
    "ERP Integration",
    "Predictive Analytics"
]
count = 0

for name in project_names:

    company = random.choice(companies)
    department = random.choice(departments)

    start = datetime.now() - timedelta(days=random.randint(10, 180))
    end = start + timedelta(days=random.randint(30, 240))

    status = random.choice(statuses)

    cursor.execute("""
       INSERT INTO projects
(company_id, project_name, project_manager, start_date, end_date, status)
VALUES (?, ?, ?, ?, ?, ?)
    """, (
    company,
    name,
    "Project Manager",
    start.strftime("%Y-%m-%d"),
    end.strftime("%Y-%m-%d"),
    status
))

    count += 1
    conn.commit()
conn.close()

print("=" * 50)
print("AURA Project Setup")
print(f"{count} Projects Added Successfully")
print("Database Updated")
print("=" * 50)
