# utils/pdf_generator.py

"""
AURA PDF Report Generator
--------------------------
Shared, reusable ReportLab building blocks for AURA enterprise reports.

generate_executive_report() and generate_employee_report() are implemented.
The helper functions (header, footer, KPI boxes, section titles, tables)
are intentionally generic so the same visual system can be reused for the
Attendance, Project, Meeting, and Business Health report generators later.
"""

import os
import sqlite3
from datetime import datetime

from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.lib import colors
from reportlab.lib.enums import TA_LEFT, TA_CENTER, TA_RIGHT
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.platypus import (
    BaseDocTemplate, PageTemplate, Frame,
    Paragraph, Spacer, Table, TableStyle, KeepTogether
)

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

DATABASE_PATH = os.environ.get("AURA_DATABASE", os.path.join(BASE_DIR, "instance", "aura.db"))
REPORTS_DIR = os.path.join(BASE_DIR, "reports")

# ==================================================
# ENTERPRISE COLOR PALETTE
# ==================================================

PALETTE = {
    "navy_dark": colors.HexColor("#0B1220"),
    "navy": colors.HexColor("#111827"),
    "slate": colors.HexColor("#1E293B"),
    "accent": colors.HexColor("#2563EB"),
    "accent_light": colors.HexColor("#DBEAFE"),
    "text_dark": colors.HexColor("#0F172A"),
    "text_muted": colors.HexColor("#64748B"),
    "border": colors.HexColor("#E2E8F0"),
    "success": colors.HexColor("#16A34A"),
    "warning": colors.HexColor("#D97706"),
    "danger": colors.HexColor("#DC2626"),
    "white": colors.white,
    "bg_light": colors.HexColor("#F8FAFC"),
}


# ==================================================
# STYLES
# ==================================================

def _get_styles():
    styles = getSampleStyleSheet()

    styles.add(ParagraphStyle(
        name="AuraBrand",
        fontName="Helvetica-Bold",
        fontSize=20,
        textColor=PALETTE["white"],
        leading=24,
    ))

    styles.add(ParagraphStyle(
        name="AuraBrandSub",
        fontName="Helvetica",
        fontSize=9,
        textColor=colors.HexColor("#93C5FD"),
        leading=12,
    ))

    styles.add(ParagraphStyle(
        name="ReportTitle",
        fontName="Helvetica-Bold",
        fontSize=15,
        textColor=PALETTE["white"],
        leading=18,
    ))

    styles.add(ParagraphStyle(
        name="ReportMeta",
        fontName="Helvetica",
        fontSize=8.5,
        textColor=colors.HexColor("#CBD5E1"),
        leading=12,
        alignment=TA_RIGHT,
    ))

    styles.add(ParagraphStyle(
        name="SectionTitle",
        fontName="Helvetica-Bold",
        fontSize=13,
        textColor=PALETTE["text_dark"],
        spaceBefore=6,
        spaceAfter=8,
    ))

    styles.add(ParagraphStyle(
        name="BodyText2",
        fontName="Helvetica",
        fontSize=9.5,
        textColor=PALETTE["text_dark"],
        leading=14,
    ))

    styles.add(ParagraphStyle(
        name="KpiValue",
        fontName="Helvetica-Bold",
        fontSize=17,
        textColor=PALETTE["text_dark"],
        alignment=TA_LEFT,
        leading=20,
    ))

    styles.add(ParagraphStyle(
        name="KpiLabel",
        fontName="Helvetica",
        fontSize=8,
        textColor=PALETTE["text_muted"],
        alignment=TA_LEFT,
        leading=10,
    ))

    styles.add(ParagraphStyle(
        name="TableHeader",
        fontName="Helvetica-Bold",
        fontSize=8.5,
        textColor=PALETTE["white"],
        alignment=TA_LEFT,
    ))

    styles.add(ParagraphStyle(
        name="TableCell",
        fontName="Helvetica",
        fontSize=8.5,
        textColor=PALETTE["text_dark"],
        alignment=TA_LEFT,
    ))

    return styles


# ==================================================
# DB ACCESS (live data only)
# ==================================================

def _get_db_connection(db_path=DATABASE_PATH):
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    return conn


def _fetch_executive_data(db_path=DATABASE_PATH):
    """Reads the same live KPI data used by the /reports/executive route."""
    conn = _get_db_connection(db_path)
    cursor = conn.cursor()

    cursor.execute("SELECT COUNT(*) FROM employees")
    total_employees = cursor.fetchone()[0]

    cursor.execute("SELECT COUNT(*) FROM departments")
    total_departments = cursor.fetchone()[0]

    cursor.execute("SELECT COUNT(*) FROM projects")
    total_projects = cursor.fetchone()[0]

    cursor.execute("SELECT COUNT(*) FROM projects WHERE status='Completed'")
    projects_completed = cursor.fetchone()[0]

    cursor.execute("SELECT COUNT(*) FROM projects WHERE status='In Progress'")
    projects_ongoing = cursor.fetchone()[0]

    cursor.execute("SELECT COUNT(*) FROM projects WHERE status='Planning'")
    projects_delayed = cursor.fetchone()[0]

    cursor.execute("SELECT COUNT(*) FROM meetings")
    total_meetings = cursor.fetchone()[0]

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

    attendance_rate = (
        round((attendance_present / total_employees) * 100)
        if total_employees > 0 else 0
    )

    business_health = attendance_rate
    risk_level = "Low" if business_health >= 80 else "Medium"

    cursor.execute("""
        SELECT
            d.department_name,
            COUNT(e.employee_id) AS employee_count
        FROM departments d
        LEFT JOIN employees e ON d.department_id = e.department_id
        GROUP BY d.department_id
        ORDER BY d.department_name
    """)
    department_rows = cursor.fetchall()

    conn.close()

    department_summary = [
        {
            "name": row["department_name"],
            "employee_count": row["employee_count"],
            "avg_performance": "N/A",
            "status": "N/A",
        }
        for row in department_rows
    ]

    ai_insights = []

    if attendance_rate >= 90:
        ai_insights.append(("Excellent Attendance",
                             f"Attendance rate is {attendance_rate}%. Workforce engagement is excellent."))
    elif attendance_rate >= 75:
        ai_insights.append(("Good Attendance",
                             f"Attendance rate is {attendance_rate}%. Employee attendance is stable."))
    else:
        ai_insights.append(("Attendance Alert",
                             f"Attendance rate dropped to {attendance_rate}%. Management should review attendance trends."))

    if projects_delayed == 0:
        ai_insights.append(("Project Delivery", "All projects are progressing as planned."))
    else:
        ai_insights.append(("Project Risk", f"{projects_delayed} project(s) require management attention."))

    ai_insights.append(("Business Health",
                         f"Overall Business Health Score is {business_health}/100 with {risk_level} risk level."))

    return {
        "total_employees": total_employees,
        "total_departments": total_departments,
        "total_projects": total_projects,
        "projects_completed": projects_completed,
        "projects_ongoing": projects_ongoing,
        "projects_delayed": projects_delayed,
        "total_meetings": total_meetings,
        "attendance_rate": attendance_rate,
        "attendance_present": attendance_present,
        "attendance_absent": attendance_absent,
        "attendance_leave": attendance_leave,
        "business_health": business_health,
        "risk_level": risk_level,
        "department_summary": department_summary,
        "ai_insights": ai_insights,
    }


