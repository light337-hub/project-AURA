# routes/email.py

from flask import (
    Blueprint,
    render_template,
    current_app,
    request,
    redirect,
    url_for,
    flash,
    session
)
import sqlite3
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from datetime import datetime
import math
import re

from utils.pdf_generator import (
    generate_executive_report,
    generate_employee_report,
    generate_attendance_report,
    generate_project_report,
    generate_meeting_report,
    generate_business_health_report,
)

from email.mime.application import MIMEApplication
import os


email_bp = Blueprint("email", __name__)


def get_db_connection():
    database_path = current_app.config.get("DATABASE", "instance/aura.db")
    os.makedirs(os.path.dirname(database_path), exist_ok=True) if os.path.dirname(database_path) else None
    conn = sqlite3.connect(database_path)
    conn.row_factory = sqlite3.Row
    return conn


def manager_only():
    if "role" not in session:
        return redirect("/")

    if session["role"] != "Manager":
        flash("Access Denied", "danger")
        return redirect("/dashboard")

    return None


# ==================================================
# EMAIL DASHBOARD
# ==================================================

@email_bp.route("/email")
def email_dashboard():
    role = session.get("role")
    user_id = session.get("user_id")

    conn = get_db_connection()
    cursor = conn.cursor()

    today = datetime.now().strftime("%Y-%m-%d")

    # --------------------------------------------------
    # Emails Sent Today
    # --------------------------------------------------
    emails_sent_today = 0
    try:
        if role == "Manager":
            cursor.execute("""
                SELECT COUNT(*)
                FROM email_history
                WHERE status = 'Sent'
                  AND DATE(sent_at) = ?
            """, (today,))
            emails_sent_today = cursor.fetchone()[0]
        else:
            cursor.execute("""
                SELECT COUNT(*)
                FROM email_history
                WHERE status='Sent'
                AND DATE(sent_at)=?
                AND sender_id=?
            """, (today, user_id))
            emails_sent_today = cursor.fetchone()[0]
    except sqlite3.OperationalError:
        emails_sent_today = 0

    # --------------------------------------------------
    # Total Recipients / Emails (role-based)
    # --------------------------------------------------
    total_recipients = 0
    try:
        if role == "Manager":
            cursor.execute("SELECT COUNT(*) FROM email_recipients")
            total_recipients = cursor.fetchone()[0]
        else:
            cursor.execute("""
                SELECT COUNT(*)
                FROM email_history
                WHERE sender_id = ?
            """, (user_id,))
            total_recipients = cursor.fetchone()[0]
    except sqlite3.OperationalError:
        total_recipients = 0

    # --------------------------------------------------
    # Other KPIs + Recent Activity (role-based)
    # --------------------------------------------------
    scheduled_jobs = 0
    total_emails = 0
    sent_emails = 0
    success_rate = 0
    recent_activity = []

    try:
        cursor.execute("SELECT COUNT(*) FROM email_schedules")
        scheduled_jobs = cursor.fetchone()[0]

        if role == "Manager":
            cursor.execute("SELECT COUNT(*) FROM email_history")
            total_emails = cursor.fetchone()[0]

            cursor.execute("SELECT COUNT(*) FROM email_history WHERE status = 'Sent'")
            sent_emails = cursor.fetchone()[0]
        else:
            cursor.execute("""
                SELECT COUNT(*)
                FROM email_history
                WHERE sender_id = ?
            """, (user_id,))
            total_emails = cursor.fetchone()[0]

            cursor.execute("""
                SELECT COUNT(*)
                FROM email_history
                WHERE sender_id = ?
                  AND status = 'Sent'
            """, (user_id,))
            sent_emails = cursor.fetchone()[0]

        success_rate = round((sent_emails / total_emails) * 100, 2) if total_emails > 0 else 0

        # Recent Activity
        if role == "Manager":
            cursor.execute("""
                SELECT
                    email_id,
                    recipient_name,
                    recipient_email,
                    subject,
                    report_name,
                    status,
                    sent_at
                FROM email_history
                ORDER BY email_id DESC
                LIMIT 10
            """)
        else:
            cursor.execute("""
                SELECT
                    email_id,
                    recipient_name,
                    recipient_email,
                    subject,
                    report_name,
                    status,
                    sent_at
                FROM email_history
                WHERE sender_id = ?
                ORDER BY email_id DESC
                LIMIT 10
            """, (user_id,))

        recent_activity = cursor.fetchall()
    except sqlite3.OperationalError:
        pass  # keep defaults as 0 / []

    conn.close()

    company_name = "ABC Technologies"
    generated_date = datetime.now().strftime("%B %d, %Y")
    generated_time = datetime.now().strftime("%I:%M %p")

    return render_template(
        "email/dashboard.html",
        company_name=company_name,
        generated_date=generated_date,
        generated_time=generated_time,
        emails_sent_today=emails_sent_today,
        total_recipients=total_recipients,
        scheduled_jobs=scheduled_jobs,
        success_rate=success_rate,
        recent_activity=recent_activity
    )


# ==================================================
# RECIPIENT MANAGEMENT
# ==================================================

