set -x
s=skills/orbis-terrae/scripts
for stamp in 2026-03-20T14:00:00+02:00 2026-03-20T12:00:00+00:00; do
uv run "$s/sun.py" compass --time "$stamp" --at 40,-3 --sun-x 500 --width 1000
done
uv run "$s/poi.py" Road --sources osmm
uv run "$s/gazetteer.py" cost --bbox 0,179.99,0.01,-179.99 --zoom 17
