from tests.test_listings import make_user, login, make_listing, get_listing


def test_admin_can_view_listings(app, client):
    donor = make_user(app, "donor@example.com")
    make_user(app, "admin@example.com", role="admin")
    make_listing(app, donor)

    login(client, "admin@example.com")

    response = client.get("/admin/listings")
    assert response.status_code == 200
    assert b"Original title" in response.data


def test_admin_can_remove_listing(app, client):
    donor = make_user(app, "donor@example.com")
    make_user(app, "admin@example.com", role="admin")
    lid = make_listing(app, donor)

    login(client, "admin@example.com")

    response = client.post(f"/admin/listings/{lid}/remove")
    assert response.status_code == 302
    assert get_listing(app, lid)["status"] == "removed"


def test_donor_cannot_view_admin_listings(app, client):
    make_user(app, "donor@example.com")
    login(client, "donor@example.com")

    response = client.get("/admin/listings")
    assert response.status_code == 403


def test_donor_cannot_remove_listing(app, client):
    donor = make_user(app, "donor@example.com")
    lid = make_listing(app, donor)

    login(client, "donor@example.com")

    response = client.post(f"/admin/listings/{lid}/remove")
    assert response.status_code == 403
    assert get_listing(app, lid)["status"] == "available"
    