@email_bp.route("/email/recipients")
def recipients_list():
    check = manager_only()
    if check:
        return check

    conn = get_db_connection()
    cursor = conn.cursor()

    search = request.args.get("search", "").strip()
    page = request.args.get("page", 1, type=int)
    per_page = 10
    offset = (page - 1) * per_page

    search_term = f"%{search}%"

    if search:
        cursor.execute("""
            SELECT COUNT(*)
            FROM email_recipients
            WHERE name LIKE ?
               OR email LIKE ?
               OR designation LIKE ?
               OR department LIKE ?
        """, (search_term, search_term, search_term, search_term))
    else:
        cursor.execute("SELECT COUNT(*) FROM email_recipients")

    total_records = cursor.fetchone()[0]
    total_pages = math.ceil(total_records / per_page) if total_records else 1

    if search:
        cursor.execute("""
            SELECT
                recipient_id,
                name,
                email,
                designation,
                department,
                active,
                created_at
            FROM email_recipients
            WHERE name LIKE ?
               OR email LIKE ?
               OR designation LIKE ?
               OR department LIKE ?
            ORDER BY recipient_id DESC
            LIMIT ? OFFSET ?
        """, (search_term, search_term, search_term, search_term, per_page, offset))
    else:
        cursor.execute("""
            SELECT
                recipient_id,
                name,
                email,
                designation,
                department,
                active,
                created_at
            FROM email_recipients
            ORDER BY recipient_id DESC
            LIMIT ? OFFSET ?
        """, (per_page, offset))

    recipients = cursor.fetchall()
    conn.close()

    return render_template(
        "email/recipients.html",
        recipients=recipients,
        search=search,
        page=page,
        total_pages=total_pages,
        total_records=total_records
    )


@email_bp.route("/email/recipients/add", methods=["GET", "POST"])
def add_recipient():
    check = manager_only()
    if check:
        return check

    if request.method == "POST":
        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip()
        designation = request.form.get("designation", "").strip()
        department = request.form.get("department", "").strip()
        active = 1 if request.form.get("active") == "1" else 0

        error = False

        if not name:
            flash("Name is required.", "danger")
            error = True

        if not email:
            flash("Email is required.", "danger")
            error = True

        if error:
            return render_template(
                "email/add_recipient.html",
                form_data=request.form
            )

        conn = get_db_connection()
        cursor = conn.cursor()

        cursor.execute("SELECT COUNT(*) FROM email_recipients WHERE email = ?", (email,))
        exists = cursor.fetchone()[0]

        if exists:
            flash("Email must be unique. This email already exists.", "danger")
            conn.close()
            return render_template(
                "email/add_recipient.html",
                form_data=request.form
            )

        created_at = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        cursor.execute("""
            INSERT INTO email_recipients
                (name, email, designation, department, active, created_at)
            VALUES (?, ?, ?, ?, ?, ?)
        """, (name, email, designation, department, active, created_at))

        conn.commit()
        conn.close()

        flash("Recipient added successfully.", "success")
        return redirect(url_for("email.recipients_list"))

    return render_template("email/add_recipient.html", form_data={})


@email_bp.route("/email/recipients/edit/<int:recipient_id>", methods=["GET", "POST"])
def edit_recipient(recipient_id):
    check = manager_only()
    if check:
        return check

    conn = get_db_connection()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT recipient_id, name, email, designation, department, active, created_at
        FROM email_recipients
        WHERE recipient_id = ?
    """, (recipient_id,))
    recipient = cursor.fetchone()

    if recipient is None:
        conn.close()
        flash("Recipient not found.", "danger")
        return redirect(url_for("email.recipients_list"))

    if request.method == "POST":
        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip()
        designation = request.form.get("designation", "").strip()
        department = request.form.get("department", "").strip()
        active = 1 if request.form.get("active") == "1" else 0

        error = False

        if not name:
            flash("Name is required.", "danger")
            error = True

        if not email:
            flash("Email is required.", "danger")
            error = True

        if error:
            conn.close()
            return render_template(
                "email/edit_recipient.html",
                recipient=recipient,
                form_data=request.form
            )

        cursor.execute("""
            SELECT COUNT(*) FROM email_recipients
            WHERE email = ? AND recipient_id != ?
        """, (email, recipient_id))
        exists = cursor.fetchone()[0]

        if exists:
            flash("Email must be unique. This email already exists.", "danger")
            conn.close()
            return render_template(
                "email/edit_recipient.html",
                recipient=recipient,
                form_data=request.form
            )

        cursor.execute("""
            UPDATE email_recipients
            SET name = ?, email = ?, designation = ?, department = ?, active = ?
            WHERE recipient_id = ?
        """, (name, email, designation, department, active, recipient_id))

        conn.commit()
        conn.close()

        flash("Recipient updated successfully.", "success")
        return redirect(url_for("email.recipients_list"))

    conn.close()
    return render_template(
        "email/edit_recipient.html",
        recipient=recipient,
        form_data=None
    )


@email_bp.route("/email/recipients/delete/<int:recipient_id>", methods=["POST"])
def delete_recipient(recipient_id):
    check = manager_only()
    if check:
        return check

    conn = get_db_connection()
    cursor = conn.cursor()

    cursor.execute("SELECT recipient_id FROM email_recipients WHERE recipient_id = ?", (recipient_id,))
    recipient = cursor.fetchone()

    if recipient is None:
        conn.close()
        flash("Recipient not found.", "danger")
        return redirect(url_for("email.recipients_list"))

    cursor.execute("DELETE FROM email_recipients WHERE recipient_id = ?", (recipient_id,))
    conn.commit()
    conn.close()

    flash("Recipient deleted successfully.", "success")
    return redirect(url_for("email.recipients_list"))


# ==================================================
# SMTP SETTINGS
# ==================================================

@email_bp.route("/email/settings", methods=["GET"])
def smtp_settings():
    check = manager_only()
    if check:
        return check

    conn = get_db_connection()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT
            id,
            smtp_server,
            smtp_port,
            sender_email,
            enable_tls
        FROM email_settings
        ORDER BY id DESC
        LIMIT 1
    """)
    settings = cursor.fetchone()
    conn.close()

    return render_template(
        "email/smtp_settings.html",
        settings=settings
    )


