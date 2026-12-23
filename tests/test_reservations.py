"""FB-06 / FB-13 acceptance checks (FR-04: reserve, cancel, conflict protection)."""
import sqlite3
import threading

import pytest
from flask import Flask
from flask.testing import FlaskClient
from werkzeug.security import generate_password_hash

from foodbridge.db import get_db

PASSWORD = "correct-horse"
FUTURE, PAST = "2099-01-01T18:00", "2000-01-01T18:00"


@pytest.fixture
def ids(app: Flask) -> dict[str, int]:
    """A donor, two approved charities, one pending charity."""
    out = {}
    with app.app_context():
        db = get_db()
        for name, role, status in [("donor", "donor", "approved"), ("c1", "charity", "approved"),
                                   ("c2", "charity", "approved"), ("pending", "charity", "pending")]:
            out[name] = db.execute(
                "INSERT INTO users (email, password_hash, org_name, role, status) VALUES (?, ?, ?, ?, ?)",
                (f"{name}@x.com", generate_password_hash(PASSWORD), name, role, status)).lastrowid
        db.commit()
    return out


def add_listing(app: Flask, donor_id: int, deadline: str = FUTURE) -> int:
    with app.app_context():
        db = get_db()
        lid = db.execute(
            "INSERT INTO listings (donor_id, title, quantity, unit, pickup_location, pickup_deadline)"
            " VALUES (?, 'Bread', 5, 'kg', 'Main St', ?)", (donor_id, deadline)).lastrowid
        db.commit()
        return lid


def login(client: FlaskClient, name: str) -> None:
    client.post("/auth/login", data={"email": f"{name}@x.com", "password": PASSWORD})


def state(app: Flask, lid: int) -> tuple[str, int]:
    with app.app_context():
        db = get_db()
        status = db.execute("SELECT status FROM listings WHERE id=?", (lid,)).fetchone()[0]
        active = db.execute("SELECT COUNT(*) FROM reservations WHERE listing_id=? AND status='active'",
                            (lid,)).fetchone()[0]
        return status, active


def test_charity_reserves_available_listing(app, client, ids) -> None:
    lid = add_listing(app, ids["donor"])
    login(client, "c1")
    assert client.post(f"/reservations/listing/{lid}").status_code == 302
    assert state(app, lid) == ("reserved", 1)
    assert b"Bread" in client.get("/reservations/").data


def test_cannot_reserve_already_reserved(app, client, ids) -> None:
    lid = add_listing(app, ids["donor"])
    login(client, "c1"); client.post(f"/reservations/listing/{lid}")
    client.post("/auth/logout"); login(client, "c2")
    resp = client.post(f"/reservations/listing/{lid}", follow_redirects=True)
    assert b"no longer available" in resp.data
    assert state(app, lid) == ("reserved", 1)


def test_cannot_reserve_expired_listing(app, client, ids) -> None:
    lid = add_listing(app, ids["donor"], PAST)
    login(client, "c1")
    client.post(f"/reservations/listing/{lid}")
    assert state(app, lid) == ("available", 0)


@pytest.mark.parametrize("who", ["donor", "pending"])
def test_only_approved_charities_can_reserve(app, client, ids, who) -> None:
    lid = add_listing(app, ids["donor"])
    login(client, who)
    assert client.post(f"/reservations/listing/{lid}").status_code == 403


def test_cancel_returns_listing_to_available(app, client, ids) -> None:
    lid = add_listing(app, ids["donor"])
    login(client, "c1"); client.post(f"/reservations/listing/{lid}")
    with app.app_context():
        rid = get_db().execute("SELECT id FROM reservations").fetchone()[0]
    assert client.post(f"/reservations/{rid}/cancel").status_code == 302
    assert state(app, lid) == ("available", 0)
    client.post("/auth/logout"); login(client, "c2")
    client.post(f"/reservations/listing/{lid}")
    assert state(app, lid) == ("reserved", 1)


def test_cancel_after_deadline_leaves_listing_expired(app, client, ids) -> None:
    lid = add_listing(app, ids["donor"])
    login(client, "c1"); client.post(f"/reservations/listing/{lid}")
    with app.app_context():
        db = get_db()
        db.execute("UPDATE listings SET pickup_deadline=? WHERE id=?", (PAST, lid)); db.commit()
        rid = db.execute("SELECT id FROM reservations").fetchone()[0]
    resp = client.post(f"/reservations/{rid}/cancel", follow_redirects=True)
    assert b"expired" in resp.data
    client.post("/auth/logout"); login(client, "c2")
    client.post(f"/reservations/listing/{lid}")
    assert state(app, lid)[1] == 0  # nobody can reserve it again


def test_cannot_cancel_someone_elses_reservation(app, client, ids) -> None:
    lid = add_listing(app, ids["donor"])
    login(client, "c1"); client.post(f"/reservations/listing/{lid}")
    with app.app_context():
        rid = get_db().execute("SELECT id FROM reservations").fetchone()[0]
    client.post("/auth/logout"); login(client, "c2")
    assert client.post(f"/reservations/{rid}/cancel").status_code == 404
    assert state(app, lid) == ("reserved", 1)


