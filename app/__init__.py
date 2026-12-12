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
from datetime import datetime

# Initialize database and migration
db = SQLAlchemy()
migrate = Migrate()

def create_app():

    app = Flask(__name__)

    # Load configuration
    app.config.from_object("config.Config")

    # Initialize extensions
    db.init_app(app)
    migrate.init_app(app, db)

    # Import database models
    from app.models import User, Doctor, Appointment

    # ---------------- HOME PAGE ----------------

    @app.route("/")
    def home():
        return render_template("home.html")

    # ---------------- HEALTH CHECK ----------------

    @app.route("/health")
    def health():
        return {"status": "running"}

    # ---------------- REGISTER ----------------

    @app.route("/register", methods=["GET", "POST"])
    def register():

        if request.method == "POST":

            full_name = (
                request.form.get("full_name") or ""
            ).strip()

            email = (
                request.form.get("email") or ""
            ).strip().lower()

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

            new_user = User(
                full_name=full_name,
                email=email,
                role="patient"
            )

            new_user.set_password(password)

            db.session.add(new_user)
            db.session.commit()

            return render_template(
                "register.html",
                success="Registration successful!"
            )

        return render_template("register.html")

    # ---------------- LOGIN ----------------

    @app.route("/login", methods=["GET", "POST"])
    def login():

        if request.method == "POST":

            email = (
                request.form.get("email") or ""
            ).strip().lower()

            password = request.form.get("password") or ""

            user = User.query.filter_by(
                email=email
            ).first()

            if user and user.check_password(password):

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

    # ---------------- DASHBOARD ----------------

    @app.route("/dashboard")
    def dashboard():

        if "user_id" not in session:
            return redirect(url_for("login"))

        return render_template(
            "dashboard.html",
            user_name=session["user_name"]
        )

    # ---------------- DOCTORS PAGE ----------------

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

            appointment_date = request.form.get(
                "appointment_date"
            )

            appointment_time = request.form.get(
                "appointment_time"
            )

            reason = (
                request.form.get("reason") or ""
            ).strip()

            if not appointment_date or not appointment_time or not reason:

                return render_template(
                    "book_appointment.html",
                    doctor=doctor,
                    now=datetime.today().strftime("%Y-%m-%d"),
                    error="Please fill in all fields."
                )

            try:

                selected_date = datetime.strptime(
                    appointment_date,
                    "%Y-%m-%d"
                ).date()

                selected_time = datetime.strptime(
                    appointment_time,
                    "%H:%M"
                ).time()

                if selected_date < datetime.today().date():

                    return render_template(
                        "book_appointment.html",
                        doctor=doctor,
                        now=datetime.today().strftime("%Y-%m-%d"),
                        error="Please select today or a future date."
                    )

            except ValueError:

                return render_template(
                    "book_appointment.html",
                    doctor=doctor,
                    now=datetime.today().strftime("%Y-%m-%d"),
                    error="Invalid date or time."
                )

            new_appointment = Appointment(
                patient_id=session["user_id"],
                doctor_id=doctor.id,
                appointment_date=selected_date,
                appointment_time=selected_time,
                reason=reason,
                status="Pending"
            )

            db.session.add(new_appointment)
            db.session.commit()

            flash(
                "Appointment booked successfully!",
                "success"
            )

            return redirect(url_for("dashboard"))

        return render_template(
            "book_appointment.html",
            doctor=doctor,
            now=datetime.today().strftime("%Y-%m-%d")
        )

    # ---------------- MY APPOINTMENTS ----------------

    @app.route("/my-appointments")
    def my_appointments():

        if "user_id" not in session:
            return redirect(url_for("login"))

        appointments = Appointment.query.filter_by(
            patient_id=session["user_id"]
        ).order_by(
            Appointment.appointment_date.desc(),
            Appointment.appointment_time.desc()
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
                "Appointment cancelled successfully!",
                "success"
            )

        return redirect(url_for("my_appointments"))
        # ---------------- MY PROFILE ----------------

    @app.route("/my-profile", methods=["GET", "POST"])
    def my_profile():

        # Check whether the user is logged in
        if "user_id" not in session:
            return redirect(url_for("login"))

        # Fetch the currently logged-in user
        user = User.query.get_or_404(session["user_id"])

        if request.method == "POST":

            full_name = (
                request.form.get("full_name") or ""
            ).strip()

            email = (
                request.form.get("email") or ""
            ).strip().lower()

            # Validate input fields
            if not full_name or not email:
                return render_template(
                    "my_profile.html",
                    user=user,
                    error="Please fill in all fields."
                )

            # Check whether another user already uses this email
            existing_user = User.query.filter(
                User.email == email,
                User.id != user.id
            ).first()

            if existing_user:
                return render_template(
                    "my_profile.html",
                    user=user,
                    error="Email address is already registered."
                )

            # Update user details
            user.full_name = full_name
            user.email = email

            # Save changes to database
            db.session.commit()

            # Update session information
            session["user_name"] = user.full_name

            flash(
                "Profile updated successfully!",
                "success"
            )

            return redirect(url_for("my_profile"))

        # Display profile page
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

    # Return Flask application
    return app