import secrets

from flask import Blueprint, render_template, request, redirect, session, flash
from werkzeug.security import generate_password_hash
from utils.db import get_db
import sqlite3

employees = Blueprint("employees", __name__)

def manager_only():
    if "role" not in session:
        return redirect("/")

    if session["role"] != "Manager":
        return "403 Access Denied", 403

    return None


@employees.route("/employees")
def employee_page():
    
    search = request.args.get("search", "")
    page = request.args.get("page", 1, type=int)

    PER_PAGE = 25
    offset = (page - 1) * PER_PAGE

    db = get_db()

    total = db.execute("""
        SELECT COUNT(*)
        FROM employees
        WHERE
            employee_name LIKE ?
            OR designation LIKE ?
            OR email LIKE ?
            OR phone LIKE ?
    """, (
        f"%{search}%",
        f"%{search}%",
        f"%{search}%",
        f"%{search}%"
    )).fetchone()[0]

    data = db.execute("""
        SELECT
            employee_id,
            employee_name,
            designation,
            email,
            phone,
            status
        FROM employees
        WHERE
            employee_name LIKE ?
            OR designation LIKE ?
            OR email LIKE ?
            OR phone LIKE ?
        ORDER BY employee_id DESC
        LIMIT ? OFFSET ?
    """, (
        f"%{search}%",
        f"%{search}%",
        f"%{search}%",
        f"%{search}%",
        PER_PAGE,
        offset
    )).fetchall()

    db.close()

    total_pages = (total + PER_PAGE - 1) // PER_PAGE

    return render_template(
        "employees/index.html",
        employees=data,
        search=search,
        page=page,
        total_pages=total_pages
    )


