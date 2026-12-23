import os
import re
import sqlite3

from flask import (
    Flask,
    flash,
    redirect,
    render_template,
    request,
    session,
    url_for,
)
from werkzeug.security import check_password_hash, generate_password_hash

from database.db import (
    create_user,
    get_db,
    get_user_by_email,
    init_db,
    seed_db,
)

EMAIL_PATTERN = re.compile(r"[^@\s]+@[^@\s]+\.[^@\s]+")

# Hardcoded profile data for the Step 4 UI-only design.
PROFILE_USER = {
    "name": "Demo User",
    "email": "demo@spendly.com",
    "initials": "DU",
    "member_since": "December 2026",
}

PROFILE_STATS = {
    "total_spent": 6246.50,
    "transaction_count": 8,
    "top_category": "Bills",
}

PROFILE_TRANSACTIONS = [
    {
        "date": "28 Dec 2026",
        "description": "Dinner with friends",
        "category": "Food",
        "amount": 275.25,
    },
    {
        "date": "24 Dec 2026",
        "description": "",
        "category": "Other",
        "amount": 200.00,
    },
    {
        "date": "20 Dec 2026",
        "description": "New shoes",
        "category": "Shopping",
        "amount": 1800.00,
    },
    {
        "date": "16 Dec 2026",
        "description": "Movie tickets",
        "category": "Entertainment",
        "amount": 350.00,
    },
    {
        "date": "12 Dec 2026",
        "description": "Pharmacy",
        "category": "Health",
        "amount": 650.75,
    },
    {
        "date": "08 Dec 2026",
        "description": "Electricity bill",
        "category": "Bills",
        "amount": 2400.00,
    },
    {
        "date": "04 Dec 2026",
        "description": "Metro card recharge",
        "category": "Transport",
        "amount": 120.00,
    },
    {
        "date": "01 Dec 2026",
        "description": "Groceries and snacks",
        "category": "Food",
        "amount": 450.50,
    },
]

PROFILE_CATEGORIES = [
    {"category": "Bills", "amount": 2400.00, "share": 38.4},
    {"category": "Shopping", "amount": 1800.00, "share": 28.8},
    {"category": "Food", "amount": 725.75, "share": 11.6},
    {"category": "Health", "amount": 650.75, "share": 10.4},
    {"category": "Entertainment", "amount": 350.00, "share": 5.6},
    {"category": "Other", "amount": 200.00, "share": 3.2},
    {"category": "Transport", "amount": 120.00, "share": 1.9},
]

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "spendly-dev-secret-change-me")

with app.app_context():
    init_db()
    seed_db()


# ------------------------------------------------------------------ #
# Routes                                                              #
# ------------------------------------------------------------------ #

@app.route("/")
def landing():
    if session.get("user_id"):
        return redirect(url_for("profile"))
    return render_template("landing.html")


@app.route("/register", methods=["GET", "POST"])
def register():
    if session.get("user_id"):
        return redirect(url_for("profile"))

    if request.method == "GET":
        return render_template("register.html", name="", email="")

    name = request.form.get("name", "").strip()
    email = request.form.get("email", "").strip().lower()
    password = request.form.get("password", "")

    error = None
    if not name:
        error = "Please enter your full name."
    elif not email or not EMAIL_PATTERN.fullmatch(email):
        error = "Please enter a valid email address."
    elif len(password) < 8:
        error = "Password must be at least 8 characters long."
    elif get_user_by_email(email) is not None:
        error = "An account with this email already exists."

    if error:
        return render_template(
            "register.html", error=error, name=name, email=email
        )

    try:
        create_user(name, email, generate_password_hash(password))
    except sqlite3.IntegrityError:
        return render_template(
            "register.html",
            error="An account with this email already exists.",
            name=name,
            email=email,
        )

    return redirect(url_for("login"))


@app.route("/login", methods=["GET", "POST"])
def login():
    if session.get("user_id"):
        return redirect(url_for("profile"))

    if request.method == "GET":
        return render_template("login.html", email="")

    email = request.form.get("email", "").strip()
    password = request.form.get("password", "")
    user = get_user_by_email(email) if email and password else None

    if user is None or not check_password_hash(user["password_hash"], password):
        return render_template(
            "login.html",
            error="Invalid email or password.",
            email=email,
        )

    session.clear()
    session["user_id"] = user["id"]
    session["user_name"] = user["name"]
    # flash(f"Welcome back, {user['name']}!", "success")
    return redirect(url_for("profile"))


@app.route("/terms")
def terms():
    return render_template("terms.html")


# ------------------------------------------------------------------ #
# Placeholder routes — students will implement these                  #
# ------------------------------------------------------------------ #

@app.route("/logout")
def logout():
    session.clear()
    flash("You have been logged out.", "success")
    return redirect(url_for("landing"))


@app.route("/profile")
def profile():
    if not session.get("user_id"):
        return redirect(url_for("login"))
    return render_template(
        "profile.html",
        user=PROFILE_USER,
        stats=PROFILE_STATS,
        transactions=PROFILE_TRANSACTIONS,
        categories=PROFILE_CATEGORIES,
    )


@app.route("/expenses/add")
def add_expense():
    return "Add expense — coming in Step 7"


@app.route("/expenses/<int:id>/edit")
def edit_expense(id):
    return "Edit expense — coming in Step 8"


@app.route("/expenses/<int:id>/delete")
def delete_expense(id):
    return "Delete expense — coming in Step 9"


if __name__ == "__main__":
    app.run(debug=True, port=5001)
