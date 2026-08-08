from flask import Blueprint, render_template, request, redirect, session
from utils.db import get_db
from math import ceil

attendance = Blueprint("attendance", __name__)


def manager_only():
    if "role" not in session:
        return redirect("/")

    if session["role"] != "Manager":
        return "403 Access Denied", 403

    return None


# ==========================
# Attendance List
# ==========================
@attendance.route("/attendance")
def attendance_page():
    search = request.args.get("search", "").strip()
    status = request.args.get("status", "").strip()
    date = request.args.get("date", "").strip()
    page = request.args.get("page", 1, type=int)

    PER_PAGE = 25
    offset = (page - 1) * PER_PAGE

    db = get_db()
    role = session.get("role")
    user_id = session.get("user_id")

    print("=" * 50)
    print("SESSION USER ID :", user_id)
    print("SESSION ROLE    :", role)
    print("=" * 50)

    try:
        if role == "Manager":
            # ===== Manager: Global KPI counts =====
            present_count = db.execute("""
                SELECT COUNT(*)
                FROM attendance
                WHERE status='Present'
            """).fetchone()[0]

            absent_count = db.execute("""
                SELECT COUNT(*)
                FROM attendance
                WHERE status='Absent'
            """).fetchone()[0]

            leave_count = db.execute("""
                SELECT COUNT(*)
                FROM attendance
                WHERE status='Leave'
            """).fetchone()[0]

            late_count = db.execute("""
                SELECT COUNT(*)
                FROM attendance
                WHERE status='Late'
            """).fetchone()[0]

            total_attendance = (
                present_count +
                absent_count +
                leave_count +
                late_count
            )

            # ===== Manager: All records =====
            total = db.execute("""
                SELECT COUNT(*)
                FROM attendance a
                JOIN employees e
                    ON a.employee_id = e.employee_id
                WHERE
                (
                    e.employee_name LIKE ?
                    OR a.check_in LIKE ?
                    OR a.check_out LIKE ?
                )
                AND (?='' OR a.status=?)
                AND (?='' OR a.attendance_date=?)
            """, (
                f"%{search}%",
                f"%{search}%",
                f"%{search}%",
                status,
                status,
                date,
                date
            )).fetchone()[0]

            data = db.execute("""
                SELECT
                    a.attendance_id,
                    e.employee_id,
                    e.employee_name,
                    d.department_name,
                    a.attendance_date,
                    a.check_in,
                    a.check_out,
                    ROUND(
                        (
                            julianday('2000-01-01 ' || a.check_out)
                            -
                            julianday('2000-01-01 ' || a.check_in)
                        ) * 24,
                        2
                    ) AS working_hours,
                    a.status
                FROM attendance a
                JOIN employees e
                    ON a.employee_id = e.employee_id
                JOIN departments d
                    ON e.department_id = d.department_id
                WHERE
                (
                    e.employee_name LIKE ?
                    OR a.check_in LIKE ?
                    OR a.check_out LIKE ?
                )
                AND (?='' OR a.status=?)
                AND (?='' OR a.attendance_date=?)
                ORDER BY a.attendance_date DESC
                LIMIT ? OFFSET ?
            """, (
                f"%{search}%",
                f"%{search}%",
                f"%{search}%",
                status,
                status,
                date,
                date,
                PER_PAGE,
                offset
            )).fetchall()

        else:
            # ===== Employee: Personal KPI counts =====
            present_count = db.execute("""
                SELECT COUNT(*)
                FROM attendance a
                JOIN employees e ON a.employee_id = e.employee_id
                WHERE e.user_id = ?
                AND a.status = 'Present'
            """, (user_id,)).fetchone()[0]

            absent_count = db.execute("""
                SELECT COUNT(*)
                FROM attendance a
                JOIN employees e ON a.employee_id = e.employee_id
                WHERE e.user_id = ?
                AND a.status = 'Absent'
            """, (user_id,)).fetchone()[0]

            leave_count = db.execute("""
                SELECT COUNT(*)
                FROM attendance a
                JOIN employees e ON a.employee_id = e.employee_id
                WHERE e.user_id = ?
                AND a.status = 'Leave'
            """, (user_id,)).fetchone()[0]

            late_count = db.execute("""
                SELECT COUNT(*)
                FROM attendance a
                JOIN employees e ON a.employee_id = e.employee_id
                WHERE e.user_id = ?
                AND a.status = 'Late'
            """, (user_id,)).fetchone()[0]

            total_attendance = (
                present_count +
                absent_count +
                leave_count +
                late_count
            )

            # ===== Employee: Only own records =====
            total = db.execute("""
                SELECT COUNT(*)
                FROM attendance a
                JOIN employees e
                    ON a.employee_id = e.employee_id
                WHERE
                    e.user_id = ?
                AND
                (
                    a.check_in LIKE ?
                    OR a.check_out LIKE ?
                    OR a.attendance_date LIKE ?
                    OR a.status LIKE ?
                )
                AND (?='' OR a.status=?)
                AND (?='' OR a.attendance_date=?)
            """, (
                user_id,
                f"%{search}%",
                f"%{search}%",
                f"%{search}%",
                f"%{search}%",
                status,
                status,
                date,
                date
            )).fetchone()[0]

            data = db.execute("""
                SELECT
                    a.attendance_id,
                    e.employee_id,
                    e.employee_name,
                    d.department_name,
                    a.attendance_date,
                    a.check_in,
                    a.check_out,
                    ROUND(
                        (
                            julianday('2000-01-01 ' || a.check_out)
                            -
                            julianday('2000-01-01 ' || a.check_in)
                        ) * 24,
                        2
                    ) AS working_hours,
                    a.status
                FROM attendance a
                JOIN employees e
                    ON a.employee_id = e.employee_id
                JOIN departments d
                    ON e.department_id = d.department_id
                WHERE
                    e.user_id = ?
                AND
                (
                    a.check_in LIKE ?
                    OR a.check_out LIKE ?
                    OR a.attendance_date LIKE ?
                    OR a.status LIKE ?
                )
                AND (?='' OR a.status=?)
                AND (?='' OR a.attendance_date=?)
                ORDER BY a.attendance_date DESC
                LIMIT ? OFFSET ?
            """, (
                user_id,
                f"%{search}%",
                f"%{search}%",
                f"%{search}%",
                f"%{search}%",
                status,
                status,
                date,
                date,
                PER_PAGE,
                offset
            )).fetchall()

        total_pages = ceil(total / PER_PAGE) if total else 1

        return render_template(
            "attendance/index.html",
            attendance=data,

            search=search,
            status=status,
            date=date,

            page=page,
            total_pages=total_pages,

            total_attendance=total_attendance,
            present_count=present_count,
            absent_count=absent_count,
            leave_count=leave_count,
            late_count=late_count
        )

    finally:
        db.close()


