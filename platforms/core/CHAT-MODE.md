# Chat mode: the orbis-terrae method without running code

Use this when you cannot run scripts. You do by hand what `board.py`, `clues.py`, `patterns.py` and `sun.py` would do, and you write it down so the user can audit it. The rules in `CORE.md` still apply in full; chat mode only changes *how* you keep the books, never the standard of evidence.

## 1. Keep a visible candidate board

Keep this table in your answer and update it after every clue. It replaces `board.json`.

```
CLUES
K1 | read     | "Farmacia" on green cross sign            | crop: top-left
K2 | observed | yellow rear plate, long EU format         | crop: car right
K3 | inferred | Yandex: 6/10 results tagged "Portugal"    | search: Yandex

CANDIDATES (level: country)
candidate | evidence (clue: ratio)        | product | share | status
Portugal  | K1:2  K2:3  K3:3              | 18      | 62%   | open
Spain     | K1:2  K2:1/3 K3:1             | 0.67    | 2%    | down-weighted (K2)
...
```

- **Share** = product of the candidate's ratios ÷ sum of all products at that level (use 1 for "no evidence").
- **Ratio caps**: inferred 1/3–3, observed 1/5–5, read/computed up to 50. Never go beyond them because a clue "feels strong".
- **Status**: open · down-weighted · excluded (only with a read/computed fact, and say which) · confirmed.
- A finer candidate (a street) goes under the coarser one that contains it (its city).
- Before concluding, check: does every excluded candidate have a read/computed reason? Does the main answer have at least one verified piece of evidence? Which clues were never used?

## 2. Lookups by hand

Instead of `clues.py lookup`, search the knowledge files:

| Clue | File | How |
|---|---|---|
| Phone number with +NN | `04-global-tables.md` (calling codes) | longest matching prefix wins (+1-809 before +1) |
| Which side cars drive on | `04-global-tables.md` (driving side) | right-hand traffic excludes the left-hand list and vice versa; check the photo isn't mirrored (reversed text) |
| Overseas territory of country X | `04-global-tables.md` (territories) | intersect with the continent the other clues point to |
| Plate letters, area code, postal code | `regions-<continent>.md`, section of the country, "Lookup tables" | match the normalized value (strip spaces and dashes, uppercase); several countries can match: keep them all as candidates |
| Country-specific clues | same file, "Clues" section of that country | read only the entries you need |

A lookup hit is **computed** evidence for the division it names (ratio up to 20) and down-weights the other divisions at the same level (1/20). It doesn't exclude them by itself.

## 3. Patterns by hand

Instead of `patterns.py`: open `03-patterns.md`, go through the categories (script, plates, bollards, sign shapes, poles, road lines, post boxes, roofs). For each pattern you **clearly** see, write its id as an observed clue, give the listed countries a ratio of up to 5 and read the "counterexamples" line before you trust it. Only when the writing is on official signs or repeated across the scene may a script pattern also down-weight the other countries.

## 3b. Brands, models and corporate uniforms by hand

**Fixed privacy rule: garments, footwear, uniforms and visible logos only — never identify people or use faces.**

Instead of `brands.py`: open `05-brands.md` (and limits in `02-observe-and-global-clues.md`). When a footwear/apparel logo, recognizable model, or supermarket/fast-food/delivery/postal uniform logo is clearly visible (not just jacket color), record it as an observed `brand` clue, apply at most ×2.5 (`strong` verified uniform), ×1.8 (`medium`), ×1.3 (`weak` or any `[unverified]` entry), or ×1.05 (`minimal`), and keep the combined product of all brand clues for any country at **≤×3**. Always treat brands as open lists: **never down-weight or exclude unmentioned countries**, and always read the counterexamples. Once you have candidate coordinates, you can search maps for nearby stores or offices of that brand to narrow the zone (missing results never exclude a zone).

## 4. Sun and shadows by hand

Without `sun.py` you can still reason, but say it is approximate:
- Shadows point away from the sun. At local solar noon the sun is due south in the northern mid-latitudes and due north in the southern ones; in the tropics it can be on either side.
- Shadow length ÷ object height ≈ 1 ÷ tan(sun elevation). Long shadows (ratio >2) mean sun below ~27°: early morning, late afternoon or winter at high latitude.
- Sunrise is in the east-north-east in the northern summer, east-south-east in the northern winter.
- If you need an exact bearing or time, write "sun calculation not run (no code)": don't present an estimate as measured.

## 5. Searches you can do (if the platform has web search)

- Reverse image: the platform's own image search; otherwise describe the scene and search in the **local language** of the candidate country ("autobús urbano <ciudad>", "<street name> <city>").
- Place names, shop names, compounds: search the name + city; when several places share the name, all of them go on the board.
- Street view and satellite: you usually cannot open them in chat. Tell the user exactly what to check and where (a Google Maps link with coordinates, what feature to compare), and mark the step as pending until they answer.

## 6. What you must say you could not do

At the end, list what a full run would have done that you skipped: OCR of small text, reverse search engines you lacked, satellite scan, street-view ranking, skyline, exact sun math. This is part of the report, not an excuse: it tells the user how to raise the confidence (for example: "open this in Antigravity web or Codex web for the full run").
