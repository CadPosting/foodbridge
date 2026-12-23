"""FB-04 and FB-05 tests: listings, browse and expiry (FR-02, FR-03)."""
from datetime import datetime, timedelta

from werkzeug.security import generate_password_hash

from foodbridge.db import get_db

PASSWORD = "correct-horse"
FUTURE = (datetime.now() + timedelta(days=365)).strftime("%Y-%m-%dT%H:%M")
PAST = "2020-01-01T18:00"

VALID = {
    "title": "Fresh bread",
    "description": "Day-old loaves",
    "quantity": "5",
    "unit": "kg",
    "allergens": "gluten",
    "storage_notes": "Keep dry",
    "pickup_location": "1 Main Street",
    "pickup_deadline": FUTURE,
}


# ---------- helpers ----------

def make_user(app, email, role="donor", status="approved"):
    with app.app_context():
        db = get_db()
        cur = db.execute(
            """INSERT INTO users (email, password_hash, org_name, role, status)
               VALUES (?, ?, 'Test Org', ?, ?)""",
            (email, generate_password_hash(PASSWORD), role, status),
        )
        db.commit()
        return cur.lastrowid


def login(client, email):
    return client.post("/auth/login", data={"email": email, "password": PASSWORD})


def make_listing(app, donor_id, status="available", title="Original title",
                 deadline=FUTURE):
    with app.app_context():
        db = get_db()
        cur = db.execute(
            """INSERT INTO listings
               (donor_id, title, quantity, unit, pickup_location,
                pickup_deadline, status)
               VALUES (?, ?, 3, 'kg', '1 Main Street', ?, ?)""",
            (donor_id, title, deadline, status),
        )
        db.commit()
        return cur.lastrowid


def get_listing(app, listing_id):
    with app.app_context():
        return get_db().execute(
            "SELECT * FROM listings WHERE id = ?", (listing_id,)
        ).fetchone()


def count_listings(app):
    with app.app_context():
        return get_db().execute("SELECT COUNT(*) FROM listings").fetchone()[0]


# ---------- create ----------

def test_donor_can_create_listing(app, client):
    make_user(app, "d1@example.com")
    login(client, "d1@example.com")
    resp = client.post("/listings/new", data=VALID)
    assert resp.status_code == 302
    assert count_listings(app) == 1
    row = get_listing(app, 1)
    assert row["title"] == "Fresh bread"
    assert row["allergens"] == "gluten"
    assert row["status"] == "available"


def test_missing_allergens_is_rejected(app, client):
    make_user(app, "d1@example.com")
    login(client, "d1@example.com")
    resp = client.post("/listings/new", data={**VALID, "allergens": ""})
    assert resp.status_code == 400
    assert count_listings(app) == 0


def test_bad_quantity_and_unit_are_rejected(app, client):
    make_user(app, "d1@example.com")
    login(client, "d1@example.com")
    assert client.post("/listings/new", data={**VALID, "quantity": "0"}).status_code == 400
    assert client.post("/listings/new", data={**VALID, "quantity": "abc"}).status_code == 400
    assert client.post("/listings/new", data={**VALID, "unit": "boxes"}).status_code == 400
    assert count_listings(app) == 0


def test_nan_quantity_is_rejected(app, client):
    make_user(app, "d1@example.com")
    login(client, "d1@example.com")
    resp = client.post("/listings/new", data={**VALID, "quantity": "nan"})
    assert resp.status_code == 400
    assert count_listings(app) == 0


def test_past_deadline_is_rejected(app, client):
    make_user(app, "d1@example.com")
    login(client, "d1@example.com")
    resp = client.post("/listings/new", data={**VALID, "pickup_deadline": PAST})
    assert resp.status_code == 400
    assert count_listings(app) == 0


def test_invalid_deadline_is_rejected(app, client):
    make_user(app, "d1@example.com")
    login(client, "d1@example.com")
    resp = client.post("/listings/new", data={**VALID, "pickup_deadline": "soon"})
    assert resp.status_code == 400
    assert count_listings(app) == 0


def test_charity_cannot_create_listing(app, client):
    make_user(app, "c1@example.com", role="charity")
    login(client, "c1@example.com")
    assert client.post("/listings/new", data=VALID).status_code == 403
    assert count_listings(app) == 0


