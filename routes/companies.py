from flask import Blueprint, render_template, request, redirect
from utils.db import get_db

companies = Blueprint("companies", __name__)


# ==========================
# Show Companies
# ==========================
@companies.route("/companies")
def companies_page():
    search = request.args.get("search", "")

    db = get_db()

    try:
        company_list = db.execute("""
            SELECT *
            FROM companies
            WHERE
                company_name LIKE ?
                OR company_code LIKE ?
                OR industry LIKE ?
                OR email LIKE ?
                OR phone LIKE ?
            ORDER BY company_id DESC
        """, (
            f"%{search}%",
            f"%{search}%",
            f"%{search}%",
            f"%{search}%",
            f"%{search}%"
        )).fetchall()

        return render_template(
            "companies/index.html",
            companies=company_list,
            search=search
        )

    finally:
        db.close()


# ==========================
# Add Company
# ==========================
@companies.route("/companies/add", methods=["GET", "POST"])
def add_company():
    if request.method == "POST":
        db = get_db()

        try:
            db.execute("""
                INSERT INTO companies
                (
                    company_name,
                    company_code,
                    industry,
                    email,
                    phone,
                    status
                )
                VALUES (?, ?, ?, ?, ?, ?)
            """, (
                request.form["company_name"],
                request.form["company_code"],
                request.form["industry"],
                request.form["email"],
                request.form["phone"],
                request.form["status"]
            ))

            db.commit()
            return redirect("/companies")

        finally:
            db.close()

    return render_template("companies/add.html")


# ==========================
# Edit Company
# ==========================
@companies.route("/companies/edit/<int:id>", methods=["GET", "POST"])
def edit_company(id):
    db = get_db()

    try:
        if request.method == "POST":
            db.execute("""
                UPDATE companies
                SET
                    company_name=?,
                    company_code=?,
                    industry=?,
                    email=?,
                    phone=?,
                    status=?
                WHERE company_id=?
            """, (
                request.form["company_name"],
                request.form["company_code"],
                request.form["industry"],
                request.form["email"],
                request.form["phone"],
                request.form["status"],
                id
            ))

            db.commit()
            return redirect("/companies")

        company = db.execute("""
            SELECT *
            FROM companies
            WHERE company_id=?
        """, (id,)).fetchone()

        return render_template(
            "companies/edit.html",
            company=company
        )

    finally:
        db.close()


# ==========================
# Delete Company
# ==========================
@companies.route("/companies/delete/<int:id>")
def delete_company(id):
    db = get_db()

    try:
        db.execute("""
            DELETE FROM companies
            WHERE company_id=?
        """, (id,))

        db.commit()
        return redirect("/companies")

    finally:
        db.close()