# AGENTS.md

This repository holds **orbis-terrae**, a skill for geolocating and chronolocating photos. Codex and Antigravity read this file; Claude Code reads `skills/orbis-terrae/SKILL.md` through the plugin.

## If the user gives you a photo to locate (or asks where/when a photo was taken)

1. Read `skills/orbis-terrae/SKILL.md` in full and follow it. It is the method; this file only adds what differs outside Claude Code.
1b. **Measure first.** The first command on any photo is `uv run "$CLAUDE_SKILL_DIR/scripts/measure.py" survey --image <photo> --source phone|eye|streetview|unknown --out-dir measure/` (`intake.py` does it as its first step). Quote its numbers, with ranges and assumptions, in the report; see Step 0 of SKILL.md.
2. Set the skill directory once per shell: `export CLAUDE_SKILL_DIR="$(git rev-parse --show-toplevel)/skills/orbis-terrae"`. If your shell doesn't keep variables between commands, put that `export` in front of every command.
3. Run scripts with `uv run "$CLAUDE_SKILL_DIR/scripts/<script>.py"`. If `uv` is missing: `pip install uv` (or `curl -LsSf https://astral.sh/uv/install.sh | sh`). First time: `uv run "$CLAUDE_SKILL_DIR/scripts/doctor.py" --network`.
4. Where the photo is:
   - Codex web: in the repository, usually `casos/entrada/` on the branch the user picked. An image pasted into the prompt is not a file: if you have no file, ask the user to upload it to the repository.
   - Antigravity web: project uploads are in `/home/antigravity/upload/`.
   - Elsewhere: the path the user gives.
5. Work in a separate folder per case, e.g. `casos/<photo name>/` (copy the photo there and `cd` into it: `board.json` and `.geo-cache/` are created in the current folder). Don't commit photos or case files unless the user asks.
6. **Network**: most of the method needs internet (reverse image search, OpenStreetMap Overpass with POST, satellite tiles, street view, elevation). If a request fails because the sandbox has no internet, say so in the report as "not done (no network)" and continue with the offline scripts (`board.py`, `clues.py`, `patterns.py`, `regions.py`, `sun.py`, `geo.py`, `pose.py`, `exif.py`). See `platforms/core/SCRIPTS.md`.
7. Reverse image search needs a browser: `uvx playwright install --with-deps chromium` if `doctor.py` says none starts. If the platform has its own browser agent, you may use it for Google Lens as the skill describes.
8. `sat_scan.py` and `match.py` download PyTorch and model weights (~2 GB) on first use: run them only when the flow calls for them and say it will take time.
9. Write the final report in the user's language (Spanish for this project's owner) with the format at the end of SKILL.md. You can't show images inline in every client: save `evidence.jpg` and name its path.

The neutral version of the method (no scripts assumed) is `platforms/core/CORE.md`; use it only when you can't run code at all.

## If the user asks you to change the skill itself

- Code and docs of the skill: `skills/orbis-terrae/`. Tests: `cd skills/orbis-terrae && for t in tests/test_*.py; do uv run $t; done`.
- Region packs hold only `.json` and `.md` (`skills/orbis-terrae/regions/README.md`); check them with `uv run skills/orbis-terrae/scripts/regions.py lint`.
- Platform adapters live in `platforms/`; rebuild the packages with `python3 tools/build_platform_packs.py` after changing the skill or the adapters.
- Tool messages and generated labels in English; keep changes additive and small.