def test_simultaneous_reservations_leave_exactly_one(app, ids) -> None:
    """FB-13: many charities click Reserve at the same moment."""
    lid = add_listing(app, ids["donor"])
    clients = []
    for name in ["c1", "c2"] * 4:
        c = app.test_client(); login(c, name); clients.append(c)
    barrier = threading.Barrier(len(clients))

    def go(c: FlaskClient) -> None:
        barrier.wait()
        c.post(f"/reservations/listing/{lid}")

    threads = [threading.Thread(target=go, args=(c,)) for c in clients]
    for t in threads: t.start()
    for t in threads: t.join()
    assert state(app, lid) == ("reserved", 1)


def test_database_blocks_second_active_reservation(app, ids) -> None:
    """FB-13 safety net: even code that skips the checks cannot double-book."""
    lid = add_listing(app, ids["donor"])
    with app.app_context():
        db = get_db()
        db.execute("INSERT INTO reservations (listing_id, charity_id) VALUES (?, ?)", (lid, ids["c1"]))
        with pytest.raises(sqlite3.IntegrityError):
            db.execute("INSERT INTO reservations (listing_id, charity_id) VALUES (?, ?)", (lid, ids["c2"]))
            
            # FB-07: Two-party collection confirmation

def test_two_party_collection(app, client, ids):
    lid = add_listing(app, ids["donor"])

    # Charity reserves the food
    login(client, "c1")
    client.post(f"/reservations/listing/{lid}")

    with app.app_context():
        db = get_db()
        rid = db.execute(
            "SELECT id FROM reservations WHERE listing_id = ?",
            (lid,)
        ).fetchone()["id"]

    # Charity records pickup
    response = client.post(f"/reservations/{rid}/collect")
    assert response.status_code == 302

    # Food must remain reserved until donor confirms
    assert state(app, lid) == ("reserved", 1)

    # Donor logs in
    client.post("/auth/logout")
    login(client, "donor")

    # Donor confirms collection
    response = client.post(f"/reservations/{rid}/confirm")
    assert response.status_code == 302

    # Food must now be collected
    assert state(app, lid) == ("collected", 0)
    
def test_donor_cannot_confirm_before_pickup(app, client, ids):
    lid = add_listing(app, ids["donor"])

    login(client, "c1")
    client.post(f"/reservations/listing/{lid}")

    with app.app_context():
        db = get_db()
        rid = db.execute(
            "SELECT id FROM reservations WHERE listing_id = ?",
            (lid,)
        ).fetchone()["id"]

    client.post("/auth/logout")
    login(client, "donor")

    # Donor tries to confirm before charity records pickup
    response = client.post(f"/reservations/{rid}/confirm")

    assert response.status_code == 404
    assert state(app, lid) == ("reserved", 1)
    
def test_cannot_cancel_after_pickup(app, client, ids):
    lid = add_listing(app, ids["donor"])

    login(client, "c1")
    client.post(f"/reservations/listing/{lid}")

    with app.app_context():
        db = get_db()
        rid = db.execute(
            "SELECT id FROM reservations WHERE listing_id = ?",
            (lid,)
        ).fetchone()["id"]

    # Charity records pickup
    client.post(f"/reservations/{rid}/collect")

    # Charity attempts cancellation
    response = client.post(f"/reservations/{rid}/cancel")

    assert response.status_code == 404
    assert state(app, lid) == ("reserved", 1)
    
def test_other_charity_cannot_collect(app, client, ids):
    lid = add_listing(app, ids["donor"])

    login(client, "c1")
    client.post(f"/reservations/listing/{lid}")

    with app.app_context():
        db = get_db()
        rid = db.execute(
            "SELECT id FROM reservations WHERE listing_id = ?",
            (lid,)
        ).fetchone()["id"]

    client.post("/auth/logout")
    login(client, "c2")

    # Another charity attempts to record pickup
    response = client.post(f"/reservations/{rid}/collect")

    assert response.status_code == 404

    with app.app_context():
        db = get_db()
        count = db.execute(
            "SELECT COUNT(*) FROM collections WHERE reservation_id = ?",
            (rid,)
        ).fetchone()[0]

    assert count == 0
    
def test_duplicate_collection_prevented(app, client, ids):
    lid = add_listing(app, ids["donor"])

    login(client, "c1")
    client.post(f"/reservations/listing/{lid}")

    with app.app_context():
        db = get_db()
        rid = db.execute(
            "SELECT id FROM reservations WHERE listing_id = ?",
            (lid,)
        ).fetchone()["id"]

    # First pickup confirmation
    client.post(f"/reservations/{rid}/collect")

    # Second pickup confirmation
    response = client.post(
        f"/reservations/{rid}/collect",
        follow_redirects=True
    )

    assert b"Collection already recorded." in response.data

    with app.app_context():
        db = get_db()
        count = db.execute(
            "SELECT COUNT(*) FROM collections WHERE reservation_id = ?",
            (rid,)
        ).fetchone()[0]

    assert count == 1
    
def test_duplicate_donor_confirmation(app, client, ids):
    lid = add_listing(app, ids["donor"])

    login(client, "c1")
    client.post(f"/reservations/listing/{lid}")

    with app.app_context():
        db = get_db()
        rid = db.execute(
            "SELECT id FROM reservations WHERE listing_id = ?",
            (lid,)
        ).fetchone()["id"]

    client.post(f"/reservations/{rid}/collect")

    client.post("/auth/logout")
    login(client, "donor")

    # First confirmation succeeds
    response = client.post(f"/reservations/{rid}/confirm")
    assert response.status_code == 302

    # Second confirmation is rejected
    response = client.post(f"/reservations/{rid}/confirm")
    assert response.status_code == 404

    assert state(app, lid) == ("collected", 0)
