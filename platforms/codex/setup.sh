#!/usr/bin/env bash
# Install script for a Codex cloud environment (Codex web > Environments > this repo > Install script).
# Runs with internet access before the agent starts. Paste its content, or call it:  bash platforms/codex/setup.sh
# Set ORBIS_TERRAE_ML=1 in the environment variables to also pre-download PyTorch and the models (≈2 GB, slow).
set -euo pipefail

cd "$(git rev-parse --show-toplevel)"
SK=skills/orbis-terrae/scripts

if ! command -v uv >/dev/null 2>&1; then
  pip install --quiet uv || curl -LsSf https://astral.sh/uv/install.sh | sh
  export PATH="$HOME/.local/bin:$PATH"
fi

# Warm uv's cache with every script's dependencies, so the agent phase doesn't need to download them.
for s in board clues patterns regions sun geo pose exif imgprep evidence ocr intake revimg tiles gsv terrain osm poi; do
  uv run "$SK/$s.py" --help >/dev/null 2>&1 || echo "warn: $s.py --help failed during setup"
done

# Browser for reverse image search (Yandex/Baidu/Bing).
uvx playwright install --with-deps chromium || echo "warn: Chromium not installed; intake.py will need --no-rev"

if [ "${ORBIS_TERRAE_ML:-0}" = "1" ]; then
  uv run "$SK/sat_scan.py" --help >/dev/null 2>&1 || true
  uv run "$SK/match.py" --help >/dev/null 2>&1 || true
fi

uv run "$SK/doctor.py" || true
echo "orbis-terrae setup done"
