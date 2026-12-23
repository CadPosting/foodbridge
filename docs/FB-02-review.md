# FB-02 · Requirements confirmation and wireframes

[Issue #2](https://github.com/CadPosting/foodbridge/issues/2) · WBS 1.2.1 · Activity A · Approved on 23 Dec 2026

Open the [eight-page PDF](FB-02-wireframes.pdf) or download the
[HTML source](FB-02-wireframes.html) and open it in a browser. The drawings
represent the proposed interface in [PR #29](https://github.com/CadPosting/foodbridge/pull/29)
at commit `77af358`. They illustrate expected behaviour. Record test results separately under FB-09.

## Confirmed requirements

- [x] FR-01, pages 2–3. Registration, login, approval, rejection and restricted actions.
- [x] FR-02, page 4. Required fields, validation, editing, withdrawal and ownership.
- [x] FR-03, page 5. Charity browsing, listing details and expired offers.
- [x] FR-04, pages 5–6. Whole-listing reservations, concurrent attempts and cancellation.
- [x] FR-05, page 6. Charity pickup followed by donor confirmation, with access restricted to the parties involved.
- [x] FR-06, pages 3 and 7. Account review, removal of unsuitable listings and confirmed totals by unit.

## Team review

All four team members reviewed and approved the requirements
and wireframes on 23 December 2026. No changes were requested.
The wireframes remain unchanged from [revision 8f643d1](https://github.com/CadPosting/foodbridge/tree/8f643d1/docs).
Page 8 captures the review form before sign-off. The table below records the final decisions.

| Member | Decision | Dated comment link |
| --- | --- | --- |
| Bashar Abdulaziz (lead) | Approved | [23 Dec 2026](https://github.com/CadPosting/foodbridge/issues/2#issuecomment-8004676848) |
| Ramzan Ahmad | Approved | [23 Dec 2026](https://github.com/CadPosting/foodbridge/issues/2#issuecomment-8004346304) |
| Mohammed Salah Al-Naqeeb | Approved | [23 Dec 2026](https://github.com/CadPosting/foodbridge/issues/2#issuecomment-8005979801) |
| Abdullah Almesri | Approved | [23 Dec 2026](https://github.com/CadPosting/foodbridge/issues/2#issuecomment-8005189117) |

### S08 and S09 reservation flow

The approved flow follows [PR #28](https://github.com/CadPosting/foodbridge/pull/28).
When the charity selects Reserve, the listing leaves Available food and the
charity lands on My reservations. The old detail URL returns 404 for all
charities. Only the charity that reserved the listing sees the pickup there.
At the deadline minute, the page hides Reserve and the server rejects a new claim.
