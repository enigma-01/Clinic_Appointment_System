from app import db
from app.models import User

def test_register_successfully(client):
    response = client.post(
        "/register",
        data={
            "full_name": "Test Patient",
            "email": "patient@example.com",
            "password": "Password123"
        },
        follow_redirects=True
    )

    assert response.status_code == 200

    user = User.query.filter_by(
        email="patient@example.com"
    ).first()

    assert user is not None
    assert user.full_name == "Test Patient"
    assert user.check_password("Password123")

def test_register_duplicate_email(client):
    user = User(
        full_name="Existing Patient",
        email="existing@example.com",
        role="patient"
    )
    user.set_password("Password123")

    db.session.add(user)
    db.session.commit()

    response = client.post(
        "/register",
        data={
            "full_name": "Another Patient",
            "email": "existing@example.com",
            "password": "Password123"
        },
        follow_redirects=True
    )

    assert response.status_code == 200

    assert b"Email is already registered." in response.data

def test_register_short_password(client):
    response = client.post(
        "/register",
        data={
            "full_name": "Test Patient",
            "email": "short@example.com",
            "password": "123"
        },
        follow_redirects=True
    )

    assert response.status_code == 200

    assert b"Password must contain at least 8 characters." in response.data

def test_login_successfully(client):
    user = User(
        full_name="Login Patient",
        email="login@example.com",
        role="patient"
    )
    user.set_password("Password123")

    db.session.add(user)
    db.session.commit()

    response = client.post(
        "/login",
        data={
            "email": "login@example.com",
            "password": "Password123"
        },
        follow_redirects=True
    )

    assert response.status_code == 200

    with client.session_transaction() as session:
        assert session["user_id"] == user.id
        assert session["user_name"] == "Login Patient"

def test_login_wrong_password(client):
    user = User(
        full_name="Login Patient",
        email="wrong@example.com",
        role="patient"
    )
    user.set_password("Password123")

    db.session.add(user)
    db.session.commit()

    response = client.post(
        "/login",
        data={
            "email": "wrong@example.com",
            "password": "WrongPassword"
        },
        follow_redirects=True
    )

    assert response.status_code == 200

    with client.session_transaction() as session:
        assert "user_id" not in session