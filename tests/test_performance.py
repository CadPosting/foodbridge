"""FB-14: Performance testing."""

import time
from foodbridge.db import get_db
from tests.conftest import register


def test_100_listings_performance(app, client):
    # Create a test donor
    register(client)

    with app.app_context():
        db = get_db()

        db.execute(
            "UPDATE users SET status = 'approved' WHERE email = ?",
            ("bakery@example.com",)
        )

        donor = db.execute(
            "SELECT id FROM users WHERE email = ?",
            ("bakery@example.com",)
        ).fetchone()

        # Generate 100 sample food listings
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

    # Log in as the donor
    client.post("/auth/login", data={
        "email": "bakery@example.com",
        "password": "correct-horse"
    })

    # Measure response time
    start = time.perf_counter()
    response = client.get("/listings/")
    duration = time.perf_counter() - start

    print(f"\nResponse time: {duration:.4f} seconds")

    # Verify successful loading
    assert response.status_code == 200

    # Verify all 100 listings appear
    for i in range(100):
        assert f"Test Food {i:03d}".encode() in response.data

    # Response must take less than 3 seconds
    assert duration < 3