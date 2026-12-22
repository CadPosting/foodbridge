# FB-02 · Requirements confirmation and wireframes

[Issue #2](https://github.com/CadPosting/foodbridge/issues/2) · WBS 1.2.1 · Activity A · Review pending

Open the [eight-page PDF](FB-02-wireframes.pdf) or download the
[HTML source](FB-02-wireframes.html) and open it in a browser. The drawings
represent the proposed interface in [PR #29](https://github.com/CadPosting/foodbridge/pull/29)
at commit `0ff48cf`. They illustrate expected behaviour. Record test results separately under FB-09.

## Requirements to confirm

- [ ] FR-01, pages 2–3. Check registration, login, approval, rejection and restricted actions.
- [ ] FR-02, page 4. Check required fields, validation, editing, withdrawal and ownership.
- [ ] FR-03, page 5. Check charity browsing, details and expired offers.
- [ ] FR-04, pages 5–6. Check whole-listing reservations, concurrent attempts and cancellation.
- [ ] FR-05, page 6. Check the order of the two confirmations and unrelated accounts.
- [ ] FR-06, pages 3 and 7. Check account review, removal and confirmed totals by unit.

## Team review

Each member should review all six requirements and add a comment to the issue or pull request.
Include the revision, screen IDs, decision and any changes needed. Bashar can record his own
review in a comment if he opens the pull request.

| Member | Decision | Dated comment link |
| --- | --- | --- |
| Bashar Abdulaziz (lead) | Pending | |
| Ramzan Ahmad | Pending | |
| Mohammed Salah Al-Naqeeb | Pending | |
| Abdullah Almesri | Pending | |

### Decision needed for S08

After a reservation, [PR #28](https://github.com/CadPosting/foodbridge/pull/28)
expects a 404 on the details page. PR #29 lets the reserving charity revisit
the page without a Reserve button. Agree on one outcome and update the corresponding
tests. Other charities must have no access to the reserved donation.

Close FB-02 once all four reviews are recorded, the six requirements are confirmed
and the decisions are reflected in the final revision. To refresh the PDF after
editing the HTML, print in landscape on A4 at 100% with background graphics on,
no margins and browser headers and footers off.