def _fetch_employee_data(db_path=DATABASE_PATH):
    """Fetches live employee and department data for the Employee Report."""
    conn = _get_db_connection(db_path)
    cursor = conn.cursor()

    cursor.execute("SELECT COUNT(*) FROM employees")
    total_employees = cursor.fetchone()[0]

    cursor.execute("SELECT COUNT(*) FROM departments")
    total_departments = cursor.fetchone()[0]

    # Department-wise headcount
    cursor.execute("""
        SELECT
            d.department_name,
            COUNT(e.employee_id) AS employee_count
        FROM departments d
        LEFT JOIN employees e ON d.department_id = e.department_id
        GROUP BY d.department_id
        ORDER BY d.department_name
    """)
    department_rows = cursor.fetchall()

    # Individual employee list
    cursor.execute("""
        SELECT
    e.employee_id,
    e.employee_name,
    d.department_name,
    e.designation,
    e.email,
    e.status
FROM employees e
LEFT JOIN departments d
ON e.department_id = d.department_id
ORDER BY e.employee_id
    """)
    employee_rows = cursor.fetchall()

    conn.close()

    department_summary = [
        {
            "name": row["department_name"],
            "employee_count": row["employee_count"],
        }
        for row in department_rows
    ]

    employees = [
        {
        "id": row["employee_id"],
        "name": row["employee_name"],
        "department": row["department_name"] or "N/A",
        "job_title": row["designation"] or "N/A",
        "email": row["email"] or "N/A",
        "status": row["status"] or "Active",
    }
        for row in employee_rows
    ]

    return {
        "total_employees": total_employees,
        "total_departments": total_departments,
        "department_summary": department_summary,
        "employees": employees,
    }


# ==================================================
# REUSABLE VISUAL BUILDING BLOCKS
# ==================================================

def _kpi_box(styles, label, value, width, accent=PALETTE["accent"]):
    """A single KPI card as a 1-cell Table."""
    inner = Table(
        [[Paragraph(str(value), styles["KpiValue"])],
         [Paragraph(label.upper(), styles["KpiLabel"])]],
        colWidths=[width],
    )
    inner.setStyle(TableStyle([
        ("LEFTPADDING", (0, 0), (-1, -1), 12),
        ("RIGHTPADDING", (0, 0), (-1, -1), 12),
        ("TOPPADDING", (0, 0), (-1, 0), 12),
        ("BOTTOMPADDING", (0, 0), (-1, 0), 2),
        ("BOTTOMPADDING", (0, 1), (-1, 1), 12),
        ("BACKGROUND", (0, 0), (-1, -1), PALETTE["bg_light"]),
        ("LINEBELOW", (0, 0), (-1, 0), 3, accent),
        ("BOX", (0, 0), (-1, -1), 0.75, PALETTE["border"]),
    ]))
    return inner


def _kpi_grid(styles, items, page_width, columns=3, gap=8):
    """Builds a responsive grid of KPI boxes."""
    box_width = (page_width - (gap * (columns - 1))) / columns
    rows = []
    row = []

    for item in items:
        if len(item) == 3:
            label, value, accent = item
        else:
            label, value = item
            accent = PALETTE["accent"]

        row.append(_kpi_box(styles, label, value, box_width, accent))

        if len(row) == columns:
            rows.append(row)
            row = []

    if row:
        while len(row) < columns:
            row.append(Spacer(box_width, 1))
        rows.append(row)

    col_widths = [box_width] * columns
    grid = Table(rows, colWidths=col_widths, hAlign="LEFT")
    grid.setStyle(TableStyle([
        ("LEFTPADDING", (0, 0), (-1, -1), 0),
        ("RIGHTPADDING", (0, 0), (-1, -1), gap),
        ("TOPPADDING", (0, 0), (-1, -1), 0),
        ("BOTTOMPADDING", (0, 0), (-1, -1), gap),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
    ]))
    return grid


def _section_title(styles, text):
    return Paragraph(text, styles["SectionTitle"])


def _data_table(styles, headers, rows, col_widths, header_bg=PALETTE["slate"]):
    header_row = [Paragraph(h, styles["TableHeader"]) for h in headers]
    body_rows = [
        [Paragraph(str(cell), styles["TableCell"]) for cell in row]
        for row in rows
    ]

    table_data = [header_row] + body_rows
    table = Table(table_data, colWidths=col_widths, repeatRows=1)

    style_cmds = [
        ("BACKGROUND", (0, 0), (-1, 0), header_bg),
        ("TEXTCOLOR", (0, 0), (-1, 0), PALETTE["white"]),
        ("LINEBELOW", (0, 0), (-1, 0), 1, header_bg),
        ("GRID", (0, 0), (-1, -1), 0.4, PALETTE["border"]),
        ("TOPPADDING", (0, 0), (-1, -1), 6),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
        ("LEFTPADDING", (0, 0), (-1, -1), 8),
        ("RIGHTPADDING", (0, 0), (-1, -1), 8),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
    ]

    for i in range(1, len(table_data)):
        if i % 2 == 0:
            style_cmds.append(("BACKGROUND", (0, i), (-1, i), PALETTE["bg_light"]))

    table.setStyle(TableStyle(style_cmds))
    return table


