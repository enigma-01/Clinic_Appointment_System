import pytest

from app import db
from app.models import User

def create_test_user():
    user = User(
        full_name="Original Patient",
        email="original@example.com",
        role="patient"
    )

    user.set_password("Password123")

    db.session.add(user)
    db.session.commit()

    return user

def login_user(client, user):
    with client.session_transaction() as session:
        session["user_id"] = user.id
        session["user_name"] = user.full_name
        session["role"] = user.role

def test_patient_can_view_profile(client):
    user = create_test_user()
    login_user(client, user)

    response = client.get("/my-profile")

    assert response.status_code == 200
    assert b"Original Patient" in response.data
    assert b"original@example.com" in response.data

def test_patient_can_update_profile(client):
    user = create_test_user()
    login_user(client, user)

    response = client.post(
        "/my-profile",
        data={
            "full_name": "Updated Patient",
            "email": "updated@example.com"
        },
        follow_redirects=True
    )

    assert response.status_code == 200

    updated_user = db.session.get(User, user.id)

    assert updated_user.full_name == "Updated Patient"
    assert updated_user.email == "updated@example.com"

    with client.session_transaction() as session:
        assert session["user_name"] == "Updated Patient"

def test_patient_cannot_use_another_users_email(client):
    user = create_test_user()

    another_user = User(
        full_name="Another Patient",
        email="another@example.com",
        role="patient"
    )
    another_user.set_password("Password123")

    db.session.add(another_user)
    db.session.commit()

    login_user(client, user)

    response = client.post(
        "/my-profile",
        data={
            "full_name": "Original Patient",
            "email": "another@example.com"
        }
    )

    assert response.status_code == 200

    unchanged_user = db.session.get(User, user.id)

    assert unchanged_user.email == "original@example.com"

def test_patient_can_change_password(client):
    user = create_test_user()
    login_user(client, user)

    response = client.post(
        "/my-profile",
        data={
            "full_name": "Original Patient",
            "email": "original@example.com",
            "current_password": "Password123",
            "new_password": "NewPassword456",
            "confirm_password": "NewPassword456"
        },
        follow_redirects=True
    )

    assert response.status_code == 200

    updated_user = db.session.get(User, user.id)

    assert updated_user.check_password("NewPassword456")
    assert not updated_user.check_password("Password123")

def test_patient_cannot_change_password_with_wrong_current_password(client):
    user = create_test_user()
    login_user(client, user)

    response = client.post(
        "/my-profile",
        data={
            "full_name": "Original Patient",
            "email": "original@example.com",
            "current_password": "WrongPassword",
            "new_password": "NewPassword456",
            "confirm_password": "NewPassword456"
        }
    )

    assert response.status_code == 200

    unchanged_user = db.session.get(User, user.id)

    assert unchanged_user.check_password("Password123")
    assert not unchanged_user.check_password("NewPassword456")

def test_patient_cannot_change_password_when_passwords_do_not_match(client):
    user = create_test_user()
    login_user(client, user)

    response = client.post(
        "/my-profile",
        data={
            "full_name": "Original Patient",
            "email": "original@example.com",
            "current_password": "Password123",
            "new_password": "NewPassword456",
            "confirm_password": "DifferentPassword789"
        }
    )

    assert response.status_code == 200

    unchanged_user = db.session.get(User, user.id)

    assert unchanged_user.check_password("Password123")
    assert not unchanged_user.check_password("NewPassword456")

def test_patient_cannot_set_short_password(client):
    user = create_test_user()
    login_user(client, user)

    response = client.post(
        "/my-profile",
        data={
            "full_name": "Original Patient",
            "email": "original@example.com",
            "current_password": "Password123",
            "new_password": "123",
            "confirm_password": "123"
        }
    )

    assert response.status_code == 200

    unchanged_user = db.session.get(User, user.id)

    assert unchanged_user.check_password("Password123")