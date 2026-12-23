# FB-02 · Requirements confirmation and wireframes

[Issue #2](https://github.com/CadPosting/foodbridge/issues/2) · WBS 1.2.1 · Activity A · Review pending

Open the [eight-page PDF](FB-02-wireframes.pdf) or download the
[HTML source](FB-02-wireframes.html) and open it in a browser. The drawings
represent the proposed interface in [PR #29](https://github.com/CadPosting/foodbridge/pull/29)
at commit `77af358`. They illustrate expected behaviour. Record test results separately under FB-09.

## Requirements to confirm

- [ ] FR-01, pages 2–3. Check registration, login, approval, rejection and restricted actions.
- [ ] FR-02, page 4. Check required fields, validation, editing, withdrawal and ownership.
- [ ] FR-03, page 5. Check charity browsing, details and expired offers.
- [ ] FR-04, pages 5–6. Check whole-listing reservations, concurrent attempts and cancellation.
- [ ] FR-05, page 6. Check the order of the two confirmations and unrelated accounts.
- [ ] FR-06, pages 3 and 7. Check account review, removal and confirmed totals by unit.

## Team review

All four team members reviewed and approved the requirements
and wireframes on 23 December 2026.

| Member | Decision | Dated comment link |
| --- | --- | --- |
| Bashar Abdulaziz (lead) | Approved | [23 Dec 2026](https://github.com/CadPosting/foodbridge/issues/2#issuecomment-8004676848) |
| Ramzan Ahmad | Approved | [23 Dec 2026](https://github.com/CadPosting/foodbridge/issues/2#issuecomment-8004346304) |
| Mohammed Salah Al-Naqeeb | Approved | [23 Dec 2026](https://github.com/CadPosting/foodbridge/issues/2#issuecomment-8005979801) |
| Abdullah Almesri | Approved | [23 Dec 2026](https://github.com/CadPosting/foodbridge/issues/2#issuecomment-8005189117) |

All six functional requirements (FR-01 to FR-06) have been
confirmed. No outstanding changes were requested.

### S08 and S09 review check

Confirm that the interface follows [PR #28](https://github.com/CadPosting/foodbridge/pull/28).
When the charity selects Reserve, the listing leaves Available food and the
charity lands on My reservations. The old detail URL returns 404 for all
charities. Only the charity that reserved the listing sees the pickup there.
At the deadline minute, the page hides Reserve and the server rejects a new claim.

Close FB-02 once all four reviews are recorded, the six requirements are confirmed
and the decisions are reflected in the final revision. To refresh the PDF after
editing the HTML, print in landscape on A4 at 100% with background graphics on,
no margins and browser headers and footers off.
