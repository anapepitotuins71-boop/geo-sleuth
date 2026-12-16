set -o pipefail
export CLAUDE_SKILL_DIR="$(git rev-parse --show-toplevel)/skills/orbis-terrae"
d=informes/astra
uv run "$CLAUDE_SKILL_DIR/scripts/doctor.py" --network 2>&1 | tee "$d/doctor-$1.log"
echo doctor=$?
(cd skills/orbis-terrae && for t in tests/test_*.py; do echo "$t"; uv run "$t" || echo "FAILED $t"; done) 2>&1 | tee "$d/tests-$1.log"
python3 tools/verify_tools.py --heavy --out-dir "$d/$1" 2>&1 | tee "$d/verify-$1.log"
echo verify=$?
uv run skills/orbis-terrae/scripts/regions.py lint 2>&1 | tee "$d/lint-$1.log"
echo lint=$?
python3 tools/test_platform_packs.py 2>&1 | tee "$d/packs-$1.log"
echo packs=$?
