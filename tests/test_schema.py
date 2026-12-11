"""FB-11 acceptance checks: the schema enforces FR-01 to FR-06 integrity rules."""
import sqlite3

import pytest
from flask import Flask

from foodbridge.db import get_db


@pytest.fixture
def db(app: Flask):
    with app.app_context():
        conn = get_db()
        conn.execute("INSERT INTO users (email, password_hash, org_name, role, status)"
                     " VALUES ('d@x.com', 'h', 'Bakery', 'donor', 'approved')")
        conn.execute("INSERT INTO users (email, password_hash, org_name, role, status)"
                     " VALUES ('c@x.com', 'h', 'Shelter', 'charity', 'approved')")
        conn.execute("INSERT INTO users (email, password_hash, org_name, role, status)"
                     " VALUES ('c2@x.com', 'h', 'Kitchen', 'charity', 'approved')")
        yield conn


def add_listing(db, **kw) -> int:
    vals = {"donor_id": 1, "title": "Bread", "quantity": 5, "unit": "kg",
            "pickup_location": "Main St", "pickup_deadline": "2099-01-01T18:00"} | kw
    cur = db.execute(
        "INSERT INTO listings (donor_id, title, quantity, unit, pickup_location, pickup_deadline)"
        " VALUES (:donor_id, :title, :quantity, :unit, :pickup_location, :pickup_deadline)", vals)
    return cur.lastrowid


def test_all_tables_exist(db) -> None:
    names = {r[0] for r in db.execute("SELECT name FROM sqlite_master WHERE type='table'")}
    assert {"users", "listings", "reservations", "collections"} <= names


def test_new_listing_is_available(db) -> None:
    lid = add_listing(db)
    assert db.execute("SELECT status FROM listings WHERE id=?", (lid,)).fetchone()[0] == "available"


@pytest.mark.parametrize("bad", [{"quantity": 0}, {"unit": "boxes"}, {"title": "  "},
                                 {"pickup_location": ""}, {"donor_id": 999}])
def test_invalid_listing_rejected(db, bad) -> None:
    with pytest.raises(sqlite3.IntegrityError):
        add_listing(db, **bad)


def test_invalid_status_rejected(db) -> None:
    lid = add_listing(db)
    with pytest.raises(sqlite3.IntegrityError):
        db.execute("UPDATE listings SET status='expired' WHERE id=?", (lid,))


def test_only_one_active_reservation_per_listing(db) -> None:
    lid = add_listing(db)
    db.execute("INSERT INTO reservations (listing_id, charity_id) VALUES (?, 2)", (lid,))
    with pytest.raises(sqlite3.IntegrityError):
        db.execute("INSERT INTO reservations (listing_id, charity_id) VALUES (?, 3)", (lid,))


def test_can_reserve_again_after_cancel(db) -> None:
    lid = add_listing(db)
    db.execute("INSERT INTO reservations (listing_id, charity_id) VALUES (?, 2)", (lid,))
    db.execute("UPDATE reservations SET status='cancelled' WHERE listing_id=?", (lid,))
    db.execute("INSERT INTO reservations (listing_id, charity_id) VALUES (?, 3)", (lid,))


def test_one_collection_per_reservation_and_order_enforced(db) -> None:
    lid = add_listing(db)
    rid = db.execute("INSERT INTO reservations (listing_id, charity_id) VALUES (?, 2)", (lid,)).lastrowid
    db.execute("INSERT INTO collections (reservation_id, charity_recorded_at)"
               " VALUES (?, '2026-12-10 10:00:00')", (rid,))
    with pytest.raises(sqlite3.IntegrityError):
        db.execute("INSERT INTO collections (reservation_id) VALUES (?)", (rid,))
    with pytest.raises(sqlite3.IntegrityError):
        db.execute("UPDATE collections SET donor_confirmed_at='2026-12-09 10:00:00'"
                   " WHERE reservation_id=?", (rid,))


def test_totals_by_unit_count_only_confirmed(db) -> None:
    for unit, qty, confirm in [("kg", 5, True), ("kg", 3, True), ("portions", 20, True), ("kg", 100, False)]:
        lid = add_listing(db, unit=unit, quantity=qty)
        rid = db.execute("INSERT INTO reservations (listing_id, charity_id) VALUES (?, 2)", (lid,)).lastrowid
        db.execute("INSERT INTO collections (reservation_id, donor_confirmed_at) VALUES (?, ?)",
                   (rid, "9999-01-01" if confirm else None))
    totals = dict(db.execute(
        "SELECT l.unit, SUM(l.quantity) FROM collections c"
        " JOIN reservations r ON r.id = c.reservation_id JOIN listings l ON l.id = r.listing_id"
        " WHERE c.donor_confirmed_at IS NOT NULL GROUP BY l.unit").fetchall())
    assert totals == {"kg": 8, "portions": 20}