@email_bp.route("/email/settings/save", methods=["POST"])
def save_smtp_settings():
    check = manager_only()
    if check:
        return check

    smtp_server = request.form.get("smtp_server", "").strip()
    smtp_port = request.form.get("smtp_port", "").strip()
    sender_email = request.form.get("sender_email", "").strip()
    app_password = request.form.get("app_password", "").strip()
    enable_tls = 1 if request.form.get("enable_tls") == "1" else 0

    if not smtp_server or not smtp_port or not sender_email:
        flash("SMTP server, port and sender email are required.", "danger")
        return redirect(url_for("email.smtp_settings"))
    try:
        smtp_port = int(smtp_port)
    except ValueError:
        flash("SMTP port must be a valid number.", "danger")
        return redirect(url_for("email.smtp_settings"))

    conn = get_db_connection()
    cursor = conn.cursor()
    # Keep SMTP credentials out of SQLite. A blank input leaves the environment credential unchanged.
    cursor.execute("SELECT id FROM email_settings ORDER BY id DESC LIMIT 1")
    existing = cursor.fetchone()

    if existing:
        cursor.execute("""
            UPDATE email_settings
            SET smtp_server = ?, smtp_port = ?, sender_email = ?, app_password = '', enable_tls = ?
            WHERE id = ?
        """, (smtp_server, smtp_port, sender_email, enable_tls, existing["id"]))
    else:
        cursor.execute("""
            INSERT INTO email_settings (smtp_server, smtp_port, sender_email, app_password, enable_tls)
            VALUES (?, ?, ?, '', ?)
        """, (smtp_server, smtp_port, sender_email, enable_tls))

    conn.commit()
    conn.close()
    flash("SMTP settings saved. Configure AURA_SMTP_APP_PASSWORD in the server environment.", "success")
    return redirect(url_for("email.smtp_settings"))


@email_bp.route("/email/settings/test", methods=["POST"])
def test_smtp_connection():
    check = manager_only()
    if check:
        return check

    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("""
        SELECT smtp_server, smtp_port, sender_email, enable_tls
        FROM email_settings
        ORDER BY id DESC
        LIMIT 1
    """)
    settings = cursor.fetchone()
    conn.close()

    app_password = os.environ.get("AURA_SMTP_APP_PASSWORD", "")
    if settings is None or not app_password:
        flash("SMTP settings or AURA_SMTP_APP_PASSWORD are missing. Configure the server environment first.", "danger")
        return redirect(url_for("email.smtp_settings"))

    try:
        server = smtplib.SMTP(settings["smtp_server"], settings["smtp_port"], timeout=10)
        server.ehlo()
        if settings["enable_tls"]:
            server.starttls()
            server.ehlo()
        server.login(settings["sender_email"], app_password)
        server.quit()
        flash("SMTP connection successful.", "success")
    except smtplib.SMTPAuthenticationError:
        flash("SMTP authentication failed. Check the server-side credential.", "danger")
    except (smtplib.SMTPException, OSError):
        flash("SMTP connection failed. Check server settings and connectivity.", "danger")

    return redirect(url_for("email.smtp_settings"))


# ==================================================
# EMAIL HISTORY
# ==================================================

