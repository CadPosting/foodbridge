-- FB-11 (WBS 1.2.2): FoodBridge database schema, covering FR-01 to FR-06.
-- See docs/architecture.md for the status model and design decisions.
--
-- Design decision: one account = one organisation. The `users` table holds the
-- organisation name, role and approval status, so FB-03 (login) and FB-12
-- (admin approval) keep working unchanged.

PRAGMA foreign_keys = ON;

DROP TABLE IF EXISTS collections;
DROP TABLE IF EXISTS reservations;
DROP TABLE IF EXISTS listings;
DROP TABLE IF EXISTS users;

-- FR-01: organisations register, log in, and are approved by an admin.
CREATE TABLE users (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    email         TEXT    NOT NULL UNIQUE,
    password_hash TEXT    NOT NULL,
    org_name      TEXT    NOT NULL,
    role          TEXT    NOT NULL CHECK (role IN ('donor', 'charity', 'admin')),
    -- FB-12 (admin approval) flips this to 'approved' or 'rejected'
    status        TEXT    NOT NULL DEFAULT 'pending' CHECK (status IN ('pending', 'approved', 'rejected')),
    created_at    TEXT    NOT NULL DEFAULT CURRENT_TIMESTAMP
);

-- FR-02 (create/edit/withdraw), FR-03 (browse, expiry), FR-06 (moderation).
CREATE TABLE listings (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    donor_id        INTEGER NOT NULL REFERENCES users (id),
    title           TEXT    NOT NULL CHECK (length(trim(title)) > 0),
    description     TEXT    NOT NULL DEFAULT '',
    allergens       TEXT    NOT NULL DEFAULT 'unknown',
    storage_notes   TEXT    NOT NULL DEFAULT '',
    quantity        REAL    NOT NULL CHECK (quantity > 0),
    unit            TEXT    NOT NULL CHECK (unit IN ('kg', 'portions', 'items', 'litres')),
    pickup_location TEXT    NOT NULL CHECK (length(trim(pickup_location)) > 0),
    pickup_deadline TEXT    NOT NULL,  -- ISO 8601, e.g. '2026-12-20T18:00'
    -- 'expired' is not stored: a listing is expired when it is 'available'
    -- and pickup_deadline has passed (computed in queries, see docs).
    status          TEXT    NOT NULL DEFAULT 'available'
                            CHECK (status IN ('available', 'reserved', 'collected',
                                              'withdrawn', 'removed')),
    removed_reason  TEXT,               -- set by an admin when status = 'removed'
    created_at      TEXT    NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at      TEXT    NOT NULL DEFAULT CURRENT_TIMESTAMP
);
CREATE INDEX idx_listings_status_deadline ON listings (status, pickup_deadline);
CREATE INDEX idx_listings_donor ON listings (donor_id);

-- FR-04: charities reserve and cancel.
CREATE TABLE reservations (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    listing_id   INTEGER NOT NULL REFERENCES listings (id),
    charity_id   INTEGER NOT NULL REFERENCES users (id),
    status       TEXT    NOT NULL DEFAULT 'active'
                         CHECK (status IN ('active', 'cancelled', 'completed')),
    created_at   TEXT    NOT NULL DEFAULT CURRENT_TIMESTAMP,
    cancelled_at TEXT
);
-- FR-04 conflict protection: the database itself allows at most ONE active
-- reservation per listing, so two simultaneous attempts cannot both succeed.
CREATE UNIQUE INDEX uq_one_active_reservation
    ON reservations (listing_id) WHERE status = 'active';
CREATE INDEX idx_reservations_charity ON reservations (charity_id);

-- FR-05: two-party collection confirmation. FR-06 totals count rows here
-- where donor_confirmed_at IS NOT NULL.
CREATE TABLE collections (
    id                   INTEGER PRIMARY KEY AUTOINCREMENT,
    reservation_id       INTEGER NOT NULL UNIQUE REFERENCES reservations (id),
    charity_recorded_at  TEXT    NOT NULL DEFAULT CURRENT_TIMESTAMP,
    donor_confirmed_at   TEXT,
    -- the donor can only confirm after the charity has recorded the pickup
    CHECK (donor_confirmed_at IS NULL OR donor_confirmed_at >= charity_recorded_at)
);
