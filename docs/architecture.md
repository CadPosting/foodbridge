# FoodBridge architecture and database schema (FB-11, WBS 1.2.2)

Owner: Mohammed Salah (reviewer: Ramzan). Covers FR-01 to FR-06.
The schema itself is in [`foodbridge/schema.sql`](../foodbridge/schema.sql).

## 1. Tables

| Table | Purpose | Requirements |
| --- | --- | --- |
| `users` | One row per organisation account: email, hashed password, organisation name, role (`donor`, `charity`, `admin`), approval status | FR-01 |
| `listings` | Surplus food posted by a donor: title, quantity + unit, pickup location, pickup deadline, status | FR-02, FR-03, FR-06 |
| `reservations` | A charity's claim on a listing; at most one active per listing | FR-04 |
| `collections` | Pickup recorded by the charity and confirmed by the donor | FR-05, FR-06 |

```
users 1 ──< listings 1 ──< reservations 1 ── 0..1 collections
  (donor_id)              (charity_id → users)
```

**One account = one organisation.** The M2 plan mentions "organisations" as a
separate entity. We keep the organisation name on `users` instead: no
requirement needs several logins per organisation, and this keeps the
existing FB-03 / FB-12 code and tests unchanged. If multi-user organisations
are ever needed, an `organisations` table can be added and `users.org_name`
replaced by a foreign key.

## 2. Status model

### Account (`users.status`)
`pending` → `approved` or `rejected` (admin decision, FB-12). Only `approved`
accounts can post or reserve (`role_required` in `auth.py`).

### Listing (`listings.status`)

| From | To | Who | Rule |
| --- | --- | --- | --- |
| – | `available` | donor | create; deadline must be in the future (FR-02) |
| `available` | `withdrawn` | donor or admin | only while not reserved (FR-02) |
| `available` | `reserved` | charity | listing not expired; insert an `active` reservation (FR-04) |
| `reserved` | `available` | charity | cancel; only if the deadline has not passed (FR-04) |
| `reserved` | `collected` | donor | after the charity has recorded the pickup and the donor confirms (FR-05) |
| any except `collected` | `removed` | admin | moderation, with `removed_reason` (FR-06) |

Edits are allowed only while `available` (reserved / collected are locked, FR-02).

**Expired** is computed, not stored, so no background job is needed:
`status = 'available' AND pickup_deadline < now`. Browse page (FR-03):

```sql
SELECT * FROM listings
WHERE status = 'available' AND pickup_deadline >= strftime('%Y-%m-%dT%H:%M', 'now', 'localtime')
ORDER BY pickup_deadline;
```

If a reservation is cancelled after the deadline, the listing stays out of
the browse list because it is expired.

### Reservation (`reservations.status`)
`active` → `cancelled` (charity cancels) or `completed` (collection confirmed).

## 3. Integrity rules enforced by the database

- `CHECK` constraints on every status and role column, positive quantity,
  non-empty title and location, allowed units.
- **Reservation conflicts (FR-04, FB-06):** the partial unique index
  `uq_one_active_reservation` allows only one `active` reservation per listing.
  The reserve route should run in one transaction:
  ```sql
  BEGIN IMMEDIATE;
  UPDATE listings SET status = 'reserved', updated_at = CURRENT_TIMESTAMP
   WHERE id = ? AND status = 'available' AND pickup_deadline >= ?;
  -- if rowcount = 0 → rollback, "no longer available"
  INSERT INTO reservations (listing_id, charity_id) VALUES (?, ?);
  COMMIT;
  ```
  Even if the application code has a bug, the second simultaneous insert fails
  with `sqlite3.IntegrityError`.
- **Two-party confirmation (FR-05, FB-07):** one `collections` row per
  reservation; `donor_confirmed_at` cannot be earlier than `charity_recorded_at`.
- Foreign keys are on (`PRAGMA foreign_keys = ON` in `db.py`). Nothing is
  hard-deleted: withdrawn / removed / cancelled rows keep the history.

## 4. Totals by unit (FR-06, FB-08)

```sql
SELECT l.unit, SUM(l.quantity) AS total, COUNT(*) AS donations
FROM collections c
JOIN reservations r ON r.id = c.reservation_id
JOIN listings l     ON l.id = r.listing_id
WHERE c.donor_confirmed_at IS NOT NULL
GROUP BY l.unit;
```

## 5. Flask folder structure

```
foodbridge/
├── __init__.py       app factory, CSRF check, blueprint registration
├── db.py             SQLite connection per request, `init-db` command
├── schema.sql        this schema
├── auth.py           FB-03 register/login/logout, role_required (FR-01)
├── admin.py          FB-12 account approval; FB-08 moderation + totals (FR-01, FR-06)
├── listings.py       FB-04/05 create, edit, withdraw, browse (FR-02, FR-03)
├── reservations.py   FB-06 reserve, cancel (FR-04)           [to do]
├── collections.py    FB-07 record + confirm pickup (FR-05)   [to do]
└── templates/        Jinja HTML only, one folder per blueprint
    ├── base.html, index.html
    ├── auth/  admin/  listings/  reservations/  collections/
tests/                one test file per blueprint + test_schema.py
docs/architecture.md  this document
```

Rules: Python modules live in `foodbridge/`, never in `templates/`. Each
feature is one blueprint, registered in `__init__.py`. All SQL uses `?`
placeholders.
