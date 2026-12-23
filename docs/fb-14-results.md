# FB-14 — Security, Performance and Usability Testing

**Project:** FoodBridge
**Tester:** Abdullah Almesri
**Date:** 23 December 2026
**Framework:** Pytest
**Environment:** Windows, Python 3.13.3

## 1. Security Testing

| Test | Result |
|---|---|
| Login session protection | PASS |
| Logout session protection | PASS |
| Invalid CSRF token rejection | PASS |
| Valid CSRF token acceptance | PASS |
| Logout through GET request blocked | PASS |

Total: 5 passed, 0 failed.

## 2. Performance Testing

| Page | Listings | Response time | Result |
|---|---|---|---|
| Donor listings | 100 | 0.0264 seconds | PASS |
| Charity browsing | 100 | 0.0292 seconds | PASS |

Both tests met the 3-second server response requirement.
All 100 listings were returned successfully.

Measurements exclude network and browser rendering time.

## 3. Usability Testing

Five volunteers were asked to reserve an available food
listing without assistance.

Acceptance criterion: at least 4 out of 5 participants
must complete the task within 120 seconds.

| Participant | Time (seconds) | Result |
|---|---|---|
| P1 | 20 | PASS |
| P2 | 52 | PASS |
| P3 | 67 | PASS |
| P4 | 81 | PASS |
| P5 | 38 | PASS |

- Successful participants: 5/5
- Success rate: 100%
- Average completion time: 51.6 seconds
- Overall result: PASS

Participant timings were reported by the tester.

## 4. Regression Testing

- Total automated tests: 110
- Passed: 110
- Failed: 0
- Pass rate: 100%
- Execution time: 65.31 seconds

The charity performance test was renamed to
test_charity_browse_performance.py for automatic
Pytest discovery.

## 5. Conclusion

All security, performance, regression and usability
tests met their acceptance criteria.
