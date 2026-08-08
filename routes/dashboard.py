from flask import Blueprint, render_template, jsonify, session
from utils.db import get_db
from datetime import date

dashboard = Blueprint("dashboard", __name__)


# ---------------------------------------------------------------------------
# Role / helper utilities
# ---------------------------------------------------------------------------

def _current_role():
    """Reads the logged-in user's role from the session.
    Defaults to 'manager' when no role is present, to preserve existing
    behaviour for any session that predates role-based access."""
    role = session.get("role")
    return (role or "manager").strip().lower()


def _is_manager():
    return _current_role() != "employee"


def _table_columns(db, table):
    """Returns the set of column names for a table, or an empty set if the
    table does not exist / cannot be inspected."""
    try:
        rows = db.execute(f"PRAGMA table_info({table})").fetchall()
        return {row["name"] for row in rows}
    except Exception:
        return set()


def _first_existing(columns, candidates):
    """Returns the first candidate column name that exists in `columns`."""
    for c in candidates:
        if c in columns:
            return c
    return None


def _resolve_employee_id(db):
    """Resolves the employee_id for the logged-in user.
    Tries session['employee_id'] first, then looks the employee up by a
    user_id-style column, then falls back to assuming the session user_id
    IS the employee_id (common single-table pattern)."""
    if session.get("employee_id"):
        return session.get("employee_id")

    user_id = session.get("user_id")
    if not user_id:
        return None

    emp_cols = _table_columns(db, "employees")
    if not emp_cols:
        return None

    link_col = _first_existing(emp_cols, ["user_id", "account_id", "login_id"])
    if link_col:
        row = db.execute(
            f"SELECT employee_id FROM employees WHERE {link_col} = ?",
            (user_id,)
        ).fetchone()
        if row:
            return row["employee_id"]

    if "employee_id" in emp_cols:
        row = db.execute(
            "SELECT employee_id FROM employees WHERE employee_id = ?",
            (user_id,)
        ).fetchone()
        if row:
            return row["employee_id"]

    return None


def _resolve_employee_name(db, employee_id):
    emp_cols = _table_columns(db, "employees")
    name_col = _first_existing(
        emp_cols, ["employee_name", "full_name", "name", "first_name"]
    )
    if not employee_id or not name_col:
        return "Employee"
    row = db.execute(
        f"SELECT {name_col} AS nm FROM employees WHERE employee_id = ?",
        (employee_id,)
    ).fetchone()
    if row and row["nm"]:
        return row["nm"]
    return "Employee"


# ---------------------------------------------------------------------------
# Page route
# ---------------------------------------------------------------------------

@dashboard.route("/dashboard")
def dashboard_page():
    is_manager = _is_manager()
    employee_name = None

    if not is_manager:
        db = get_db()
        try:
            emp_id = _resolve_employee_id(db)
            employee_name = _resolve_employee_name(db, emp_id)
        except Exception:
            employee_name = "Employee"
        finally:
            db.close()

    return render_template(
        "dashboard/dashboard.html",
        is_manager=is_manager,
        employee_name=employee_name
    )


# ---------------------------------------------------------------------------
# Existing manager APIs — routes, names and manager-facing behaviour are
# UNCHANGED. Each is now role-aware so an employee session hitting these
# endpoints directly never receives company-wide figures.
# ---------------------------------------------------------------------------

@dashboard.route("/api/dashboard")
def dashboard_api():

    db = get_db()
    try:
        if _is_manager():
            meetings = db.execute(
                "SELECT COUNT(*) FROM meetings"
            ).fetchone()[0]
            employees = db.execute(
                "SELECT COUNT(*) FROM employees"
            ).fetchone()[0]

            departments = db.execute(
                "SELECT COUNT(*) FROM departments"
            ).fetchone()[0]

            projects = db.execute(
                "SELECT COUNT(*) FROM projects"
            ).fetchone()[0]

            completed_projects = db.execute(
                "SELECT COUNT(*) FROM projects WHERE status='Completed'"
            ).fetchone()[0]

            attendance = db.execute(
                "SELECT COUNT(*) FROM attendance"
            ).fetchone()[0]

            return jsonify({
                "employees": employees,
                "departments": departments,
                "projects": projects,
                "meetings": meetings,
                "attendance": attendance,
                "completed_projects": completed_projects
            })

        # Employee: same response shape, scoped to their own records only.
        emp_id = _resolve_employee_id(db)
        meetings = projects = completed_projects = attendance = departments = 0
        employees = 1 if emp_id else 0

        if emp_id:
            proj_cols = _table_columns(db, "projects")
            proj_link = _first_existing(
                proj_cols, ["employee_id", "assigned_to", "assigned_employee_id"]
            )
            if proj_link:
                projects = db.execute(
                    f"SELECT COUNT(*) FROM projects WHERE {proj_link} = ?",
                    (emp_id,)
                ).fetchone()[0]
                completed_projects = db.execute(
                    f"SELECT COUNT(*) FROM projects WHERE {proj_link} = ? AND status='Completed'",
                    (emp_id,)
                ).fetchone()[0]

            meet_cols = _table_columns(db, "meetings")
            meet_link = _first_existing(
                meet_cols, ["employee_id", "attendee_id", "organizer_id"]
            )
            if meet_link:
                meetings = db.execute(
                    f"SELECT COUNT(*) FROM meetings WHERE {meet_link} = ?",
                    (emp_id,)
                ).fetchone()[0]

            att_cols = _table_columns(db, "attendance")
            att_link = _first_existing(att_cols, ["employee_id"])
            if att_link:
                attendance = db.execute(
                    f"SELECT COUNT(*) FROM attendance WHERE {att_link} = ?",
                    (emp_id,)
                ).fetchone()[0]

        return jsonify({
            "employees": employees,
            "departments": departments,
            "projects": projects,
            "meetings": meetings,
            "attendance": attendance,
            "completed_projects": completed_projects
        })
    except Exception:
        return jsonify({
            "employees": 0, "departments": 0, "projects": 0,
            "meetings": 0, "attendance": 0, "completed_projects": 0
        })
    finally:
        db.close()


