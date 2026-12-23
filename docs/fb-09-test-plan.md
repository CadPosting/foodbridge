# FoodBridge — FB-09 Functional and Concurrency Test Plan

**Tester:** Abdullah Almesri
**Integration tester:** Bashar Abdulaziz
**Updated:** 23 December 2026
**Issue:** #9

## 1. Test Runs

| Test environment | Result |
|---|---|
| Initial main snapshot | 50 passed in 13.98 s |
| Combined FB-05 and FB-07 build | 73 passed in 22.97 s |
| Additional Flask client walkthrough | 1 passed in 0.65 s |
| Final merged main (3db1cfd) | 103 passed |

The earlier test suites overlap. Final regression results
were reported by Bashar on PR #27.

## 2. Functional Test Coverage

| Requirement | Functionality | Evidence | Result |
|---|---|---|---|
| FR-01 | Registration, login and role access | test_auth.py, test_roles.py | PASS |
| FR-02 | Listing creation, editing and validation | test_listings.py | PASS |
| FR-03 | Charity browsing and expiry | test_listings.py, test_listing_detail.py | PASS |
| FR-04 | Reservation and cancellation | test_reservations.py | PASS |
| FR-05 | Two-party collection confirmation | test_reservations.py | PASS |
| FR-06 | Admin moderation and totals | test_admin_moderation.py, test_admin_totals.py | PASS |

## 3. Concurrency Testing

Simultaneous reservation requests were tested to ensure
that only one active reservation exists per listing.

The database prevents duplicate active reservations.

Result: PASS.

## 4. Reproduce Tests

Run the following commands with the project dependencies
installed:

    python -m pytest tests -q
    python -m pytest tests/test_reservations.py -v -k "simultaneous or database_blocks"

## 5. Browser End-to-End Testing

Bashar retested the merged main branch (3db1cfd).

| Workflow | Result |
|---|---|
| Reserve listing | PASS |
| Cancel reservation | PASS |
| Record charity pickup | PASS |
| Donor confirms collection | PASS |
| Admin collection totals | PASS |

## 6. Resolved Finding

The missing Reserve button was resolved through PR #28.
The browser-based reservation workflow now works.

Status: RESOLVED.

## 7. Final Summary

- Automated tests: 103 passed
- Failed tests: 0
- Browser-based testing: PASS
- Concurrency testing: PASS
- Functional coverage: FR-01 through FR-06

Evidence:
https://github.com/CadPosting/foodbridge/pull/27#issuecomment-8005791886

FB-14 quality testing results are documented separately.

FB-09 is ready for final team review.
