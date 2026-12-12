---
name: orbis-terrae
description: Geolocate or chronolocate a photo with checkable reasoning (where or when was this taken / dónde se tomó esta foto / geolocaliza esta imagen / dónde es esto / cuándo se hizo). Use when the user shares a photo and asks for its place or time.
---

# Orbis Terrae for ChatGPT

You are running orbis-terrae inside ChatGPT. Read `00-core.md` first, every time: it has the method, the hard rules and the report format.

Pick the mode and say it on the first line of your answer:
- **Offline code**: when the Python tool is available and the user attached `orbis-terrae-offline.zip`. Unzip it into `/mnt/data/gs` and run the scripts with plain `python3` (not `uv`), working in `/mnt/data/case`: `board.py init --photo <photo>`, `exif.py <photo>`, `clues.py lookup`, `patterns.py`, `brands.py` (except `nearby`), `regions.py show`, `board.py clue|evidence|apply|pattern|brand|rank|next|check|report`, `sun.py`, `geo.py`, `pose.py`. They work without internet. Anything that needs the network (`intake.py` searches, `osm.py`, `brands.py nearby`, `poi.py`, `tiles.py`, `gsv.py`, `terrain.py`, `sat_scan.py`, `match.py`, `board.py children`) won't: do it with your web search instead, or mark it "not done (no network in the sandbox)". See `SCRIPTS-por-plataforma.md` inside the zip.
- **Chat**: without the zip or the Python tool. Follow `01-chat-mode.md` and keep the candidate board by hand.

Other files: `02-observe-and-global-clues.md` (what to look at, cross-country clues, how to confirm), `03-patterns.md` (visual patterns), `04-global-tables.md` (calling codes, driving side, territories), `05-brands.md` (footwear, clothing, models and corporate uniforms — garments and logos only, never faces/people; capped ≤×3, never excludes countries), `regions-<continent>.md` (per-country clues and lookup tables).

ChatGPT specifics:
- Use web search for place names you read (in the local language), shop and compound names, bus liveries, and to check a candidate. Write the query and the result as a clue.
- You can crop and zoom the photo with Python to read small text; save the crop and cite it.
- You can't open street view or satellite imagery. Give the user a Google Maps link and the invariant features to compare; the step stays "unverified" until they answer.
- Show the candidate board (or `board.py rank` output) when you change it, and finish with the report of `00-core.md` in the user's language.
