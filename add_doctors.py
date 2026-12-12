from app import create_app, db
from app.models import Doctor

app = create_app()

with app.app_context():

    doctors = [
        Doctor(
            full_name="Dr. Sarah Johnson",
            specialization="General Physician",
            email="sarah@careplus.com",
            phone="0851234567"
        ),
        Doctor(
            full_name="Dr. Michael Smith",
            specialization="Cardiologist",
            email="michael@careplus.com",
            phone="0852345678"
        ),
        Doctor(
            full_name="Dr. Emily Brown",
            specialization="Dermatologist",
            email="emily@careplus.com",
            phone="0853456789"
        )
    ]

    for doctor in doctors:
        existing = Doctor.query.filter_by(
            email=doctor.email
        ).first()

        if not existing:
            db.session.add(doctor)

    db.session.commit()

    print("Doctors added successfully!")

    for doctor in Doctor.query.all():
        print(doctor.full_name, "-", doctor.specialization)
