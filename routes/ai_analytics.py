from flask import Blueprint, render_template, request

ai_analytics = Blueprint("ai_analytics", __name__)


# ==========================
# AI Analytics Home
# ==========================
@ai_analytics.route("/ai-analytics")
def ai_page():
    return render_template("ai_analytics.html")


# ==========================
# Employee AI
# ==========================
@ai_analytics.route("/employee-ai")
def employee_ai():
    return render_template("employee_ai.html")


@ai_analytics.route("/employee-ai/predict", methods=["POST"])
def employee_predict():

    experience = int(request.form["experience"])
    attendance = int(request.form["attendance"])
    projects = int(request.form["projects_completed"])
    performance = int(request.form["performance_score"])

    score = (
        experience * 3
        + attendance * 0.4
        + projects * 2
        + performance * 0.8
    )

    score = max(0, min(100, score))

    if score >= 90:
        prediction = "🟢 Excellent Employee"
    elif score >= 75:
        prediction = "🟡 Good Employee"
    elif score >= 60:
        prediction = "🟠 Average Employee"
    else:
        prediction = "🔴 Poor Employee"

    return render_template(
        "employee_result.html",
        prediction=prediction,
        score=round(score, 2)
    )


# ==========================
# Project Risk AI
# ==========================
@ai_analytics.route("/project-ai")
def project_ai():
    return render_template("project_ai.html")


@ai_analytics.route("/project-ai/predict", methods=["POST"])
def project_predict():

    progress = int(request.form["progress"])
    budget = int(request.form["budget"])
    team = int(request.form["team"])
    days = int(request.form["days"])

    risk_score = (
    (100 - progress) * 0.4
    + budget * 0.2
    + max(0, (10 - team)) * 1.5
    + max(0, (30 - days)) * 0.5
)
    risk_score = max(0, min(100, risk_score))

    risk_score = max(0, min(100, risk_score))

    if risk_score >= 70:
        prediction = "🔴 High Risk"
    elif risk_score >= 40:
        prediction = "🟡 Medium Risk"
    else:
        prediction = "🟢 Low Risk"

    return render_template(
        "project_result.html",
        prediction=prediction,
        score=round(risk_score, 2)
    )


# ==========================
# Attendance AI
# ==========================
@ai_analytics.route("/attendance-ai")
def attendance_ai():
    return render_template("attendance_ai.html")


@ai_analytics.route("/attendance-ai/predict", methods=["POST"])
def attendance_predict():

    attendance = int(request.form["attendance"])
    late = int(request.form["late"])
    leave = int(request.form["leave"])
    overtime = int(request.form["overtime"])

    score = (
        attendance
        - (late * 2)
        - (leave * 5)
        + (overtime * 1)
    )

    score = max(0, min(100, score))

    if score >= 90:
        prediction = "🟢 Excellent Attendance"
    elif score >= 75:
        prediction = "🟡 Good Attendance"
    elif score >= 60:
        prediction = "🟠 Average Attendance"
    else:
        prediction = "🔴 Poor Attendance"

    return render_template(
        "attendance_result.html",
        prediction=prediction,
        score=round(score, 2)
    )