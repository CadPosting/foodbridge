"""FB-14: Security testing."""

from tests.conftest import register


def test_login_clears_old_session(client):
    # Create a test account
    register(client)

    # Add information to the old session
    with client.session_transaction() as session:
        session["old_data"] = "temporary"

    # Log in
    response = client.post("/auth/login", data={
        "email": "bakery@example.com",
        "password": "correct-horse"
    })

    assert response.status_code == 302

    # Verify old session information was removed
    with client.session_transaction() as session:
        assert "old_data" not in session
        assert "user_id" in session
        
def test_logout_clears_session(client):
    register(client)

    client.post("/auth/login", data={
        "email": "bakery@example.com",
        "password": "correct-horse"
    })

    with client.session_transaction() as session:
        assert "user_id" in session

    response = client.post("/auth/logout")
    assert response.status_code == 302

    with client.session_transaction() as session:
        assert "user_id" not in session
        assert len(session) == 0
        
def test_invalid_csrf_token_rejected(app, client):
    register(client)

    client.post("/auth/login", data={
        "email": "bakery@example.com",
        "password": "correct-horse"
    })

    # Enable CSRF protection for this test
    app.config["TESTING_SKIP_CSRF"] = False

    with client.session_transaction() as session:
        session["csrf_token"] = "valid-token"
        user_id = session["user_id"]

    # Submit an incorrect security token
    response = client.post("/auth/logout", data={
        "csrf_token": "invalid-token"
    })

    assert response.status_code == 400

    # Verify the user remains logged in
    with client.session_transaction() as session:
        assert session["user_id"] == user_id
        
def test_valid_csrf_token_accepted(app, client):
    register(client)

    client.post("/auth/login", data={
        "email": "bakery@example.com",
        "password": "correct-horse"
    })

    app.config["TESTING_SKIP_CSRF"] = False

    client.get("/")

    with client.session_transaction() as session:
        assert "user_id" in session
        token = session["csrf_token"]

    response = client.post("/auth/logout", data={
        "csrf_token": token
    })

    assert response.status_code == 302

    with client.session_transaction() as session:
        assert "user_id" not in session
        
def test_logout_get_request_blocked(client):
    register(client)

    client.post("/auth/login", data={
        "email": "bakery@example.com",
        "password": "correct-horse"
    })

    with client.session_transaction() as session:
        assert "user_id" in session

    response = client.get("/auth/logout")

    assert response.status_code == 405

    with client.session_transaction() as session:
        assert "user_id" in session