from flask import Blueprint, render_template, request, redirect, session
from utils.db import get_db
from math import ceil

def manager_only():
    if "role" not in session:
        return redirect("/")

    if session["role"] != "Manager":
        return "403 Access Denied", 403

    return None

departments = Blueprint("departments", __name__)


# ==========================
# Department List
# ==========================
@departments.route("/departments")
def departments_page():
    search = request.args.get("search", "").strip()
    company = request.args.get("company", "").strip()
    page = request.args.get("page", 1, type=int)

    role = session.get("role")

    PER_PAGE = 25
    offset = (page - 1) * PER_PAGE

    db = get_db()

    try:
        # KPI Cards
        total_departments = db.execute(
            "SELECT COUNT(*) FROM departments"
        ).fetchone()[0]

        companies_count = db.execute(
            "SELECT COUNT(*) FROM companies"
        ).fetchone()[0]

        if role == "Manager":
            total = db.execute("""
                SELECT COUNT(*)
                FROM departments d
                JOIN companies c
                    ON d.company_id = c.company_id
                WHERE
                (
                    d.department_name LIKE ?
                    OR d.department_head LIKE ?
                    OR c.company_name LIKE ?
                )
                AND
                (?='' OR d.company_id=?)
            """, (
                f"%{search}%",
                f"%{search}%",
                f"%{search}%",
                company,
                company
            )).fetchone()[0]
        else:
            # Temporary employee version
            total = db.execute("""
                SELECT COUNT(*)
                FROM departments d
                JOIN companies c
                    ON d.company_id = c.company_id
                WHERE
                    d.department_name LIKE ?
                    OR d.department_head LIKE ?
                    OR c.company_name LIKE ?
            """, (
                f"%{search}%",
                f"%{search}%",
                f"%{search}%"
            )).fetchone()[0]

        total_pages = ceil(total / PER_PAGE) if total else 1

        if role == "Manager":
            data = db.execute("""
                SELECT
                    d.department_id,
                    d.department_name,
                    d.department_head,
                    d.company_id,
                    c.company_name,
                    d.created_at,
                    COUNT(e.employee_id) AS employee_count
                FROM departments d
                JOIN companies c
                    ON d.company_id = c.company_id
                LEFT JOIN employees e
                    ON d.department_id = e.department_id
                WHERE
                (
                    d.department_name LIKE ?
                    OR d.department_head LIKE ?
                    OR c.company_name LIKE ?
                )
                AND
                (?='' OR d.company_id=?)
                GROUP BY
                    d.department_id,
                    d.department_name,
                    d.department_head,
                    d.company_id,
                    c.company_name,
                    d.created_at
                ORDER BY d.department_id DESC
                LIMIT ? OFFSET ?
            """, (
                f"%{search}%",
                f"%{search}%",
                f"%{search}%",
                company,
                company,
                PER_PAGE,
                offset
            )).fetchall()
        else:
            # Temporary employee version
            data = db.execute("""
                SELECT
                    d.department_id,
                    d.department_name,
                    d.department_head,
                    d.company_id,
                    c.company_name,
                    d.created_at,
                    COUNT(e.employee_id) AS employee_count
                FROM departments d
                JOIN companies c
                    ON d.company_id = c.company_id
                LEFT JOIN employees e
                    ON d.department_id = e.department_id
                WHERE
                    d.department_name LIKE ?
                    OR d.department_head LIKE ?
                    OR c.company_name LIKE ?
                GROUP BY
                    d.department_id,
                    d.department_name,
                    d.department_head,
                    d.company_id,
                    c.company_name,
                    d.created_at
                ORDER BY d.department_id DESC
                LIMIT ? OFFSET ?
            """, (
                f"%{search}%",
                f"%{search}%",
                f"%{search}%",
                PER_PAGE,
                offset
            )).fetchall()

        return render_template(
            "departments/index.html",
            departments=data,
            search=search,
            page=page,
            total_pages=total_pages,
            total_departments=total_departments,
            companies_count=companies_count
        )

    finally:
        db.close()


# ==========================
# Add Department
# ==========================
@departments.route("/departments/add", methods=["GET", "POST"])
def add_department():
    check = manager_only()
    if check:
        return check

    db = get_db()

    try:
        companies = db.execute("""
            SELECT
                company_id,
                company_name
            FROM companies
            ORDER BY company_name
        """).fetchall()

        if request.method == "POST":
            # Prevent Duplicate Department
            existing = db.execute("""
                SELECT department_id
                FROM departments
                WHERE
                    LOWER(department_name)=LOWER(?)
                    AND company_id=?
            """, (
                request.form["department_name"],
                request.form["company_id"]
            )).fetchone()

            if existing:
                return render_template(
                    "departments/add.html",
                    companies=companies,
                    error="Department already exists."
                )

            db.execute("""
                INSERT INTO departments
                (
                    company_id,
                    department_name,
                    department_head
                )
                VALUES (?, ?, ?)
            """, (
                request.form["company_id"],
                request.form["department_name"],
                request.form["department_head"]
            ))

            db.commit()
            return redirect("/departments")

        return render_template(
            "departments/add.html",
            companies=companies
        )

    finally:
        db.close()


# ==========================
# Edit Department
# ==========================
@departments.route("/departments/edit/<int:id>", methods=["GET", "POST"])
def edit_department(id):
    check = manager_only()
    if check:
        return check

    db = get_db()

    try:
        if request.method == "POST":
            db.execute("""
                UPDATE departments
                SET
                    company_id=?,
                    department_name=?,
                    department_head=?
                WHERE department_id=?
            """, (
                request.form["company_id"],
                request.form["department_name"],
                request.form["department_head"],
                id
            ))

            db.commit()
            return redirect("/departments")

        department = db.execute("""
            SELECT *
            FROM departments
            WHERE department_id=?
        """, (id,)).fetchone()

        companies = db.execute("""
            SELECT
                company_id,
                company_name
            FROM companies
            ORDER BY company_name
        """).fetchall()

        return render_template(
            "departments/edit.html",
            department=department,
            companies=companies
        )

    finally:
        db.close()


# ==========================
# Delete Department
# ==========================
@departments.route("/departments/delete/<int:id>")
def delete_department(id):
    check = manager_only()
    if check:
        return check

    db = get_db()

    try:
        employee = db.execute("""
            SELECT COUNT(*)
            FROM employees
            WHERE department_id=?
        """, (id,)).fetchone()[0]

        if employee > 0:
            return """
            <h2>Cannot Delete Department</h2>
            <p>Employees are assigned to this department.</p>
            <a href="/departments">← Back</a>
            """

        db.execute("""
            DELETE FROM departments
            WHERE department_id=?
        """, (id,))

        db.commit()
        return redirect("/departments")

    finally:
        db.close()