def test_pending_donor_cannot_create_listing(app, client):
    make_user(app, "d1@example.com", status="pending")
    login(client, "d1@example.com")
    assert client.post("/listings/new", data=VALID).status_code == 403
    assert count_listings(app) == 0


def test_anonymous_is_sent_to_login(client):
    resp = client.post("/listings/new", data=VALID)
    assert resp.status_code == 302
    assert "/auth/login" in resp.headers["Location"]


# ---------- edit ----------

def test_donor_can_edit_own_listing(app, client):
    donor = make_user(app, "d1@example.com")
    lid = make_listing(app, donor)
    login(client, "d1@example.com")
    resp = client.post(f"/listings/{lid}/edit", data={**VALID, "title": "New title"})
    assert resp.status_code == 302
    assert get_listing(app, lid)["title"] == "New title"


def test_other_donor_cannot_edit(app, client):
    owner = make_user(app, "d1@example.com")
    make_user(app, "d2@example.com")
    lid = make_listing(app, owner)
    login(client, "d2@example.com")
    resp = client.post(f"/listings/{lid}/edit", data={**VALID, "title": "Hacked"})
    assert resp.status_code == 403
    assert get_listing(app, lid)["title"] == "Original title"


def test_admin_can_edit_any_listing(app, client):
    owner = make_user(app, "d1@example.com")
    make_user(app, "admin@example.com", role="admin")
    lid = make_listing(app, owner)
    login(client, "admin@example.com")
    resp = client.post(f"/listings/{lid}/edit", data={**VALID, "title": "By admin"})
    assert resp.status_code == 302
    assert get_listing(app, lid)["title"] == "By admin"


def test_reserved_listing_cannot_be_edited(app, client):
    donor = make_user(app, "d1@example.com")
    lid = make_listing(app, donor, status="reserved")
    login(client, "d1@example.com")
    client.post(f"/listings/{lid}/edit", data={**VALID, "title": "Too late"})
    row = get_listing(app, lid)
    assert row["title"] == "Original title"
    assert row["status"] == "reserved"


def test_withdrawn_listing_cannot_be_edited(app, client):
    donor = make_user(app, "d1@example.com")
    lid = make_listing(app, donor, status="withdrawn")
    login(client, "d1@example.com")
    client.post(f"/listings/{lid}/edit", data={**VALID, "title": "Back again"})
    assert get_listing(app, lid)["title"] == "Original title"


def test_edit_with_past_deadline_is_rejected(app, client):
    donor = make_user(app, "d1@example.com")
    lid = make_listing(app, donor)
    login(client, "d1@example.com")
    resp = client.post(f"/listings/{lid}/edit", data={**VALID, "pickup_deadline": PAST})
    assert resp.status_code == 400
    assert get_listing(app, lid)["pickup_deadline"] == FUTURE


# ---------- withdraw ----------

def test_donor_can_withdraw_own_listing(app, client):
    donor = make_user(app, "d1@example.com")
    lid = make_listing(app, donor)
    login(client, "d1@example.com")
    assert client.post(f"/listings/{lid}/withdraw").status_code == 302
    assert get_listing(app, lid)["status"] == "withdrawn"


def test_admin_can_withdraw_any_listing(app, client):
    owner = make_user(app, "d1@example.com")
    make_user(app, "admin@example.com", role="admin")
    lid = make_listing(app, owner)
    login(client, "admin@example.com")
    assert client.post(f"/listings/{lid}/withdraw").status_code == 302
    assert get_listing(app, lid)["status"] == "withdrawn"


def test_other_donor_cannot_withdraw(app, client):
    owner = make_user(app, "d1@example.com")
    make_user(app, "d2@example.com")
    lid = make_listing(app, owner)
    login(client, "d2@example.com")
    assert client.post(f"/listings/{lid}/withdraw").status_code == 403
    assert get_listing(app, lid)["status"] == "available"


def test_reserved_listing_cannot_be_withdrawn(app, client):
    donor = make_user(app, "d1@example.com")
    lid = make_listing(app, donor, status="reserved")
    login(client, "d1@example.com")
    client.post(f"/listings/{lid}/withdraw")
    assert get_listing(app, lid)["status"] == "reserved"


def test_withdraw_reserved_listing_says_so(app, client):
    donor = make_user(app, "d1@example.com")
    lid = make_listing(app, donor, status="reserved")
    login(client, "d1@example.com")
    resp = client.post(f"/listings/{lid}/withdraw", follow_redirects=True)
    assert b"can no longer be withdrawn" in resp.data
    assert get_listing(app, lid)["status"] == "reserved"


