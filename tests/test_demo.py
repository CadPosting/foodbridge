"""FB-15 demo data and FB-14 listing response checks."""
from collections import Counter
from datetime import datetime
from time import perf_counter

import pytest

from demo import DISTRICTS, seed_demo
from foodbridge import create_app
from foodbridge.db import get_db


@pytest.fixture
def demo_app(tmp_path):
    app = create_app({
        "TESTING": True,
        "TESTING_SKIP_CSRF": True,
        "DATABASE": str(tmp_path / "demo.db"),
    })
    with app.app_context():
        seed_demo()
    return app


def test_sample_data(demo_app):
    with demo_app.app_context():
        db = get_db()
        roles = db.execute("SELECT role FROM users WHERE status='approved'").fetchall()
        assert sorted(row["role"] for row in roles) == ["admin", "charity", "donor"]
        rows = db.execute("SELECT * FROM listings ORDER BY pickup_deadline").fetchall()
        assert len(rows) == len({r["title"] for r in rows}) == 100
        assert len({r["pickup_deadline"] for r in rows}) == 100
        assert datetime.fromisoformat(rows[0]["pickup_deadline"]) > datetime.now()
        assert all(r["status"] == "available" and r["quantity"] > 0 for r in rows)
        assert all(r["allergens"] and r["storage_notes"] for r in rows)
        assert {r["unit"] for r in rows} == {"kg", "items", "portions", "litres"}
        districts = Counter(r["pickup_location"].split(", ")[1] for r in rows)
        assert districts == {district: 10 for district in DISTRICTS}
        assert not db.execute("PRAGMA foreign_key_check").fetchall()


def test_seed_refuses_to_overwrite_data(demo_app):
    with demo_app.app_context():
        db = get_db()
        db.execute("UPDATE listings SET title='Keep this donation' WHERE id=1")
        db.commit()
        with pytest.raises(RuntimeError, match="empty database"):
            seed_demo()
        assert db.execute("SELECT title FROM listings WHERE id=1").fetchone()[0] == "Keep this donation"


@pytest.mark.parametrize("role, path", [
    ("donor", "/listings/"),
    ("charity", "/listings/browse"),
])
def test_demo_listing_response(demo_app, role, path):
    client = demo_app.test_client()
    login = client.post("/auth/login", data={
        "email": role + "@example.com", "password": "FoodDemo26!",
    })
    assert login.status_code == 302
    start = perf_counter()
    response = client.get(path)
    elapsed = perf_counter() - start
    print(f"{role} listing response in {elapsed:.4f} seconds")
    assert response.status_code == 200
    with demo_app.app_context():
        titles = get_db().execute("SELECT title FROM listings").fetchall()
    html = response.get_data(as_text=True)
    assert len(titles) == 100
    assert all(f'>{row["title"]}<' in html for row in titles)
    assert elapsed < 3
