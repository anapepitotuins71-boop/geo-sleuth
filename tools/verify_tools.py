#!/usr/bin/env python3
"""Run every tool of the skill on real inputs and write a report of what works.

Each check runs one tool (a script or one of its subcommands) in a throw-away folder, on the sample photos of `casos/`, and passes only
when the command exits 0, prints what it should and creates the files it should. The report keeps four levels apart, so a tool that was
only started is never counted as a tool that was tested:

  OK       ran on real data and produced the expected output (and the expected files)
  START    only `--help` / import was run: it starts, its behaviour was not exercised here (needs a browser, ~2 GB of models, or writes data)
  FAIL     ran and broke
  SKIP     not run (`--no-network`, or `--heavy` not given)

Usage:  python3 tools/verify_tools.py [--no-network] [--heavy] [--only id,id] [--out-dir informes]
Writes: <out-dir>/verificacion.json and <out-dir>/INFORME-HERRAMIENTAS.md
"""
from __future__ import annotations

import argparse
import json
import math
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SKILL = ROOT / "skills" / "orbis-terrae"
SCRIPTS = SKILL / "scripts"
PHOTO = ROOT / "casos" / "ladera-pizarra" / "photo.jpg"
STREET = ROOT / "casos" / "atardecer" / "photo.jpg"
UV = shutil.which("uv") or "uv"


def synth_pose_spec(work: Path) -> None:
    """A camera and six points with known pixels (the same construction as tests/test_pose.py), for `pose.py solve`."""
    sys.path.insert(0, str(SCRIPTS))
    import numpy as np
    import pose
    lat0, lon0 = 30.0, 120.0
    kx, ky = pose._frame(lat0)
    truth = np.array([0.0, 0.0, 12.0, 20.0, -5.0, 0.0, 800.0])
    enu = np.array([[-60, 220, 0], [40, 260, 25], [90, 180, 5], [-20, 140, 15], [10, 320, 40], [-90, 300, 8]], float)
    uv, _ = pose.project(truth, enu, 1000, 750)
    spec = {"image_size": [1000, 750], "frame": "stored", "fix": ["roll", "hfov"],
            "init": {"at": [lat0, lon0], "height": 12, "heading": 0, "pitch": 0, "hfov": 2 * math.degrees(math.atan(500 / 800))},
            "points": [{"name": f"P{i}", "ll": [lat0 + n / ky, lon0 + e / kx], "h": u, "px": [float(x), float(y)]}
                       for i, ((e, n, u), (x, y)) in enumerate(zip(enu, uv))]}
    (work / "pose_spec.json").write_text(json.dumps(spec))


def write_evidence_spec(work: Path) -> None:
    (work / "ev_spec.json").write_text(json.dumps({
        "map": "area.jpg", "width": 900, "camera": [40.4168, -3.7038], "heading": 60, "hfov": 60, "range_m": 150,
        "labels": [{"at": [40.4170, -3.7030], "text": "target", "color": "#ffdd55"}]}))


def write_geojson(work: Path) -> None:
    (work / "points.json").write_text(json.dumps({"a": [40.4168, -3.7038], "b": [40.4172, -3.7030]}))
    (work / "pose_points.json").write_text(json.dumps({"p": [30.0006, 120.0004]}))


def write_scale_input(work: Path) -> None:
    (work / "pose_cands.json").write_text(json.dumps({"here": [30.0, 120.0]}))


