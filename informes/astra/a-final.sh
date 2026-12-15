set -eu
d=informes/astra
export OPENBLAS_NUM_THREADS=1
python3 "$d/bugs.py" > "$d/bugs.md"
bash "$d/repro-tests.sh" > "$d/repro-tests-final.log" 2>&1
CONTROLS=1 uv run "$d/matriz.py" > "$d/control-a.jsonl"
uv run "$d/matriz.py" > "$d/matriz-a.jsonl"
uv run "$d/transport.py" > "$d/transport-a.jsonl"
uv run "$d/browser_matrix.py" > "$d/browser-a.jsonl"
python3 "$d/matrix_report.py" a > "$d/matriz.md"
bash "$d/compat.sh" > "$d/compat-a.log" 2>&1
grep -E '^FAIL|^ERROR' "$d/compat-a.log" && exit 1
echo "All checks passed"
