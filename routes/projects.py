from flask import Blueprint, render_template, request, redirect
from utils.db import get_db
from math import ceil
from flask import session

def manager_only():
    if "role" not in session:
        return redirect("/")

    if session["role"] != "Manager":
        return "403 Access Denied", 403

    return None

projects = Blueprint("projects", __name__)


# ==========================
# Project List
# ==========================
@projects.route("/projects")
def project_page():
    search = request.args.get("search", "").strip()
    status = request.args.get("status", "").strip()
    company = request.args.get("company", "").strip()
    page = request.args.get("page", 1, type=int)

    role = session.get("role")
    user_id = session.get("user_id")

    PER_PAGE = 25
    offset = (page - 1) * PER_PAGE

    db = get_db()

    try:
        # Project Statistics (KPI cards)
        total_projects = db.execute(
            "SELECT COUNT(*) FROM projects"
        ).fetchone()[0]

        planning_count = db.execute(
            "SELECT COUNT(*) FROM projects WHERE status='Planning'"
        ).fetchone()[0]

        in_progress_count = db.execute(
            "SELECT COUNT(*) FROM projects WHERE status='In Progress'"
        ).fetchone()[0]

        completed_count = db.execute(
            "SELECT COUNT(*) FROM projects WHERE status='Completed'"
        ).fetchone()[0]

        if role == "Manager":
            # Manager total query
            total = db.execute("""
                SELECT COUNT(*)
                FROM projects p
                JOIN companies c
                    ON p.company_id = c.company_id
                WHERE
                (
                    p.project_name LIKE ?
                    OR c.company_name LIKE ?
                    OR p.project_manager LIKE ?
                )
                AND
                (?='' OR p.status=?)
                AND
                (?='' OR p.company_id=?)
            """, (
                f"%{search}%",
                f"%{search}%",
                f"%{search}%",
                status,
                status,
                company,
                company
            )).fetchone()[0]

            total_pages = ceil(total / PER_PAGE) if total else 1

            # Manager data query (same filters as total)
            data = db.execute("""
                SELECT
                    p.project_id,
                    p.project_name,
                    c.company_name,
                    p.project_manager,
                    p.start_date,
                    p.end_date,
                    p.status
                FROM projects p
                JOIN companies c
                    ON p.company_id = c.company_id
                WHERE
                (
                    p.project_name LIKE ?
                    OR c.company_name LIKE ?
                    OR p.project_manager LIKE ?
                )
                AND
                (?='' OR p.status=?)
                AND
                (?='' OR p.company_id=?)
                ORDER BY p.project_id DESC
                LIMIT ? OFFSET ?
            """, (
                f"%{search}%",
                f"%{search}%",
                f"%{search}%",
                status,
                status,
                company,
                company,
                PER_PAGE,
                offset
            )).fetchall()

        else:
            # Employee total query (temporary – search only, no assignment filter yet)
            total = db.execute("""
                SELECT COUNT(*)
                FROM projects p
                JOIN companies c
                    ON p.company_id = c.company_id
                WHERE
                    p.project_name LIKE ?
                    OR c.company_name LIKE ?
                    OR p.project_manager LIKE ?
                    OR p.status LIKE ?
            """, (
                f"%{search}%",
                f"%{search}%",
                f"%{search}%",
                f"%{search}%"
            )).fetchone()[0]

            total_pages = ceil(total / PER_PAGE) if total else 1

            # Employee data query (temporary – search only)
            data = db.execute("""
                SELECT
                    p.project_id,
                    p.project_name,
                    c.company_name,
                    p.project_manager,
                    p.start_date,
                    p.end_date,
                    p.status
                FROM projects p
                JOIN companies c
                    ON p.company_id = c.company_id
                WHERE
                    p.project_name LIKE ?
                    OR c.company_name LIKE ?
                    OR p.project_manager LIKE ?
                    OR p.status LIKE ?
                ORDER BY p.project_id DESC
                LIMIT ? OFFSET ?
            """, (
                f"%{search}%",
                f"%{search}%",
                f"%{search}%",
                f"%{search}%",
                PER_PAGE,
                offset
            )).fetchall()

        return render_template(
            "projects/index.html",
            projects=data,
            search=search,
            status=status,
            company=company,
            page=page,
            total_pages=total_pages,
            total_projects=total_projects,
            planning_count=planning_count,
            in_progress_count=in_progress_count,
            completed_count=completed_count
        )

    finally:
        db.close()


# ==========================
# Add Project
# ==========================
@projects.route("/projects/add", methods=["GET", "POST"])
def add_project():

    check = manager_only()
    if check:
        return check

    db = get_db()

    try:
        if request.method == "POST":
            db.execute("""
                INSERT INTO projects
                (
                    company_id,
                    project_name,
                    project_manager,
                    start_date,
                    end_date,
                    status
                )
                VALUES (?, ?, ?, ?, ?, ?)
            """, (
                request.form["company_id"],
                request.form["project_name"],
                request.form["project_manager"],
                request.form["start_date"],
                request.form["end_date"],
                request.form["status"]
            ))

            db.commit()
            return redirect("/projects")

        companies = db.execute("""
            SELECT company_id, company_name
            FROM companies
            ORDER BY company_name
        """).fetchall()

        return render_template(
            "projects/add.html",
            companies=companies
        )

    finally:
        db.close()


# ==========================
# Edit Project
# ==========================
@projects.route("/projects/edit/<int:id>", methods=["GET", "POST"])
def edit_project(id):

    check = manager_only()
    if check:
        return check

    db = get_db()

    try:
        if request.method == "POST":
            db.execute("""
                UPDATE projects
                SET
                    company_id=?,
                    project_name=?,
                    project_manager=?,
                    start_date=?,
                    end_date=?,
                    status=?
                WHERE project_id=?
            """, (
                request.form["company_id"],
                request.form["project_name"],
                request.form["project_manager"],
                request.form["start_date"],
                request.form["end_date"],
                request.form["status"],
                id
            ))

            db.commit()
            return redirect("/projects")

        project = db.execute("""
            SELECT *
            FROM projects
            WHERE project_id=?
        """, (id,)).fetchone()

        companies = db.execute("""
            SELECT company_id, company_name
            FROM companies
            ORDER BY company_name
        """).fetchall()

        return render_template(
            "projects/edit.html",
            project=project,
            companies=companies
        )

    finally:
        db.close()


# ==========================
# Delete Project
# ==========================
@projects.route("/projects/delete/<int:id>")
def delete_project(id):

    check = manager_only()
    if check:
        return check

    db = get_db()

    try:
        db.execute("""
            DELETE FROM projects
            WHERE project_id=?
        """, (id,))

        db.commit()
        return redirect("/projects")

    finally:
        db.close()