from app import create_app

def test_register_rejects_post_without_csrf_token():
    app = create_app({
        "TESTING": True,
        "SECRET_KEY": "test-secret-key",
        "SQLALCHEMY_DATABASE_URI": "sqlite:///:memory:",
        "SQLALCHEMY_TRACK_MODIFICATIONS": False,
        "WTF_CSRF_ENABLED": True,
        "WTF_CSRF_CHECK_DEFAULT": True
    })

    client = app.test_client()

    response = client.post(
        "/register",
        data={
            "full_name": "Test User",
            "email": "test@example.com",
            "password": "Password123"
        }
    )

    assert response.status_code == 400