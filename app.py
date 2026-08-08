from flask import Flask, render_template, request, redirect, session
from routes.email import email_bp
from routes.dashboard import dashboard
from routes.employees import employees
from routes.attendance import attendance
from routes.projects import projects
from routes.business_health import business_health_bp
from routes.departments import departments
from routes.reports import reports_bp
from routes.ai_analytics import ai_analytics
from routes.employee_ai import employee_ai
from routes.smart_report_ai import smart_report_ai
from routes.meetings import meetings

app = Flask(__name__)
app.config["SECRET_KEY"] = "aura_super_secret_key_2026"
app.config["DATABASE"] = "database.db"

from services.scheduler import start_scheduler
start_scheduler()

app.register_blueprint(email_bp)
app.register_blueprint(dashboard)
app.register_blueprint(employees)
app.register_blueprint(attendance)
app.register_blueprint(projects)
app.register_blueprint(business_health_bp)
app.register_blueprint(departments)
app.register_blueprint(reports_bp)
app.register_blueprint(ai_analytics)
app.register_blueprint(employee_ai)
app.register_blueprint(smart_report_ai)
app.register_blueprint(meetings)


from utils.db import get_db

@app.route("/")
def home():
    return render_template("login.html")


@app.route("/login", methods=["POST"])
def login():

    username = request.form["username"].strip()
    password = request.form["password"].strip()

    db = get_db()

    # Find user by username
    user = db.execute("""
        SELECT *
        FROM users
        WHERE username = ?
    """, (username,)).fetchone()

    db.close()

    if not user:
        return "Invalid username or password."

    if user["status"] != "Active":
        return "Your account has been deactivated. Please contact your manager or HR."

    if user["password"] != password:
        return "Invalid username or password."

    session["user_id"] = user["user_id"]
    session["company_id"] = user["company_id"]
    session["role"] = user["role"]
    session["full_name"] = user["full_name"]
    print("USER ID:", session["user_id"])
    print("ROLE:", session["role"])
    print("NAME:", session["full_name"])


    return redirect("/dashboard")
@app.route("/logout")
def logout():
    session.clear()
    return redirect("/")


if __name__ == "__main__":
    app.run(debug=True, use_reloader=False)