@email_bp.route("/email/history")
def email_history():
    role = session.get("role")
    user_id = session.get("user_id")

    print("=" * 40)
    print("Logged User:", user_id)
    print("Role:", role)
    print("=" * 40)

    conn = get_db_connection()
    cursor = conn.cursor()

    search = request.args.get("search", "").strip()
    page = request.args.get("page", 1, type=int)
    per_page = 10
    offset = (page - 1) * per_page

    search_term = f"%{search}%"

    # ===========================
    # KPI Cards
    # ===========================
    try:
        if role == "Manager":
            cursor.execute("SELECT COUNT(*) FROM email_history")
            total_emails = cursor.fetchone()[0]

            cursor.execute("SELECT COUNT(*) FROM email_history WHERE status = 'Sent'")
            sent_emails = cursor.fetchone()[0]

            cursor.execute("SELECT COUNT(*) FROM email_history WHERE status = 'Failed'")
            failed_emails = cursor.fetchone()[0]
        else:
            cursor.execute("""
                SELECT COUNT(*)
                FROM email_history
                WHERE sender_id = ?
            """, (user_id,))
            total_emails = cursor.fetchone()[0]

            cursor.execute("""
                SELECT COUNT(*)
                FROM email_history
                WHERE sender_id = ? AND status = 'Sent'
            """, (user_id,))
            sent_emails = cursor.fetchone()[0]

            cursor.execute("""
                SELECT COUNT(*)
                FROM email_history
                WHERE sender_id = ? AND status = 'Failed'
            """, (user_id,))
            failed_emails = cursor.fetchone()[0]

        success_rate = round((sent_emails / total_emails) * 100, 2) if total_emails > 0 else 0
    except sqlite3.OperationalError:
        total_emails = 0
        sent_emails = 0
        failed_emails = 0
        success_rate = 0

    # ===========================
    # Total records (Search Aware + Role Aware)
    # ===========================
    try:
        if role == "Manager":
            if search:
                cursor.execute("""
                    SELECT COUNT(*)
                    FROM email_history
                    WHERE recipient_name LIKE ?
                       OR recipient_email LIKE ?
                       OR subject LIKE ?
                       OR report_name LIKE ?
                       OR status LIKE ?
                       OR sender_name LIKE ?
                       OR sender_role LIKE ?
                """, (search_term, search_term, search_term, search_term, search_term, search_term, search_term))
            else:
                cursor.execute("SELECT COUNT(*) FROM email_history")
        else:
            if search:
                cursor.execute("""
                    SELECT COUNT(*)
                    FROM email_history
                    WHERE sender_id = ?
                      AND (
                            recipient_name LIKE ?
                         OR recipient_email LIKE ?
                         OR subject LIKE ?
                         OR report_name LIKE ?
                         OR status LIKE ?
                         OR sender_name LIKE ?
                         OR sender_role LIKE ?
                      )
                """, (user_id, search_term, search_term, search_term, search_term, search_term, search_term, search_term))
            else:
                cursor.execute("""
                    SELECT COUNT(*)
                    FROM email_history
                    WHERE sender_id = ?
                """, (user_id,))

        total_records = cursor.fetchone()[0]
    except sqlite3.OperationalError:
        total_records = 0

    total_pages = math.ceil(total_records / per_page) if total_records else 1

    # ===========================
    # History Records (Search Aware + Role Aware)
    # ===========================
    history_records = []
    try:
        if role == "Manager":
            if search:
                cursor.execute("""
                    SELECT
                        email_id,
                        sender_name,
                        sender_role,
                        recipient_name,
                        recipient_email,
                        subject,
                        report_name,
                        status,
                        sent_at,
                        error_message
                    FROM email_history
                    WHERE recipient_name LIKE ?
                       OR recipient_email LIKE ?
                       OR subject LIKE ?
                       OR report_name LIKE ?
                       OR status LIKE ?
                       OR sender_name LIKE ?
                       OR sender_role LIKE ?
                    ORDER BY email_id DESC
                    LIMIT ? OFFSET ?
                """, (search_term, search_term, search_term, search_term, search_term, search_term, search_term, per_page, offset))
            else:
                cursor.execute("""
                    SELECT
                        email_id,
                        sender_name,
                        sender_role,
                        recipient_name,
                        recipient_email,
                        subject,
                        report_name,
                        status,
                        sent_at,
                        error_message
                    FROM email_history
                    ORDER BY email_id DESC
                    LIMIT ? OFFSET ?
                """, (per_page, offset))
        else:
            if search:
                cursor.execute("""
                    SELECT
                        email_id,
                        sender_name,
                        sender_role,
                        recipient_name,
                        recipient_email,
                        subject,
                        report_name,
                        status,
                        sent_at,
                        error_message
                    FROM email_history
                    WHERE sender_id = ?
                      AND (
                            recipient_name LIKE ?
                         OR recipient_email LIKE ?
                         OR subject LIKE ?
                         OR report_name LIKE ?
                         OR status LIKE ?
                         OR sender_name LIKE ?
                         OR sender_role LIKE ?
                      )
                    ORDER BY email_id DESC
                    LIMIT ? OFFSET ?
                """, (user_id, search_term, search_term, search_term, search_term, search_term, search_term, search_term, per_page, offset))
            else:
                cursor.execute("""
                    SELECT
                        email_id,
                        sender_name,
                        sender_role,
                        recipient_name,
                        recipient_email,
                        subject,
                        report_name,
                        status,
                        sent_at,
                        error_message
                    FROM email_history
                    WHERE sender_id = ?
                    ORDER BY email_id DESC
                    LIMIT ? OFFSET ?
                """, (user_id, per_page, offset))

        history_records = cursor.fetchall()

        print("=" * 60)
        print("USER ID :", user_id)
        print("ROLE    :", role)
        print("ROWS    :", len(history_records))

        for row in history_records:
            print(dict(row))

        print("=" * 60)

    except sqlite3.OperationalError as e:
        print("SQL ERROR:", e)
        history_records = []

    conn.close()

    return render_template(
        "email/email_history.html",
        total_emails=total_emails,
        sent_emails=sent_emails,
        failed_emails=failed_emails,
        success_rate=success_rate,
        history_records=history_records,
        search=search,
        page=page,
        total_pages=total_pages,
        total_records=total_records
    )
