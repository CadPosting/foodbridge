"""FB-06 / FB-05 integration: Reserve button on the listing details page."""
from .test_reservations import FUTURE, PAST, add_listing, ids, login, state  # noqa: F401


def page(client, lid):
    return client.get(f"/listings/{lid}")


def test_approved_charity_sees_reserve_button(app, client, ids):
    lid = add_listing(app, ids["donor"])
    login(client, "c1")
    resp = page(client, lid)
    assert resp.status_code == 200
    assert b">Reserve</button>" in resp.data
    assert f"/reservations/listing/{lid}".encode() in resp.data


def test_no_button_when_expired(app, client, ids):
    lid = add_listing(app, ids["donor"], PAST)
    login(client, "c1")
    resp = page(client, lid)
    assert b"Expired" in resp.data and b">Reserve</button>" not in resp.data


def test_reserve_from_details_page_then_listing_is_gone(app, client, ids):
    lid = add_listing(app, ids["donor"])
    login(client, "c1")
    client.post(f"/reservations/listing/{lid}")
    assert state(app, lid) == ("reserved", 1)
    assert page(client, lid).status_code == 404


def test_pending_charity_and_donor_cannot_open_page(app, client, ids):
    lid = add_listing(app, ids["donor"])
    login(client, "pending")
    assert page(client, lid).status_code == 403
    client.post("/auth/logout"); login(client, "donor")
    assert page(client, lid).status_code == 403


def test_anonymous_redirected(app, client, ids):
    lid = add_listing(app, ids["donor"])
    assert page(client, lid).status_code == 302
