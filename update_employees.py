import random
import sqlite3
from utils.db import get_db
from datetime import datetime, timedelta

db = get_db()
cursor = db.cursor()
names = [
    "Rahul Sharma",
    "Priya Nair",
    "Arjun Kumar",
    "Sneha Reddy",
    "Vikram Singh",
    "Anjali Gupta",
    "Rohan Patel",
    "Kiran Das",
    "Meera Iyer",
    "Akash Verma",
    "Nisha Sharma",
    "Ajay Kumar",
    "Pooja Singh",
    "Deepak Patel",
    "Sanjay Rao",
    "Neha Kapoor",
    "Amit Yadav",
    "Kavya Menon",
    "Varun Jain",
    "Harish Kumar"
]
designations = [
    "Software Engineer",
    "Senior Software Engineer",
    "Team Lead",
    "Project Manager",
    "AI Engineer",
    "Data Analyst",
    "HR Executive",
    "HR Manager",
    "Sales Executive",
    "Sales Manager",
    "Marketing Executive",
    "Marketing Manager",
    "UI/UX Designer",
    "DevOps Engineer",
    "QA Engineer"
]
domains = [
    "abctech.com",
    "aura.com",
    "company.com"
]
def random_date():
    start = datetime(2022, 1, 1)
    end = datetime(2026, 7, 1)

    days = (end - start).days

    return (
        start + timedelta(days=random.randint(0, days))
    ).strftime("%Y-%m-%d")
rows = cursor.execute(
    "SELECT employee_id FROM employees"
).fetchall()

for row in rows:

    employee_id = row[0]

    name = random.choice(names)

    email = (
        name.lower().replace(" ", ".")
        + str(employee_id)
        + "@"
        + random.choice(domains)
    )

    phone = "9" + "".join(
        random.choice("0123456789") for _ in range(9)
    )

    designation = random.choice(designations)

    salary = random.randint(30000, 120000)

    joining_date = random_date()

    cursor.execute("""
        UPDATE employees
        SET employee_name=?,
            email=?,
            phone=?,
            designation=?,
            salary=?,
            joining_date=?
        WHERE employee_id=?
    """, (
        name,
        email,
        phone,
        designation,
        salary,
        joining_date,
        employee_id
    ))
    db.commit()
db.close()

print("Employee dataset updated successfully!")