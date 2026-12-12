# Multiple shadows and ground surfaces

## Multiple shadows

Use rectified measurements of vertical objects on level ground. Height and shadow
length must use the same units within each observation: metres, or a common relative
scale. Raw image pixels along a vertical object and a receding ground plane are not
comparable. Relative object heights alone, without comparable shadow lengths, are
insufficient. Optional bearings are compass bearings from the object to its shadow
end, measured clockwise from true north.

Save a JSON list as `shadows.json` (these values illustrate input, not a verified case):

```json
[
  {"height": 2.0, "length": 1.8, "height_error": 0.1, "length_error": 0.1, "offset_minutes": 0},
  {"height": 1.0, "length": 0.7, "height_error": 0.05, "length_error": 0.05, "offset_minutes": 60}
]
```

`offset_minutes` is elapsed time at the same place from the first observation
(which must have offset zero). Omitted offsets mean simultaneous shadows. Each
absolute error bound uses the measurement's units. Optional `bearing` and
`bearing_error` use degrees; the latter defaults to 5. `--tol` adds a conservative
angular error (default 2 degrees) for the solar/measurement model.

```bash
uv run ${CLAUDE_SKILL_DIR}/scripts/sun.py estimate --observations shadows.json \
  --dates 2024-06-01:2024-06-30 --latitude-range 30,50 --longitude -3 \
  --time-range 480,960 --step-minutes 10 --step-latitude 1 --out estimate.json
uv run ${CLAUDE_SKILL_DIR}/scripts/board.py sun --observations shadows.json \
  --dates 2024-06-01:2024-06-30 --latitude-range 30,50 --longitude -3 \
  --time-range 480,960 --step-minutes 10 --step-latitude 1
```

Search dates include both ends. The supplied year and bounds are assumptions.
`--time-range` is minutes of day (0..1439); with known longitude it is UTC. Without
longitude the output is **local mean solar time**, not civil time: longitude, time
zone and exact UTC date remain unknown. The astronomical date is approximated at
Greenwich in that mode. `--step-days` defaults to 1; endpoints are always sampled.
Searches are bounded to 1950–2050 and 30 million observation checks; narrow the
bounds or use coarser steps when the work limit is reached.

The result includes `best_sample`, the count of **all** compatible grid samples,
`uncertainty.by_date` with time and latitude intervals, date and latitude envelopes,
grid resolution, input observations and warnings. Multiple compatible modes are
retained in these marginal ranges, but their correlations are not. A best sample
is not proof of a unique solution. Half-cell padding is only a sampling envelope,
not a confidence percentage or a guarantee of continuous coverage. Re-run with
smaller steps to check stability; no sampled match is never grounds for exclusion.
Two simultaneous shadows may leave all three unknowns underdetermined.

`board.py sun` stores the complete estimate under an inferred `sun-estimate` clue.
Use its returned clue ID in `board.py evidence --clue K1 --for Candidate:2 --why ...`
after comparing candidate extents with the full compatible ranges. No country
bounds or matches are fabricated. Re-running the same observation path replaces
its clue and clears old evidence. All solar-estimate clues together contribute at
most ×2 (or ×1/2 against) per candidate, including inherited evidence. They never
justify exclusion or count as verified support.

## Ground catalogue

```bash
uv run ${CLAUDE_SKILL_DIR}/scripts/ground.py list
uv run ${CLAUDE_SKILL_DIR}/scripts/ground.py show laterite
uv run ${CLAUDE_SKILL_DIR}/scripts/board.py ground red-earth laterite --file ground_crop.jpg
```

The ten IDs are `asphalt`, `red-earth`, `laterite`, `sand`, `snow`, `cobblestone`,
`concrete`, `grass`, `loess`, `volcanic-gravel`. Spanish aliases are also accepted
(quote multiword aliases). Read each entry's regions, counterexamples and sources
before identifying it in a photo. Imported material, image colour and season can
mislead. These are editorial hints, not calibrated probabilities or exhaustive maps.

The command records observed clues and supports only already-listed country
candidates in the illustrative catalogue. It never removes, excludes or penalizes
other countries, or generates a shortlist that could omit the true country.
Common surfaces carry weight 1. Repeat after adding countries to score them.
Repeated surfaces reuse their clue; all ground clues combined are capped at ×1.5
per candidate, including inherited evidence. A manual opposing weight is capped
at ×1/1.5; even manually read/computed ground clues cannot exclude candidates.