@dashboard.route("/api/project_status")
def project_status():
    if not _is_manager():
        return jsonify([])

    db = get_db()

    data = db.execute("""
        SELECT
            status,
            COUNT(*) AS total
        FROM projects
        GROUP BY status
    """).fetchall()

    db.close()

    return jsonify([
        {
            "status": row["status"],
            "count": row["total"]
        }
        for row in data
    ])


@dashboard.route("/api/attendance_trend")
def attendance_trend():
    if not _is_manager():
        return jsonify([])

    db = get_db()

    data = db.execute("""
        SELECT
            attendance_date,
            COUNT(*) AS total
        FROM attendance
        GROUP BY attendance_date
        ORDER BY attendance_date
        LIMIT 30
    """).fetchall()

    db.close()

    return jsonify([
        {
            "date": row["attendance_date"],
            "count": row["total"]
        }
        for row in data
    ])


@dashboard.route("/api/employees_department")
def employees_department():
    if not _is_manager():
        return jsonify([])

    db = get_db()

    data = db.execute("""
        SELECT
            d.department_name,
            COUNT(e.employee_id) AS total
        FROM departments d
        LEFT JOIN employees e
        ON d.department_id = e.department_id
        GROUP BY d.department_name
        ORDER BY total DESC
    """).fetchall()

    db.close()

    return jsonify([
        {
            "department": row["department_name"],
            "count": row["total"]
        }
        for row in data
    ])


@dashboard.route("/api/ai_insights")
def ai_insights():
    if not _is_manager():
        return jsonify({
            "total_projects": 0, "completed": 0, "in_progress": 0,
            "planning": 0, "completion_rate": 0
        })

    db = get_db()

    total_projects = db.execute(
        "SELECT COUNT(*) FROM projects"
    ).fetchone()[0]

    completed = db.execute(
        "SELECT COUNT(*) FROM projects WHERE status='Completed'"
    ).fetchone()[0]

    in_progress = db.execute(
        "SELECT COUNT(*) FROM projects WHERE status='In Progress'"
    ).fetchone()[0]

    planning = db.execute(
        "SELECT COUNT(*) FROM projects WHERE status='Planning'"
    ).fetchone()[0]

    db.close()

    completion_rate = round(
        (completed / total_projects) * 100, 2
    ) if total_projects else 0

    return jsonify({
        "total_projects": total_projects,
        "completed": completed,
        "in_progress": in_progress,
        "planning": planning,
        "completion_rate": completion_rate
    })


# ---------------------------------------------------------------------------
# NEW — Employee-only APIs. Purely additive; nothing above was removed or
# renamed. Every query is scoped to the logged-in employee, and falls back
# to safe placeholders whenever a needed column/table can't be found.
# ---------------------------------------------------------------------------

