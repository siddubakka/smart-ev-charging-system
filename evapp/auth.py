"""Authentication: registration, login, logout and role guards.

Passwords are salted + hashed with werkzeug (scrypt) - the database only
ever stores the hash (Chapter 2.2 Security requirement).
"""
import re
import functools

from flask import (Blueprint, flash, g, redirect, render_template, request,
                   session, url_for)
from werkzeug.security import check_password_hash, generate_password_hash

from .db import db_cursor, flash_db_error

bp = Blueprint("auth", __name__)

EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[a-z]{2,}$", re.I)
PHONE_RE = re.compile(r"^\d{10}$")


# ----------------------------------------------------------------------
# Guards used by every protected route
# ----------------------------------------------------------------------
def login_required(view):
    @functools.wraps(view)
    def wrapped(*args, **kwargs):
        if not g.get("user_id"):
            flash("Please log in to continue.", "warning")
            return redirect(url_for("auth.login", next=request.path))
        return view(*args, **kwargs)
    return wrapped


def admin_required(view):
    @functools.wraps(view)
    def wrapped(*args, **kwargs):
        if not g.get("user_id"):
            flash("Please log in to continue.", "warning")
            return redirect(url_for("auth.login", next=request.path))
        if g.get("role") != "ADMIN":
            flash("Administrator access only.", "danger")
            return redirect(url_for("main.home"))
        return view(*args, **kwargs)
    return wrapped


@bp.before_app_request
def load_user():
    uid = session.get("user_id")
    g.user_id = uid
    g.role = session.get("role")
    g.name = session.get("name")
    if uid:
        with db_cursor(commit=False) as cur:
            cur.execute(
                "SELECT user_id, full_name, email, phone, role FROM users WHERE user_id=%s",
                (uid,))
            row = cur.fetchone()
        if row is None:  # account deleted mid-session
            session.clear()
            g.user_id = g.role = g.name = None
        else:
            g.name = row["full_name"]


# ----------------------------------------------------------------------
# Register
# ----------------------------------------------------------------------
@bp.route("/register", methods=["GET", "POST"])
def register():
    if g.user_id:
        return redirect(url_for("main.home"))

    if request.method == "POST":
        full_name = request.form.get("full_name", "").strip()
        email = request.form.get("email", "").strip().lower()
        phone = request.form.get("phone", "").strip()
        password = request.form.get("password", "")

        problems = []
        if len(full_name) < 3:
            problems.append("Enter your full name (at least 3 characters).")
        if not EMAIL_RE.match(email):
            problems.append("Enter a valid email address.")
        if not PHONE_RE.match(phone):
            problems.append("Phone must be exactly 10 digits.")
        if len(password) < 6:
            problems.append("Password must be at least 6 characters.")
        if problems:
            for p in problems:
                flash(p, "danger")
            return render_template("auth/register.html", form=request.form), 400

        try:
            with db_cursor() as cur:
                cur.execute(
                    "INSERT INTO users (full_name, email, phone, password_hash, role) "
                    "VALUES (%s, %s, %s, %s, 'USER')",
                    (full_name, email, phone, generate_password_hash(password)))
        except Exception as err:            # duplicate email/phone -> 1062
            flash_db_error(err, action="register")
            return render_template("auth/register.html", form=request.form), 409

        flash("Account created - sign in to start booking slots.", "success")
        return redirect(url_for("auth.login"))

    return render_template("auth/register.html", form={})


# ----------------------------------------------------------------------
# Login (invalid credentials -> single generic message, no user probing)
# ----------------------------------------------------------------------
@bp.route("/login", methods=["GET", "POST"])
def login():
    if g.user_id:
        return redirect(url_for("main.home"))

    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")

        with db_cursor(commit=False) as cur:
            cur.execute(
                "SELECT user_id, full_name, password_hash, role FROM users WHERE email=%s",
                (email,))
            user = cur.fetchone()

        if user is None or not check_password_hash(user["password_hash"], password):
            flash("Invalid email or password. Please try again.", "danger")
            return render_template("auth/login.html", form=request.form), 401

        session.clear()
        session["user_id"] = user["user_id"]
        session["role"] = user["role"]
        session["name"] = user["full_name"]

        flash(f"Welcome back, {user['full_name'].split()[0]}!", "success")
        dest = request.args.get("next") or (
            url_for("admin.dashboard") if user["role"] == "ADMIN"
            else url_for("main.stations"))
        return redirect(dest)

    return render_template("auth/login.html", form={})


@bp.route("/logout")
def logout():
    session.clear()
    flash("You have been logged out.", "info")
    return redirect(url_for("main.home"))
