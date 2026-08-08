from flask import Blueprint, render_template, current_app, request
import sqlite3
from datetime import datetime
import math
from utils.pdf_generator import generate_executive_report
from flask import send_file
from utils.pdf_generator import generate_employee_report
from utils.pdf_generator import generate_attendance_report

reports_bp = Blueprint("reports", __name__)
def get_db_connection():
    conn = sqlite3.connect(current_app.config["DATABASE"])
    conn.row_factory = sqlite3.Row
    return conn
@reports_bp.route("/reports/attendance")
def attendance_report():
    conn = get_db_connection()
    cursor = conn.cursor()
    search = request.args.get("search", "").strip()
    page = request.args.get("page", 1, type=int)
    per_page = 10
    offset = (page - 1) * per_page
    # ===========================
    # KPI Cards (Search Aware)
    # ===========================
    if search:
        search_term = f"%{search}%"
        # Total Records
        cursor.execute("""
            SELECT COUNT(*)
            FROM attendance a
            JOIN employees e ON a.employee_id = e.employee_id
            JOIN departments d ON e.department_id = d.department_id
            WHERE e.employee_name LIKE ?
               OR d.department_name LIKE ?
               OR a.status LIKE ?
        """, (search_term, search_term, search_term))
        total_records = cursor.fetchone()[0]
        # Present
        cursor.execute("""
            SELECT COUNT(*)
            FROM attendance a
            JOIN employees e ON a.employee_id = e.employee_id
            JOIN departments d ON e.department_id = d.department_id
            WHERE a.status='Present'
              AND (e.employee_name LIKE ? OR d.department_name LIKE ? OR a.status LIKE ?)
        """, (search_term, search_term, search_term))
        present = cursor.fetchone()[0]
        # Absent
        cursor.execute("""
            SELECT COUNT(*)
            FROM attendance a
            JOIN employees e ON a.employee_id = e.employee_id
            JOIN departments d ON e.department_id = d.department_id
            WHERE a.status='Absent'
              AND (e.employee_name LIKE ? OR d.department_name LIKE ? OR a.status LIKE ?)
        """, (search_term, search_term, search_term))
        absent = cursor.fetchone()[0]
        # Leave
        cursor.execute("""
            SELECT COUNT(*)
            FROM attendance a
            JOIN employees e ON a.employee_id = e.employee_id
            JOIN departments d ON e.department_id = d.department_id
            WHERE a.status='Leave'
              AND (e.employee_name LIKE ? OR d.department_name LIKE ? OR a.status LIKE ?)
        """, (search_term, search_term, search_term))
        leave = cursor.fetchone()[0]
        # Active Employees
        cursor.execute("""
            SELECT COUNT(DISTINCT e.employee_id)
            FROM employees e
            JOIN departments d ON e.department_id = d.department_id
            LEFT JOIN attendance a ON e.employee_id = a.employee_id
            WHERE e.status='Active'
              AND (e.employee_name LIKE ? OR d.department_name LIKE ?)
        """, (search_term, search_term))
        active_employees = cursor.fetchone()[0]
    else:
        cursor.execute("SELECT COUNT(*) FROM attendance")
        total_records = cursor.fetchone()[0]
        cursor.execute("SELECT COUNT(*) FROM attendance WHERE status='Present'")
        present = cursor.fetchone()[0]
        cursor.execute("SELECT COUNT(*) FROM attendance WHERE status='Absent'")
        absent = cursor.fetchone()[0]
        cursor.execute("SELECT COUNT(*) FROM attendance WHERE status='Leave'")
        leave = cursor.fetchone()[0]
        cursor.execute("SELECT COUNT(*) FROM employees WHERE status='Active'")
        active_employees = cursor.fetchone()[0]
    # Fixed attendance_rate calculation
    attendance_rate = round((present / total_records) * 100, 2) if total_records > 0 else 0
    has_data = total_records > 0
    # ===========================
    # Department Summary (Search Aware)
    # ===========================
    if search:
        cursor.execute("""
            SELECT
                d.department_name,
                SUM(CASE WHEN a.status='Present' THEN 1 ELSE 0 END) AS present,
                SUM(CASE WHEN a.status='Absent' THEN 1 ELSE 0 END) AS absent,
                SUM(CASE WHEN a.status='Leave' THEN 1 ELSE 0 END) AS leave_count,
                COUNT(a.attendance_id) AS total
            FROM attendance a
            JOIN employees e
                ON a.employee_id = e.employee_id
            JOIN departments d
                ON e.department_id = d.department_id
            WHERE
                e.employee_name LIKE ?
                OR d.department_name LIKE ?
                OR a.status LIKE ?
            GROUP BY d.department_id
            ORDER BY d.department_name
        """, (
            search_term,
            search_term,
            search_term
        ))
    else:
        cursor.execute("""
            SELECT
                d.department_name,
                SUM(CASE WHEN a.status='Present' THEN 1 ELSE 0 END) AS present,
                SUM(CASE WHEN a.status='Absent' THEN 1 ELSE 0 END) AS absent,
                SUM(CASE WHEN a.status='Leave' THEN 1 ELSE 0 END) AS leave_count,
                COUNT(a.attendance_id) AS total
            FROM attendance a
            JOIN employees e
                ON a.employee_id = e.employee_id
            JOIN departments d
                ON e.department_id = d.department_id
            GROUP BY d.department_id
            ORDER BY d.department_name
        """)
    department_summary = cursor.fetchall()
    # ===========================
    # Recent Attendance
    # ===========================
    if search:
        cursor.execute("""
            SELECT COUNT(*)
            FROM attendance a
            JOIN employees e ON a.employee_id = e.employee_id
            JOIN departments d ON e.department_id = d.department_id
            WHERE
                e.employee_name LIKE ?
                OR d.department_name LIKE ?
                OR a.status LIKE ?
        """, (
            f"%{search}%",
            f"%{search}%",
            f"%{search}%"
        ))
    else:
        cursor.execute("SELECT COUNT(*) FROM attendance")
    total_recent_records = cursor.fetchone()[0]
    total_pages = math.ceil(total_recent_records / per_page)

    if search:
        cursor.execute("""
            SELECT
                e.employee_name,
                d.department_name,
                a.attendance_date,
                a.check_in,
                a.check_out,
                a.status
            FROM attendance a
            JOIN employees e ON a.employee_id = e.employee_id
            JOIN departments d ON e.department_id = d.department_id
            WHERE e.employee_name LIKE ?
               OR d.department_name LIKE ?
               OR a.status LIKE ?
            ORDER BY a.attendance_date DESC
            LIMIT ? OFFSET ?
        """, (f"%{search}%", f"%{search}%", f"%{search}%", per_page, offset))
    else:
        cursor.execute("""
            SELECT
                e.employee_name,
                d.department_name,
                a.attendance_date,
                a.check_in,
                a.check_out,
                a.status
            FROM attendance a
            JOIN employees e ON a.employee_id = e.employee_id
            JOIN departments d ON e.department_id = d.department_id
            ORDER BY a.attendance_date DESC
            LIMIT ? OFFSET ?
        """, (per_page, offset))
    recent_attendance = cursor.fetchall()
    conn.close()
    ai_insights = """
<div class="ai-point">✓ Overall attendance performance is stable.</div>
<div class="ai-point">✓ HR department maintains excellent attendance.</div>
<div class="ai-point">✓ Leave percentage remains within acceptable limits.</div>
<div class="ai-point">✓ No unusual attendance trend detected.</div>
"""
    # Fix 1
    company_name = "ABC Technologies"
    now = datetime.now()
    generated_date = now.strftime("%B %d, %Y")
    generated_time = now.strftime("%I:%M %p")
    has_data = total_records > 0
    is_filtered = bool(search)
 
    return render_template(
        
        "reports/attendance_report.html",
        
        company_name=company_name,
        generated_date=generated_date,
        generated_time=generated_time,
        has_data=has_data,
        is_filtered=is_filtered,
        total_records=total_records,
        present=present,
        absent=absent,
        leave=leave,
        active_employees=active_employees,
        attendance_rate=attendance_rate,
        department_summary=department_summary,
        recent_attendance=recent_attendance,
        ai_insights=ai_insights,
        search=search,
        page=page,
        per_page=per_page,
        total_pages=total_pages
    )