# ==================================================
# PAGE DECORATION (header band + footer)
# ==================================================

def _draw_header_band(canvas_obj, doc, styles, report_title, company_name,
                       generated_date, generated_time):
    canvas_obj.saveState()

    band_height = 26 * mm
    page_width, page_height = doc.pagesize

    canvas_obj.setFillColor(PALETTE["navy_dark"])
    canvas_obj.rect(0, page_height - band_height, page_width, band_height, stroke=0, fill=1)

    canvas_obj.setFillColor(PALETTE["accent"])
    canvas_obj.rect(0, page_height - band_height, 4 * mm, band_height, stroke=0, fill=1)

    canvas_obj.setFillColor(colors.HexColor("#4FD1FF"))
    canvas_obj.setFont("Helvetica-Bold", 16)
    canvas_obj.drawString(16 * mm, page_height - 12 * mm, "\u2B22")

    canvas_obj.setFillColor(PALETTE["white"])
    canvas_obj.setFont("Helvetica-Bold", 14)
    canvas_obj.drawString(24 * mm, page_height - 11.5 * mm, "AURA")

    canvas_obj.setFillColor(colors.HexColor("#93C5FD"))
    canvas_obj.setFont("Helvetica", 7.5)
    canvas_obj.drawString(24 * mm, page_height - 16 * mm, "Artificial Unified Resource Analytics")

    canvas_obj.setFillColor(PALETTE["white"])
    canvas_obj.setFont("Helvetica-Bold", 12)
    canvas_obj.drawRightString(page_width - 16 * mm, page_height - 10.5 * mm, report_title)

    canvas_obj.setFillColor(colors.HexColor("#CBD5E1"))
    canvas_obj.setFont("Helvetica", 8)
    canvas_obj.drawRightString(page_width - 16 * mm, page_height - 15 * mm, company_name)
    canvas_obj.drawRightString(
        page_width - 16 * mm, page_height - 19 * mm,
        f"Generated: {generated_date} at {generated_time}"
    )

    canvas_obj.restoreState()


def _draw_footer(canvas_obj, doc):
    canvas_obj.saveState()

    page_width, _ = doc.pagesize

    canvas_obj.setStrokeColor(PALETTE["border"])
    canvas_obj.setLineWidth(0.5)
    canvas_obj.line(16 * mm, 14 * mm, page_width - 16 * mm, 14 * mm)

    canvas_obj.setFillColor(PALETTE["text_muted"])
    canvas_obj.setFont("Helvetica", 7.5)

    canvas_obj.drawString(16 * mm, 9 * mm, "Generated by AURA \u2014 Artificial Unified Resource Analytics")
    canvas_obj.drawCentredString(page_width / 2, 9 * mm, "CONFIDENTIAL")
    canvas_obj.drawRightString(page_width - 16 * mm, 9 * mm, f"Page {canvas_obj.getPageNumber()}")

    canvas_obj.restoreState()


def _page_decoration_factory(styles, report_title, company_name, generated_date, generated_time):
    def _decorate(canvas_obj, doc):
        _draw_header_band(canvas_obj, doc, styles, report_title, company_name,
                           generated_date, generated_time)
        _draw_footer(canvas_obj, doc)
    return _decorate


# ==================================================
# MAIN ENTRY POINTS
# ==================================================

def generate_executive_report(db_path=DATABASE_PATH, output_path=None,
                               company_name="ABC Technologies"):
    """
    Generates a premium enterprise Executive Report PDF using live SQLite data.
    Default output: reports/Executive_Report.pdf
    """
    os.makedirs(REPORTS_DIR, exist_ok=True)

    if output_path is None:
        output_path = os.path.join(REPORTS_DIR, "Executive_Report.pdf")

    data = _fetch_executive_data(db_path)
    styles = _get_styles()

    now = datetime.now()
    generated_date = now.strftime("%B %d, %Y")
    generated_time = now.strftime("%I:%M %p")

    page_size = A4
    top_margin = 32 * mm
    bottom_margin = 20 * mm
    side_margin = 16 * mm
    usable_width = page_size[0] - (2 * side_margin)

    doc = BaseDocTemplate(
        output_path,
        pagesize=page_size,
        topMargin=top_margin,
        bottomMargin=bottom_margin,
        leftMargin=side_margin,
        rightMargin=side_margin,
        title="AURA Executive Report",
        author="AURA Enterprise Reporting System",
    )

    frame = Frame(
        side_margin, bottom_margin,
        usable_width, page_size[1] - top_margin - bottom_margin,
        id="main_frame",
    )

    decorate = _page_decoration_factory(
        styles, "Executive Report", company_name, generated_date, generated_time
    )

    template = PageTemplate(id="executive", frames=[frame], onPage=decorate)
    doc.addPageTemplates([template])

    story = []

    # ---------- Executive Summary ----------
    story.append(_section_title(styles, "Executive Summary"))
    summary_text = (
        f"This report presents a consolidated overview of organizational performance "
        f"for {company_name} as of {generated_date}. It covers workforce composition, "
        f"departmental distribution, project delivery status, meeting activity, and "
        f"the current attendance-driven business health score. Data reflects the "
        f"latest available records in the AURA operational database."
    )
    story.append(Paragraph(summary_text, styles["BodyText2"]))
    story.append(Spacer(1, 14))

    # ---------- KPI Dashboard ----------
    story.append(_section_title(styles, "KPI Dashboard"))

    health_accent = (
        PALETTE["success"] if data["business_health"] >= 80
        else PALETTE["warning"] if data["business_health"] >= 60
        else PALETTE["danger"]
    )

    kpi_items = [
        ("Employees", data["total_employees"]),
        ("Departments", data["total_departments"]),
        ("Projects", data["total_projects"]),
        ("Meetings", data["total_meetings"]),
        ("Attendance %", f"{data['attendance_rate']}%"),
        ("Business Health", f"{data['business_health']}/100", health_accent),
    ]

    story.append(_kpi_grid(styles, kpi_items, usable_width, columns=3, gap=8))
    story.append(Spacer(1, 16))

    # ---------- Project Status ----------
    story.append(_section_title(styles, "Project Delivery Status"))
    project_rows = [
        ["Completed", data["projects_completed"]],
        ["In Progress", data["projects_ongoing"]],
        ["Planning", data["projects_delayed"]],
        ["Total", data["total_projects"]],
    ]
    story.append(_data_table(
        styles,
        headers=["Status", "Count"],
        rows=project_rows,
        col_widths=[usable_width * 0.7, usable_width * 0.3],
    ))
    story.append(Spacer(1, 16))

    # ---------- Attendance Snapshot ----------
    story.append(_section_title(styles, "Latest Attendance Snapshot"))
    attendance_rows = [
        ["Present", data["attendance_present"]],
        ["Absent", data["attendance_absent"]],
        ["Leave", data["attendance_leave"]],
    ]
    story.append(_data_table(
        styles,
        headers=["Status", "Count"],
        rows=attendance_rows,
        col_widths=[usable_width * 0.7, usable_width * 0.3],
    ))
    story.append(Spacer(1, 16))

    # ---------- Department Summary ----------
    story.append(_section_title(styles, "Department Summary"))
    if data["department_summary"]:
        dept_rows = [
            [d["name"], d["employee_count"], f"{d['avg_performance']}%", d["status"]]
            for d in data["department_summary"]
        ]
        story.append(_data_table(
            styles,
            headers=["Department", "Employees", "Avg. Performance", "Status"],
            rows=dept_rows,
            col_widths=[
                usable_width * 0.40,
                usable_width * 0.20,
                usable_width * 0.20,
                usable_width * 0.20,
            ],
        ))
    else:
        story.append(Paragraph("No department records are currently available.", styles["BodyText2"]))
    story.append(Spacer(1, 16))

    # ---------- AI Insights ----------
    story.append(_section_title(styles, "AI Executive Insights"))
    for title, description in data["ai_insights"]:
        insight_block = [
            Paragraph(f"<b>{title}</b>", styles["BodyText2"]),
            Paragraph(description, styles["BodyText2"]),
            Spacer(1, 8),
        ]
        story.append(KeepTogether(insight_block))

    doc.build(story)
    return output_path


