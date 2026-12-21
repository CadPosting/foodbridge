# FB-14 — Security, Performance and Usability Testing

**Project:** FoodBridge
**Tester:** Abdullah Almesri
**Date:** 21 December 2026
**Testing Framework:** Pytest
**Environment:** Windows, Python 3.13.3

## 1. Security Testing

The following automated tests were conducted to verify
session management and CSRF protection.

| Test | Expected Result | Status |
|------|-----------------|--------|
| Login session protection | Previous session data cleared | PASS |
| Logout session protection | Session completely cleared | PASS |
| Invalid CSRF token | Request rejected (400) | PASS |
| Valid CSRF token | Request accepted (302) | PASS |
| Logout through GET request | Request rejected (405) | PASS |

Total security tests: 5
Passed: 5
Failed: 0

## 2. Performance Testing

### Objective
Verify that the donor listings page responds in less than
3 seconds with 100 food listings.

### Method
- Create an approved test donor.
- Generate 100 sample food listings.
- Authenticate the donor.
- Measure the server response time using time.perf_counter().
- Verify that all 100 listings are returned.

### Results

| Metric | Result |
|--------|--------|
| Number of listings | 100 |
| Required response time | Under 3 seconds |
| Actual response time | 0.0187 seconds |
| HTTP status code | 200 |
| Result | PASS |

The measurement covers server-side response time using
the Flask test client, excluding network and browser
rendering time.

### Charity Browse Page Performance

The charity browsing feature was tested separately
using the FB-05 development branch.

| Metric | Result |
|--------|--------|
| Number of listings | 100 |
| Required response time | Under 3 seconds |
| Actual response time | 0.0308 seconds |
| HTTP status code | 200 |
| Result | PASS |

All 100 listings were successfully returned.
The measurement excludes browser rendering and network delays.
Retesting after integration into main is recommended.

## 3. Usability Testing

### Objective
Verify that users can successfully reserve a food
listing within two minutes.

### Acceptance Criteria
At least 4 out of 5 participants must successfully
complete the reservation task within 120 seconds.

### Procedure
1. Provide participants with an approved charity account.
2. Ask each participant to find an available food listing.
3. Ask them to reserve the listing without assistance.
4. Record completion time and any difficulties.

### Results

| Participant | Time (seconds) | Success | Comments |
|-------------|----------------|---------|----------|
| P1 | Pending | Pending | Pending |
| P2 | Pending | Pending | Pending |
| P3 | Pending | Pending | Pending |
| P4 | Pending | Pending | Pending |
| P5 | Pending | Pending | Pending |

Overall result: Pending


## 4. Current Summary

- Automated tests conducted: 7
- Passed: 7
- Failed: 0
- Pass rate: 100%

Six tests were conducted on the FB-14 branch and one
additional performance test on the FB-05 branch.

Usability testing remains pending.