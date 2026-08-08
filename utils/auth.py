from flask import session, redirect

def manager_only():
    if "role" not in session:
        return redirect("/")

    if session["role"] != "Manager":
        return "403 Access Denied", 403

    return None