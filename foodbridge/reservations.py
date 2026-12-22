"""FB-06: charities reserve and cancel listings (FR-04).
FB-13: reservation conflict protection (FR-04)."""
import logging
import sqlite3
from datetime import datetime
from typing import Any

from flask import Blueprint, abort, flash, g, redirect, render_template, url_for

from .auth import role_required
from .db import get_db

bp = Blueprint("reservations", __name__, url_prefix="/reservations")
log = logging.getLogger(__name__)


def now_iso() -> str:
    """Current local time in the same format as listings.pickup_deadline."""
    return datetime.now().strftime("%Y-%m-%dT%H:%M")


@bp.route("/")
@role_required("charity")
def mine() -> str:
    """The charity's own reservations, active ones first."""
    rows = get_db().execute(
        "SELECT r.id, r.status, r.created_at, l.title, l.quantity, l.unit,"
        " l.pickup_location, l.pickup_deadline, u.org_name AS donor,"
        " c.charity_recorded_at, c.donor_confirmed_at"
        " FROM reservations r JOIN listings l ON l.id = r.listing_id"
        " JOIN users u ON u.id = l.donor_id"
        " LEFT JOIN collections c ON c.reservation_id = r.id"
        " WHERE r.charity_id = ?"
        " ORDER BY r.status = 'active' DESC, r.created_at DESC",
        (g.user["id"],),
    ).fetchall()
    return render_template("reservations/mine.html", reservations=rows)


@bp.route("/listing/<int:listing_id>", methods=("POST",))
@role_required("charity")
def reserve(listing_id: int) -> Any:
    db = get_db()
    try:
        # LEARN (FB-13): BEGIN IMMEDIATE locks the database for writing, so a
        # second charity clicking at the same moment waits instead of reading
        # stale data. The UPDATE only succeeds while the listing is still
        # available and not expired, and the unique index on active
        # reservations is a second safety net: two simultaneous attempts can
        # never both end with an active reservation.
        db.execute("BEGIN IMMEDIATE")
        cur = db.execute(
            "UPDATE listings SET status = 'reserved', updated_at = CURRENT_TIMESTAMP"
            " WHERE id = ? AND status = 'available' AND pickup_deadline >= ?",
            (listing_id, now_iso()),
        )
        if cur.rowcount == 0:
            db.rollback()
            flash("Sorry, this listing is no longer available.")
            return redirect(url_for("reservations.mine"))
        db.execute("INSERT INTO reservations (listing_id, charity_id) VALUES (?, ?)",
                   (listing_id, g.user["id"]))
        db.commit()
    except sqlite3.IntegrityError:
        db.rollback()
        flash("Sorry, another charity reserved this listing first.")
        return redirect(url_for("reservations.mine"))
    log.info("Charity %s reserved listing %s", g.user["id"], listing_id)
    flash("Reserved. Please collect it before the pickup deadline.")
    return redirect(url_for("reservations.mine"))


@bp.route("/<int:reservation_id>/cancel", methods=("POST",))
@role_required("charity")
def cancel(reservation_id: int) -> Any:
    db = get_db()
    db.execute("BEGIN IMMEDIATE")
    # LEARN: "charity_id = ?" means a charity can only cancel its own
    # reservation, even if someone changes the id in the URL.
    res = db.execute(
        "SELECT r.id, r.listing_id, l.pickup_deadline FROM reservations r"
        " JOIN listings l ON l.id = r.listing_id"
        " WHERE r.id = ? AND r.charity_id = ? AND r.status = 'active'"
        " AND NOT EXISTS (SELECT 1 FROM collections WHERE reservation_id = r.id)",
        (reservation_id, g.user["id"]),
    ).fetchone()
    if res is None:
        db.rollback()
        abort(404)
    db.execute("UPDATE reservations SET status = 'cancelled', cancelled_at = CURRENT_TIMESTAMP"
               " WHERE id = ?", (reservation_id,))
    # FR-04: the listing goes back to 'available' only if its deadline has
    # not passed. Otherwise it stays out of the browse page as expired.
    db.execute("UPDATE listings SET status = 'available', updated_at = CURRENT_TIMESTAMP"
               " WHERE id = ? AND status = 'reserved'", (res["listing_id"],))
    db.commit()
    expired = res["pickup_deadline"] < now_iso()
    log.info("Charity %s cancelled reservation %s", g.user["id"], reservation_id)
    flash("Reservation cancelled." + (" The listing has expired, so it won't be offered again."
                                      if expired else " The listing is available to others again."))
    return redirect(url_for("reservations.mine"))