def generate_employee_report(db_path=DATABASE_PATH, output_path=None,
                              company_name="ABC Technologies"):
    """
    Generates a premium enterprise Employee Report PDF using live SQLite data.
    Default output: reports/Employee_Report.pdf
    """
    os.makedirs(REPORTS_DIR, exist_ok=True)

    if output_path is None:
        output_path = os.path.join(REPORTS_DIR, "Employee_Report.pdf")

    data = _fetch_employee_data(db_path)
    styles = _get_styles()

    now = datetime.now()
    generated_date = now.strftime("%B %d, %Y")
    generated_time = now.strftime("%I:%M %p")

    page_size = A4
    top_margin = 32 * mm
    bottom_margin = 20 * mm
    side_margin = 16 * mm
    usable_width = page_size[0] - (2 * side_margin)

    doc = BaseDocTemplate(
        output_path,
        pagesize=page_size,
        topMargin=top_margin,
        bottomMargin=bottom_margin,
        leftMargin=side_margin,
        rightMargin=side_margin,
        title="AURA Employee Report",
        author="AURA Enterprise Reporting System",
    )

    frame = Frame(
        side_margin, bottom_margin,
        usable_width, page_size[1] - top_margin - bottom_margin,
        id="main_frame",
    )

    decorate = _page_decoration_factory(
        styles, "Employee Report", company_name, generated_date, generated_time
    )

    template = PageTemplate(id="employee", frames=[frame], onPage=decorate)
    doc.addPageTemplates([template])

    story = []

    # ---------- Report Summary ----------
    story.append(_section_title(styles, "Employee Report Summary"))
    summary_text = (
        f"This report provides a complete view of the workforce at {company_name} "
        f"as of {generated_date}. It includes total headcount, departmental "
        f"distribution, and a detailed roster of all employees currently recorded "
        f"in the AURA system."
    )
    story.append(Paragraph(summary_text, styles["BodyText2"]))
    story.append(Spacer(1, 14))

    # ---------- KPI Dashboard ----------
    story.append(_section_title(styles, "Workforce Overview"))
    kpi_items = [
        ("Total Employees", data["total_employees"]),
        ("Departments", data["total_departments"]),
        ("Active Records", data["total_employees"]),
    ]
    story.append(_kpi_grid(styles, kpi_items, usable_width, columns=3, gap=8))
    story.append(Spacer(1, 16))

    # ---------- Department Summary ----------
    story.append(_section_title(styles, "Headcount by Department"))
    if data["department_summary"]:
        dept_rows = [
            [d["name"], d["employee_count"]]
            for d in data["department_summary"]
        ]
        story.append(_data_table(
            styles,
            headers=["Department", "Employees"],
            rows=dept_rows,
            col_widths=[usable_width * 0.7, usable_width * 0.3],
        ))
    else:
        story.append(Paragraph("No department records are currently available.", styles["BodyText2"]))
    story.append(Spacer(1, 16))

    # ---------- Employee Roster ----------
    story.append(_section_title(styles, "Employee Roster"))
    if data["employees"]:
        emp_rows = [
            [
                e["id"],
                e["name"],
                e["department"],
                e["job_title"],
                e["status"],
            ]
            for e in data["employees"]
        ]
        story.append(_data_table(
            styles,
            headers=["ID", "Name", "Department", "Job Title", "Status"],
            rows=emp_rows,
            col_widths=[
                usable_width * 0.10,
                usable_width * 0.25,
                usable_width * 0.25,
                usable_width * 0.25,
                usable_width * 0.15,
            ],
        ))
    else:
        story.append(Paragraph("No employee records are currently available.", styles["BodyText2"]))

    doc.build(story)
    return output_path


