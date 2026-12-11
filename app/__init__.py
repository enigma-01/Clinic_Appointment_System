from flask import (
    Flask, render_template, request,
    redirect, url_for, session, flash
)

from werkzeug.security import (
    generate_password_hash, check_password_hash
)

from flask_sqlalchemy import SQLAlchemy
from flask_migrate import Migrate

db = SQLAlchemy()
migrate = Migrate()

def create_app():

    app = Flask(__name__)

    app.config.from_object("config.Config")

    db.init_app(app)
    migrate.init_app(app, db)

    from app import models
    from app.models import User

    # HOME PAGE
    @app.route("/")
    def home():
        return render_template("home.html")

    # HEALTH CHECK
    @app.route("/health")
    def health():
        return {"status": "running"}

    # PATIENT REGISTRATION
    @app.route("/register", methods=["GET", "POST"])
    def register():

        if request.method == "POST":

            full_name = (request.form.get("full_name") or "").strip()
            email = (request.form.get("email") or "").strip().lower()
            password = request.form.get("password") or ""

            if not full_name or not email or not password:
                return render_template(
                    "register.html",
                    error="Please fill in all fields."
                )

            existing_user = User.query.filter_by(
                email=email
            ).first()

            if existing_user:
                return render_template(
                    "register.html",
                    error="Email already registered."
                )

            hashed_password = generate_password_hash(password)

            new_user = User(
                full_name=full_name,
                email=email,
                password_hash=hashed_password,
                role="patient"
            )

            db.session.add(new_user)
            db.session.commit()

            return render_template(
                "register.html",
                success="Registration successful!"
            )

        return render_template("register.html")

    # USER LOGIN
    @app.route("/login", methods=["GET", "POST"])
    def login():

        if request.method == "POST":

            email = (request.form.get("email") or "").strip().lower()
            password = request.form.get("password") or ""

            user = User.query.filter_by(
                email=email
            ).first()

            if user and check_password_hash(
                user.password_hash, password
            ):

                session["user_id"] = user.id
                session["user_name"] = user.full_name
                session["role"] = user.role

                flash("Login successful!", "success")

                return redirect(url_for("dashboard"))

            return render_template(
                "login.html",
                error="Invalid email or password."
            )

        return render_template("login.html")

    # PATIENT DASHBOARD
    @app.route("/dashboard")
    def dashboard():

        if "user_id" not in session:
            return redirect(url_for("login"))

        return render_template(
            "dashboard.html",
            user_name=session["user_name"]
        )

    # LOGOUT
    @app.route("/logout")
    def logout():

        session.clear()

        flash("You have been logged out.", "success")

        return redirect(url_for("login"))

    return app