@bp.route("/<int:reservation_id>/collect", methods=("POST",))
@role_required("charity")
def collect(reservation_id: int) -> Any:
    db = get_db()
    db.execute("BEGIN IMMEDIATE")

    res = db.execute(
        "SELECT r.id FROM reservations r"
        " JOIN listings l ON l.id = r.listing_id"
        " WHERE r.id = ? AND r.charity_id = ?"
        " AND r.status = 'active'"
        " AND l.status = 'reserved'",
        (reservation_id, g.user["id"]),
    ).fetchone()

    if res is None:
        db.rollback()
        abort(404)

    existing = db.execute(
        "SELECT id FROM collections WHERE reservation_id = ?",
        (reservation_id,),
    ).fetchone()

    if existing:
        db.rollback()
        flash("Collection already recorded.")
        return redirect(url_for("reservations.mine"))

    db.execute(
        "INSERT INTO collections (reservation_id) VALUES (?)",
        (reservation_id,),
    )
    db.commit()

    flash("Collection recorded. Waiting for donor confirmation.")
    return redirect(url_for("reservations.mine"))

@bp.route("/<int:reservation_id>/confirm", methods=("POST",))
@role_required("donor")
def confirm(reservation_id: int) -> Any:
    db = get_db()

    with db:
        db.execute("BEGIN IMMEDIATE")

        res = db.execute(
            "SELECT r.id, r.listing_id FROM reservations r"
            " JOIN listings l ON l.id = r.listing_id"
            " JOIN collections c ON c.reservation_id = r.id"
            " WHERE r.id = ? AND l.donor_id = ?"
            " AND r.status = 'active'"
            " AND l.status = 'reserved'"
            " AND c.donor_confirmed_at IS NULL",
            (reservation_id, g.user["id"]),
        ).fetchone()

        if res is None:
            abort(404)

        db.execute(
            "UPDATE collections"
            " SET donor_confirmed_at = CURRENT_TIMESTAMP"
            " WHERE reservation_id = ?",
            (reservation_id,),
        )

        db.execute(
            "UPDATE reservations SET status = 'completed'"
            " WHERE id = ?",
            (reservation_id,),
        )

        db.execute(
            "UPDATE listings SET status = 'collected',"
            " updated_at = CURRENT_TIMESTAMP WHERE id = ?",
            (res["listing_id"],),
        )

    flash("Collection confirmed successfully.")
    return redirect(url_for("index"))

@bp.route("/pending")
@role_required("donor")
def pending() -> str:
    rows = get_db().execute(
        "SELECT r.id, l.title, l.quantity, l.unit,"
        " u.org_name AS charity, c.charity_recorded_at"
        " FROM reservations r"
        " JOIN listings l ON l.id = r.listing_id"
        " JOIN collections c ON c.reservation_id = r.id"
        " JOIN users u ON u.id = r.charity_id"
        " WHERE l.donor_id = ?"
        " AND r.status = 'active'"
        " AND l.status = 'reserved'"
        " AND c.donor_confirmed_at IS NULL"
        " ORDER BY c.charity_recorded_at DESC",
        (g.user["id"],),
    ).fetchall()

    return render_template(
        "reservations/pending.html",
        reservations=rows
    )
