"""FB-04: donors create, edit and withdraw listings (FR-02)."""
import math
from datetime import datetime
from flask import (Blueprint, abort, flash, g, redirect, render_template,
                   request, url_for)

from .auth import login_required, role_required
from .db import get_db

bp = Blueprint("listings", __name__, url_prefix="/listings")

UNITS = ("kg", "portions", "items", "litres")


@bp.app_template_filter("food_icon")
def food_icon(title):
    words = title.casefold().split()
    for name, keywords in {
        "bread": {"bread", "simit", "rolls", "börek", "tart"},
        "soup": {"soup", "stew", "çorba"},
        "fruit": {"fruit", "apples", "tomatoes"},
    }.items():
        if keywords.intersection(words):
            return name + ".svg"
    return "box.svg"


def now_str():
    # Same format the form sends and the database stores, so text comparison works.
    return datetime.now().strftime("%Y-%m-%dT%H:%M")


def read_form(f):
    """Return (values, error)."""
    title = f.get("title", "").strip()
    location = f.get("pickup_location", "").strip()
    deadline = f.get("pickup_deadline", "").strip()
    allergens = f.get("allergens", "").strip()
    unit = f.get("unit", "")
    try:
        quantity = float(f.get("quantity", ""))
    except ValueError:
        return None, "Quantity must be a number."
    if not (title and location and deadline and allergens):
        return None, "Please fill in all required fields."
    try:
        deadline = datetime.fromisoformat(deadline).strftime("%Y-%m-%dT%H:%M")
    except ValueError:
        return None, "Enter a valid pickup deadline."
    if deadline <= now_str():
        return None, "The pickup deadline must be in the future."
    if not math.isfinite(quantity) or quantity <= 0 or unit not in UNITS:
        return None, "Enter a quantity above 0 and choose a unit."
    values = (
        title,
        f.get("description", "").strip(),
        quantity,
        unit,
        location,
        deadline,
        allergens,
        f.get("storage_notes", "").strip(),
    )
    return values, None


def get_listing_or_404(listing_id):
    row = get_db().execute(
        """SELECT * FROM listings WHERE id = ?""", (listing_id,)
    ).fetchone()
    if row is None:
        abort(404)
    return row


def can_modify(listing):
    return g.user["role"] == "admin" or listing["donor_id"] == g.user["id"]


def back_to_list():
    if g.user["role"] == "donor":
        return redirect(url_for("listings.my_listings"))
    return redirect(url_for("index"))


@bp.route("/")
@role_required("donor")
def my_listings():
    rows = get_db().execute(
        """SELECT * FROM listings
           WHERE donor_id = ?
           ORDER BY created_at DESC""",
        (g.user["id"],),
    ).fetchall()
    return render_template("listings/mine.html", listings=rows, now=now_str())


@bp.route("/new", methods=("GET", "POST"))
@role_required("donor")
def create_listing():
    if request.method == "POST":
        values, error = read_form(request.form)
        if error is None:
            db = get_db()
            db.execute(
                """INSERT INTO listings
                   (donor_id, title, description, quantity, unit,
                    pickup_location, pickup_deadline, allergens, storage_notes)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (g.user["id"], *values),
            )
            db.commit()
            flash("Listing created.")
            return redirect(url_for("listings.my_listings"))
        flash(error)
        return render_template(
            "listings/listings.html", form=request.form, editing=False
        ), 400
    return render_template("listings/listings.html", form={}, editing=False)


@bp.route("/<int:listing_id>/edit", methods=("GET", "POST"))
@role_required("donor", "admin")
def edit_listing(listing_id):
    listing = get_listing_or_404(listing_id)
    if not can_modify(listing):
        abort(403)
    if listing["status"] != "available":
        flash("This listing can no longer be edited.")
        return back_to_list()

    if request.method == "POST":
        values, error = read_form(request.form)
        if error is None:
            db = get_db()
            cur = db.execute(
                """UPDATE listings
                   SET title = ?, description = ?, quantity = ?, unit = ?,
                       pickup_location = ?, pickup_deadline = ?,
                       allergens = ?, storage_notes = ?,
                       updated_at = CURRENT_TIMESTAMP
                   WHERE id = ? AND status = 'available'""",
                (*values, listing_id),
            )
            db.commit()
            if cur.rowcount:
                flash("Listing updated.")
            else:
                flash("The listing changed and was not saved.")
            return back_to_list()
        flash(error)
        return render_template(
            "listings/listings.html", form=request.form, editing=True
        ), 400
    return render_template(
        "listings/listings.html", form=dict(listing), editing=True
    )


@bp.route("/<int:listing_id>/withdraw", methods=("POST",))
@role_required("donor", "admin")
def withdraw_listing(listing_id):
    listing = get_listing_or_404(listing_id)
    if not can_modify(listing):
        abort(403)
    db = get_db()
    cur = db.execute(
        """UPDATE listings
           SET status = 'withdrawn', updated_at = CURRENT_TIMESTAMP
           WHERE id = ? AND status = 'available'""",
        (listing_id,),
    )
    db.commit()
    if cur.rowcount:
        flash("Listing withdrawn.")
    else:
        flash("This listing can no longer be withdrawn.")
    return back_to_list()

@bp.route("/browse")
@role_required("charity")
def browse():
    rows = get_db().execute(
        """SELECT l.*, u.org_name
           FROM listings l JOIN users u ON u.id = l.donor_id
           WHERE l.status = 'available'
           ORDER BY l.pickup_deadline <= ?, l.pickup_deadline ASC""", (now_str(),)
    ).fetchall()
    return render_template("listings/browse.html", listings=rows, now=now_str())


@bp.route("/<int:listing_id>")
@login_required
def listing_detail(listing_id):
    if g.user["role"] != "charity":
        abort(403)
    if g.user["status"] != "approved":
        return render_template("listings/detail.html", l=None), 403
    row = get_db().execute(
        """SELECT l.*, u.org_name
           FROM listings l JOIN users u ON u.id = l.donor_id
           WHERE l.id = ?""",
        (listing_id,),
    ).fetchone()
    if row is None:
        abort(404)
    if row["status"] != "available":
        # Only the charity with the active reservation can revisit this page.
        if row["status"] != "reserved" or not get_db().execute(
            """SELECT 1 FROM reservations
               WHERE listing_id=? AND charity_id=? AND status='active'""",
            (listing_id, g.user["id"]),
        ).fetchone():
            abort(404)
    return render_template("listings/detail.html", l=row, now=now_str())
