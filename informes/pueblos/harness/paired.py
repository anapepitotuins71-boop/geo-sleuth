#!/usr/bin/env python3
"""Paired comparison of two graded runs (grade-*.txt from make_blind_benchmark --grade), optionally excluding ids.

usage: paired.py BEFORE.txt AFTER.txt [--skip t18,t37]"""
import re
import sys

skip = set(sys.argv[sys.argv.index("--skip") + 1].split(",")) if "--skip" in sys.argv else set()


def load(p):
    rows = {}
    for line in open(p):
        m = re.match(r"\s+(t\d+)\terror_km=([\d.]+)\tr50=(\S+)\tr80=(\S+)\tr95=(\S+)", line)
        if m:
            rows[m[1]] = (float(m[2]), float(m[3]), float(m[4]), float(m[5]))
    return rows


b, a = load(sys.argv[1]), load(sys.argv[2])
ids = [t for t in sorted(b) if t in a and t not in skip]
n = len(ids)
print(f"n={n} (skipped {sorted(skip)})")
for lab, rows in (("before", b), ("after", a)):
    line = f"{lab:7s}"
    for k in (25, 200, 750):
        line += f" <{k}: {sum(rows[t][0] <= k for t in ids):2d}"
    for i, q in ((1, 50), (2, 80), (3, 95)):
        line += f"  r{q}: {sum(rows[t][0] <= rows[t][i] for t in ids):2d}"
    med = sorted(rows[t][2] for t in ids)[n // 2]
    line += f"  med_r80={med:.0f}"
    print(line)
better = sum(a[t][0] < b[t][0] * 0.8 for t in ids)
worse = sum(a[t][0] > b[t][0] * 1.25 for t in ids)
print(f"after closer by >20 %: {better}; farther by >25 %: {worse}; similar: {n - better - worse}")
cross = [t for t in ids if (a[t][0] <= 200) != (b[t][0] <= 200)]
print("200-km flips:", ", ".join(f"{t} {b[t][0]:.0f}->{a[t][0]:.0f}" for t in cross))