def test_withdraw_needs_post(app, client):
    donor = make_user(app, "d1@example.com")
    lid = make_listing(app, donor)
    login(client, "d1@example.com")
    assert client.get(f"/listings/{lid}/withdraw").status_code == 405
    assert get_listing(app, lid)["status"] == "available"


# ---------- my listings ----------

def test_my_listings_shows_only_own(app, client):
    d1 = make_user(app, "d1@example.com")
    d2 = make_user(app, "d2@example.com")
    make_listing(app, d1, title="Mine")
    make_listing(app, d2, title="Somebody else")
    login(client, "d1@example.com")
    page = client.get("/listings/").data
    assert b"Mine" in page
    assert b"Somebody else" not in page


def test_my_listings_marks_expired(app, client):
    donor = make_user(app, "d1@example.com")
    make_listing(app, donor, title="Old bread", deadline=PAST)
    login(client, "d1@example.com")
    assert b"Expired" in client.get("/listings/").data


# ---------- FB-05: browse and details ----------

def test_charity_sees_available_listing(app, client):
    donor = make_user(app, "d1@example.com")
    make_user(app, "c1@example.com", role="charity")
    make_listing(app, donor, title="Fresh soup")
    login(client, "c1@example.com")
    resp = client.get("/listings/browse")
    assert resp.status_code == 200
    assert b"Fresh soup" in resp.data
    assert b"Expired" not in resp.data


def test_browse_hides_reserved_and_withdrawn(app, client):
    donor = make_user(app, "d1@example.com")
    make_user(app, "c1@example.com", role="charity")
    make_listing(app, donor, status="reserved", title="Reserved item")
    make_listing(app, donor, status="withdrawn", title="Withdrawn item")
    login(client, "c1@example.com")
    page = client.get("/listings/browse").data
    assert b"Reserved item" not in page
    assert b"Withdrawn item" not in page


def test_browse_marks_expired(app, client):
    donor = make_user(app, "d1@example.com")
    make_user(app, "c1@example.com", role="charity")
    make_listing(app, donor, title="Old bread", deadline=PAST)
    login(client, "c1@example.com")
    page = client.get("/listings/browse").data
    assert b"Old bread" in page
    assert b"Expired" in page


def test_donor_cannot_browse(app, client):
    make_user(app, "d1@example.com")
    login(client, "d1@example.com")
    assert client.get("/listings/browse").status_code == 403


def test_pending_charity_cannot_browse(app, client):
    make_user(app, "c1@example.com", role="charity", status="pending")
    login(client, "c1@example.com")
    assert client.get("/listings/browse").status_code == 403


def test_detail_page_for_available_listing(app, client):
    donor = make_user(app, "d1@example.com")
    make_user(app, "c1@example.com", role="charity")
    lid = make_listing(app, donor, title="Fresh soup")
    login(client, "c1@example.com")
    resp = client.get(f"/listings/{lid}")
    assert resp.status_code == 200
    assert b"Fresh soup" in resp.data


def test_detail_page_marks_expired(app, client):
    donor = make_user(app, "d1@example.com")
    make_user(app, "c1@example.com", role="charity")
    lid = make_listing(app, donor, title="Old bread", deadline=PAST)
    login(client, "c1@example.com")
    resp = client.get(f"/listings/{lid}")
    assert resp.status_code == 200
    assert b"Expired" in resp.data


def test_detail_page_404_for_reserved_listing(app, client):
    donor = make_user(app, "d1@example.com")
    make_user(app, "c1@example.com", role="charity")
    lid = make_listing(app, donor, status="reserved")
    login(client, "c1@example.com")
    assert client.get(f"/listings/{lid}").status_code == 404

    # ---------- home page links ----------

def test_charity_home_page_links_to_browse(app, client):
    make_user(app, "c1@example.com", role="charity")
    login(client, "c1@example.com")
    page = client.get("/").data
    assert b"Available food" in page
    assert b"My listings" not in page


def test_donor_home_page_links_to_listings(app, client):
    make_user(app, "d1@example.com")
    login(client, "d1@example.com")
    page = client.get("/").data
    assert b"My listings" in page
    assert b"New listing" in page
    assert b"Available food" not in page