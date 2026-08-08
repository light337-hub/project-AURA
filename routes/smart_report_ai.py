from flask import Blueprint, render_template
from utils.db import get_db

smart_report_ai = Blueprint("smart_report_ai", __name__)

@smart_report_ai.route("/smart-report-ai")
def smart_report():

    db = get_db()

    employees = db.execute(
        "SELECT COUNT(*) FROM employees"
    ).fetchone()[0]

    departments = db.execute(
        "SELECT COUNT(*) FROM departments"
    ).fetchone()[0]

    projects = db.execute(
        "SELECT COUNT(*) FROM projects"
    ).fetchone()[0]

    completed = db.execute(
        "SELECT COUNT(*) FROM projects WHERE status='Completed'"
    ).fetchone()[0]

    progress = db.execute(
        "SELECT COUNT(*) FROM projects WHERE status='In Progress'"
    ).fetchone()[0]

    planning = db.execute(
        "SELECT COUNT(*) FROM projects WHERE status='Planning'"
    ).fetchone()[0]

    db.close()

    completion_rate = round((completed / projects) * 100, 2) if projects else 0

    return render_template(
        "smart_report_ai.html",
        employees=employees,
        departments=departments,
        projects=projects,
        completed=completed,
        progress=progress,
        planning=planning,
        completion_rate=completion_rate
    )