@reports_bp.route("/reports/attendance/download")
def download_attendance_report():

    pdf_path = generate_attendance_report()

    return send_file(
        pdf_path,
        as_attachment=True,
        download_name="Attendance_Report.pdf",
        mimetype="application/pdf"
    )    

@reports_bp.route("/reports")
def reports_dashboard():

    now = datetime.now()

    return render_template(
        "reports/reports_dashboard.html",
        generated_date=now.strftime("%B %d, %Y"),
        generated_time=now.strftime("%I:%M %p"),
        company_name="ABC Technologies"
    )
@reports_bp.route("/reports/executive")
def executive_report():
    conn = get_db_connection()
    cursor = conn.cursor()
    company_name = "ABC Technologies"
    now = datetime.now()
    generated_date = now.strftime("%B %d, %Y")
    generated_time = now.strftime("%I:%M %p")
    generated_time = datetime.now().strftime("%I:%M %p")
    # Employees
    cursor.execute("SELECT COUNT(*) FROM employees")
    total_employees = cursor.fetchone()[0]
    # Departments
    cursor.execute("SELECT COUNT(*) FROM departments")
    total_departments = cursor.fetchone()[0]
    # Projects
    cursor.execute("SELECT COUNT(*) FROM projects")
    total_projects = cursor.fetchone()[0]
    cursor.execute("SELECT COUNT(*) FROM projects WHERE status='Completed'")
    projects_completed = cursor.fetchone()[0]
    cursor.execute("SELECT COUNT(*) FROM projects WHERE status='In Progress'")
    projects_ongoing = cursor.fetchone()[0]
    cursor.execute("SELECT COUNT(*) FROM projects WHERE status='Planning'")
    projects_delayed = cursor.fetchone()[0]
    # Meetings
    cursor.execute("SELECT COUNT(*) FROM meetings")
    total_meetings = cursor.fetchone()[0]
    # Attendance (Latest Date)
    cursor.execute("SELECT MAX(attendance_date) FROM attendance")
    latest_date = cursor.fetchone()[0]
    if latest_date:
        cursor.execute(
            "SELECT COUNT(*) FROM attendance WHERE attendance_date=? AND status='Present'",
            (latest_date,)
        )
        attendance_present = cursor.fetchone()[0]
        cursor.execute(
            "SELECT COUNT(*) FROM attendance WHERE attendance_date=? AND status='Absent'",
            (latest_date,)
        )
        attendance_absent = cursor.fetchone()[0]
        cursor.execute(
            "SELECT COUNT(*) FROM attendance WHERE attendance_date=? AND status='Leave'",
            (latest_date,)
        )
        attendance_leave = cursor.fetchone()[0]
    else:
        attendance_present = attendance_absent = attendance_leave = 0
    attendance_rate = round((attendance_present / total_employees) * 100) if total_employees > 0 else 0
    # Business Health
    business_health = attendance_rate
    risk_level = "Low" if business_health >= 80 else "Medium"
    growth_trend = "Positive"
    recommendation = "Continue current business strategy."
    # AI Executive Insights
    ai_insights = []
    if attendance_rate >= 90:
        ai_insights.append({
            "title": "Excellent Attendance",
            "description": f"Attendance rate is {attendance_rate}%. Workforce engagement is excellent.",
            "type": "success"
        })
    elif attendance_rate >= 75:
        ai_insights.append({
            "title": "Good Attendance",
            "description": f"Attendance rate is {attendance_rate}%. Employee attendance is stable.",
            "type": "info"
        })
    else:
        ai_insights.append({
            "title": "Attendance Alert",
            "description": f"Attendance rate dropped to {attendance_rate}%. Management should review attendance trends.",
            "type": "warning"
        })
    if projects_delayed == 0:
        ai_insights.append({
            "title": "Project Delivery",
            "description": "All projects are progressing as planned.",
            "type": "success"
        })
    else:
        ai_insights.append({
            "title": "Project Risk",
            "description": f"{projects_delayed} project(s) require management attention.",
            "type": "warning"
        })
    ai_insights.append({
        "title": "Business Health",
        "description": f"Overall Business Health Score is {business_health}/100 with {risk_level} risk level.",
        "type": "info"
    })
    # Department Summary
    cursor.execute("""
        SELECT
            d.department_name,
            COUNT(e.employee_id) AS employee_count
        FROM departments d
        LEFT JOIN employees e ON d.department_id = e.department_id
        GROUP BY d.department_id
        ORDER BY d.department_name
    """)
    department_summary = []
    for row in cursor.fetchall():
        department_summary.append({
            "name": row["department_name"],
            "employee_count": row["employee_count"],
            "avg_performance": 85,
            "status": "Good",
            "status_class": "good"
        })
    conn.close()
    return render_template(
        "reports/executive_report.html",
        company_name=company_name,
        generated_date=generated_date,
        generated_time=generated_time,
        total_employees=total_employees,
        total_departments=total_departments,
        attendance_rate=attendance_rate,
        total_projects=total_projects,
        total_meetings=total_meetings,
        business_health=business_health,
        projects_completed=projects_completed,
        projects_ongoing=projects_ongoing,
        projects_delayed=projects_delayed,
        attendance_present=attendance_present,
        attendance_absent=attendance_absent,
        attendance_leave=attendance_leave,
        risk_level=risk_level,
        growth_trend=growth_trend,
        recommendation=recommendation,
        department_summary=department_summary,
        ai_insights=ai_insights
    )