# id, tool, what it is for, steps (each a list of args after `uv run <script>`; (script, args...) for other scripts), expectations
# expect: regexes on stdout+stderr; files: paths that must exist and be non-empty afterwards
def checks() -> list[dict]:
    P, S = "photo.jpg", "street.jpg"
    C = []

    def add(id, tool, what, steps, expect=(), files=(), net=False, heavy=False, level="OK", timeout=240, prep=None):
        C.append(dict(id=id, tool=tool, what=what, steps=steps, expect=list(expect), files=list(files), net=net, heavy=heavy,
                      level=level, timeout=timeout, prep=prep))

    def ocr_inputs(work):
        (work / "intake.json").write_text(json.dumps({"ocr": [{"text": "Praza Maior"}]}), encoding="utf-8")

    add("osm-ocr", "osm.py ocr", "build a local OCR query without contacting Overpass",
        [["board.py", "init", "--photo", P], ["board.py", "add", "Test", "--level", "city", "--bbox", "42,-8,42.01,-7.99"],
         ["osm.py", "ocr", "intake.json", "--candidate", "Test", "--dry-run", "--json", "--out", "query.json"]],
        expect=[r'"planned"', "addr:street", "42.01"], files=["query.json"], prep=ocr_inputs)
    add("exif-check", "exif.py --check", "list metadata checks, omissions and conflicts",
        [["exif.py", P, "--check"]], expect=['"checked":', '"issues":', '"skipped":'])
    add("provenance", "board.py provenance", "detect reused content across clues",
        [["board.py", "init", "--photo", P],
         ["board.py", "clue", "one", "--kind", "text", "--status", "read", "--file", P],
         ["board.py", "clue", "two", "--kind", "text", "--status", "read", "--file", P],
         ["board.py", "provenance", "--json"]],
        expect=[r'"shared": \[\["K1", "K2"\]\]', r'[a-f0-9]{64}'], files=["board.json"])

    # ---- board
    add("board", "board.py", "candidate board: init, clue, rank, next, check, report",
        [["board.py", "init", "--photo", P], ["board.py", "clue", "yellow centre line seen", "--kind", "markings", "--status", "observed"],
         ["board.py", "country", "es"], ["board.py", "rank"], ["board.py", "next"], ["board.py", "check"], ["board.py", "log"]],
        expect=[r"K1"], files=["board.json"])
    add("board-apply", "board.py apply / pattern", "lookup tables and visual patterns become candidates and capped evidence",
        [["board.py", "init", "--photo", P], ["board.py", "apply", "--kind", "calling-code", "--value", "+34"],
         ["board.py", "pattern", "plate-mercosur", "--file", P], ["board.py", "rank"]], expect=[r"(?i)spain|ES|brazil"], files=["board.json"])
    # ---- clues / regions / patterns
    add("clues", "clues.py", "calling codes, driving side, overseas territories, plates and area codes",
        [["clues.py", "lookup", "calling-code", "+594"], ["clues.py", "lookup", "territories", "France", "--continent", "South America"]],
        expect=[r"(?i)guiana"])
    add("regions", "regions.py", "country packs: list, show, lint",
        [["regions.py", "list"], ["regions.py", "show", "es"], ["regions.py", "lint"]], expect=[r"(?i)\bes\b"])
    add("patterns", "patterns.py", "visual pattern catalogue: checklist, search, show, match, country (now with walls, floors, ground and light)",
        [["patterns.py", "list", "--category", "walls"], ["patterns.py", "checklist", "--category", "light"],
         ["patterns.py", "search", "whitewashed"], ["patterns.py", "show", "floor-calcada-portuguesa"],
         ["patterns.py", "match", "plate-mercosur", "wall-azulejo-facade"], ["patterns.py", "country", "pt"]],
        expect=[r"(?i)whitewashed|azulejo"])
    # ---- exif / imgprep
    add("exif", "exif.py", "metadata, capture time, focal length", [["exif.py", P]], expect=[r'"size"|size'])
    add("imgprep", "imgprep.py", "zoom, edges, variants, grid, piers",
        [["imgprep.py", "zoom", P, "--box", "400,300,900,600", "--scale", "2", "--out", "z.png"],
         ["imgprep.py", "edges", P, "--out-dir", "edges"], ["imgprep.py", "variants", P, "--box", "300,100,1200,900", "--out-dir", "v"],
         ["imgprep.py", "grid", P, "--rows", "2", "--cols", "2", "--out-dir", "tiles"]], files=["z.png", "edges", "v", "tiles"])
    # ---- geometry
    add("geo", "geo.py", "coordinates, bearing, destination point, distance from pixels, intersection",
        [["geo.py", "bearing", "40.4168,-3.7038", "40.4170,-3.7030"], ["geo.py", "dest", "40.4168,-3.7038", "--bearing", "47", "--dist", "120"],
         ["geo.py", "range", "--real", "55", "--pixels", "195", "--image-width", "1279", "--hfov", "53"],
         ["geo.py", "convert", "--from", "wgs", "--to", "gcj", "39.9042", "116.4074"]], expect=[r"\d"])
    add("pose", "pose.py", "camera position from points of known location: solve",
        [["pose.py", "solve", "pose_spec.json", "--search-radius", "200"]], expect=[r"(?i)height|heading|rms"], prep=synth_pose_spec)
    add("pose-check", "pose.py check", "score candidate camera positions",
        [["pose.py", "check", "pose_spec.json", "--cands", "pose_cands.json"]], expect=[r"(?i)here|chi|rms"],
        prep=lambda w: (synth_pose_spec(w), write_scale_input(w)))
    # ---- sun and seasons
    add("sun-pos", "sun.py pos / ratio / compass", "sun position, shadow ratio, heading from the sun in the frame",
        [["sun.py", "pos", "--at", "40.4,-3.7", "--time", "2025-06-21T12:00", "--tz", "Europe/Madrid"], ["sun.py", "ratio", "--shadow", "1.2"],
         ["sun.py", "compass", "--at", "40.4,-3.7", "--tz", "Europe/Madrid", "--sun-x", "2600", "--width", "4032", "--x", "1500"]],
        expect=[r"(?i)elev|azimuth"])
    add("sun-locate", "sun.py when / facing / dish", "the sun conditions back to a time of day, a heading, a satellite longitude",
        [["sun.py", "when", "--at", "40.4,-3.7", "--date", "2025-06-21", "--tz", "Europe/Madrid", "--elev", "40", "--shadow-bearing", "90", "--az-tol", "15"],
         ["sun.py", "facing", "--at", "40.4,-3.7", "--time", "2025-06-21T17:00", "--tz", "Europe/Madrid", "--lit", "left", "--shaded", "right"],
         ["sun.py", "dish", "--at", "31.23,121.47", "--sat", "92.2"]], expect=[r"\d{2}:\d{2}", r"(?i)heading", r"(?i)azimuth|elevation"])
    add("sun-overlay", "sun.py overlay", "sun, its path (and the solstices) drawn over the photo",
        [["sun.py", "overlay", "--image", P, "--at", "41.65,-1.85", "--time", "2024-10-12T17:30", "--tz", "Europe/Madrid", "--heading", "235",
          "--hfov", "66", "--horizon-row", "520", "--seasons", "--out", "overlay.png"]], files=["overlay.png"], expect=[r"sun at pixel"])
    add("sun-reflect", "sun.py reflect / panel", "glare in glass, glitter path on water, solar-panel tilt",
        [["sun.py", "reflect", "--at", "40.4,-3.7", "--time", "2025-06-20T17:30", "--tz", "Europe/Madrid", "--wall-normal", "250"],
         ["sun.py", "reflect", "--at", "36.7,-4.4", "--time", "2025-08-01T19:40", "--tz", "Europe/Madrid", "--water"],
         ["sun.py", "panel", "--tilt", "35", "--facing", "180"]], expect=[r"(?i)glass|glitter|latitude"])
    add("season-table", "season.py table", "month by month: noon elevation, day length, cues", [["season.py", "table", "--at", "41.6,-1.9"]],
        expect=[r"(?i)noon elev"])
    add("season-date", "season.py date / check", "season from the sun and the vegetation",
        [["season.py", "date", "--at", "41.6,-1.9", "--noon-shadow", "1.4", "--cue", "bare-trees"],
         ["season.py", "date", "--at", "40,0", "--day-length", "14"], ["season.py", "check", "--at", "-34.6,-58.4", "--cue", "snow", "--cue", "bare-trees"]],
        expect=[r"(?i)declination|day length|months"])
    # ---- measure
    add("measure-survey", "measure.py survey", "THE FIRST STEP of every photo: horizon, camera height, focal range, ground distances with assumptions",
        [["measure.py", "survey", "--image", S, "--source", "streetview", "--horizon-row", "760", "--out-dir", "svy"]], expect=[r"FIRST MEASUREMENTS", r"ground at row"],
        files=["svy/survey.json", "svy/survey.png"])
    add("measure-camheight", "measure.py camheight", "camera height from the photographer's stature (1.60 m → ~1.4 m with a phone)",
        [["measure.py", "camheight", "--person-height", "1.60", "--posture", "phone", "--out", "ch.png"]], expect=[r"1\.4"], files=["ch.png"])
    add("measure-ground", "measure.py ground", "distance to ground points in m / km / ft / mi with an error",
        [["measure.py", "ground", "--image", P, "--hfov", "66", "--person-height", "1.6", "--horizon-row", "430", "--point", "800,900",
          "--point", "800,650", "--out", "ground.png", "--json", "ground.json"]], expect=[r"point 1.*m"], files=["ground.png", "ground.json"])
    add("measure-rings", "measure.py rings", "distance rings over the photo",
        [["measure.py", "rings", "--image", P, "--hfov", "66", "--person-height", "1.6", "--horizon-row", "430", "--out", "rings.png"]],
        expect=[r"rings:"], files=["rings.png"])
    add("measure-depth", "measure.py depth", "ground depth map with scale bar",
        [["measure.py", "depth", "--image", P, "--hfov", "66", "--person-height", "1.6", "--horizon-row", "430", "--out", "depth.png"]],
        expect=[r"depth:"], files=["depth.png"])
    add("measure-scale", "measure.py scale", "metres per pixel from a reference, then other lengths",
        [["measure.py", "scale", "--image", P, "--ref", "780,990,1040,990", "--ref-m", "1.0", "--measure", "300,820,1300,820", "--out", "scale.png"]],
        expect=[r"segment 1"], files=["scale.png"])
    add("measure-range", "measure.py range / height", "distance from a known height, height from distance, from the ground plane, from a shadow",
        [["measure.py", "range", "--image", P, "--object-height", "1.75", "--top", "1020,1000", "--bottom", "1020,1190", "--hfov", "66", "--out", "range.png"],
         ["measure.py", "height", "--image", P, "--ground-plane", "--person-height", "1.6", "--horizon-row", "430", "--top", "520,505",
          "--bottom", "520,540", "--out", "height.png"], ["measure.py", "height", "--shadow-m", "10", "--sun-elev", "45", "--out", "shadow.png"]],
        expect=[r"height"], files=["range.png", "height.png", "shadow.png"])
    add("measure-horizon", "measure.py horizon", "distance to the horizon and the hidden part of a far target",
        [["measure.py", "horizon", "--height", "1.7", "--target-height", "100", "--distance", "20km", "--out", "horizon.png"]],
        expect=[r"horizon at"], files=["horizon.png"])
    add("measure-horizon-find", "measure.py horizon-find", "horizon row and roll found in the photo (and an honest refusal when it is only a skyline)",
        [["measure.py", "horizon-find", "--image", S, "--out", "hf.png"]], expect=[r"horizon row"], files=["hf.png"])
    add("measure-vanishing", "measure.py vanishing", "horizon, roll and focal length from lines parallel in the world",
        [["measure.py", "vanishing", "--image", S, "--line", "340,885,650,797", "--line", "0,1030,600,830", "--out", "vp.png"]],
        expect=[r"vanishing point"], files=["vp.png"])
    add("measure-bearing", "measure.py bearing", "bearing, elevation, angle between objects and distance from a known width",
        [["measure.py", "bearing", "--image", P, "--hfov", "66", "--heading", "245", "--horizon-row", "430", "--point", "300,400", "--point", "1300,420",
          "--known-width", "50", "--out", "bearing.png"]], expect=[r"bearing"], files=["bearing.png"])
    # ---- documents / maps (network)
    add("tiles", "tiles.py fetch / px2ll", "satellite mosaic of a place, pixel → lat/lon",
        [["tiles.py", "fetch", "40.4168,-3.7038", "--zoom", "17", "--radius", "1", "--out", "area.jpg"], ["tiles.py", "px2ll", "area.jpg", "--px", "100,100"]],
        files=["area.jpg"], net=True)
    add("evidence", "evidence.py", "evidence image: camera, heading wedge and labels on satellite imagery",
        [["tiles.py", "fetch", "40.4168,-3.7038", "--zoom", "17", "--radius", "1", "--out", "area.jpg"], ["evidence.py", "ev_spec.json", "--out", "evidence.jpg"]],
        files=["evidence.jpg"], net=True, prep=write_evidence_spec)
    add("terrain", "terrain.py elev / view", "elevation and a rendered skyline from a camera position",
        [["terrain.py", "elev", "--at", "40.4168,-3.7038"], ["terrain.py", "view", "--at", "40.9,-4.0", "--heading", "180", "--hfov", "60", "--range", "20000", "--out", "view.png"]],
        files=["view.png"], net=True, timeout=400)
    add("osm", "osm.py find", "OpenStreetMap features in a bounding box (Overpass)",
        [["osm.py", "find", "--bbox", "40.4150,-3.7060,40.4185,-3.7020", '["amenity"]']], net=True, timeout=300)
    add("gazetteer", "gazetteer.py info", "administrative areas from OpenStreetMap", [["gazetteer.py", "info", "Madrid"]], net=True, timeout=300)
    add("poi", "poi.py", "place names to coordinates", [["poi.py", "Plaza Mayor", "--city", "Madrid", "--region", "es", "--out", "pois.json"]], net=True, timeout=300)
    add("gsv", "gsv.py near", "nearest street-view panorama", [["gsv.py", "near", "40.4155,-3.7074", "--radius", "60"]], net=True, timeout=300)
    add("doctor", "doctor.py", "environment self-check", [["doctor.py", "--network"]], net=True, timeout=300)
    add("ocr", "ocr.py", "text in the photo (RapidOCR / Tesseract)", [["ocr.py", S, "--out", "ocr.json"]], files=["ocr.json"], timeout=900, heavy=True)
    add("intake", "intake.py", "metadata + OCR + reverse search in one command (reverse search off here)",
        [["intake.py", P, "--out-dir", "intake", "--no-rev", "--board", "board.json"]], files=["intake/intake.json"], timeout=900, heavy=True)
    add("sat-presets", "sat_scan.py presets", "list the satellite-scan presets (no model download)", [["sat_scan.py", "presets"]], expect=[r"(?i)track|stadium"], timeout=600)
    add("revimg-query", "revimg.py --query", "keyword web search through a real headless browser (text only, no photo is sent)",
        [["revimg.py", "--query", "plaza mayor madrid", "--text-engines", "bingintl", "--out-dir", "q"]], net=True, timeout=300,
        files=["q"])
    add("baidu-near", "baidu_pano.py near", "nearest Baidu panorama (Beijing)", [["baidu_pano.py", "near", "39.9042,116.4074"]], net=True, timeout=200)
    # ---- only started (need a browser, models, or write shared data)
    for tool, what, why in (
            ("revimg.py", "reverse image search (Baidu, Yandex): the photo-upload mode", "uploads the photo to search engines: only the text mode is run above"),
            ("sat_scan.py", "rank satellite cells with CLIP", "downloads PyTorch and ~2 GB of model weights"),
            ("match.py", "rank street-view images against the photo (DINOv2 + SIFT)", "downloads PyTorch and ~2 GB of model weights"),
            ("refresh.py", "rebuild the data tables from their sources", "writes into data/ from the network")):
        add("start-" + tool.split(".")[0], tool, what, [[tool, "--help"]], level="START", timeout=300)
    return C