@dashboard.route("/api/employee/summary")
def employee_summary():
    if _is_manager():
        return jsonify({"error": "not available"}), 403

    db = get_db()
    try:
        emp_id = _resolve_employee_id(db)
        employee_name = _resolve_employee_name(db, emp_id)

        today_status = "No Record"
        today_time = None
        project_count = 0
        meeting_count = 0

        if emp_id:
            att_cols = _table_columns(db, "attendance")
            att_link = _first_existing(att_cols, ["employee_id"])
            date_col = _first_existing(att_cols, ["attendance_date"])
            status_col = _first_existing(att_cols, ["status"])
            time_col = _first_existing(att_cols, ["check_in", "check_in_time", "time"])

            if att_link and date_col:
                today = date.today().isoformat()
                row = db.execute(
                    f"SELECT * FROM attendance WHERE {att_link} = ? AND {date_col} = ?",
                    (emp_id, today)
                ).fetchone()

                if row:
                    today_status = row[status_col] if status_col else "Present"
                    today_time = row[time_col] if time_col else None
                else:
                    today_status = "Not Marked"

            proj_cols = _table_columns(db, "projects")
            proj_link = _first_existing(
                proj_cols, ["employee_id", "assigned_to", "assigned_employee_id"]
            )
            if proj_link:
                project_count = db.execute(
                    f"SELECT COUNT(*) FROM projects WHERE {proj_link} = ?",
                    (emp_id,)
                ).fetchone()[0]

            meet_cols = _table_columns(db, "meetings")
            meet_link = _first_existing(
                meet_cols, ["employee_id", "attendee_id", "organizer_id"]
            )
            if meet_link:
                meeting_count = db.execute(
                    f"SELECT COUNT(*) FROM meetings WHERE {meet_link} = ?",
                    (emp_id,)
                ).fetchone()[0]

        return jsonify({
            "employee_name": employee_name,
            "today_attendance_status": today_status,
            "today_attendance_time": today_time,
            "project_count": project_count,
            "meeting_count": meeting_count,
            "task_count": None  # placeholder — no tasks table exists yet
        })
    except Exception:
        return jsonify({
            "employee_name": "Employee",
            "today_attendance_status": "Unavailable",
            "today_attendance_time": None,
            "project_count": 0,
            "meeting_count": 0,
            "task_count": None
        })
    finally:
        db.close()


@dashboard.route("/api/employee/projects")
def employee_projects():
    if _is_manager():
        return jsonify([])

    db = get_db()
    try:
        emp_id = _resolve_employee_id(db)
        if not emp_id:
            return jsonify([])

        proj_cols = _table_columns(db, "projects")
        proj_link = _first_existing(
            proj_cols, ["employee_id", "assigned_to", "assigned_employee_id"]
        )
        if not proj_link:
            return jsonify([])

        name_col = _first_existing(
            proj_cols, ["project_name", "title", "name"]
        ) or "status"

        rows = db.execute(
            f"SELECT {name_col} AS name, status FROM projects WHERE {proj_link} = ?",
            (emp_id,)
        ).fetchall()

        return jsonify([
            {"name": row["name"], "status": row["status"]} for row in rows
        ])
    except Exception:
        return jsonify([])
    finally:
        db.close()


@dashboard.route("/api/employee/meetings")
def employee_meetings():
    if _is_manager():
        return jsonify({"meetings": [], "upcoming": None})

    db = get_db()
    try:
        emp_id = _resolve_employee_id(db)
        if not emp_id:
            return jsonify({"meetings": [], "upcoming": None})

        meet_cols = _table_columns(db, "meetings")
        meet_link = _first_existing(
            meet_cols, ["employee_id", "attendee_id", "organizer_id"]
        )
        if not meet_link:
            return jsonify({"meetings": [], "upcoming": None})

        title_col = _first_existing(meet_cols, ["title", "subject", "meeting_title"]) or meet_link
        date_col = _first_existing(meet_cols, ["meeting_date", "date"])
        time_col = _first_existing(meet_cols, ["meeting_time", "time"])

        select_parts = [f"{title_col} AS title"]
        if date_col:
            select_parts.append(f"{date_col} AS mdate")
        if time_col:
            select_parts.append(f"{time_col} AS mtime")

        order_clause = f"ORDER BY {date_col}" if date_col else ""

        rows = db.execute(
            f"SELECT {', '.join(select_parts)} FROM meetings WHERE {meet_link} = ? {order_clause}",
            (emp_id,)
        ).fetchall()

        meetings_list = []
        for row in rows:
            item = {"title": row["title"]}
            if date_col:
                item["date"] = row["mdate"]
            if time_col:
                item["time"] = row["mtime"]
            meetings_list.append(item)

        upcoming = None
        if date_col:
            today = date.today().isoformat()
            future = [m for m in meetings_list if m.get("date") and m["date"] >= today]
            upcoming = future[0] if future else None
        elif meetings_list:
            upcoming = meetings_list[0]

        return jsonify({"meetings": meetings_list, "upcoming": upcoming})
    except Exception:
        return jsonify({"meetings": [], "upcoming": None})
    finally:
        db.close()


@dashboard.route("/api/employee/notifications")
def employee_notifications():
    if _is_manager():
        return jsonify([])
    # No notifications table exists yet — static placeholder feed.
    return jsonify([
        {"message": "Welcome to AURA. Notifications will appear here.", "type": "info"}
    ])