#!/usr/bin/env python3
"""Run prior.py (from a given skill copy) on every obs/<id>.json and write <out>/<id>.prior.json (+ .cells.npz).

usage: run_prior.py --obs DIR --skill SKILL_DIR --out DIR [--extra "--source streetview"]
Measurement harness for the pueblos session (not part of the skill)."""
import argparse
import json
import shlex
import subprocess
from pathlib import Path

ONE = ("driving_side", "relief", "road_type", "guardrail", "pylon", "setting", "continent", "hemisphere")
MANY = ("flora", "phenology", "lithology", "soil_color", "pattern", "climate")


def flags(pf: dict) -> list[str]:
    out = []
    for k in ONE:
        v = pf.get(k)
        if v:
            out += [f"--{k.replace('_', '-')}", str(v)]
    for k in MANY:
        vals = pf.get(k) or pf.get(k + "s") or []
        if isinstance(vals, str):
            vals = [vals]
        for v in vals:
            if v:
                out += [f"--{k.replace('_', '-')}", str(v)]
    if pf.get("coastal"):
        out.append("--coastal")
    if pf.get("month"):
        out += ["--month", str(pf["month"])]
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--obs", required=True)
    ap.add_argument("--skill", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--extra", default="")
    ap.add_argument("--script", default="prior.py")
    a = ap.parse_args()
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    for f in sorted(Path(a.obs).glob("t*.json")):
        o = json.loads(f.read_text())
        pf = o.get("prior_flags") or {}
        cmd = ["uv", "run", str(Path(a.skill) / "scripts" / a.script), "compute", *flags(pf), *shlex.split(a.extra),
               "--out", str(out / f"{f.stem}.prior.json")]
        p = subprocess.run(cmd, capture_output=True, text=True)
        status = "ok" if p.returncode == 0 else f"FAIL {p.returncode}: {p.stderr.strip()[-300:]}"
        print(f.stem, status, " ".join(cmd[3:-2]))
        (out / f"{f.stem}.cmd.txt").write_text(" ".join(shlex.quote(c) for c in cmd) + "\n" + p.stdout[-3000:] + p.stderr[-2000:])


if __name__ == "__main__":
    main()