def run_check(c: dict, work_root: Path, env: dict, no_network: bool, heavy: bool) -> dict:
    r = {"id": c["id"], "tool": c["tool"], "what": c["what"], "net": c["net"], "level": c["level"]}
    if c["net"] and no_network:
        return {**r, "status": "SKIP", "note": "needs network (--no-network)"}
    if c["heavy"] and not heavy:
        return {**r, "status": "SKIP", "note": "heavy (models / long): run with --heavy"}
    work = work_root / c["id"]
    work.mkdir(parents=True)
    shutil.copy(PHOTO, work / "photo.jpg")
    shutil.copy(STREET, work / "street.jpg")
    if c["prep"]:
        c["prep"](work)
    out_all, t0, cmds = "", time.time(), []
    for step in c["steps"]:
        cmd = [UV, "run", str(SCRIPTS / step[0]), *step[1:]]
        cmds.append("uv run " + " ".join([step[0], *[(f'"{a}"' if " " in a or a.startswith("[") else a) for a in step[1:]]]))
        try:
            p = subprocess.run(cmd, cwd=work, env=env, capture_output=True, text=True, timeout=c["timeout"])
        except subprocess.TimeoutExpired:
            return {**r, "status": "FAIL", "note": f"timeout after {c['timeout']} s in: {cmds[-1]}", "seconds": round(time.time() - t0, 1), "commands": cmds}
        out_all += p.stdout + p.stderr
        if p.returncode != 0:
            tail = (p.stderr or p.stdout).strip().splitlines()[-3:]
            return {**r, "status": "FAIL", "note": f"exit {p.returncode} in `{cmds[-1]}`: " + " | ".join(tail)[:300],
                    "seconds": round(time.time() - t0, 1), "commands": cmds}
    miss = [rx for rx in c["expect"] if not re.search(rx, out_all)]
    gone = [f for f in c["files"] if not (work / f).exists() or ((work / f).is_file() and (work / f).stat().st_size == 0)]
    status = "FAIL" if (miss or gone) else c["level"]
    note = ""
    if miss:
        note += "output missing /" + "/, /".join(miss) + "/. "
    if gone:
        note += "files missing: " + ", ".join(gone)
    first = next((ln.strip() for ln in out_all.splitlines() if ln.strip() and not ln.startswith(("Installed", "Downloading", "Resolved", "Prepared"))), "")
    return {**r, "status": status, "note": note.strip() or first[:200], "seconds": round(time.time() - t0, 1), "commands": cmds,
            "files": c["files"]}


