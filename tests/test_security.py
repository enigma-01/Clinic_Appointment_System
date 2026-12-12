from app import db
from app.models import User, Doctor, Appointment
from datetime import date, time, timedelta

def create_user(name, email, password="Password123"):
    user = User(
        full_name=name,
        email=email,
        role="patient"
    )

    user.set_password(password)

    db.session.add(user)
    db.session.commit()

    return user

def create_doctor():
    doctor = Doctor(
        full_name="Dr Security Test",
        specialization="General Medicine",
        email="securitydoctor@example.com",
        phone="1234567890"
    )

    db.session.add(doctor)
    db.session.commit()

    return doctor

def login_user(client, user):
    with client.session_transaction() as session:
        session["user_id"] = user.id
        session["user_name"] = user.full_name
        session["role"] = user.role

def test_password_is_not_stored_as_plain_text(client):
    user = create_user(
        "Security Patient",
        "security@example.com",
        "Password123"
    )

    assert user.password_hash != "Password123"
    assert user.check_password("Password123")

def test_password_hash_is_different_from_original_password(client):
    user = create_user(
        "Hash Patient",
        "hash@example.com",
        "MySecretPassword"
    )

    assert user.password_hash != "MySecretPassword"
    assert user.password_hash.startswith("scrypt:")

def test_logged_out_user_cannot_access_dashboard(client):
    response = client.get("/dashboard")

    assert response.status_code == 302
    assert "/login" in response.headers["Location"]

def test_logged_out_user_cannot_access_doctors(client):
    response = client.get("/doctors")

    assert response.status_code == 302
    assert "/login" in response.headers["Location"]

def test_logged_out_user_cannot_access_profile(client):
    response = client.get("/my-profile")

    assert response.status_code == 302
    assert "/login" in response.headers["Location"]

def test_logged_out_user_cannot_book_appointment(client):
    doctor = create_doctor()

    response = client.get(
        f"/book-appointment/{doctor.id}"
    )

    assert response.status_code == 302
    assert "/login" in response.headers["Location"]

def test_patient_cannot_view_another_patients_appointments(client):
    patient_one = create_user(
        "Patient One",
        "one@example.com"
    )

    patient_two = create_user(
        "Patient Two",
        "two@example.com"
    )

    doctor = create_doctor()

    appointment = Appointment(
        patient_id=patient_one.id,
        doctor_id=doctor.id,
        appointment_date=date.today() + timedelta(days=5),
        appointment_time=time(10, 30),
        reason="Private consultation",
        status="Pending"
    )

    db.session.add(appointment)
    db.session.commit()

    login_user(client, patient_two)

    response = client.get("/my-appointments")

    assert response.status_code == 200
    assert b"Private consultation" not in response.data

def test_logged_out_user_cannot_cancel_appointment(client):
    user = create_user(
        "Cancel Security Patient",
        "cancelsecurity@example.com"
    )

    doctor = create_doctor()

    appointment = Appointment(
        patient_id=user.id,
        doctor_id=doctor.id,
        appointment_date=date.today() + timedelta(days=5),
        appointment_time=time(11, 0),
        reason="Security consultation",
        status="Pending"
    )

    db.session.add(appointment)
    db.session.commit()

    response = client.post(
        f"/cancel-appointment/{appointment.id}"
    )

    assert response.status_code == 302
    assert "/login" in response.headers["Location"]

    unchanged_appointment = db.session.get(
        Appointment,
        appointment.id
    )

    assert unchanged_appointment.status == "Pending"