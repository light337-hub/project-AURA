from flask import Blueprint, render_template, current_app, session
import sqlite3
from datetime import datetime

# No url_prefix here on purpose: both public URLs are declared explicitly
# on the view function below (see PART 1 fix), so the prefix is not needed
# and can't conflict with either of them.
business_health_bp = Blueprint('business_health', __name__)


def get_db_connection():
    conn = sqlite3.connect(current_app.config['DATABASE'])
    conn.row_factory = sqlite3.Row
    return conn


# ---------------------------------------------------------------------------
# PART 1 FIX — URL routing
#
# Both public URLs now resolve to the exact same view/endpoint, with
# strict_slashes=False on each rule so neither trailing-slash variant can
# ever 404 or bounce into a redirect loop:
#   /business-health    and   /business-health/
#   /business_health/   and   /business_health
# ---------------------------------------------------------------------------
@business_health_bp.route('/business-health', strict_slashes=False)
@business_health_bp.route('/business_health/', strict_slashes=False)
def business_health_dashboard():
    conn = get_db_connection()
    cursor = conn.cursor()
    role = session.get("role")
    user_id = session.get("user_id")

    # Get latest attendance date for demo data
    cursor.execute("SELECT MAX(attendance_date) as latest_date FROM attendance")
    latest_attendance_row = cursor.fetchone()
    latest_attendance = latest_attendance_row['latest_date'] if latest_attendance_row and latest_attendance_row['latest_date'] else datetime.now().strftime('%Y-%m-%d')

    # Workforce metrics
    cursor.execute("SELECT COUNT(*) as total_employees FROM employees")
    total_employees_row = cursor.fetchone()
    total_employees = total_employees_row['total_employees'] if total_employees_row else 0

    cursor.execute("""
        SELECT status, COUNT(*) as count 
        FROM attendance 
        WHERE attendance_date = ?
        GROUP BY status
    """, (latest_attendance,))
    attendance_data = {row['status']: row['count'] for row in cursor.fetchall()}

    present = attendance_data.get('Present', 0)
    leave = attendance_data.get('Leave', 0)
    late = attendance_data.get('Late', 0)
    absent = attendance_data.get('Absent', 0)

    # Projects
    cursor.execute("SELECT COUNT(*) as total_projects FROM projects")
    total_projects_row = cursor.fetchone()
    total_projects = total_projects_row['total_projects'] if total_projects_row else 0

    cursor.execute("""
        SELECT status, COUNT(*) as count 
        FROM projects 
        GROUP BY status
    """)
    project_data = {row['status']: row['count'] for row in cursor.fetchall()}

    completed_projects = project_data.get('Completed', 0)
    in_progress = project_data.get('In Progress', 0)
    planning = project_data.get('Planning', 0)

    # Meetings
    cursor.execute("SELECT COUNT(*) as total_meetings FROM meetings")
    total_meetings_row = cursor.fetchone()
    total_meetings = total_meetings_row['total_meetings'] if total_meetings_row else 0

    cursor.execute("""
        SELECT status, COUNT(*) as count 
        FROM meetings 
        GROUP BY status
    """)
    meeting_data = {row['status']: row['count'] for row in cursor.fetchall()}

    completed_meetings = meeting_data.get('Completed', 0)
    scheduled = meeting_data.get('Scheduled', 0)
    cancelled = meeting_data.get('Cancelled', 0)

    # Calculate health scores (0-100)
    attendance_health = 0
    if total_employees > 0:
        attendance_health = round(((present + late) / total_employees) * 100)

    project_health = 0
    if total_projects > 0:
        project_health = round(((completed_projects * 1.0 + in_progress * 0.6 + planning * 0.3) / total_projects) * 100)

    meeting_health = 0
    if total_meetings > 0:
        meeting_health = round(((completed_meetings * 1.0 + scheduled * 0.7) / total_meetings) * 100)

    # Business Health Score
    business_health_score = round(
        (attendance_health * 0.35) +
        (project_health * 0.35) +
        (meeting_health * 0.30)
    )

    # AI Decision Center - rule-based insights
    insights = []
    if attendance_health >= 90:
        insights.append("Attendance is excellent today.")
    elif attendance_health >= 75:
        insights.append("Attendance is good with minor issues.")
    else:
        insights.append("Attendance requires attention.")

    if total_projects > 0 and (completed_projects / total_projects) > 0.7:
        insights.append("Projects are on track.")
    elif in_progress >= 2:
        insights.append("Two projects require attention.")
    elif in_progress > 0:
        insights.append("Some projects require attention.")
    else:
        insights.append("Projects need acceleration.")

    if scheduled > 0 and cancelled == 0:
        insights.append("Meetings are well scheduled.")
    elif cancelled > 0:
        insights.append("Review cancelled meetings for rescheduling.")
    else:
        insights.append("Meetings schedule looks stable.")

    insights.append("Workforce is stable.")

    # Business Status
    if business_health_score >= 85:
        business_status = "Excellent"
        status_color = "success"
    elif business_health_score >= 70:
        business_status = "Good"
        status_color = "info"
    elif business_health_score >= 50:
        business_status = "Fair"
        status_color = "warning"
    else:
        business_status = "Needs Attention"
        status_color = "danger"

    ai_confidence = min(95, max(70, business_health_score))

    last_updated = datetime.now().strftime("%B %d, %Y at %I:%M %p")

    # -----------------------------------------------------------------
    # Derived-only additions below: no new tables/columns are queried.
    # These are pure Python groupings of values already fetched above,
    # added to support the Risk Center / Events / Recommendations
    # sections without touching the schema.
    # -----------------------------------------------------------------

    # Risk Center tiers, built from existing counts only
    risk_high = absent
    risk_medium = cancelled
    risk_low = planning

    # Upcoming & Events strip, built from existing counts only
    events_today_meetings = scheduled
    events_cancelled_meetings = cancelled
    events_employee_leave = leave
    events_upcoming_work = planning + in_progress

    # Smart Recommendations - rule-based, derived from metrics already computed
    recommendations = []
    if attendance_health < 75:
        recommendations.append("Attendance health is below target — review absentee patterns and follow up with impacted teams this week.")
    if project_health < 70:
        recommendations.append("Project health trails target — reprioritize in-progress work and unblock stalled items.")
    if meeting_health < 70 or cancelled > 0:
        recommendations.append("Meeting cadence needs attention — reschedule cancelled meetings and confirm upcoming ones.")
    if business_health_score >= 85:
        recommendations.append("Overall performance is strong — maintain current operating rhythm and document what is working.")
    if not recommendations:
        recommendations.append("All core metrics are within healthy range — continue current execution and monitor daily.")
    recommendations.append(f"{total_employees} employees, {total_projects} projects, and {total_meetings} meetings are being tracked in real time.")

    # =====================================================================
    # Employee Dashboard Metrics (FIXED STRUCTURE)
    # =====================================================================
    if role == "Employee":
        cursor.execute("""
            SELECT employee_id, employee_name, company_id
            FROM employees
            WHERE user_id = ?
        """, (user_id,))

        employee = cursor.fetchone()

        if employee:
            employee_id = employee["employee_id"]
            company_id = employee["company_id"]

            # Attendance
            cursor.execute("""
                SELECT status, COUNT(*) AS total
                FROM attendance
                WHERE employee_id = ?
                GROUP BY status
            """, (employee_id,))

            attendance = {
                row["status"]: row["total"]
                for row in cursor.fetchall()
            }

            present = attendance.get("Present", 0)
            late = attendance.get("Late", 0)
            leave = attendance.get("Leave", 0)
            absent = attendance.get("Absent", 0)

            total_days = present + late + leave + absent

            if total_days:
                attendance_health = round(
                    ((present + late) / total_days) * 100
                )
            else:
                attendance_health = 0

            # Company Projects
            cursor.execute("""
                SELECT COUNT(*)
                FROM projects
                WHERE company_id=?
            """, (company_id,))

            total_projects = cursor.fetchone()[0]

            # Company Meetings
            cursor.execute("""
                SELECT COUNT(*)
                FROM meetings
                WHERE company_id=?
            """, (company_id,))

            total_meetings = cursor.fetchone()[0]

            # Personal Performance
            business_health_score = attendance_health

        conn.close()

        return render_template(
            "business_health_employee.html",
            total_employees=total_employees,
            present=present,
            leave=leave,
            late=late,
            absent=absent,
            total_projects=total_projects,
            completed_projects=completed_projects,
            in_progress=in_progress,
            planning=planning,
            total_meetings=total_meetings,
            completed_meetings=completed_meetings,
            scheduled=scheduled,
            cancelled=cancelled,
            attendance_health=attendance_health,
            project_health=project_health,
            meeting_health=meeting_health,
            business_health_score=business_health_score,
            business_status=business_status,
            status_color=status_color,
            ai_confidence=ai_confidence,
            last_updated=last_updated,
            insights=insights,
            latest_attendance=latest_attendance,
            risk_high=risk_high,
            risk_medium=risk_medium,
            risk_low=risk_low,
            events_today_meetings=events_today_meetings,
            events_cancelled_meetings=events_cancelled_meetings,
            events_employee_leave=events_employee_leave,
            events_upcoming_work=events_upcoming_work,
            recommendations=recommendations
        )
    # =====================================================================
    # Manager Dashboard (FIXED STRUCTURE)
    # =====================================================================
    elif role == "Manager":
        conn.close()

        return render_template(
            "business_health_manager.html",
            total_employees=total_employees,
            present=present,
            leave=leave,
            late=late,
            absent=absent,
            total_projects=total_projects,
            completed_projects=completed_projects,
            in_progress=in_progress,
            planning=planning,
            total_meetings=total_meetings,
            completed_meetings=completed_meetings,
            scheduled=scheduled,
            cancelled=cancelled,
            attendance_health=attendance_health,
            project_health=project_health,
            meeting_health=meeting_health,
            business_health_score=business_health_score,
            business_status=business_status,
            status_color=status_color,
            ai_confidence=ai_confidence,
            last_updated=last_updated,
            insights=insights,
            latest_attendance=latest_attendance,
            risk_high=risk_high,
            risk_medium=risk_medium,
            risk_low=risk_low,
            events_today_meetings=events_today_meetings,
            events_cancelled_meetings=events_cancelled_meetings,
            events_employee_leave=events_employee_leave,
            events_upcoming_work=events_upcoming_work,
            recommendations=recommendations
        )

    conn.close()
    return redirect("/")