if __name__ == "__main__":
    path = generate_executive_report()
    print(f"Executive report generated at: {path}")
    
# ==================================================
# ATTENDANCE REPORT — DATA ACCESS (live data only)
# ==================================================
#
# Schema (as specified — do not deviate):
#   attendance(attendance_id, company_id, employee_id, attendance_date,
#              check_in, check_out, status, created_at)
#   employees(employee_id, department_id, employee_name, designation, status)
#   departments(department_id, department_name)
#
# Join structure required:
#   attendance LEFT JOIN employees ON attendance.employee_id = employees.employee_id
#              LEFT JOIN departments ON employees.department_id = departments.department_id

def _fetch_attendance_data(db_path=DATABASE_PATH):
    """Reads live attendance records joined to employees/departments."""
    conn = _get_db_connection(db_path)
    cursor = conn.cursor()

    cursor.execute("SELECT COUNT(*) FROM attendance")
    total_records = cursor.fetchone()[0]

    cursor.execute("SELECT COUNT(*) FROM attendance WHERE status='Present'")
    present_count = cursor.fetchone()[0]

    cursor.execute("SELECT COUNT(*) FROM attendance WHERE status='Absent'")
    absent_count = cursor.fetchone()[0]

    cursor.execute("SELECT COUNT(*) FROM attendance WHERE status='Late'")
    late_count = cursor.fetchone()[0]

    attendance_percentage = (
        round((present_count / total_records) * 100)
        if total_records > 0 else 0
    )

    # ---------- Department-wise attendance summary ----------
    cursor.execute("""
        SELECT
            departments.department_name AS department_name,
            COUNT(attendance.attendance_id) AS total_records,
            SUM(CASE WHEN attendance.status='Present' THEN 1 ELSE 0 END) AS present_count,
            SUM(CASE WHEN attendance.status='Absent' THEN 1 ELSE 0 END) AS absent_count,
            SUM(CASE WHEN attendance.status='Late' THEN 1 ELSE 0 END) AS late_count
        FROM attendance
        LEFT JOIN employees ON attendance.employee_id = employees.employee_id
        LEFT JOIN departments ON employees.department_id = departments.department_id
        GROUP BY departments.department_id
        ORDER BY departments.department_name
    """)
    department_rows = cursor.fetchall()

    department_summary = [
        {
            "department_name": row["department_name"] or "N/A",
            "total_records": row["total_records"],
            "present_count": row["present_count"] or 0,
            "absent_count": row["absent_count"] or 0,
            "late_count": row["late_count"] or 0,
        }
        for row in department_rows
    ]

    # ---------- Attendance details ----------
    cursor.execute("""
        SELECT
            attendance.employee_id AS employee_id,
            employees.employee_name AS employee_name,
            departments.department_name AS department_name,
            attendance.attendance_date AS attendance_date,
            attendance.status AS status,
            attendance.check_in AS check_in,
            attendance.check_out AS check_out
        FROM attendance
        LEFT JOIN employees ON attendance.employee_id = employees.employee_id
        LEFT JOIN departments ON employees.department_id = departments.department_id
        ORDER BY attendance.attendance_date DESC, attendance.employee_id
    """)
    detail_rows = cursor.fetchall()

    conn.close()

    attendance_details = [
        {
            "employee_id": row["employee_id"],
            "employee_name": row["employee_name"] or "N/A",
            "department_name": row["department_name"] or "N/A",
            "attendance_date": row["attendance_date"] or "N/A",
            "status": row["status"] or "N/A",
            "check_in": row["check_in"] or "N/A",
            "check_out": row["check_out"] or "N/A",
        }
        for row in detail_rows
    ]

    return {
        "total_records": total_records,
        "present_count": present_count,
        "absent_count": absent_count,
        "late_count": late_count,
        "attendance_percentage": attendance_percentage,
        "department_summary": department_summary,
        "attendance_details": attendance_details,
    }


# ==================================================
# ATTENDANCE REPORT — MAIN ENTRY POINT
# ==================================================

