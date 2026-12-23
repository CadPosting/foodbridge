from .test_reservations import add_listing, ids, login
from foodbridge.db import get_db


def test_role_links_and_assets(client):
    home = client.get("/")
    assert b"role=donor" in home.data and b"role=charity" in home.data
    for name in ("site.css", "site.js", "share.png", "vendor/dm-sans.woff2"):
        assert client.get("/static/" + name).status_code == 200


def test_pending_account_dashboard(client, ids):
    login(client, "pending")
    page = client.get("/")
    assert b"waiting for admin approval" in page.data
    assert b"/listings/browse" not in page.data


def test_reserved_detail_is_private(app, client, ids):
    lid = add_listing(app, ids["donor"])
    login(client, "c1")
    client.post(f"/reservations/listing/{lid}")
    assert b"Bread" in client.get("/reservations/").data
    assert b"Bread" not in client.get("/listings/browse").data
    client.post("/auth/logout")
    login(client, "c2")
    assert client.get(f"/listings/{lid}").status_code == 404
    assert b"Bread" not in client.get("/reservations/").data


def test_unrelated_donor_cannot_confirm_or_view(app, client, ids):
    lid = add_listing(app, ids["donor"])
    login(client, "c1")
    client.post(f"/reservations/listing/{lid}")
    with app.app_context():
        db = get_db()
        rid = db.execute("SELECT id FROM reservations WHERE listing_id=?", (lid,)).fetchone()[0]
        db.execute("""INSERT INTO users (email, org_name, password_hash, role, status)
                      SELECT 'other@x.com', 'Other', password_hash, role, status
                      FROM users WHERE id=?""", (ids["donor"],))
        db.commit()
    client.post(f"/reservations/{rid}/collect")
    client.post("/auth/logout")
    login(client, "other")
    assert b"Bread" not in client.get("/reservations/pending").data
    assert client.post(f"/reservations/{rid}/confirm").status_code == 404
    with app.app_context():
        row = get_db().execute("SELECT * FROM collections WHERE reservation_id=?", (rid,)).fetchone()
        assert row["charity_recorded_at"] and row["donor_confirmed_at"] is None