# ==================================================
# COMPOSE EMAIL
# ==================================================

@email_bp.route("/email/compose", methods=["GET", "POST"])
def compose_email():
    conn = get_db_connection()
    cursor = conn.cursor()

    # Active recipients for the selection list
    cursor.execute("""
        SELECT recipient_id, name, email, designation, department
        FROM email_recipients
        WHERE active = 1
        ORDER BY name ASC
    """)
    recipients = cursor.fetchall()

    if request.method == "POST":
        recipient_ids = request.form.getlist("recipient_ids")
        subject = request.form.get("subject", "").strip()
        message_body = request.form.get("message", "").strip()
        report_name = "Manual Email"

        error = False

        if not recipient_ids:
            flash("Please select at least one recipient.", "danger")
            error = True

        if not subject:
            flash("Subject is required.", "danger")
            error = True

        if not message_body:
            flash("Message body is required.", "danger")
            error = True

        if error:
            conn.close()
            return render_template(
                "email/compose_email.html",
                recipients=recipients,
                form_data=request.form
            )

        # Resolve selected recipients
        placeholders = ",".join("?" for _ in recipient_ids)
        cursor.execute(f"""
            SELECT recipient_id, name, email
            FROM email_recipients
            WHERE recipient_id IN ({placeholders})
        """, recipient_ids)
        selected_recipients = cursor.fetchall()

        # Load SMTP settings
        cursor.execute("""
            SELECT smtp_server, smtp_port, sender_email, enable_tls
            FROM email_settings
            ORDER BY id DESC
            LIMIT 1
        """)
        settings = cursor.fetchone()

        if settings is None:
            conn.close()
            flash("No SMTP settings found. Please configure SMTP settings first.", "danger")
            return redirect(url_for("email.compose_email"))

        smtp_server = settings["smtp_server"]
        smtp_port = settings["smtp_port"]
        sender_email = settings["sender_email"]
        app_password = os.environ.get("AURA_SMTP_APP_PASSWORD", "")
        enable_tls = settings["enable_tls"]

        if not app_password:
            conn.close()
            flash("Configure AURA_SMTP_APP_PASSWORD in the server environment before sending email.", "danger")
            return redirect(url_for("email.compose_email"))

        # Sender info from session
        sender_id = session.get("user_id")
        sender_name = session.get("full_name")
        sender_role = session.get("role")
        print("=" * 60)
        print("SESSION USER ID :", sender_id)
        print("SESSION NAME    :", sender_name)
        print("SESSION ROLE    :", sender_role)
        print("=" * 60)

        sent_count = 0
        failed_count = 0
        server = None
        server_ready = False
        connection_error = None

        try:
            server = smtplib.SMTP(smtp_server, smtp_port, timeout=15)
            server.ehlo()

            if enable_tls:
                server.starttls()
                server.ehlo()

            server.login(sender_email, app_password)
            server_ready = True
        except (smtplib.SMTPException, OSError) as e:
            server_ready = False
            connection_error = str(e)

        try:
            for recipient in selected_recipients:
                recipient_name = recipient["name"]
                recipient_email = recipient["email"]
                sent_at = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                status = "Failed"
                error_message = None

                if server_ready:
                    try:
                        msg = MIMEMultipart()
                        msg["From"] = sender_email
                        msg["To"] = recipient_email
                        msg["Subject"] = subject
                        msg.attach(MIMEText(message_body, "plain"))

                        server.sendmail(sender_email, recipient_email, msg.as_string())

                        status = "Sent"
                        sent_count += 1
                    except (smtplib.SMTPException, OSError) as e:
                        status = "Failed"
                        error_message = str(e)
                        failed_count += 1
                else:
                    status = "Failed"
                    error_message = connection_error
                    failed_count += 1

                cursor.execute("""
                    INSERT INTO email_history
                    (
                        sender_id,
                        sender_name,
                        sender_role,
                        recipient_name,
                        recipient_email,
                        subject,
                        report_name,
                        status,
                        sent_at,
                        error_message
                    )
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, (
                    sender_id,
                    sender_name,
                    sender_role,
                    recipient_name,
                    recipient_email,
                    subject,
                    report_name,
                    status,
                    sent_at,
                    error_message
                ))
        finally:
            if server:
                try:
                    server.quit()
                except Exception:
                    pass

        conn.commit()
        conn.close()

        if failed_count == 0:
            flash(f"Email sent successfully to {sent_count} recipient(s).", "success")
        elif sent_count == 0:
            flash(f"Failed to send email to all {failed_count} recipient(s).", "danger")
        else:
            flash(f"Sent to {sent_count} recipient(s), failed for {failed_count} recipient(s).", "danger")

        return redirect(url_for("email.compose_email"))

    conn.close()
    return render_template(
        "email/compose_email.html",
        recipients=recipients,
        form_data=None
    )


# ==================================================
# SEND REPORTS
# ==================================================

REPORT_TYPES = {
    "executive": "Executive Report",
    "employee": "Employee Report",
    "attendance": "Attendance Report",
    "project": "Project Report",
    "meeting": "Meeting Report",
    "business_health": "Business Health Report",
}


def build_report_email_html(report_label, recipient_name, company_name="AURA Enterprise"):
    now = datetime.now()
    generated_date = now.strftime("%B %d, %Y")
    generated_time = now.strftime("%I:%M %p")

    return f"""
<!DOCTYPE html>
<html>
<head>
<meta charset=UTF-8>
</head>

<body style="margin:0;padding:0;background:#f4f7fb;font-family:Arial,Helvetica,sans-serif;">

<table width="100%" cellpadding="0" cellspacing="0" style="padding:40px 0;">
<tr>
<td align="center">

<table width="650" cellpadding="0" cellspacing="0"
style="background:#ffffff;border-radius:12px;overflow:hidden;border:1px solid #e5e7eb;">

<tr>
<td style="background:#0F172A;padding:28px;text-align:center;">

<h1 style="margin:0;color:#ffffff;">
AURA Platform
</h1>

<p style="margin-top:8px;color:#cbd5e1;">
Artificial Unified Resource Analytics
</p>

</td>
</tr>

<tr>

<td style="padding:35px;">

<h2 style="margin-top:0;color:#2563eb;">
{report_label}
</h2>

<p>Hello <strong>{recipient_name}</strong>,</p>

<p>
Your requested report has been successfully generated by
<strong>AURA Platform</strong>.
</p>

<table width="100%"
style="margin-top:20px;border-collapse:collapse;">

<tr>
<td style="padding:10px;border:1px solid #ddd;">
<strong>Report</strong>
</td>

<td style="padding:10px;border:1px solid #ddd;">
{report_label}
</td>
</tr>

<tr>
<td style="padding:10px;border:1px solid #ddd;">
<strong>Date</strong>
</td>

<td style="padding:10px;border:1px solid #ddd;">
{generated_date}
</td>
</tr>

<tr>
<td style="padding:10px;border:1px solid #ddd;">
<strong>Time</strong>
</td>

<td style="padding:10px;border:1px solid #ddd;">
{generated_time}
</td>
</tr>

</table>

<p style="margin-top:25px;">
The detailed report is attached as a PDF document.
</p>

<p>
Thank you for using
<strong>{company_name}</strong>.
</p>

</td>
</tr>

<tr>

<td style="background:#f8fafc;padding:20px;text-align:center;font-size:13px;color:#64748b;">

<strong>AURA Platform</strong><br>

AI-Powered Enterprise Decision Intelligence

<br><br>

© 2026 AURA Platform

</td>
</tr>

</table>

</td>
</tr>
</table>

</body>
</html>
"""


@email_bp.route("/email/send-reports", methods=["GET", "POST"])
def send_reports():
    check = manager_only()
    if check:
        return check

    conn = get_db_connection()
    cursor = conn.cursor()

    if request.method == "POST":
        recipient_email = request.form.get("recipient_email", "").strip()
        report_key = request.form.get("report_type", "").strip()

        error = False

        if not recipient_email:
            flash("Recipient email is required.", "danger")
            error = True
        else:
            EMAIL_PATTERN = r"^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$"
            if not re.match(EMAIL_PATTERN, recipient_email):
                flash("Please enter a valid email address.", "danger")
                error = True

        if report_key not in REPORT_TYPES:
            flash("Please select a valid report type.", "danger")
            error = True

        if error:
            conn.close()
            return render_template(
                "email/send_reports.html",
                report_types=REPORT_TYPES,
                form_data=request.form
            )

        report_label = REPORT_TYPES[report_key]
        pdf_path = None

        if report_key == "executive":
            pdf_path = generate_executive_report()
        elif report_key == "employee":
            pdf_path = generate_employee_report()
        elif report_key == "attendance":
            pdf_path = generate_attendance_report()
        elif report_key == "project":
            pdf_path = generate_project_report()
        elif report_key == "meeting":
            pdf_path = generate_meeting_report()
        elif report_key == "business_health":
            pdf_path = generate_business_health_report()

        subject = f"AURA | {report_label}"

        cursor.execute("""
            SELECT full_name
            FROM users
            WHERE email = ?
        """, (recipient_email,))

        user = cursor.fetchone()

        recipient_name = user["full_name"] if user else "Recipient"

        selected_recipients = [{
            "name": recipient_name,
            "email": recipient_email
        }]

        # Load SMTP settings
        cursor.execute("""
            SELECT smtp_server,
                   smtp_port,
                   sender_email,
                   enable_tls
            FROM email_settings
            ORDER BY id DESC
            LIMIT 1
        """)

        settings = cursor.fetchone()

        if settings is None:
            conn.close()
            flash("No SMTP settings found. Please configure SMTP settings first.", "danger")
            return redirect(url_for("email.send_reports"))

        smtp_server = settings["smtp_server"]
        smtp_port = settings["smtp_port"]
        sender_email = settings["sender_email"]
        app_password = os.environ.get("AURA_SMTP_APP_PASSWORD", "")
        enable_tls = settings["enable_tls"]

        if not app_password:
            conn.close()
            flash("Configure AURA_SMTP_APP_PASSWORD in the server environment before sending reports.", "danger")
            return redirect(url_for("email.send_reports"))

        # Sender info from session
        sender_id = session.get("user_id")
        sender_name = session.get("full_name")
        sender_role = session.get("role")

        sent_count = 0
        failed_count = 0
        server = None
        server_ready = False
        connection_error = None

        try:
            server = smtplib.SMTP(smtp_server, smtp_port, timeout=15)
            server.ehlo()

            if enable_tls:
                server.starttls()
                server.ehlo()

            server.login(sender_email, app_password)
            server_ready = True
        except (smtplib.SMTPException, OSError) as e:
            server_ready = False
            connection_error = str(e)

        try:
            for recipient in selected_recipients:
                recipient_name = recipient["name"]
                recipient_email = recipient["email"]
                sent_at = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                status = "Failed"
                error_message = None

                html_body = build_report_email_html(report_label, recipient_name)

                if server_ready:
                    try:
                        msg = MIMEMultipart()
                        msg["From"] = f"AURA Platform <{sender_email}>"
                        msg["To"] = recipient_email
                        msg["Subject"] = subject
                        msg.attach(MIMEText(html_body, "html"))

                        if pdf_path and os.path.exists(pdf_path):
                            with open(pdf_path, "rb") as pdf_file:
                                attachment = MIMEApplication(pdf_file.read(), _subtype="pdf")
                                attachment.add_header(
                                    "Content-Disposition", "attachment",
                                    filename=os.path.basename(pdf_path)
                                )
                                msg.attach(attachment)

                        server.sendmail(sender_email, recipient_email, msg.as_string())

                        status = "Sent"
                        sent_count += 1
                    except (smtplib.SMTPException, OSError) as e:
                        status = "Failed"
                        error_message = str(e)
                        failed_count += 1
                else:
                    status = "Failed"
                    error_message = connection_error
                    failed_count += 1

                cursor.execute("""
                    INSERT INTO email_history
                    (
                        sender_id,
                        sender_name,
                        sender_role,
                        recipient_name,
                        recipient_email,
                        subject,
                        report_name,
                        status,
                        sent_at,
                        error_message
                    )
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, (
                    sender_id,
                    sender_name,
                    sender_role,
                    recipient_name,
                    recipient_email,
                    subject,
                    report_label,
                    status,
                    sent_at,
                    error_message
                ))
        finally:
            if server:
                try:
                    server.quit()
                except Exception:
                    pass

        conn.commit()
        conn.close()

        if failed_count == 0:
            flash(f"{report_label} sent successfully to {sent_count} recipient(s).", "success")
        elif sent_count == 0:
            flash(f"Failed to send {report_label} to all {failed_count} recipient(s).", "danger")
        else:
            flash(f"{report_label} sent to {sent_count} recipient(s), failed for {failed_count} recipient(s).", "danger")

        return redirect(url_for("email.send_reports"))

    conn.close()
    return render_template(
        "email/send_reports.html",
        report_types=REPORT_TYPES,
        form_data=None
    )