def generate_attendance_report(db_path=DATABASE_PATH, output_path=None,
                                company_name="ABC Technologies"):
    """
    Generates the Attendance Report PDF using live SQLite data.
    Output: reports/Attendance_Report.pdf (unless output_path overridden).

    Reuses the same visual system as generate_executive_report() /
    generate_employee_report(): _get_styles, _kpi_grid, _section_title,
    _data_table, _page_decoration_factory (header band + footer). No
    duplication of that logic; this function only assembles
    attendance-specific content.
    """
    os.makedirs(REPORTS_DIR, exist_ok=True)

    if output_path is None:
        output_path = os.path.join(REPORTS_DIR, "Attendance_Report.pdf")

    data = _fetch_attendance_data(db_path)
    styles = _get_styles()

    now = datetime.now()
    generated_date = now.strftime("%B %d, %Y")
    generated_time = now.strftime("%I:%M %p")

    page_size = A4
    top_margin = 32 * mm
    bottom_margin = 20 * mm
    side_margin = 16 * mm
    usable_width = page_size[0] - (2 * side_margin)

    doc = BaseDocTemplate(
        output_path,
        pagesize=page_size,
        topMargin=top_margin,
        bottomMargin=bottom_margin,
        leftMargin=side_margin,
        rightMargin=side_margin,
        title="AURA Attendance Report",
        author="AURA Enterprise Reporting System",
    )

    frame = Frame(
        side_margin, bottom_margin,
        usable_width, page_size[1] - top_margin - bottom_margin,
        id="main_frame",
    )

    # Reuses the exact same header-band + footer drawing logic as the
    # Executive/Employee Reports, just with a different report_title.
    decorate = _page_decoration_factory(
        styles, "Attendance Report", company_name, generated_date, generated_time
    )

    template = PageTemplate(id="attendance", frames=[frame], onPage=decorate)
    doc.addPageTemplates([template])

    story = []

    # ---------- Attendance Summary ----------
    story.append(_section_title(styles, "Attendance Summary"))
    summary_text = (
        f"This report presents a consolidated overview of employee attendance "
        f"at {company_name} as of {generated_date}. It covers overall presence, "
        f"absenteeism, late arrivals, and department-wise attendance patterns, "
        f"along with the full attendance log. Data reflects the latest available "
        f"records in the AURA operational database."
    )
    story.append(Paragraph(summary_text, styles["BodyText2"]))
    story.append(Spacer(1, 14))

    # ---------- KPI Dashboard ----------
    story.append(_section_title(styles, "KPI Dashboard"))

    kpi_items = [
        ("Total Records", data["total_records"]),
        ("Present", data["present_count"], PALETTE["success"]),
        ("Absent", data["absent_count"], PALETTE["danger"]),
        ("Late", data["late_count"], PALETTE["warning"]),
        ("Attendance %", f"{data['attendance_percentage']}%"),
    ]

    story.append(_kpi_grid(styles, kpi_items, usable_width, columns=3, gap=8))
    story.append(Spacer(1, 16))

    # ---------- Department-wise Attendance Summary ----------
    story.append(_section_title(styles, "Department-wise Attendance Summary"))
    if data["department_summary"]:
        department_rows = [
            [
                d["department_name"],
                d["total_records"],
                d["present_count"],
                d["absent_count"],
                d["late_count"],
            ]
            for d in data["department_summary"]
        ]
        story.append(_data_table(
            styles,
            headers=["Department", "Total", "Present", "Absent", "Late"],
            rows=department_rows,
            col_widths=[
                usable_width * 0.40,
                usable_width * 0.15,
                usable_width * 0.15,
                usable_width * 0.15,
                usable_width * 0.15,
            ],
        ))
    else:
        story.append(Paragraph("No department attendance records are currently available.", styles["BodyText2"]))
    story.append(Spacer(1, 16))

    # ---------- Attendance Details Table ----------
    story.append(_section_title(styles, "Attendance Details"))
    if data["attendance_details"]:
        detail_rows = [
            [
                r["employee_id"],
                r["employee_name"],
                r["department_name"],
                r["attendance_date"],
                r["status"],
                r["check_in"],
                r["check_out"],
            ]
            for r in data["attendance_details"]
        ]
        story.append(_data_table(
            styles,
            headers=["ID", "Employee Name", "Department", "Date", "Status", "Check-In", "Check-Out"],
            rows=detail_rows,
            col_widths=[
                usable_width * 0.08,
                usable_width * 0.19,
                usable_width * 0.16,
                usable_width * 0.15,
                usable_width * 0.12,
                usable_width * 0.15,
                usable_width * 0.15,
            ],
        ))
    else:
        story.append(Paragraph("No attendance records are currently available.", styles["BodyText2"]))

    doc.build(story)

    return output_path
# ==================================================
# PROJECT REPORT — DATA ACCESS
# ==================================================

def _fetch_project_data(db_path=DATABASE_PATH):
    """Reads live project data."""

    conn = _get_db_connection(db_path)
    cursor = conn.cursor()

    # KPI Counts
    cursor.execute("SELECT COUNT(*) FROM projects")
    total_projects = cursor.fetchone()[0]

    cursor.execute("SELECT COUNT(*) FROM projects WHERE status='Completed'")
    completed_projects = cursor.fetchone()[0]

    cursor.execute("SELECT COUNT(*) FROM projects WHERE status='In Progress'")
    in_progress_projects = cursor.fetchone()[0]

    cursor.execute("SELECT COUNT(*) FROM projects WHERE status='Planning'")
    planning_projects = cursor.fetchone()[0]

    # Project List
    cursor.execute("""
        SELECT
            project_id,
            project_name,
            project_manager,
            start_date,
            end_date,
            status
        FROM projects
        ORDER BY project_id
    """)

    rows = cursor.fetchall()

    conn.close()

    projects = []

    for row in rows:
        projects.append({
            "id": row["project_id"],
            "name": row["project_name"],
            "manager": row["project_manager"] or "N/A",
            "start_date": row["start_date"] or "N/A",
            "end_date": row["end_date"] or "N/A",
            "status": row["status"] or "Planning",
        })

    return {
        "total_projects": total_projects,
        "completed_projects": completed_projects,
        "in_progress_projects": in_progress_projects,
        "planning_projects": planning_projects,
        "projects": projects,
    }
def generate_project_report(db_path=DATABASE_PATH, output_path=None,
                            company_name="ABC Technologies"):
    """
    Generates the Project Report PDF using live SQLite data.
    """

    os.makedirs(REPORTS_DIR, exist_ok=True)

    if output_path is None:
        output_path = os.path.join(REPORTS_DIR, "Project_Report.pdf")

    data = _fetch_project_data(db_path)
    styles = _get_styles()

    now = datetime.now()
    generated_date = now.strftime("%B %d, %Y")
    generated_time = now.strftime("%I:%M %p")

    page_size = A4
    top_margin = 32 * mm
    bottom_margin = 20 * mm
    side_margin = 16 * mm
    usable_width = page_size[0] - (2 * side_margin)

    doc = BaseDocTemplate(
        output_path,
        pagesize=page_size,
        topMargin=top_margin,
        bottomMargin=bottom_margin,
        leftMargin=side_margin,
        rightMargin=side_margin,
        title="AURA Project Report",
        author="AURA Enterprise Reporting System",
    )

    frame = Frame(
        side_margin,
        bottom_margin,
        usable_width,
        page_size[1] - top_margin - bottom_margin,
        id="main_frame",
    )

    decorate = _page_decoration_factory(
        styles,
        "Project Report",
        company_name,
        generated_date,
        generated_time,
    )

    template = PageTemplate(
        id="project",
        frames=[frame],
        onPage=decorate,
    )

    doc.addPageTemplates([template])

    story = []

    # Summary
    story.append(_section_title(styles, "Project Summary"))

    story.append(Paragraph(
        f"""
        This report provides a complete overview of all projects currently
        managed within <b>{company_name}</b>. It includes project statistics,
        status distribution, and the detailed project register generated on
        {generated_date}.
        """,
        styles["BodyText2"]
    ))

    story.append(Spacer(1, 14))

    # KPI Dashboard
    story.append(_section_title(styles, "Project KPI Dashboard"))

    kpi_items = [
        ("Total Projects", data["total_projects"]),
        ("Completed", data["completed_projects"], PALETTE["success"]),
        ("In Progress", data["in_progress_projects"], PALETTE["accent"]),
        ("Planning", data["planning_projects"], PALETTE["warning"]),
    ]

    story.append(
        _kpi_grid(
            styles,
            kpi_items,
            usable_width,
            columns=2,
            gap=10,
        )
    )

    story.append(Spacer(1, 16))

    # Project Table
    story.append(_section_title(styles, "Project Register"))

    rows = []

    for p in data["projects"]:
        rows.append([
            p["id"],
            p["name"],
            p["manager"],
            p["start_date"],
            p["end_date"],
            p["status"],
        ])

    story.append(
        _data_table(
            styles,
            headers=[
                "ID",
                "Project",
                "Manager",
                "Start",
                "End",
                "Status",
            ],
            rows=rows,
            col_widths=[
                usable_width * 0.08,
                usable_width * 0.28,
                usable_width * 0.20,
                usable_width * 0.14,
                usable_width * 0.14,
                usable_width * 0.16,
            ],
        )
    )

    doc.build(story)
    print("Project PDF generated:", output_path)
    print("Exists:", os.path.exists(output_path))


    return output_path