@reports_bp.route("/reports/executive/download")
def download_executive_report():

    pdf_path = generate_executive_report()

    return send_file(
        pdf_path,
        as_attachment=True,
        download_name="Executive_Report.pdf",
        mimetype="application/pdf"
    )
    
    
@reports_bp.route("/reports/employees")
def employee_report():
    search = request.args.get("search", "").strip()
    conn = get_db_connection()
    cursor = conn.cursor()

    company_name = "ABC Technologies"
    now = datetime.now()
    generated_date = now.strftime("%B %d, %Y")
    generated_time = now.strftime("%I:%M %p")

    # KPI Cards (always global)
    cursor.execute("SELECT COUNT(*) FROM employees")
    total_employees = cursor.fetchone()[0]

    cursor.execute("SELECT COUNT(*) FROM employees WHERE status='Active'")
    active_employees = cursor.fetchone()[0]

    cursor.execute("SELECT COUNT(*) FROM employees WHERE status!='Active'")
    inactive_employees = cursor.fetchone()[0]

    cursor.execute("SELECT COUNT(*) FROM departments")
    total_departments = cursor.fetchone()[0]

    # Pagination
    page = request.args.get("page", 1, type=int)
    per_page = 10
    offset = (page - 1) * per_page

    search_term = f"%{search}%"

    # ===========================
    # Total records (Search Aware)
    # ===========================
    if search:
        cursor.execute("""
            SELECT COUNT(*)
            FROM employees e
            LEFT JOIN departments d ON e.department_id = d.department_id
            WHERE
                e.employee_name LIKE ?
                OR d.department_name LIKE ?
                OR e.designation LIKE ?
                OR e.email LIKE ?
        """, (search_term, search_term, search_term, search_term))
    else:
        cursor.execute("SELECT COUNT(*) FROM employees")

    total_records = cursor.fetchone()[0]
    total_pages = math.ceil(total_records / per_page) if total_records else 1

    # ===========================
    # Employee List (Search Aware)
    # ===========================
    if search:
        cursor.execute("""
            SELECT
                e.employee_id,
                e.employee_name,
                e.email,
                e.phone,
                e.designation,
                e.joining_date,
                e.salary,
                e.status,
                d.department_name
            FROM employees e
            LEFT JOIN departments d ON e.department_id = d.department_id
            WHERE
                e.employee_name LIKE ?
                OR d.department_name LIKE ?
                OR e.designation LIKE ?
                OR e.email LIKE ?
            ORDER BY e.employee_id ASC
            LIMIT ? OFFSET ?
        """, (
            search_term,
            search_term,
            search_term,
            search_term,
            per_page,
            offset
        ))
    else:
        cursor.execute("""
            SELECT
                e.employee_id,
                e.employee_name,
                e.email,
                e.phone,
                e.designation,
                e.joining_date,
                e.salary,
                e.status,
                d.department_name
            FROM employees e
            LEFT JOIN departments d ON e.department_id = d.department_id
            ORDER BY e.employee_id ASC
            LIMIT ? OFFSET ?
        """, (per_page, offset))

    employees = cursor.fetchall()
    conn.close()

    return render_template(
        "reports/employee_report.html",
        company_name=company_name,
        generated_date=generated_date,
        generated_time=generated_time,
        total_employees=total_employees,
        active_employees=active_employees,
        inactive_employees=inactive_employees,
        total_departments=total_departments,
        employees=employees,
        page=page,
        total_pages=total_pages,
        search=search,          # important for template
        total_records=total_records  # useful for "Showing X–Y of Z"
    )