# ==================================================
# SCHEDULED EMAILS
# ==================================================

@email_bp.route("/email/scheduled")
def scheduled_emails_list():
    check = manager_only()
    if check:
        return check

    search = request.args.get("search", "").strip()
    page = request.args.get("page", 1, type=int)

    PER_PAGE = 25
    offset = (page - 1) * PER_PAGE

    conn = get_db_connection()
    cursor = conn.cursor()

    try:
        if search:
            search_term = f"%{search}%"
            cursor.execute("""
                SELECT COUNT(*)
                FROM email_schedules
                WHERE
                    report_type LIKE ?
                    OR frequency LIKE ?
                    OR recipient_email LIKE ?
            """, (search_term, search_term, search_term))
            total = cursor.fetchone()[0]

            cursor.execute("""
                SELECT *
                FROM email_schedules
                WHERE
                    report_type LIKE ?
                    OR frequency LIKE ?
                    OR recipient_email LIKE ?
                ORDER BY schedule_id DESC
                LIMIT ? OFFSET ?
            """, (search_term, search_term, search_term, PER_PAGE, offset))
            schedules_data = cursor.fetchall()
        else:
            cursor.execute("SELECT COUNT(*) FROM email_schedules")
            total = cursor.fetchone()[0]

            cursor.execute("""
                SELECT *
                FROM email_schedules
                ORDER BY schedule_id DESC
                LIMIT ? OFFSET ?
            """, (PER_PAGE, offset))
            schedules_data = cursor.fetchall()

        total_pages = math.ceil(total / PER_PAGE) if total else 1

        cursor.execute("SELECT COUNT(*) FROM email_schedules")
        total_schedules = cursor.fetchone()[0]

        cursor.execute("SELECT COUNT(*) FROM email_schedules WHERE enabled=1")
        active_schedules = cursor.fetchone()[0]

        cursor.execute("SELECT COUNT(*) FROM email_schedules WHERE enabled=0")
        inactive_schedules = cursor.fetchone()[0]

        return render_template(
            "email/scheduled_emails.html",
            schedules=schedules_data,
            search=search,
            page=page,
            total_pages=total_pages,
            total_schedules=total_schedules,
            active_schedules=active_schedules,
            inactive_schedules=inactive_schedules
        )

    finally:
        conn.close()