# ==================================================
# MEETING REPORT — DATA ACCESS
# ==================================================

def _fetch_meeting_data(db_path=DATABASE_PATH):
    """Reads live meeting data."""

    conn = _get_db_connection(db_path)
    cursor = conn.cursor()

    # KPI Counts
    cursor.execute("SELECT COUNT(*) FROM meetings")
    total_meetings = cursor.fetchone()[0]

    cursor.execute("SELECT COUNT(*) FROM meetings WHERE status='Completed'")
    completed_meetings = cursor.fetchone()[0]

    cursor.execute("SELECT COUNT(*) FROM meetings WHERE status='Upcoming'")
    upcoming_meetings = cursor.fetchone()[0]

    cursor.execute("SELECT COUNT(*) FROM meetings WHERE status='Cancelled'")
    cancelled_meetings = cursor.fetchone()[0]

    # Meeting List
    cursor.execute("""
        SELECT
            meeting_id,
            meeting_title,
            organizer,
            meeting_date,
            meeting_time,
            participants,
            location,
            status
        FROM meetings
        ORDER BY meeting_date DESC
    """)

    rows = cursor.fetchall()

    conn.close()

    meetings = []

    for row in rows:
        meetings.append({
            "id": row["meeting_id"],
            "title": row["meeting_title"],
            "organizer": row["organizer"] or "N/A",
            "date": row["meeting_date"] or "N/A",
            "time": row["meeting_time"] or "N/A",
            "participants": row["participants"] or "N/A",
            "location": row["location"] or "N/A",
            "status": row["status"] or "Upcoming",
        })

    return {
        "total_meetings": total_meetings,
        "completed_meetings": completed_meetings,
        "upcoming_meetings": upcoming_meetings,
        "cancelled_meetings": cancelled_meetings,
        "meetings": meetings,
    }
def generate_meeting_report(db_path=DATABASE_PATH,
                            output_path=None,
                            company_name="ABC Technologies"):
    """
    Generates the Meeting Report PDF using live SQLite data.
    """

    os.makedirs(REPORTS_DIR, exist_ok=True)

    if output_path is None:
        output_path = os.path.join(REPORTS_DIR, "Meeting_Report.pdf")

    data = _fetch_meeting_data(db_path)
    styles = _get_styles()

    now = datetime.now()
    generated_date = now.strftime("%B %d, %Y")
    generated_time = now.strftime("%I:%M %p")

    page_size = A4
    top_margin = 32 * mm
    bottom_margin = 20 * mm
    side_margin = 16 * mm
    usable_width = page_size[0] - (2 * side_margin)

    doc = BaseDocTemplate(
        output_path,
        pagesize=page_size,
        topMargin=top_margin,
        bottomMargin=bottom_margin,
        leftMargin=side_margin,
        rightMargin=side_margin,
        title="AURA Meeting Report",
        author="AURA Enterprise Reporting System",
    )

    frame = Frame(
        side_margin,
        bottom_margin,
        usable_width,
        page_size[1] - top_margin - bottom_margin,
        id="main_frame",
    )

    decorate = _page_decoration_factory(
        styles,
        "Meeting Report",
        company_name,
        generated_date,
        generated_time,
    )

    template = PageTemplate(
        id="meeting",
        frames=[frame],
        onPage=decorate,
    )

    doc.addPageTemplates([template])

    story = []

    # Summary
    story.append(_section_title(styles, "Meeting Summary"))

    story.append(
        Paragraph(
            f"""
            This report provides a comprehensive overview of meetings
            scheduled within <b>{company_name}</b>. It includes meeting
            statistics, schedules, organizers, and meeting status.
            """,
            styles["BodyText2"],
        )
    )

    story.append(Spacer(1, 14))

    # KPI Dashboard
    story.append(_section_title(styles, "Meeting KPI Dashboard"))

    kpi_items = [
        ("Total Meetings", data["total_meetings"]),
        ("Completed", data["completed_meetings"], PALETTE["success"]),
        ("Upcoming", data["upcoming_meetings"], PALETTE["accent"]),
        ("Cancelled", data["cancelled_meetings"], PALETTE["danger"]),
    ]

    story.append(
        _kpi_grid(
            styles,
            kpi_items,
            usable_width,
            columns=2,
            gap=10,
        )
    )

    story.append(Spacer(1, 16))

    # Meeting Register
    story.append(_section_title(styles, "Meeting Register"))

    rows = []

    for meeting in data["meetings"]:
        rows.append([
            meeting["id"],
            meeting["title"],
            meeting["organizer"],
            meeting["date"],
            meeting["time"],
            meeting["status"],
        ])

    story.append(
        _data_table(
            styles,
            headers=[
                "ID",
                "Meeting",
                "Organizer",
                "Date",
                "Time",
                "Status",
            ],
            rows=rows,
            col_widths=[
                usable_width * 0.08,
                usable_width * 0.34,
                usable_width * 0.18,
                usable_width * 0.16,
                usable_width * 0.10,
                usable_width * 0.14,
            ],
        )
    )

    doc.build(story)

    return output_path
