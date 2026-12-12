from datetime import date, time, timedelta

from app import db
from app.models import User, Doctor, Appointment

def create_patient(name, email):
    user = User(
        full_name=name,
        email=email,
        role="patient"
    )
    user.set_password("Password123")

    db.session.add(user)
    db.session.commit()

    return user

def create_doctor():
    doctor = Doctor(
        full_name="Dr Test Doctor",
        specialization="General Medicine",
        email="doctor@example.com",
        phone="1234567890"
    )

    db.session.add(doctor)
    db.session.commit()

    return doctor

def login_patient(client, user):
    with client.session_transaction() as session:
        session["user_id"] = user.id
        session["user_name"] = user.full_name
        session["role"] = user.role

def test_patient_can_view_doctors(client):
    user = create_patient(
        "Test Patient",
        "patient1@example.com"
    )
    create_doctor()

    login_patient(client, user)

    response = client.get("/doctors")

    assert response.status_code == 200
    assert b"Dr Test Doctor" in response.data

def test_patient_can_book_appointment(client):
    user = create_patient(
        "Booking Patient",
        "booking@example.com"
    )
    doctor = create_doctor()

    login_patient(client, user)

    appointment_date = date.today() + timedelta(days=7)

    response = client.post(
        f"/book-appointment/{doctor.id}",
        data={
            "appointment_date": appointment_date.isoformat(),
            "appointment_time": "10:30",
            "reason": "General check-up"
        },
        follow_redirects=True
    )

    assert response.status_code == 200

    appointment = Appointment.query.filter_by(
        patient_id=user.id,
        doctor_id=doctor.id
    ).first()

    assert appointment is not None
    assert appointment.appointment_date == appointment_date
    assert appointment.appointment_time == time(10, 30)
    assert appointment.reason == "General check-up"
    assert appointment.status == "Pending"

def test_patient_cannot_book_past_appointment(client):
    user = create_patient(
        "Past Date Patient",
        "past@example.com"
    )
    doctor = create_doctor()

    login_patient(client, user)

    past_date = date.today() - timedelta(days=1)

    response = client.post(
        f"/book-appointment/{doctor.id}",
        data={
            "appointment_date": past_date.isoformat(),
            "appointment_time": "10:30",
            "reason": "General check-up"
        }
    )

    assert response.status_code == 200

    appointment = Appointment.query.filter_by(
        patient_id=user.id
    ).first()

    assert appointment is None

def test_patient_can_view_own_appointments(client):
    user = create_patient(
        "Appointment Patient",
        "appointments@example.com"
    )
    doctor = create_doctor()

    appointment = Appointment(
        patient_id=user.id,
        doctor_id=doctor.id,
        appointment_date=date.today() + timedelta(days=5),
        appointment_time=time(11, 0),
        reason="Routine check-up",
        status="Pending"
    )

    db.session.add(appointment)
    db.session.commit()

    login_patient(client, user)

    response = client.get("/my-appointments")

    assert response.status_code == 200
    assert b"Routine check-up" in response.data

def test_patient_can_cancel_own_appointment(client):
    user = create_patient(
        "Cancel Patient",
        "cancel@example.com"
    )
    doctor = create_doctor()

    appointment = Appointment(
        patient_id=user.id,
        doctor_id=doctor.id,
        appointment_date=date.today() + timedelta(days=5),
        appointment_time=time(12, 0),
        reason="Dental consultation",
        status="Pending"
    )

    db.session.add(appointment)
    db.session.commit()

    appointment_id = appointment.id

    login_patient(client, user)

    response = client.post(
        f"/cancel-appointment/{appointment_id}",
        follow_redirects=True
    )

    assert response.status_code == 200

    cancelled_appointment = db.session.get(
        Appointment,
        appointment_id
    )

    assert cancelled_appointment.status == "Cancelled"

def test_patient_cannot_cancel_another_patients_appointment(client):
    patient_one = create_patient(
        "Patient One",
        "patientone@example.com"
    )

    patient_two = create_patient(
        "Patient Two",
        "patienttwo@example.com"
    )

    doctor = create_doctor()

    appointment = Appointment(
        patient_id=patient_one.id,
        doctor_id=doctor.id,
        appointment_date=date.today() + timedelta(days=5),
        appointment_time=time(14, 0),
        reason="Private consultation",
        status="Pending"
    )

    db.session.add(appointment)
    db.session.commit()

    appointment_id = appointment.id

    # Log in as a different patient
    login_patient(client, patient_two)

    response = client.post(
        f"/cancel-appointment/{appointment_id}"
    )

    assert response.status_code == 404

    unchanged_appointment = db.session.get(
        Appointment,
        appointment_id
    )

    assert unchanged_appointment.status == "Pending"

def test_unauthenticated_user_cannot_access_appointments(client):
    response = client.get("/my-appointments")

    assert response.status_code == 302

    assert "/login" in response.headers["Location"]