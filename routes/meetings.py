from flask import Blueprint, render_template, request, redirect, url_for, session
from utils.db import get_db
from math import ceil

def manager_only():
    if "role" not in session:
        return redirect("/")

    if session["role"] != "Manager":
        return "403 Access Denied", 403

    return None

meetings = Blueprint("meetings", __name__)


# ==========================
# Meeting List
# ==========================
@meetings.route("/meetings")
def meeting_list():
    search = request.args.get("search", "").strip()
    status = request.args.get("status", "").strip()
    page = request.args.get("page", 1, type=int)

    role = session.get("role")
    user_id = session.get("user_id")

    PER_PAGE = 25
    offset = (page - 1) * PER_PAGE

    db = get_db()

    try:
        # KPI stats (same for both roles)
        total_meetings = db.execute(
            "SELECT COUNT(*) FROM meetings"
        ).fetchone()[0]

        upcoming_meetings = db.execute(
            "SELECT COUNT(*) FROM meetings WHERE status='Upcoming'"
        ).fetchone()[0]

        completed_meetings = db.execute(
            "SELECT COUNT(*) FROM meetings WHERE status='Completed'"
        ).fetchone()[0]

        cancelled_meetings = db.execute(
            "SELECT COUNT(*) FROM meetings WHERE status='Cancelled'"
        ).fetchone()[0]

        # ==================================================
        # TOTAL & DATA QUERIES (role-based)
        # ==================================================
        if role == "Manager":
            total = db.execute("""
                SELECT COUNT(*)
                FROM meetings
                WHERE
                (
                    meeting_title LIKE ?
                    OR organizer LIKE ?
                    OR status LIKE ?
                    OR meeting_date LIKE ?
                )
                AND
                (?='' OR status=?)
            """, (
                f"%{search}%",
                f"%{search}%",
                f"%{search}%",
                f"%{search}%",
                status,
                status
            )).fetchone()[0]

            total_pages = ceil(total / PER_PAGE) if total else 1

            # Manager data query
            meetings_data = db.execute("""
                SELECT *
                FROM meetings
                WHERE
                (
                    meeting_title LIKE ?
                    OR organizer LIKE ?
                    OR status LIKE ?
                    OR meeting_date LIKE ?
                )
                AND
                (?='' OR status=?)
                ORDER BY meeting_date DESC
                LIMIT ? OFFSET ?
            """, (
                f"%{search}%",
                f"%{search}%",
                f"%{search}%",
                f"%{search}%",
                status,
                status,
                PER_PAGE,
                offset
            )).fetchall()

        else:
            total = db.execute("""
                SELECT COUNT(*)
                FROM meetings
                WHERE
                (
                    meeting_title LIKE ?
                    OR organizer LIKE ?
                    OR status LIKE ?
                    OR meeting_date LIKE ?
                )
                AND
                (?='' OR status=?)
            """, (
                f"%{search}%",
                f"%{search}%",
                f"%{search}%",
                f"%{search}%",
                status,
                status
            )).fetchone()[0]

            total_pages = ceil(total / PER_PAGE) if total else 1

            # Employee data query
            meetings_data = db.execute("""
                SELECT *
                FROM meetings
                WHERE
                (
                    meeting_title LIKE ?
                    OR organizer LIKE ?
                    OR status LIKE ?
                    OR meeting_date LIKE ?
                )
                AND
                (?='' OR status=?)
                ORDER BY meeting_date DESC
                LIMIT ? OFFSET ?
            """, (
                f"%{search}%",
                f"%{search}%",
                f"%{search}%",
                f"%{search}%",
                status,
                status,
                PER_PAGE,
                offset
            )).fetchall()

        return render_template(
            "meetings/index.html",
            meetings=meetings_data,
            search=search,
            status=status,
            page=page,
            total_pages=total_pages,
            total_meetings=total_meetings,
            upcoming_meetings=upcoming_meetings,
            completed_meetings=completed_meetings,
            cancelled_meetings=cancelled_meetings
        )

    finally:
        db.close()
# ==========================
# Add Meeting
# ==========================
@meetings.route("/add-meeting", methods=["GET", "POST"])
def add_meeting():
    check = manager_only()
    if check:
        return check

    db = get_db()

    try:
        if request.method == "POST":
            db.execute("""
                INSERT INTO meetings
                (
                    company_id,
                    department_id,
                    meeting_title,
                    organizer,
                    meeting_date,
                    meeting_time,
                    participants,
                    agenda,
                    status
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                request.form["company_id"],
                request.form["department_id"],
                request.form["meeting_title"],
                request.form["organizer"],
                request.form["meeting_date"],
                request.form["meeting_time"],
                request.form["participants"],
                request.form["agenda"],
                request.form["status"]
            ))

            db.commit()
            return redirect(url_for("meetings.meeting_list"))

        companies = db.execute(
            "SELECT company_id, company_name FROM companies"
        ).fetchall()

        departments = db.execute(
            "SELECT department_id, department_name FROM departments"
        ).fetchall()

        return render_template(
            "meetings/add.html",
            companies=companies,
            departments=departments
        )

    finally:
        db.close()


# ==========================
# Edit Meeting
# ==========================
@meetings.route("/edit-meeting/<int:meeting_id>", methods=["GET", "POST"])
def edit_meeting(meeting_id):
    check = manager_only()
    if check:
        return check

    db = get_db()

    try:
        if request.method == "POST":
            db.execute("""
                UPDATE meetings
                SET
                    company_id=?,
                    department_id=?,
                    meeting_title=?,
                    organizer=?,
                    meeting_date=?,
                    meeting_time=?,
                    participants=?,
                    agenda=?,
                    status=?
                WHERE meeting_id=?
            """, (
                request.form["company_id"],
                request.form["department_id"],
                request.form["meeting_title"],
                request.form["organizer"],
                request.form["meeting_date"],
                request.form["meeting_time"],
                request.form["participants"],
                request.form["agenda"],
                request.form["status"],
                meeting_id
            ))

            db.commit()
            return redirect(url_for("meetings.meeting_list"))

        meeting = db.execute(
            "SELECT * FROM meetings WHERE meeting_id=?",
            (meeting_id,)
        ).fetchone()

        companies = db.execute(
            "SELECT * FROM companies"
        ).fetchall()

        departments = db.execute(
            "SELECT * FROM departments"
        ).fetchall()

        return render_template(
            "meetings/edit.html",
            meeting=meeting,
            companies=companies,
            departments=departments
        )

    finally:
        db.close()


# ==========================
# View Meeting
# ==========================
@meetings.route("/meeting/<int:meeting_id>")
def view_meeting(meeting_id):

    db = get_db()

    try:
        meeting = db.execute("""
            SELECT
                m.*,
                c.company_name,
                d.department_name
            FROM meetings m
            LEFT JOIN companies c
                ON m.company_id = c.company_id
            LEFT JOIN departments d
                ON m.department_id = d.department_id
            WHERE m.meeting_id = ?
        """, (meeting_id,)).fetchone()

        return render_template(
            "meetings/view.html",
            meeting=meeting,
            role=session.get("role")      # ← THIS LINE MUST EXIST
        )

    finally:
        db.close()

# ==========================
# Delete Meeting
# ==========================
@meetings.route("/delete-meeting/<int:meeting_id>")
def delete_meeting(meeting_id):
    check = manager_only()
    if check:
        return check

    db = get_db()

    try:
        db.execute(
            "DELETE FROM meetings WHERE meeting_id = ?",
            (meeting_id,)
        )

        db.commit()
        return redirect(url_for("meetings.meeting_list"))

    finally:
        db.close()