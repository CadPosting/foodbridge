"""FB-06 / FB-05 integration: Reserve button on the listing details page."""
import pytest
from .test_reservations import FUTURE, PAST, add_listing, ids, login, state  # noqa: F401
from foodbridge.db import get_db


def page(client, lid):
    return client.get(f"/listings/{lid}")


def test_approved_charity_sees_reserve_button(app, client, ids):
    lid = add_listing(app, ids["donor"])
    login(client, "c1")
    resp = page(client, lid)
    assert resp.status_code == 200
    assert b"Bread" in resp.data and b">Reserve</button>" in resp.data
    assert f"/reservations/listing/{lid}".encode() in resp.data


def test_button_reserves_the_listing(app, client, ids):
    lid = add_listing(app, ids["donor"])
    login(client, "c1")
    client.post(f"/reservations/listing/{lid}")
    assert state(app, lid) == ("reserved", 1)
    resp = page(client, lid)
    assert b">Reserve</button>" not in resp.data and b"already reserved" in resp.data


def test_no_button_when_expired(app, client, ids):
    lid = add_listing(app, ids["donor"], PAST)
    login(client, "c1")
    resp = page(client, lid)
    assert b">Reserve</button>" not in resp.data and b"expired" in resp.data


def test_no_button_for_pending_charity(app, client, ids):
    lid = add_listing(app, ids["donor"])
    login(client, "pending")
    resp = page(client, lid)
    assert b">Reserve</button>" not in resp.data and b"waiting for admin approval" in resp.data


def test_no_button_for_donor(app, client, ids):
    lid = add_listing(app, ids["donor"])
    login(client, "donor")
    assert b">Reserve</button>" not in page(client, lid).data


def test_anonymous_redirected_and_missing_404(app, client, ids):
    lid = add_listing(app, ids["donor"])
    assert page(client, lid).status_code == 302
    login(client, "c1")
    assert page(client, 9999).status_code == 404


def test_withdrawn_hidden_from_charity(app, client, ids):
    lid = add_listing(app, ids["donor"])
    with app.app_context():
        db = get_db(); db.execute("UPDATE listings SET status='withdrawn' WHERE id=?", (lid,)); db.commit()
    login(client, "c1")
    assert page(client, lid).status_code == 404
