from flask import (
    Flask,
    render_template,
    request,
    redirect,
    url_for,
    session,
    flash
)

from flask_sqlalchemy import SQLAlchemy
from flask_migrate import Migrate
from flask_wtf.csrf import CSRFProtect
from datetime import date, time

# Database and migration initialization
db = SQLAlchemy()
migrate = Migrate()

# CSRF protection
csrf = CSRFProtect()

def create_app(test_config=None):

    app = Flask(__name__)

    # Load application configuration
    app.config.from_object("config.Config")

    # Apply custom configuration for automated tests
    if test_config is not None:
        app.config.update(test_config)

    # Initialize CSRF protection
    csrf.init_app(app)

    # Initialize database and migrations
    db.init_app(app)
    migrate.init_app(app, db)

    # Import database models
    from app.models import User, Doctor, Appointment

    # ---------------- HOME ----------------

    @app.route("/")
    def home():
        return render_template("home.html")

    # ---------------- HEALTH CHECK ----------------

    @app.route("/health")
    def health():
        return {"status": "OK"}

    # ---------------- REGISTER ----------------

    @app.route("/register", methods=["GET", "POST"])
    def register():

        if request.method == "POST":

            full_name = (request.form.get("full_name") or "").strip()
            email = (request.form.get("email") or "").strip().lower()
            password = request.form.get("password") or ""

            if not full_name or not email or not password:
                flash("Please complete all fields.", "error")
                return render_template("register.html")

            if len(password) < 8:
                flash(
                    "Password must contain at least 8 characters.",
                    "error"
                )
                return render_template("register.html")

            existing_user = User.query.filter_by(email=email).first()

            if existing_user:
                flash("Email is already registered.", "error")
                return render_template("register.html")

            new_user = User(
                full_name=full_name,
                email=email,
                role="patient"
            )

            new_user.set_password(password)

            db.session.add(new_user)
            db.session.commit()

            flash(
                "Registration successful. Please log in.",
                "success"
            )

            return redirect(url_for("login"))

        return render_template("register.html")

    # ---------------- LOGIN ----------------

    @app.route("/login", methods=["GET", "POST"])
    def login():

        if request.method == "POST":

            email = (request.form.get("email") or "").strip().lower()
            password = request.form.get("password") or ""

            user = User.query.filter_by(email=email).first()

            if user and user.check_password(password):

                session.clear()

                session["user_id"] = user.id
                session["user_name"] = user.full_name
                session["role"] = user.role

                flash("Login successful!", "success")

                return redirect(url_for("dashboard"))

            flash("Invalid email or password.", "error")

        return render_template("login.html")

    # ---------------- DASHBOARD ----------------

    @app.route("/dashboard")
    def dashboard():

        if "user_id" not in session:
            flash("Please log in to continue.", "error")
            return redirect(url_for("login"))

        return render_template(
            "dashboard.html",
            user_name=session.get("user_name")
        )

    # ---------------- DOCTORS ----------------

    @app.route("/doctors")
    def doctors():

        if "user_id" not in session:
            return redirect(url_for("login"))

        all_doctors = Doctor.query.all()

        return render_template(
            "doctors.html",
            doctors=all_doctors
        )

    # ---------------- BOOK APPOINTMENT ----------------

    @app.route(
        "/book-appointment/<int:doctor_id>",
        methods=["GET", "POST"]
    )
    def book_appointment(doctor_id):

        if "user_id" not in session:
            return redirect(url_for("login"))

        doctor = Doctor.query.get_or_404(doctor_id)

        if request.method == "POST":

            appointment_date_value = (
                request.form.get("appointment_date")
                or request.form.get("date")
                or ""
            ).strip()

            appointment_time_value = (
                request.form.get("appointment_time")
                or request.form.get("time")
                or ""
            ).strip()

            reason = (request.form.get("reason") or "").strip()

            try:
                appointment_date = date.fromisoformat(
                    appointment_date_value
                )

                appointment_time = time.fromisoformat(
                    appointment_time_value
                )

            except ValueError:
                flash(
                    "Please enter a valid appointment date and time.",
                    "error"
                )

                return render_template(
                    "book_appointment.html",
                    doctor=doctor
                )

            if appointment_date < date.today():
                flash("Please choose a future date.", "error")

                return render_template(
                    "book_appointment.html",
                    doctor=doctor
                )

            new_appointment = Appointment(
                patient_id=session["user_id"],
                doctor_id=doctor.id,
                appointment_date=appointment_date,
                appointment_time=appointment_time,
                reason=reason,
                status="Pending"
            )

            db.session.add(new_appointment)
            db.session.commit()

            flash(
                "Appointment booked successfully!",
                "success"
            )

            return redirect(url_for("my_appointments"))

        return render_template(
            "book_appointment.html",
            doctor=doctor,
            now=date.today().isoformat()
        )

    # ---------------- MY APPOINTMENTS ----------------

    @app.route("/my-appointments")
    def my_appointments():

        if "user_id" not in session:
            return redirect(url_for("login"))

        appointments = Appointment.query.filter_by(
            patient_id=session["user_id"]
        ).order_by(
            Appointment.created_at.desc()
        ).all()

        return render_template(
            "my_appointments.html",
            appointments=appointments
        )

    # ---------------- CANCEL APPOINTMENT ----------------

    @app.route(
        "/cancel-appointment/<int:appointment_id>",
        methods=["POST"]
    )
    def cancel_appointment(appointment_id):

        if "user_id" not in session:
            return redirect(url_for("login"))

        appointment = Appointment.query.filter_by(
            id=appointment_id,
            patient_id=session["user_id"]
        ).first_or_404()

        if appointment.status == "Cancelled":

            flash(
                "This appointment is already cancelled.",
                "info"
            )

        else:

            appointment.status = "Cancelled"
            db.session.commit()

            flash(
                "Appointment cancelled successfully.",
                "success"
            )

        return redirect(url_for("my_appointments"))

    # ---------------- MY PROFILE ----------------

    @app.route("/my-profile", methods=["GET", "POST"])
    def my_profile():

        if "user_id" not in session:
            return redirect(url_for("login"))

        user = User.query.get_or_404(session["user_id"])

        if request.method == "POST":

            full_name = (
                request.form.get("full_name") or ""
            ).strip()

            email = (
                request.form.get("email") or ""
            ).strip().lower()

            current_password = (
                request.form.get("current_password") or ""
            )

            new_password = (
                request.form.get("new_password") or ""
            )

            confirm_password = (
                request.form.get("confirm_password") or ""
            )

            if not full_name or not email:

                flash(
                    "Name and email are required.",
                    "error"
                )

                return render_template(
                    "my_profile.html",
                    user=user
                )

            existing_user = User.query.filter(
                User.email == email,
                User.id != user.id
            ).first()

            if existing_user:

                flash(
                    "Email is already registered.",
                    "error"
                )

                return render_template(
                    "my_profile.html",
                    user=user
                )

            # Change password only when password fields are used
            if current_password or new_password or confirm_password:

                if not current_password:

                    flash(
                        "Enter your current password.",
                        "error"
                    )

                    return render_template(
                        "my_profile.html",
                        user=user
                    )

                if not user.check_password(current_password):

                    flash(
                        "Current password is incorrect.",
                        "error"
                    )

                    return render_template(
                        "my_profile.html",
                        user=user
                    )

                if not new_password or not confirm_password:

                    flash(
                        "Enter and confirm your new password.",
                        "error"
                    )

                    return render_template(
                        "my_profile.html",
                        user=user
                    )

                if len(new_password) < 8:

                    flash(
                        "Password must contain at least 8 characters.",
                        "error"
                    )

                    return render_template(
                        "my_profile.html",
                        user=user
                    )

                if new_password != confirm_password:

                    flash(
                        "New passwords do not match.",
                        "error"
                    )

                    return render_template(
                        "my_profile.html",
                        user=user
                    )

                user.set_password(new_password)

            # Update profile details
            user.full_name = full_name
            user.email = email

            db.session.commit()

            session["user_name"] = user.full_name

            flash(
                "Profile updated successfully!",
                "success"
            )

            return redirect(url_for("my_profile"))

        return render_template(
            "my_profile.html",
            user=user
        )

    # ---------------- LOGOUT ----------------

    @app.route("/logout")
    def logout():

        session.clear()

        flash(
            "You have been logged out.",
            "success"
        )

        return redirect(url_for("login"))

    return app