# ==========================
# Add Attendance
# ==========================
@attendance.route("/attendance/add", methods=["GET", "POST"])
def add_attendance():
    check = manager_only()
    if check:
        return check

    db = get_db()

    try:
        if request.method == "POST":

            status = request.form["status"]

            check_in = request.form.get("check_in")
            check_out = request.form.get("check_out")

            if status in ["Leave", "Absent"]:
                check_in = None
                check_out = None

            db.execute("""
                INSERT INTO attendance
                (
                    company_id,
                    employee_id,
                    attendance_date,
                    check_in,
                    check_out,
                    status
                )
                VALUES (?, ?, ?, ?, ?, ?)
            """, (
                1,
                request.form["employee_id"],
                request.form["attendance_date"],
                check_in,
                check_out,
                status
            ))

            db.commit()
            return redirect("/attendance")

        employees = db.execute("""
            SELECT
                employee_id,
                employee_name
            FROM employees
            ORDER BY employee_name
        """).fetchall()

        return render_template(
            "attendance/add.html",
            employees=employees
        )

    finally:
        db.close()

# ==========================
# Edit Attendance
# ==========================
@attendance.route("/attendance/edit/<int:id>", methods=["GET", "POST"])
def edit_attendance(id):
    check = manager_only()
    if check:
        return check

    db = get_db()

    try:
        if request.method == "POST":
            db.execute("""
                UPDATE attendance
                SET
                    company_id=?,
                    employee_id=?,
                    attendance_date=?,
                    check_in=?,
                    check_out=?,
                    status=?
                WHERE attendance_id=?
            """, (
                1,
                request.form["employee_id"],
                request.form["attendance_date"],
                request.form.get("check_in"),
                request.form.get("check_out"),
                request.form["status"],
                id
            ))

            db.commit()
            return redirect("/attendance")

        attendance_record = db.execute("""
            SELECT *
            FROM attendance
            WHERE attendance_id=?
        """, (id,)).fetchone()

        employees = db.execute("""
            SELECT employee_id, employee_name
            FROM employees
            ORDER BY employee_name
        """).fetchall()

        return render_template(
            "attendance/edit.html",
            attendance=attendance_record,
            employees=employees
        )

    finally:
        db.close()


# ==========================
# View Attendance
# ==========================
@attendance.route("/attendance/<int:id>")
def view_attendance(id):

    db = get_db()

    try:
        attendance_record = db.execute("""
            SELECT
                a.*,
                e.employee_name,
                d.department_name
            FROM attendance a
            JOIN employees e
                ON a.employee_id = e.employee_id
            LEFT JOIN departments d
                ON e.department_id = d.department_id
            WHERE a.attendance_id=?
        """, (id,)).fetchone()

        return render_template(
            "attendance/view.html",
            attendance=attendance_record
        )

    finally:
        db.close()


# ==========================
# Delete Attendance
# ==========================
@attendance.route("/attendance/delete/<int:id>")
def delete_attendance(id):
    check = manager_only()
    if check:
        return check

    db = get_db()

    try:
        db.execute("""
            DELETE FROM attendance
            WHERE attendance_id=?
        """, (id,))

        db.commit()
        return redirect("/attendance")

    finally:
        db.close()


# ==========================
# Employee Check In
# ==========================
@attendance.route("/attendance/checkin", methods=["POST"])
def check_in():
    return "Coming Soon"