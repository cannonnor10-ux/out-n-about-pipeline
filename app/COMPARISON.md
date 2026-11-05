# Prototype vs approved v1 mockups (/workspace/ona/design/v1/)

Screens compared at 390x844: home.png vs 01-home.png, events.png vs 02/03/04,
event-detail.png vs 05/06, saved.png vs 07.

## Matches
- Brand: navy, cream, coral-ink text and buttons, Fraunces headings, Inter body, logo badge on white with ring.
- App bar, bottom tab bar with coral-50 active pill, chip and tag styles, card radius and shadow.
- Events: title with map button, search field, date strip with dots on days that have events and coral borders on Fri to Sun, Today / This weekend / Free / Family chips, town chips, count line, event rows with time in coral-ink, heart toggle.
- Detail sheet: illustrated hero, close and share buttons, category tag, date and time with zone, venue block, four-button action row (Save, Calendar, Directions, Share), source and trust block with Original link.

## Differences
1. Data is real (approved feed events), so there are no Free or Family tags on these samples: the feeds rarely give price, and none of the 16 sample events is in the family category.
2. Home headline reads "This weekend in southern Utah" (wraps to two lines) instead of "This weekend in St. George", because events span several towns. The location chip is "All towns" and links to Events; "Near me" is left out until location filtering exists.
3. Home weather card and NWS flood alert are left out. No weather or NWS source is wired yet, and the mockup values were placeholders.
4. "Featured this weekend" with the paid "Featured" tag becomes "This weekend" with the category tag, since there is no featured or sponsored system yet. It falls back to "Coming up" when nothing is on this weekend.
5. Trail pick and the saved-this-weekend card: the trail pick is left out (trail data needs fact-checking). The saved card shows only when something is saved.
6. Events list groups by day (TUE, NOV 3) rather than Morning / Evening, because the default view is all upcoming days. Times show the zone (10:00 AM MST). The "Sort: Soonest" dropdown is static text "Soonest first".
7. Date strip covers 14 days and scrolls; the mockup showed 7.
8. Detail sheet: "Good to know" (parking, forecast) becomes "About" with the feed description, and is hidden when the feed has none (Tuacahn gives none). Distance ("2.4 mi away") is left out. The trust line says "Fetched <time> · Approved by Out N About".
9. The bottom "Share to Instagram story" button becomes "View the original listing". Share cards for Instagram are a later step.
10. No fake iOS status bar. The yellow tag reads "Sample review state" instead of "Sample data".
11. Map and Local tabs open a friendly "Coming in the next phase" screen. Saved has a simple list, not the lists and badges from the mockup.
12. Photos: still the illustrated scenes (photo decision pending). Scene color follows the category.
