from flask import Blueprint, render_template, request, redirect
from utils.db import get_db
import sqlite3

tasks = Blueprint("tasks", __name__)


@tasks.route("/tasks")
def task_page():
    search = request.args.get("search", "")
    db = get_db()
    try:
        data = db.execute("""
            SELECT
                t.task_id,
                t.task_name,
                p.project_name,
                e.employee_name,
                t.priority,
                t.due_date,
                t.status
            FROM tasks t
            JOIN projects p
                ON t.project_id = p.project_id
            JOIN employees e
                ON t.employee_id = e.employee_id
            WHERE
                t.task_name LIKE ?
                OR p.project_name LIKE ?
                OR e.employee_name LIKE ?
                OR t.priority LIKE ?
                OR t.status LIKE ?
            ORDER BY t.task_id DESC
            LIMIT 100
        """, (
            f"%{search}%",
            f"%{search}%",
            f"%{search}%",
            f"%{search}%",
            f"%{search}%"
        )).fetchall()
        return render_template(
            "tasks/index.html",
            tasks=data,
            search=search
        )
    finally:
        db.close()


@tasks.route("/tasks/add", methods=["GET", "POST"])
def add_task():
    db = get_db()
    try:
        companies = db.execute("""
            SELECT company_id, company_name
            FROM companies
        """).fetchall()
        projects = db.execute("""
            SELECT project_id, project_name
            FROM projects
        """).fetchall()
        employees = db.execute("""
            SELECT employee_id, employee_name
            FROM employees
        """).fetchall()

        if request.method == "POST":
            try:
                db.execute("""
                    INSERT INTO tasks
                    (
                        company_id,
                        project_id,
                        employee_id,
                        task_name,
                        priority,
                        due_date,
                        status
                    )
                    VALUES (?, ?, ?, ?, ?, ?, ?)
                """, (
                    request.form["company_id"],
                    request.form["project_id"],
                    request.form["employee_id"],
                    request.form["task_name"],
                    request.form["priority"],
                    request.form["due_date"],
                    request.form["status"]
                ))
                db.commit()
                return redirect("/tasks")
            except sqlite3.IntegrityError as e:
                error = str(e)
                if "FOREIGN KEY" in error:
                    message = "Invalid employee, company or project."
                elif "UNIQUE" in error:
                    message = "Duplicate task."
                else:
                    message = "Unable to save task."
                return render_template(
                    "tasks/add.html",
                    companies=companies,
                    projects=projects,
                    employees=employees,
                    error=message
                )

        return render_template(
            "tasks/add.html",
            companies=companies,
            projects=projects,
            employees=employees
        )
    finally:
        db.close()


@tasks.route("/tasks/edit/<int:id>", methods=["GET", "POST"])
def edit_task(id):
    db = get_db()
    try:
        if request.method == "POST":
            try:
                db.execute("""
                    UPDATE tasks
                    SET
                        company_id=?,
                        project_id=?,
                        employee_id=?,
                        task_name=?,
                        priority=?,
                        due_date=?,
                        status=?
                    WHERE task_id=?
                """, (
                    request.form["company_id"],
                    request.form["project_id"],
                    request.form["employee_id"],
                    request.form["task_name"],
                    request.form["priority"],
                    request.form["due_date"],
                    request.form["status"],
                    id
                ))
                db.commit()
                return redirect("/tasks")
            except sqlite3.IntegrityError as e:
                error = str(e)
                if "FOREIGN KEY" in error:
                    message = "Invalid employee, company or project."
                elif "UNIQUE" in error:
                    message = "Duplicate task."
                else:
                    message = "Unable to save task."
                task = db.execute("""
                    SELECT *
                    FROM tasks
                    WHERE task_id=?
                """, (id,)).fetchone()
                companies = db.execute("""
                    SELECT company_id, company_name
                    FROM companies
                """).fetchall()
                projects = db.execute("""
                    SELECT project_id, project_name
                    FROM projects
                """).fetchall()
                employees = db.execute("""
                    SELECT employee_id, employee_name
                    FROM employees
                """).fetchall()
                return render_template(
                    "tasks/edit.html",
                    task=task,
                    companies=companies,
                    projects=projects,
                    employees=employees,
                    error=message
                )

        task = db.execute("""
            SELECT *
            FROM tasks
            WHERE task_id=?
        """, (id,)).fetchone()
        companies = db.execute("""
            SELECT company_id, company_name
            FROM companies
        """).fetchall()
        projects = db.execute("""
            SELECT project_id, project_name
            FROM projects
        """).fetchall()
        employees = db.execute("""
            SELECT employee_id, employee_name
            FROM employees
        """).fetchall()
        return render_template(
            "tasks/edit.html",
            task=task,
            companies=companies,
            projects=projects,
            employees=employees
        )
    finally:
        db.close()


@tasks.route("/tasks/delete/<int:id>")
def delete_task(id):
    db = get_db()
    try:
        db.execute("""
            DELETE FROM tasks
            WHERE task_id=?
        """, (id,))
        db.commit()
        return redirect("/tasks")
    finally:
        db.close()