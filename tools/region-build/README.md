# Region pack build scripts (provenance)

These are the one-off scripts that built the FR, IT, DE, PL, BR, AR, RU, UA, GB, AU, IN and ID packs on 2026-12-12, kept as they ran so a reviewer can see how each table was derived. They are not part of the skill (packs stay data-only) and are not a maintained build: they read inputs from the builder's `/tmp` and some steps were followed by hand edits, which each table's `_meta.note` describes.

- `scripts/`: the scripts, grouped by the working folder they ran in (`gs/` FR and IT, `w/` DE and PL, `arbr/` BR and AR, `ruua/` RU and UA, `build/` GB and AU, top level IN and ID).
- `inputs.sha256.json`: size and SHA-256 of every input file the scripts read. A rebuild that fetches a file with another hash is working from changed data, so diff the resulting table before replacing it.

What is still missing for a reproducible build: fetch steps for every input (most came from Wikipedia raw wikitext and WebFetch summaries), and validation of each large table against a second independent source. Until then, `fetched` in a table's `_meta` is the date the data was read, not a statement that it was verified; `data_as_of` gives the date of the snapshot where it differs (DE area codes: 2017), and rows no source confirmed are kept out of lookups in `_meta.unverified_rows`.