@email_bp.route("/email/scheduled/add", methods=["GET", "POST"])
def add_scheduled_email():
    check = manager_only()
    if check:
        return check

    conn = get_db_connection()
    cursor = conn.cursor()

    try:
        if request.method == "POST":
            frequency = request.form["frequency"]

            day_of_week = request.form.get("day_of_week") if frequency == "Weekly" else None
            day_of_month = request.form.get("day_of_month") if frequency == "Monthly" else None

            enabled = 1 if request.form.get("enabled") == "on" else 0

            cursor.execute("""
                INSERT INTO email_schedules
                (
                    report_type,
                    frequency,
                    day_of_week,
                    day_of_month,
                    send_time,
                    recipient_email,
                    enabled,
                    last_sent,
                    next_run
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                request.form["report_type"],
                frequency,
                day_of_week,
                day_of_month,
                request.form["send_time"],
                request.form["recipient_email"],
                enabled,
                None,
                None
            ))

            conn.commit()
            return redirect(url_for("email.scheduled_emails_list"))

        cursor.execute(
            "SELECT recipient_id, name, email FROM email_recipients ORDER BY name"
        )
        recipients = cursor.fetchall()

        return render_template(
            "email/add_schedule.html",
            report_types=REPORT_TYPES,
            recipients=recipients
        )

    finally:
        conn.close()


@email_bp.route("/email/scheduled/edit/<int:schedule_id>", methods=["GET", "POST"])
def edit_scheduled_email(schedule_id):
    check = manager_only()
    if check:
        return check

    conn = get_db_connection()
    cursor = conn.cursor()

    try:
        if request.method == "POST":
            frequency = request.form["frequency"]

            day_of_week = request.form.get("day_of_week") if frequency == "Weekly" else None
            day_of_month = request.form.get("day_of_month") if frequency == "Monthly" else None

            enabled = 1 if request.form.get("enabled") == "on" else 0

            cursor.execute("""
                UPDATE email_schedules
                SET
                    report_type=?,
                    frequency=?,
                    day_of_week=?,
                    day_of_month=?,
                    send_time=?,
                    recipient_email=?,
                    enabled=?
                WHERE schedule_id=?
            """, (
                request.form["report_type"],
                frequency,
                day_of_week,
                day_of_month,
                request.form["send_time"],
                request.form["recipient_email"],
                enabled,
                schedule_id
            ))

            conn.commit()
            return redirect(url_for("email.scheduled_emails_list"))

        cursor.execute(
            "SELECT * FROM email_schedules WHERE schedule_id=?",
            (schedule_id,)
        )
        schedule = cursor.fetchone()

        cursor.execute(
            "SELECT recipient_id, name, email FROM email_recipients ORDER BY name"
        )
        recipients = cursor.fetchall()

        return render_template(
            "email/edit_schedule.html",
            schedule=schedule,
            report_types=REPORT_TYPES,
            recipients=recipients
        )

    finally:
        conn.close()


@email_bp.route("/email/scheduled/delete/<int:schedule_id>")
def delete_scheduled_email(schedule_id):
    check = manager_only()
    if check:
        return check

    conn = get_db_connection()
    cursor = conn.cursor()

    try:
        cursor.execute(
            "DELETE FROM email_schedules WHERE schedule_id = ?",
            (schedule_id,)
        )
        conn.commit()
        return redirect(url_for("email.scheduled_emails_list"))

    finally:
        conn.close()


@email_bp.route("/email/scheduled/toggle/<int:schedule_id>")
def toggle_scheduled_email(schedule_id):
    check = manager_only()
    if check:
        return check

    conn = get_db_connection()
    cursor = conn.cursor()

    try:
        cursor.execute(
            "SELECT enabled FROM email_schedules WHERE schedule_id=?",
            (schedule_id,)
        )
        schedule = cursor.fetchone()

        if schedule is not None:
            new_status = 0 if schedule["enabled"] == 1 else 1

            cursor.execute(
                "UPDATE email_schedules SET enabled=? WHERE schedule_id=?",
                (new_status, schedule_id)
            )
            conn.commit()

        return redirect(url_for("email.scheduled_emails_list"))

    finally:
        conn.close()