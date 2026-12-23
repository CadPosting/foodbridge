import time
from foodbridge.db import get_db
from tests.conftest import register


def test_charity_browse_performance(app, client):
    # Create donor and charity accounts
    register(client)
    register(client, email="charity@example.com", role="charity")

    with app.app_context():
        db = get_db()

        db.execute("UPDATE users SET status = 'approved'")

        donor = db.execute(
            "SELECT id FROM users WHERE email = ?",
            ("bakery@example.com",)
        ).fetchone()

        # Generate 100 available food listings
        for i in range(100):
            db.execute(
                "INSERT INTO listings "
                "(donor_id, title, quantity, unit, "
                "pickup_location, pickup_deadline) "
                "VALUES (?, ?, ?, ?, ?, ?)",
                (
                    donor["id"],
                    f"Test Food {i:03d}",
                    5,
                    "kg",
                    "Halic University",
                    "2099-12-31T18:00"
                )
            )

        db.commit()

    # Log in as a charity
    client.post("/auth/login", data={
        "email": "charity@example.com",
        "password": "correct-horse"
    })

    # Measure browsing response time
    start = time.perf_counter()
    response = client.get("/listings/browse")
    duration = time.perf_counter() - start

    print(f"\nCharity response time: {duration:.4f} seconds")

    assert response.status_code == 200

    # Verify all 100 listings appear
    for i in range(100):
        assert f"Test Food {i:03d}".encode() in response.data

    # Performance requirement
    assert duration < 3