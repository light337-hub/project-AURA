from flask import Blueprint, render_template

employee_ai = Blueprint("employee_ai", __name__)

@employee_ai.route("/employee-ai")
def employee_ai_page():
    return render_template("employee_ai.html")