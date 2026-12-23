"""FB-06 / FB-05 integration: Reserve button on the listing details page."""
import pytest
from .test_reservations import PAST, add_listing, ids, login, state  # noqa: F401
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


def test_reserve_from_details_page_then_listing_is_gone(app, client, ids):
    lid = add_listing(app, ids["donor"])
    login(client, "c1")
    response = client.post(f"/reservations/listing/{lid}", follow_redirects=True)
    assert response.request.path == "/reservations/"
    assert b"Record pickup" in response.data
    assert state(app, lid) == ("reserved", 1)
    assert page(client, lid).status_code == 404


@pytest.mark.parametrize("minute,allowed", [("11:59", True), ("12:00", False), ("12:01", False)])
def test_reserve_deadline_matches_page_and_server(app, client, ids, monkeypatch, minute, allowed):
    now = f"2030-01-01T{minute}"
    monkeypatch.setattr("foodbridge.listings.now_str", lambda: now)
    monkeypatch.setattr("foodbridge.reservations.now_iso", lambda: now)
    lid = add_listing(app, ids["donor"], "2030-01-01T12:00")
    login(client, "c1")
    resp = page(client, lid)
    assert resp.status_code == 200
    assert (b">Reserve</button>" in resp.data) == allowed
    assert (b"Expired" in resp.data) == (not allowed)
    client.post(f"/reservations/listing/{lid}")
    assert state(app, lid) == (("reserved", 1) if allowed else ("available", 0))


def test_no_button_when_expired(app, client, ids):
    lid = add_listing(app, ids["donor"], PAST)
    login(client, "c1")
    resp = page(client, lid)
    assert b">Reserve</button>" not in resp.data and b"Expired" in resp.data


def test_no_button_for_pending_charity(app, client, ids):
    lid = add_listing(app, ids["donor"])
    login(client, "pending")
    resp = page(client, lid)
    assert resp.status_code == 403
    assert b">Reserve</button>" not in resp.data and b"waiting for admin approval" in resp.data


def test_no_button_for_donor(app, client, ids):
    lid = add_listing(app, ids["donor"])
    login(client, "donor")
    resp = page(client, lid)
    assert resp.status_code == 403
    assert b">Reserve</button>" not in resp.data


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
