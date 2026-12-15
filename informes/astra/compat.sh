set -eu
uv run --no-project --python 3.10 informes/astra/compat.py
cd skills/orbis-terrae
for t in tests/test_*.py; do
    if [ "$t" = tests/test_match.py ]; then echo "Skipping extra torch install" ; continue; fi
    echo "$t"; uv run --python 3.10 "$t" || echo "FAILED $t"
done
