import sqlite3
from utils.db import get_db
conn = get_db()
cursor = conn.cursor()

departments = [
    "Engineering",
    "Product",
    "Marketing",
    "Sales",
    "HR",
    "Finance",
    "Operations"
]

heads = [
    "Rahul Sharma",
    "Neha Patel",
    "Arjun Kumar",
    "Priya Singh",
    "Anita Rao",
    "Vikram Mehta",
    "Suresh Nair"
]

# Company IDs 1, 2 and 3
for company_id in [1, 2, 3]:
    for dept, head in zip(departments, heads):
        cursor.execute(
            """
            INSERT INTO departments
            (company_id, department_name, department_head)
            VALUES (?, ?, ?)
            """,
            (company_id, dept, head)
        )

conn.commit()
conn.close()

print("=" * 50)
print("AURA Department Setup")
print("21 Departments Added Successfully")
print("Database Updated")
print("=" * 50)