from tests.test_listings import make_user, login, make_listing
from foodbridge.db import get_db


def test_empty_totals(app, client):
    make_user(app, "admin@example.com", role="admin")
    login(client, "admin@example.com")

    response = client.get("/admin/totals")
    assert response.status_code == 200
    assert b"No confirmed collections yet." in response.data


def test_confirmed_collection_totals(app, client):
    donor = make_user(app, "donor@example.com")
    charity = make_user(app, "charity@example.com", role="charity")
    make_user(app, "admin@example.com", role="admin")

    first = make_listing(app, donor, status="collected")
    second = make_listing(app, donor, status="collected")
    third = make_listing(app, donor, status="collected")
    pending = make_listing(app, donor, status="reserved")

    with app.app_context():
        db = get_db()

        db.execute(
            "UPDATE listings SET unit = 'portions', quantity = 10 WHERE id = ?",
            (third,)
        )

        for lid in (first, second, third, pending):
            rid = db.execute(
                """INSERT INTO reservations
                   (listing_id, charity_id, status)
                   VALUES (?, ?, ?)""",
                (lid, charity, "active" if lid == pending else "completed")
            ).lastrowid

            db.execute(
                "INSERT INTO collections (reservation_id) VALUES (?)",
                (rid,)
            )

            if lid != pending:
                db.execute(
                    """UPDATE collections
                       SET donor_confirmed_at = charity_recorded_at
                       WHERE reservation_id = ?""",
                    (rid,)
                )

        db.commit()

    login(client, "admin@example.com")
    response = client.get("/admin/totals")

    assert response.status_code == 200
    assert b"Total confirmed listings: 3" in response.data
    assert b"<td>kg</td>" in response.data
    assert b"<td>6.0</td>" in response.data
    assert b"<td>portions</td>" in response.data
    assert b"<td>10.0</td>" in response.data


def test_donor_cannot_view_totals(app, client):
    make_user(app, "donor@example.com")
    login(client, "donor@example.com")

    response = client.get("/admin/totals")
    assert response.status_code == 403