def _fetch_business_health_data(db_path=DATABASE_PATH):
    """
    Calculates Business Health metrics from live data.
    """

    conn = _get_db_connection(db_path)
    cursor = conn.cursor()

    # Employees
    cursor.execute("SELECT COUNT(*) FROM employees")
    total_employees = cursor.fetchone()[0]

    # Latest attendance date
    cursor.execute("SELECT MAX(attendance_date) FROM attendance")
    latest_date = cursor.fetchone()[0]

    attendance = {}

    if latest_date:
        cursor.execute("""
            SELECT status, COUNT(*)
            FROM attendance
            WHERE attendance_date = ?
            GROUP BY status
        """, (latest_date,))

        attendance = {
            row[0]: row[1]
            for row in cursor.fetchall()
        }

    present = attendance.get("Present", 0)
    leave = attendance.get("Leave", 0)
    late = attendance.get("Late", 0)
    absent = attendance.get("Absent", 0)

    # Projects
    cursor.execute("SELECT COUNT(*) FROM projects")
    total_projects = cursor.fetchone()[0]

    cursor.execute("""
        SELECT status, COUNT(*)
        FROM projects
        GROUP BY status
    """)

    project = {
        row[0]: row[1]
        for row in cursor.fetchall()
    }

    completed = project.get("Completed", 0)
    in_progress = project.get("In Progress", 0)
    planning = project.get("Planning", 0)

    # Meetings
    cursor.execute("SELECT COUNT(*) FROM meetings")
    total_meetings = cursor.fetchone()[0]

    cursor.execute("""
        SELECT status, COUNT(*)
        FROM meetings
        GROUP BY status
    """)

    meeting = {
        row[0]: row[1]
        for row in cursor.fetchall()
    }

    completed_meeting = meeting.get("Completed", 0)
    scheduled = meeting.get("Scheduled", 0)
    cancelled = meeting.get("Cancelled", 0)

    conn.close()

    attendance_health = round(((present + late) / total_employees) * 100) if total_employees else 0

    project_health = round(
        ((completed + in_progress * 0.6 + planning * 0.3) / total_projects) * 100
    ) if total_projects else 0

    meeting_health = round(
        ((completed_meeting + scheduled * 0.7) / total_meetings) * 100
    ) if total_meetings else 0

    business_health = round(
        attendance_health * 0.35 +
        project_health * 0.35 +
        meeting_health * 0.30
    )

    return {
        "total_employees": total_employees,
        "total_projects": total_projects,
        "total_meetings": total_meetings,
        "attendance_health": attendance_health,
        "project_health": project_health,
        "meeting_health": meeting_health,
        "business_health": business_health,
    }
def generate_business_health_report(
        db_path=DATABASE_PATH,
        output_path=None,
        company_name="ABC Technologies"):

    """
    Generate Business Health Report PDF.
    """

    os.makedirs(REPORTS_DIR, exist_ok=True)

    if output_path is None:
        output_path = os.path.join(
            REPORTS_DIR,
            "Business_Health_Report.pdf"
        )

    data = _fetch_business_health_data(db_path)

    styles = _get_styles()

    now = datetime.now()

    generated_date = now.strftime("%B %d, %Y")
    generated_time = now.strftime("%I:%M %p")

    page_size = A4

    top_margin = 32 * mm
    bottom_margin = 20 * mm
    side_margin = 16 * mm

    usable_width = page_size[0] - (2 * side_margin)

    doc = BaseDocTemplate(
        output_path,
        pagesize=A4,
        topMargin=top_margin,
        bottomMargin=bottom_margin,
        leftMargin=side_margin,
        rightMargin=side_margin,
        title="Business Health Report",
        author="AURA"
    )

    frame = Frame(
        side_margin,
        bottom_margin,
        usable_width,
        page_size[1] - top_margin - bottom_margin,
        id="frame"
    )

    decorate = _page_decoration_factory(
        styles,
        "Business Health Report",
        company_name,
        generated_date,
        generated_time
    )

    doc.addPageTemplates([
        PageTemplate(
            id="business_health",
            frames=[frame],
            onPage=decorate
        )
    ])

    story = []

    # =====================================================
    # Executive Summary
    # =====================================================

    story.append(
        _section_title(styles, "Executive Summary")
    )

    story.append(
        Paragraph(
            f"""
            The Business Health Report provides an executive overview
            of organisational performance across employees,
            attendance, projects and meetings.

            The overall Business Health Score is calculated using
            live operational data collected from the AURA platform.
            """,
            styles["BodyText2"]
        )
    )

    story.append(Spacer(1, 14))

    # =====================================================
    # KPI Dashboard
    # =====================================================

    story.append(
        _section_title(styles, "Business Health KPI Dashboard")
    )

    kpis = [

        ("Business Health", f'{data["business_health"]}%'),

        ("Attendance", f'{data["attendance_health"]}%'),

        ("Projects", f'{data["project_health"]}%'),

        ("Meetings", f'{data["meeting_health"]}%'),

        ("Employees", data["total_employees"]),

        ("Projects", data["total_projects"]),

        ("Meetings", data["total_meetings"])
    ]

    story.append(
        _kpi_grid(
            styles,
            kpis,
            usable_width,
            columns=2,
            gap=10
        )
    )

    story.append(Spacer(1, 18))

    # =====================================================
    # Score Breakdown
    # =====================================================

    story.append(
        _section_title(styles, "Health Score Breakdown")
    )

    rows = [

        ["Attendance Health", f'{data["attendance_health"]}%'],

        ["Project Health", f'{data["project_health"]}%'],

        ["Meeting Health", f'{data["meeting_health"]}%'],

        ["Overall Business Health", f'{data["business_health"]}%']
    ]

    story.append(

        _data_table(

            styles,

            headers=["Metric", "Score"],

            rows=rows,

            col_widths=[
                usable_width * 0.65,
                usable_width * 0.35
            ]
        )

    )

    doc.build(story)

    return output_path