@reports_bp.route("/reports/employee/download")
def download_employee_report():

    pdf_path = generate_employee_report()

    return send_file(
        pdf_path,
        as_attachment=True,
        download_name="Employee_Report.pdf",
        mimetype="application/pdf"
    )    
    
@reports_bp.route("/reports/projects")
def project_report():

    conn = get_db_connection()
    cursor = conn.cursor()

    search = request.args.get("search", "").strip()

    page = request.args.get("page", 1, type=int)
    per_page = 10
    offset = (page - 1) * per_page

    company_name = "ABC Technologies"
    generated_date = datetime.now().strftime("%B %d, %Y")

    search_term = f"%{search}%"

    # ===========================
    # KPI Cards (Search Aware)
    # ===========================

    if search:
        cursor.execute("""
            SELECT COUNT(*)
            FROM projects
            WHERE project_name LIKE ?
               OR project_manager LIKE ?
               OR status LIKE ?
        """, (search_term, search_term, search_term))
        total_projects = cursor.fetchone()[0]

        cursor.execute("""
            SELECT COUNT(*)
            FROM projects
            WHERE status='Completed'
              AND (project_name LIKE ? OR project_manager LIKE ? OR status LIKE ?)
        """, (search_term, search_term, search_term))
        completed_projects = cursor.fetchone()[0]

        cursor.execute("""
            SELECT COUNT(*)
            FROM projects
            WHERE status='In Progress'
              AND (project_name LIKE ? OR project_manager LIKE ? OR status LIKE ?)
        """, (search_term, search_term, search_term))
        in_progress_projects = cursor.fetchone()[0]

        cursor.execute("""
            SELECT COUNT(*)
            FROM projects
            WHERE status='Planning'
              AND (project_name LIKE ? OR project_manager LIKE ? OR status LIKE ?)
        """, (search_term, search_term, search_term))
        planning_projects = cursor.fetchone()[0]

    else:
        cursor.execute("SELECT COUNT(*) FROM projects")
        total_projects = cursor.fetchone()[0]

        cursor.execute("SELECT COUNT(*) FROM projects WHERE status='Completed'")
        completed_projects = cursor.fetchone()[0]

        cursor.execute("SELECT COUNT(*) FROM projects WHERE status='In Progress'")
        in_progress_projects = cursor.fetchone()[0]

        cursor.execute("SELECT COUNT(*) FROM projects WHERE status='Planning'")
        planning_projects = cursor.fetchone()[0]

    completion_rate = (
        round((completed_projects / total_projects) * 100, 2)
        if total_projects > 0 else 0
    )

    active_projects = in_progress_projects + planning_projects
    has_data = total_projects > 0
    is_filtered = bool(search)

    # ===========================
    # Pagination
    # ===========================

    if search:
        cursor.execute("""
            SELECT COUNT(*)
            FROM projects
            WHERE project_name LIKE ?
               OR project_manager LIKE ?
               OR status LIKE ?
        """, (search_term, search_term, search_term))
    else:
        cursor.execute("SELECT COUNT(*) FROM projects")

    total_recent_records = cursor.fetchone()[0]
    total_pages = math.ceil(total_recent_records / per_page) if total_recent_records else 1

    # ===========================
    # Recent Projects
    # ===========================

    if search:
        cursor.execute("""
            SELECT
                project_name,
                project_manager,
                start_date,
                end_date,
                status
            FROM projects
            WHERE project_name LIKE ?
               OR project_manager LIKE ?
               OR status LIKE ?
            ORDER BY created_at DESC
            LIMIT ? OFFSET ?
        """, (
            search_term,
            search_term,
            search_term,
            per_page,
            offset
        ))
    else:
        cursor.execute("""
            SELECT
                project_name,
                project_manager,
                start_date,
                end_date,
                status
            FROM projects
            ORDER BY created_at DESC
            LIMIT ? OFFSET ?
        """, (
            per_page,
            offset
        ))

    recent_projects = cursor.fetchall()

    # ===========================
    # AI Insights
    # ===========================

    ai_insights = []

    if completion_rate >= 80:
        ai_insights.append("Project completion rate is excellent.")
    elif completion_rate >= 60:
        ai_insights.append("Project completion rate is satisfactory.")
    else:
        ai_insights.append("Project completion rate needs improvement.")

    if planning_projects > 0:
        ai_insights.append(f"{planning_projects} project(s) are still in the planning stage.")

    if in_progress_projects > completed_projects:
        ai_insights.append("More projects are currently in progress than completed.")

    if total_projects == 0:
        ai_insights.append("No project records are available.")

    conn.close()

    return render_template(
        "reports/project_report.html",
        total_projects=total_projects,
        completed_projects=completed_projects,
        in_progress_projects=in_progress_projects,
        planning_projects=planning_projects,
        completion_rate=completion_rate,
        active_projects=active_projects,
        has_data=has_data,
        is_filtered=is_filtered,
        company_name=company_name,
        generated_date=generated_date,
        search=search,
        recent_projects=recent_projects,
        ai_insights=ai_insights,
        page=page,
        per_page=per_page,
        total_pages=total_pages,
    )
