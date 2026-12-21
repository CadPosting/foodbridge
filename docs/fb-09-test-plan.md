# FoodBridge · FB-09 functional and concurrency test plan

21 December 2026 · [Issue #9](https://github.com/CadPosting/foodbridge/issues/9) · Draft for team review

**Decision — Keep the browser walkthrough open.** Automated reservation and collection checks passed. On the combined copy, an approved charity could view a listing but could not reserve it from the page.

## Test runs

| Local snapshot | Checks | Result |
|---|---|---|
| Application and six test modules retrieved from main | Existing suite | 50 passed in 13.98 s |
| Same copy with the changed files from [PR #23](https://github.com/CadPosting/foodbridge/pull/23) and [PR #25](https://github.com/CadPosting/foodbridge/pull/25) | Existing suite | 73 passed in 22.97 s |
| Combined copy | Additional Flask client walkthrough below | 1 passed in 0.65 s |

The two suites overlap. The combined copy was assembled locally before merge. These results cover the retrieved files and do not establish the status of a future merged build. The separate FB-14 tests are outside these counts.

## Coverage and expected outcomes

| Area | Expected outcome | Evidence in tests/ |
|---|---|---|
| FR-01 · Accounts | Registration creates a pending account. Approval grants role-appropriate access. | test_auth.py, test_roles.py |
| FR-02 · Donor listings | Donors create, edit and withdraw their listings. Invalid quantities and past deadlines are rejected. | test_listings.py |
| FR-03 · Charity browsing | Approved charities see available food. Reserved and withdrawn items are hidden. Expired items are marked. | test_listings.py |
| FR-04 · Reservations | A charity can reserve and cancel. Two concurrent requests leave one active reservation. | test_reservations.py |
| FR-05 · Collection | The charity records pickup before donor confirmation. Duplicate confirmation is blocked. | test_reservations.py |
| FR-06 · Administration | Admins can moderate listings and view confirmed totals by unit. Donors cannot access these pages. | test_admin_moderation.py, test_admin_totals.py |

Coverage reflects the combined copy. Browsing and two-party collection depend on the pending changes.

## Reproduce the checks

Use a clean checkout of the intended revision with Python 3.12 and the project dependencies installed. Each test uses a temporary SQLite database. The standard fixture skips CSRF checks by default. Record the revision and output for each run.

```sh
python -m pytest tests -q
python -m pytest tests/test_reservations.py -v -k "simultaneous or database_blocks"
```

The concurrency test synchronizes two charity clients and sends both requests for one listing. Verify the listing is reserved with exactly one active reservation. The separate database test verifies that a second active reservation raises an integrity error. Both passed in the suite.

## Additional walkthrough and open finding

1. Create an available Bread listing for an approved donor. Sign in as an approved charity and find Bread in the browse results.
2. Open the details page. It returned HTTP 200 but lacked a form targeting the reservation endpoint. The page offered no Reserve button.
3. Continue through a direct test-client POST to the reservation endpoint. Verify one active reservation and confirm Bread disappears from browse results.
4. Record pickup. Verify the charity sees “Waiting for donor confirmation” and the donor sees Bread under pending collections.
5. Confirm as the donor. Verify the listing is collected, there are zero active reservations and Bread disappears from pending collections.

Steps 3–5 passed using direct requests. The missing control in step 2 remains a browser blocker.

## Remaining team checks

- [ ] On the integrated build, verify that an approved charity can reserve an available listing directly from the page. Check that expired listings cannot be reserved.
- [ ] Repeat the walkthrough in a browser without direct requests. Verify the confirmed quantity appears once under the correct unit in admin totals.
- [ ] Rerun the suite on the merged revision and record the commit, results and any failures.
- [ ] Run the separate FB-14 volunteer sessions only after the browser path works. Keep timing results in FB-14.