def run_unit_tests(env: dict) -> list[dict]:
    out = []
    for t in sorted((SKILL / "tests").glob("test_*.py")):
        t0 = time.time()
        try:
            p = subprocess.run([UV, "run", str(t)], capture_output=True, text=True, timeout=900, env=env, cwd=SKILL)
            txt = p.stderr + p.stdout
            m = re.search(r"Ran (\d+) tests? in", txt)
            out.append({"file": t.name, "tests": int(m.group(1)) if m else None, "ok": p.returncode == 0 and bool(re.search(r"\nOK", txt)),
                        "seconds": round(time.time() - t0, 1)})
        except subprocess.TimeoutExpired:
            out.append({"file": t.name, "tests": None, "ok": False, "seconds": 900})
    return out


ICON = {"OK": "✅", "START": "🟡", "FAIL": "⛔", "SKIP": "⏭"}


def write_report(results: list[dict], unit: list[dict], out_dir: Path) -> None:
    n = {k: sum(1 for r in results if r["status"] == k) for k in ICON}
    tools_ok = sorted({r["tool"] for r in results if r["status"] == "OK"})
    lines = [f"# Informe de herramientas de orbis-terrae ({time.strftime('%Y-%m-%d')})", "",
             "Cada herramienta se ejecutó de verdad en una carpeta temporal con las fotos de `casos/` (`tools/verify_tools.py`). "
             "Se da por buena solo si termina bien, imprime lo esperado y crea los archivos esperados.", "",
             f"**Resumen:** {n['OK']} herramientas probadas con datos reales ✅ · {n['START']} que solo arrancan 🟡 · {n['FAIL']} que fallan ⛔ · {n['SKIP']} sin probar ⏭ "
             f"(de {len(results)} revisadas). Pruebas unitarias: {sum(1 for u in unit if u['ok'])}/{len(unit)} archivos en verde, "
             f"{sum(u['tests'] or 0 for u in unit)} tests.", "",
             "Leyenda: ✅ ejecutada con datos y verificada · 🟡 solo se comprobó que arranca (`--help`): necesita navegador, ~2 GB de modelos o escribe datos · "
             "⛔ falló · ⏭ no se ejecutó.", "", "## Herramientas revisadas", "",
             "| # | Herramienta | Para qué sirve | Resultado | Seg. | Evidencia |", "|---|---|---|---|---|---|"]
    for i, r in enumerate(results, 1):
        ev = r.get("note", "").replace("|", "/").replace("\n", " ")
        lines.append(f"| {i} | `{r['tool']}` | {r['what']} | {ICON[r['status']]} {r['status']} | {r.get('seconds', '')} | {ev[:140]} |")
    lines += ["", "## Pruebas unitarias del repositorio", "", "| Archivo | Tests | Resultado | Seg. |", "|---|---|---|---|"]
    for u in unit:
        lines.append(f"| `{u['file']}` | {u['tests']} | {'✅ OK' if u['ok'] else '⛔ FALLA'} | {u['seconds']} |")
    lines += ["", "## Comandos probados", ""]
    for r in results:
        if r.get("commands"):
            lines.append(f"- **{r['tool']}**: " + "; ".join(f"`{c}`" for c in r["commands"]))
    extra = out_dir / "revision-independiente.md"
    if extra.exists():
        lines += ["", extra.read_text().rstrip()]
    (out_dir / "INFORME-HERRAMIENTAS.md").write_text("\n".join(lines) + "\n")
    (out_dir / "verificacion.json").write_text(json.dumps({"results": results, "unit_tests": unit, "tools_ok": tools_ok}, indent=1, ensure_ascii=False))


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--no-network", action="store_true")
    ap.add_argument("--heavy", action="store_true", help="also run OCR and intake (install RapidOCR, several minutes)")
    ap.add_argument("--only", help="comma-separated check ids")
    ap.add_argument("--skip-unit", action="store_true")
    ap.add_argument("--out-dir", type=Path, default=ROOT / "informes")
    a = ap.parse_args()
    a.out_dir.mkdir(parents=True, exist_ok=True)
    env = {**os.environ, "CLAUDE_SKILL_DIR": str(SKILL)}
    only = set(a.only.split(",")) if a.only else None
    results = []
    with tempfile.TemporaryDirectory(prefix="orbis-verify-") as tmp:
        for c in checks():
            if only and c["id"] not in only:
                continue
            r = run_check(c, Path(tmp), env, a.no_network, a.heavy)
            if r["status"] == "FAIL" and c["net"]:                      # public services have transient errors (502, timeouts): one retry, said openly
                time.sleep(8)
                shutil.rmtree(Path(tmp) / c["id"], ignore_errors=True)
                first = r["note"]
                r = run_check(c, Path(tmp), env, a.no_network, a.heavy)
                if r["status"] != "FAIL":
                    r["note"] = f"passed on the 2nd try (1st: {first[:90]})"
            results.append(r)
            print(f"{ICON[r['status']]} {c['id']:<22} {r['status']:<5} {r.get('seconds', ''):>6}  {r.get('note', '')[:110]}", flush=True)
    unit = [] if a.skip_unit else run_unit_tests(env)
    for u in unit:
        print(("✅" if u["ok"] else "⛔"), u["file"], u["tests"])
    write_report(results, unit, a.out_dir)
    print(f"\nwrote {a.out_dir}/INFORME-HERRAMIENTAS.md")
    sys.exit(1 if any(r["status"] == "FAIL" for r in results) or any(not u["ok"] for u in unit) else 0)


if __name__ == "__main__":
    main()
