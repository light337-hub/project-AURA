import sqlite3

conn = sqlite3.connect("database.db", timeout=30)
cursor = conn.cursor()

employees = cursor.execute("""
SELECT employee_id,
       company_id,
       employee_name,
       email
FROM employees
ORDER BY employee_id
""").fetchall()

print("Employees Found:", len(employees))

count = 1

for emp in employees:

    try:
        employee_id = emp[0]
        company_id = emp[1]
        employee_name = emp[2]
        email = emp[3]

        username = f"employee{count}"

        cursor.execute("""
        INSERT INTO users
        (
            company_id,
            full_name,
            email,
            username,
            password,
            role
        )
        VALUES (?, ?, ?, ?, ?, ?)
        """, (
            company_id,
            employee_name,
            email,
            username,
            "123456",
            "Employee"
        ))

        user_id = cursor.lastrowid

        cursor.execute("""
        UPDATE employees
        SET user_id=?
        WHERE employee_id=?
        """, (
            user_id,
            employee_id
        ))

        print("Inserted:", username)

        count += 1

    except Exception as e:
        print("ERROR:", e)

# --------------------
# SAVE DATABASE
# --------------------
conn.commit()
conn.close()

print("=" * 50)
print(f"Employee Users Created : {count-1}")
print("=" * 50)