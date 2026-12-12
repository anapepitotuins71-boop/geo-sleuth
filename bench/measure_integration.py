"""Reproduce the two offline country rankings from the frozen observation file."""

import json
from pathlib import Path
import sys
import tempfile
import subprocess

ROOT = Path(__file__).resolve().parents[1] / "skills/orbis-terrae"
sys.path.insert(0, str(ROOT / "scripts"))
import patterns


def rankings(cases):
    sides = json.loads((patterns.DATA / "driving_side.json").read_text())
    for case in cases:
        features = case["features"]
        ids = [x for values in features.values() for x in values if patterns.get_or_none(x)]
        side = next((x for x in features.get("vehicles", []) if x in ("left", "right")), None)
        before = [
            r["code"]
            for r in patterns.match(ids)["ranking"]
            if not side or sides.get(r["name"], {}).get("side", side) == side
        ][:3]
        with tempfile.TemporaryDirectory() as d:
            inp = Path(d) / "features.json"
            inp.write_text(json.dumps(features))
            out = subprocess.check_output(
                [sys.executable, ROOT / "scripts/analyze.py", inp, "--board", Path(d) / "board.json"]
            )
        result = json.loads(out)
        yield case, before, [r["code"] for r in result["ranking"]], result["tied_first"]


if __name__ == "__main__":
    cases = json.loads((ROOT / "tests/integration_cases.json").read_text())
    rows = list(rankings(cases))
    for label, subset in [
        ("Total", rows),
        ("Mínimos o engañosos", [r for r in rows if r[0]["minimal_or_misleading"]]),
    ]:
        for idx, method in [(1, "antes"), (2, "después")]:
            for n in (1, 3):
                hits = sum(r[0]["country"] in r[idx][:n] for r in subset)
                print(f"{label}, {method}, top {n}: {hits}/{len(subset)} ({100 * hits / len(subset):.1f} %)")
    print("\n| Caso | País | Antes | Después | Empatados en primera posición después |")
    print("|---|---|---|---|---|")
    for case, before, after, ties in rows:
        print(
            f"| {case['id']} | {case['country']} | {', '.join(before) or '∅'} | {', '.join(after)} | {ties} |"
        )