@employees.route("/employees/add", methods=["GET", "POST"])
def add_employee():
    check = manager_only()
    if check:
        return check

    db = get_db()

    try:
        companies = db.execute("""
            SELECT company_id, company_name
            FROM companies
        """).fetchall()

        departments = db.execute("""
            SELECT department_id, department_name
            FROM departments
        """).fetchall()

        if request.method == "POST":
            try:
                db.execute("""
                    INSERT INTO employees (
                        company_id,
                        department_id,
                        employee_name,
                        email,
                        phone,
                        designation,
                        joining_date,
                        salary,
                        status
                    )
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, (
                    request.form["company_id"],
                    request.form["department_id"],
                    request.form["employee_name"],
                    request.form["email"],
                    request.form["phone"],
                    request.form["designation"],
                    request.form["joining_date"],
                    request.form["salary"],
                    request.form["status"]
                ))
                db.commit()

                # Get new employee_id
                employee_id = db.execute(
                    "SELECT last_insert_rowid()"
                ).fetchone()[0]

                # Create next employee username
                last = db.execute("""
                    SELECT MAX(CAST(SUBSTR(username, 9) AS INTEGER))
                    FROM users
                    WHERE username LIKE 'employee%'
                """).fetchone()[0]

                if last is None:
                    last = 0

                username = f"employee{last + 1}"

                # Generate a unique one-time password; never use a shared default.
                temporary_password = secrets.token_urlsafe(12)

                # Create user account with a password hash.
                cursor = db.execute("""
                    INSERT INTO users
                    (
                        company_id,
                        full_name,
                        email,
                        password,
                        role,
                        username,
                        status
                    )
                    VALUES (?, ?, ?, ?, ?, ?, ?)
                """, (
                    request.form["company_id"],
                    request.form["employee_name"],
                    request.form["email"],
                    generate_password_hash(temporary_password),
                    "Employee",
                    username,
                    request.form["status"]
                ))

                # Get new user_id
                user_id = cursor.lastrowid

                # Link employee to user
                db.execute("""
                    UPDATE employees
                    SET user_id = ?
                    WHERE employee_id = ?
                """, (
                    user_id,
                    employee_id
                ))

                db.commit()
                flash(
                    f"Employee account created. Username: {username} | "
                    f"One-time temporary password: {temporary_password}. "
                    "Share it securely; it will not be shown again.",
                    "success"
                )
                return redirect("/employees")

            except sqlite3.IntegrityError as e:
                error = str(e)

                if "employees.email" in error:
                    message = "An employee with this email already exists."
                elif "employees.phone" in error:
                    message = "This phone number is already registered."
                else:
                    message = "Unable to create employee due to duplicate data."

                return render_template(
                    "employees/add.html",
                    companies=companies,
                    departments=departments,
                    error=message
                )

        # GET request – show the form
        return render_template(
            "employees/add.html",
            companies=companies,
            departments=departments
        )

    finally:
        db.close()


@employees.route("/employees/edit/<int:id>", methods=["GET", "POST"])
def edit_employee(id):
    check = manager_only()
    if check:
        return check

    db = get_db()

    try:
        companies = db.execute("""
            SELECT company_id, company_name
            FROM companies
        """).fetchall()

        departments = db.execute("""
            SELECT department_id, department_name
            FROM departments
        """).fetchall()

        if request.method == "POST":
            try:
                employee = db.execute("""
SELECT user_id
FROM employees
WHERE employee_id = ?
""", (id,)).fetchone()

                if employee and employee["user_id"]:
                    db.execute("""
    UPDATE users
    SET
        full_name = ?,
        email = ?,
        status = ?
    WHERE user_id = ?
    """, (
                        request.form["employee_name"],
                        request.form["email"],
                        request.form["status"],
                        employee["user_id"]
                    ))

                db.execute("""
                    UPDATE employees
                    SET
                        company_id = ?,
                        department_id = ?,
                        employee_name = ?,
                        email = ?,
                        phone = ?,
                        designation = ?,
                        joining_date = ?,
                        salary = ?,
                        status = ?
                    WHERE employee_id = ?
                """, (
                    request.form["company_id"],
                    request.form["department_id"],
                    request.form["employee_name"],
                    request.form["email"],
                    request.form["phone"],
                    request.form["designation"],
                    request.form["joining_date"],
                    request.form["salary"],
                    request.form["status"],
                    id
                ))
                db.commit()
                return redirect("/employees")

            except sqlite3.IntegrityError as e:
                error = str(e)

                if "employees.email" in error:
                    message = "An employee with this email already exists."
                elif "employees.phone" in error:
                    message = "This phone number is already registered."
                else:
                    message = "Unable to update employee due to duplicate data."

                employee = db.execute("""
                    SELECT * FROM employees WHERE employee_id = ?
                """, (id,)).fetchone()

                return render_template(
                    "employees/edit.html",
                    employee=employee,
                    companies=companies,
                    departments=departments,
                    error=message
                )

        employee = db.execute("""
            SELECT * FROM employees WHERE employee_id = ?
        """, (id,)).fetchone()

        return render_template(
            "employees/edit.html",
            employee=employee,
            companies=companies,
            departments=departments
        )

    finally:
        db.close()


@employees.route("/employees/delete/<int:id>")
def delete_employee(id):
    check = manager_only()
    if check:
        return check

    db = get_db()

    try:
        employee = db.execute("""
SELECT user_id
FROM employees
WHERE employee_id = ?
""", (id,)).fetchone()

        if employee and employee["user_id"]:
            db.execute("""
    DELETE FROM users
    WHERE user_id = ?
    """, (employee["user_id"],))

        db.execute("""
DELETE FROM employees
WHERE employee_id = ?
""", (id,))

        db.commit()

        return redirect("/employees")

    except sqlite3.IntegrityError:
        return """
        <h2>Cannot Delete Employee</h2>
        <p>This employee is linked with Attendance, Tasks or other records.</p>
        <a href="/employees">← Back to Employees</a>
        """

    finally:
        db.close()


@employees.route("/employees/deactivate/<int:id>")
def deactivate_employee(id):
    check = manager_only()
    if check:
        return check

    db = get_db()

    try:
        employee = db.execute("""
            SELECT user_id
            FROM employees
            WHERE employee_id=?
        """, (id,)).fetchone()

        if employee:
            if employee["user_id"]:
                db.execute("""
                UPDATE users
                SET status='Inactive'
                WHERE user_id=?
            """, (employee["user_id"],))

            db.execute("""
                UPDATE employees
                SET status='Inactive'
                WHERE employee_id=?
            """, (id,))

            db.commit()

        return redirect("/employees")

    finally:
        db.close()


@employees.route("/employees/activate/<int:id>")
def activate_employee(id):
    check = manager_only()
    if check:
        return check

    db = get_db()

    try:
        employee = db.execute("""
            SELECT user_id
            FROM employees
            WHERE employee_id=?
        """, (id,)).fetchone()

        if employee:
            if employee["user_id"]:
                db.execute("""
                UPDATE users
                SET status='Active'
                WHERE user_id=?
            """, (employee["user_id"],))

            db.execute("""
                UPDATE employees
                SET status='Active'
                WHERE employee_id=?
            """, (id,))

            db.commit()

        return redirect("/employees")

    finally:
        db.close()