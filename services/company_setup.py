import sqlite3
from utils.db import get_db
conn = get_db()
cursor = conn.cursor()

companies = [
    ("ABC Technologies", "ABC", "Software"),
    ("BrightSoft Pvt Ltd", "BSP", "IT Services"),
    ("Future Minds", "FM", "AI & Analytics")
]

for company in companies:
    cursor.execute("""
        INSERT INTO companies
        (company_name, company_code, industry)
        VALUES (?, ?, ?)
    """, company)

conn.commit()
conn.close()

print("=" * 50)
print("AURA Company Setup")
print("3 Companies Added Successfully")
print("Database Updated")
print("=" * 50)