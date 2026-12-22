# FoodBridge local preview

Run `python demo.py` with the project requirements installed. The browser opens at a local address printed in the terminal. Close the server with Ctrl+C. Each restart creates a fresh temporary database with six fictional Istanbul donations. This preview does not initialise or overwrite the normal database.

Sign in using donor@example.com, charity@example.com or admin@example.com. The shared password is `FoodDemo26!`. These credentials apply only to the sample accounts. Do not enter personal data in the prototype.

## Walkthrough

1. As donor, choose New listing and add food with a future deadline.
2. Log out. As charity, search Available food, open the listing, reserve it and record pickup.
3. As donor, open Pending collections and confirm the handover.
4. As admin, check Collection totals for the correct unit.

## Integration

This interface builds on the browsing and collection features in PRs #23 and #25. The listing page includes the Reserve action from FB-06 and adapts the initial tests from PR #28. The server and interface both treat the deadline minute as expired. Once a charity reserves a listing, only that charity can revisit its detail page. Check the current PR #28 tests before merging because that branch expects a 404 even for the reserving charity.

## Design assets

Bootstrap Grid and DM Sans are served locally with licences in foodbridge/static/vendor. The interface uses original SVG icons. The built-in image generation tool produced foodbridge/static/share.png using the following prompt.

Hand-drawn editorial illustration for a food donation website. Horizontal 5:4 composition on pure white. No text. Two friendly smiling young adult Turkish volunteers in profile facing each other from the waist up passing a single large kraft cardboard box overflowing with leafy greens, carrots, red tomatoes and a baguette between them. Left: curly black-haired bearded man wearing a golden yellow shirt with rolled sleeves. Right: woman with her long dark brown hair in a high flowing ponytail wearing a deep emerald green shirt. Both have uncovered heads and visible hair. Behind them a large irregular pale mint organic blob with subtle green silhouettes of Istanbul's Galata Tower on a hill, a Bosphorus suspension bridge and seagulls. Dark green stylized leaves cluster either side at the bottom. A small floating solid coral heart between them above the food with tiny rays. Modern boutique illustration with confident fine black ink contours, minimal expressive faces, bold flat cut paper shapes, tiny delicate printed grain texture, rich colors. Beautiful, warm, optimistic. Natural hands supporting the same box. Compact composition with curved bottom cropped organically at the waist. Fill canvas with entire illustration isolated on pure white, slim margins, no clipping. No rectangular edges, no shadows, no borders, no typography.