@reports_bp.route("/reports/meetings")
def meeting_report():

    conn = get_db_connection()
    cursor = conn.cursor()

    search = request.args.get("search", "").strip()

    page = request.args.get("page", 1, type=int)
    per_page = 10
    offset = (page - 1) * per_page

    company_name = "ABC Technologies"
    generated_date = datetime.now().strftime("%B %d, %Y")

    search_term = f"%{search}%"

    # ===========================
    # KPI Cards
    # ===========================

    if search:

        cursor.execute("""
            SELECT COUNT(*)
            FROM meetings
            WHERE meeting_title LIKE ?
               OR organizer LIKE ?
               OR location LIKE ?
               OR status LIKE ?
        """, (
            search_term,
            search_term,
            search_term,
            search_term
        ))
        total_meetings = cursor.fetchone()[0]

        cursor.execute("""
            SELECT COUNT(*)
            FROM meetings
            WHERE status='Completed'
              AND (
                meeting_title LIKE ?
                OR organizer LIKE ?
                OR location LIKE ?
                OR status LIKE ?
              )
        """, (
            search_term,
            search_term,
            search_term,
            search_term
        ))
        completed_meetings = cursor.fetchone()[0]

        cursor.execute("""
            SELECT COUNT(*)
            FROM meetings
            WHERE status='Upcoming'
              AND (
                meeting_title LIKE ?
                OR organizer LIKE ?
                OR location LIKE ?
                OR status LIKE ?
              )
        """, (
            search_term,
            search_term,
            search_term,
            search_term
        ))
        upcoming_meetings = cursor.fetchone()[0]

        cursor.execute("""
            SELECT COUNT(*)
            FROM meetings
            WHERE status='Cancelled'
              AND (
                meeting_title LIKE ?
                OR organizer LIKE ?
                OR location LIKE ?
                OR status LIKE ?
              )
        """, (
            search_term,
            search_term,
            search_term,
            search_term
        ))
        cancelled_meetings = cursor.fetchone()[0]

    else:

        cursor.execute("SELECT COUNT(*) FROM meetings")
        total_meetings = cursor.fetchone()[0]

        cursor.execute("SELECT COUNT(*) FROM meetings WHERE status='Completed'")
        completed_meetings = cursor.fetchone()[0]

        cursor.execute("SELECT COUNT(*) FROM meetings WHERE status='Upcoming'")
        upcoming_meetings = cursor.fetchone()[0]

        cursor.execute("SELECT COUNT(*) FROM meetings WHERE status='Cancelled'")
        cancelled_meetings = cursor.fetchone()[0]

    today = datetime.now().strftime("%Y-%m-%d")

    if search:

        cursor.execute("""
            SELECT COUNT(*)
            FROM meetings
            WHERE meeting_date=?
              AND (
                meeting_title LIKE ?
                OR organizer LIKE ?
                OR location LIKE ?
                OR status LIKE ?
              )
        """, (
            today,
            search_term,
            search_term,
            search_term,
            search_term
        ))

    else:

        cursor.execute("""
            SELECT COUNT(*)
            FROM meetings
            WHERE meeting_date=?
        """, (today,))

    todays_meetings = cursor.fetchone()[0]

    completion_rate = (
        round((completed_meetings / total_meetings) * 100, 2)
        if total_meetings > 0 else 0
    )

    has_data = total_meetings > 0
    is_filtered = bool(search)

    # ===========================
    # Pagination
    # ===========================

    if search:

        cursor.execute("""
            SELECT COUNT(*)
            FROM meetings
            WHERE meeting_title LIKE ?
               OR organizer LIKE ?
               OR location LIKE ?
               OR status LIKE ?
        """, (
            search_term,
            search_term,
            search_term,
            search_term
        ))

    else:

        cursor.execute("""
            SELECT COUNT(*)
            FROM meetings
        """)

    total_recent_records = cursor.fetchone()[0]

    total_pages = (
        math.ceil(total_recent_records / per_page)
        if total_recent_records else 1
    )

    # ===========================
    # Recent Meetings
    # ===========================

    if search:

        cursor.execute("""
            SELECT
                meeting_title,
                organizer,
                meeting_date,
                meeting_time,
                location,
                status
            FROM meetings
            WHERE meeting_title LIKE ?
               OR organizer LIKE ?
               OR location LIKE ?
               OR status LIKE ?
            ORDER BY created_at DESC
            LIMIT ? OFFSET ?
        """, (
            search_term,
            search_term,
            search_term,
            search_term,
            per_page,
            offset
        ))

    else:

        cursor.execute("""
            SELECT
                meeting_title,
                organizer,
                meeting_date,
                meeting_time,
                location,
                status
            FROM meetings
            ORDER BY created_at DESC
            LIMIT ? OFFSET ?
        """, (
            per_page,
            offset
        ))

    recent_meetings = cursor.fetchall()

    # ===========================
    # AI Insights
    # ===========================

    ai_insights = []

    if completion_rate >= 80:
        ai_insights.append(
            "Meeting completion rate is excellent. Most scheduled meetings are successfully completed."
        )

    elif completion_rate >= 60:
        ai_insights.append(
            "Meeting completion rate is good, but there is room for improvement."
        )

    else:
        ai_insights.append(
            "Meeting completion rate is low. Review scheduling and follow-up processes."
        )

    if upcoming_meetings > completed_meetings:
        ai_insights.append(
            "There are more upcoming meetings than completed ones. Ensure schedules are managed efficiently."
        )

    if todays_meetings > 0:
        ai_insights.append(
            f"There are {todays_meetings} meeting(s) scheduled for today."
        )

    if cancelled_meetings > 0:
        ai_insights.append(
            "Some meetings have been cancelled. Review cancellation trends to improve planning."
        )

    if total_meetings == 0:
        ai_insights.append(
            "No meeting records are currently available."
        )

    conn.close()

    return render_template(
        "reports/meeting_report.html",

        company_name=company_name,
        generated_date=generated_date,

        search=search,

        total_meetings=total_meetings,
        completed_meetings=completed_meetings,
        upcoming_meetings=upcoming_meetings,
        cancelled_meetings=cancelled_meetings,
        todays_meetings=todays_meetings,
        completion_rate=completion_rate,

        has_data=has_data,
        is_filtered=is_filtered,

        recent_meetings=recent_meetings,
        ai_insights=ai_insights,

        page=page,
        per_page=per_page,
        total_pages=total_pages
    )
