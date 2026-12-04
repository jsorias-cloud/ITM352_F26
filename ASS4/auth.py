import json
from functools import wraps
from pathlib import Path

from flask import Blueprint, redirect, render_template, request, session, url_for
from werkzeug.security import check_password_hash

auth = Blueprint("auth", __name__)
USERS_FILE = Path(__file__).resolve().parent / "users.json"


def load_users():
    if not USERS_FILE.exists():
        return {}
    with USERS_FILE.open(encoding="utf-8") as file:
        return json.load(file)


def save_users(users):
    with USERS_FILE.open("w", encoding="utf-8") as file:
        json.dump(users, file, indent=4)


def login_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if "username" not in session:
            return redirect(url_for("auth.login"))
        return view(*args, **kwargs)

    return wrapped


@auth.route("/register", methods=["GET", "POST"])
def register():
    if session.get("username"):
        return redirect(url_for("home"))

    error = None
    if request.method == "POST":
        username = request.form.get("username", "").strip().casefold()
        password = request.form.get("password", "")
        confirm_password = request.form.get("confirm_password", "")
        users = load_users()

        if not username or len(username) > 32:
            error = "Username must be between 1 and 32 characters."
        elif username in users:
            error = "That username already exists. Please log in."
        elif not password:
            error = "Password is required."
        elif password != confirm_password:
            error = "Passwords do not match."
        else:
            users[username] = {"password": password}
            save_users(users)
            session.clear()
            session["username"] = username
            return redirect(url_for("home"))

    return render_template("register.html", error=error)


@auth.route("/login", methods=["GET", "POST"])
def login():
    if session.get("username"):
        return redirect(url_for("home"))

    error = None
    if request.method == "POST":
        username = request.form.get("username", "").strip().casefold()
        password = request.form.get("password", "")
        stored_password = load_users().get(username)
        if password_matches(stored_password, password):
            session.clear()
            session["username"] = username
            return redirect(url_for("home"))
        error = "Invalid username or password. If you do not have an account, register."

    return render_template("login.html", error=error)


def password_matches(stored_password, password):
    if isinstance(stored_password, dict):
        return stored_password.get("password") == password
    if isinstance(stored_password, str) and stored_password.startswith(
        ("scrypt:", "pbkdf2:")
    ):
        return check_password_hash(stored_password, password)
    return stored_password == password


@auth.route("/logout", methods=["POST"])
def logout():
    session.clear()
    return redirect(url_for("home"))