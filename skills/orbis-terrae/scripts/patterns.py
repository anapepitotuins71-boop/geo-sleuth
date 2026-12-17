#!/usr/bin/env python3
# /// script
# requires-python = ">=3.10"
# dependencies = []
# ///
"""Visual pattern reading: designs you can recognize in a photo without reading a word, and the countries they point to.

The catalog (data/patterns.json) covers writing systems and diacritics, plate designs, roadside bollards, road-sign shapes
and colors, utility poles, road markings, post boxes and roof habits. Each entry says what to look for, which countries it
points to, how strong it is, when it misleads, and an image search to compare against. Nothing goes online.

  checklist [--category c]      what to look for in the photo, grouped by category (go through it with the edge crops)
  list [--category c]           one line per pattern: id, strength, countries
  search <words>                find pattern ids from a description ("yellow center line", "orange reflector")
  show <id>                     full entry
  match <id> [<id> ...]         combine several observed patterns into a country ranking (likelihood ratios multiply)
  country <cc|name>             what the catalog expects to see in a country: use it to write falsification conditions
  contrast <cc> <cc> [...]      what would tell the leading candidate countries apart (no-text scenes: look again for these)

Recording on the board: `board.py pattern <id> [<id> ...] --file crop.png` adds one observed clue per pattern and
country-level evidence (observed: likelihood ratio capped at 5, can rank but never exclude). Patterns of one category
(two bollard designs, two script hints) are related, so together they are capped at 5 per country too. Re-running a pattern
updates its clue; patterns that list few countries create those candidates first, so the order of ids doesn't matter.

Scoring (shared with board.py): listed countries strong 5 / medium 3 / weak 1.5; 'also' countries the square root of that;
'against' countries, and for a 'closed' pattern every other country, 1/3 (strong), 1/2 (medium), 1/1.5 (weak). Script patterns
are closed only with --official (seen on official/public signage or repeated): writing travels with restaurants and diaspora shops.
"""
from __future__ import annotations

import argparse
import json
import math
import re
import sys
import unicodedata
from pathlib import Path

DATA = Path(__file__).parent.parent / "data"
LR_FOR = {"strong": 5.0, "medium": 3.0, "weak": 1.5}
LR_AGAINST = {"strong": 3.0, "medium": 2.0, "weak": 1.5}
EXTRA_NAMES = {"XK": "Kosovo"}   # not in ISO 3166-1, so not in country_names.json

_CAT: dict | None = None
_NAMES: dict | None = None


def catalog() -> dict:
    global _CAT
    if _CAT is None:
        f = DATA / "patterns.json"
        if not f.exists():
            sys.exit(f"{f} not found: reinstall the skill folder")
        _CAT = json.loads(f.read_text(encoding="utf-8"))
    return _CAT


def patterns() -> list[dict]:
    return catalog()["patterns"]


def _names() -> dict:
    global _NAMES
    if _NAMES is None:
        f = DATA / "country_names.json"
        d = json.loads(f.read_text(encoding="utf-8")) if f.exists() else {}
        _NAMES = {"iso": d.get("iso3166") or {}, "aliases": d.get("aliases") or {}}
    return _NAMES


def country_name(code: str) -> str:
    return EXTRA_NAMES.get(code) or (_names()["iso"].get(code) or [code])[0]


def _fold(s: str) -> str:
    s = unicodedata.normalize("NFKD", s or "")
    return re.sub(r"[^a-z0-9]", "", "".join(ch for ch in s if not unicodedata.combining(ch)).lower())


def country_code(name: str) -> str | None:
    """ISO alpha-2 code for a code, English name or alias; None when unknown."""
    n = (name or "").strip().split(" (")[0]
    if not n:
        return None
    if len(n) == 2 and n.isalpha():
        up = n.upper()
        if up in _names()["iso"] or up in EXTRA_NAMES:
            return up
    n = _names()["aliases"].get(n, n)
    f = _fold(n)
    for code, names in list(_names()["iso"].items()) + [(k, [v]) for k, v in EXTRA_NAMES.items()]:
        if any(_fold(x) == f for x in names):
            return code
    return None


def get_or_none(pid: str) -> dict | None:
    return next((p for p in patterns() if p["id"] == pid), None)


def get(pid: str) -> dict:
    for p in patterns():
        if p["id"] == pid:
            return p
    close = [p["id"] for p in search(pid.replace("-", " "))][:5]
    sys.exit(f"No pattern '{pid}'." + (f" Did you mean: {', '.join(close)}?" if close else " `patterns.py search <words>` finds ids."))


def search(text: str) -> list[dict]:
    """Rank entries by how many query words they contain. A word is matched inside the entry's words, so it never spans two of
    them; letters such as ł, ß, ø, ъ, 止まれ, 한 are matched as written, Latin words also without accents."""
    words = [w for w in text.lower().split() if w.strip()]
    scored = []
    for p in patterns():
        raw = " ".join([p["id"], p["name"], p["look_for"], p["category"], p.get("within", "")]).lower()
        tokens = re.findall(r"\w+", raw)
        folded = [_fold(t) for t in tokens]
        hits = 0
        for w in words:
            fw = _fold(w)
            if any(w in t for t in tokens) or (fw and any(fw in t for t in folded if t)):
                hits += 1
        if hits:
            scored.append((hits, p))
    scored.sort(key=lambda t: -t[0])
    return [p for _, p in scored]


def closed(p: dict, official: bool = False) -> bool:
    """Does the closed list down-weight other countries? Writing is carried abroad (restaurants, diaspora shops, imported goods),
    so a script pattern counts as closed only when it was seen on official or public signage, or repeated across the scene."""
    return bool(p.get("closed")) and (p["category"] != "script" or official)


def weights(p: dict, universe: set[str] | None = None, official: bool = False) -> dict[str, float]:
    """Likelihood ratio per country code for one observed pattern. `universe`: the other countries a closed pattern down-weights."""
    s = p["strength"]
    w: dict[str, float] = {}
    for c in p.get("countries", []):
        w[c] = LR_FOR[s]
    for c in p.get("also", []):
        w.setdefault(c, math.sqrt(LR_FOR[s]))
    for c in p.get("against", []):
        w[c] = 1 / LR_AGAINST[s]
    if closed(p, official):
        for c in universe or ():
            w.setdefault(c, 1 / LR_AGAINST[s])
    return w


def match(ids: list[str], official: bool = False) -> dict:
    ps = [get(i) for i in dict.fromkeys(ids)]   # one observation counts once
    universe = {c for p in ps for c in p.get("countries", []) + p.get("also", []) + p.get("against", [])}
    score = {c: 1.0 for c in universe}
    support: dict[str, list[str]] = {c: [] for c in universe}
    oppose: dict[str, list[str]] = {c: [] for c in universe}
    for p in ps:
        for c, lr in weights(p, universe, official).items():
            score[c] *= lr
            (support if lr > 1 else oppose)[c].append(p["id"])
    ranking = sorted(universe, key=lambda c: (-score[c], c))
    return {"others_lr": 1.0, "official": official,
            "patterns": [{"id": p["id"], "name": p["name"], "strength": p["strength"], "closed": closed(p, official),
                          "within": p.get("within", "")} for p in ps],
            "ranking": [{"code": c, "name": country_name(c), "lr": round(score[c], 3), "support": support[c], "oppose": oppose[c]}
                        for c in ranking]}


def contrast(names: list[str], scripts: bool = False, min_ratio: float = 1.5) -> list[dict]:
    """Patterns whose sighting would move the candidate countries apart: the likelihood ratio (as `match` scores it, closed lists
    down-weighting the other candidates) differs by at least `min_ratio` between the best and the worst candidate. Sorted by
    that ratio. Scripts are left out by default: with readable writing the photo is not a no-text case."""
    codes = []
    for n in names:
        c = country_code(n)
        if not c:
            sys.exit(f"Unknown country '{n}': use the ISO code (ES, JP) or the English name")
        if c not in codes:
            codes.append(c)
    if len(codes) < 2:
        sys.exit("contrast needs at least two candidate countries")
    rows = []
    for p in patterns():
        if p["category"] == "script" and not scripts:
            continue
        w = weights(p, set(codes), official=True)
        lr = {c: w.get(c, 1.0) for c in codes}
        hi, lo = max(lr.values()), min(lr.values())
        if hi / lo < min_ratio:
            continue
        rows.append({"id": p["id"], "category": p["category"], "name": p["name"], "look_for": p["look_for"],
                     "strength": p["strength"], "ratio": round(hi / lo, 3), "lr": {c: round(v, 3) for c, v in lr.items()},
                     "favors": [c for c in codes if lr[c] == hi]})
    rows.sort(key=lambda r: (-r["ratio"], r["category"], r["id"]))
    return rows


def _fmt_countries(p: dict) -> str:
    out = ", ".join(p.get("countries", []))
    if p.get("also"):
        out += (" + also " if out else "also ") + ", ".join(p["also"])
    if p.get("against"):
        out += ("; " if out else "") + "against " + ", ".join(p["against"])
    return out + (" (closed)" if p.get("closed") else "")


def cmd_checklist(args) -> None:
    cats = catalog()["_meta"].get("categories", {})
    for cat, desc in cats.items():
        if args.category and cat != args.category:
            continue
        print(f"## {cat}: {desc}")
        for p in patterns():
            if p["category"] == cat:
                print(f"- [{p['id']}] {p['name']}: {p['look_for']}")
        print()
    print("Record each pattern you actually see: `board.py pattern <id> --file <zoomed crop>`. Seen but unsure → describe it with "
          "`board.py clue --status observed` instead; a wrong id is worse than none.")


def cmd_list(args) -> None:
    for p in patterns():
        if args.category and p["category"] != args.category:
            continue
        print(f"{p['id']:36} {p['strength']:6} {_fmt_countries(p)}")


def cmd_search(args) -> None:
    hits = search(" ".join(args.words))
    if not hits:
        print("No pattern matches; describe the object with `board.py clue --status observed` instead.")
    for p in hits[: args.limit]:
        print(f"{p['id']:36} {p['name']}  →  {_fmt_countries(p)}")


def cmd_show(args) -> None:
    p = get(args.id)
    if args.json:
        print(json.dumps(p, ensure_ascii=False, indent=1))
        return
    print(f"{p['id']}  [{p['category']}, {p['strength']}]  {p['name']}")
    print(f"  Look for: {p['look_for']}")
    print(f"  Points to: {', '.join(f'{c} {country_name(c)}' for c in p.get('countries', [])) or '—'}")
    for key, label in (("also", "Also (half weight)"), ("against", "Against")):
        if p.get(key):
            print(f"  {label}: {', '.join(f'{c} {country_name(c)}' for c in p[key])}")
    if p.get("closed") and p["category"] == "script":
        print("  Closed list only with --official (writing on official/public signs or repeated across the scene): then other country "
              "candidates are down-weighted. Without it the list is open: writing travels with restaurants and diaspora shops")
    elif p.get("closed"):
        print("  Closed list: other country candidates are down-weighted")
    if p.get("within"):
        print(f"  Within the country: {p['within']}")
    print(f"  Counterexamples: {p['counterexamples']}")
    if p.get("compare"):
        print(f"  Compare: image search \"{p['compare']}\" (replace <…>) and put the result next to your crop before recording")
    print(f"  Sources: {'; '.join(p.get('sources', []))}")


def cmd_match(args) -> None:
    if len(set(args.ids)) < len(args.ids):
        print("Repeated ids counted once: one observation is one piece of evidence.")
    r = match(args.ids, args.official)
    if args.json:
        print(json.dumps(r, ensure_ascii=False, indent=1))
        return
    print(f"{len(r['patterns'])} patterns: " + ", ".join(f"{p['id']} ({p['strength']})" for p in r["patterns"]))
    others_shown = False
    for row in r["ranking"][: args.limit]:
        if not others_shown and row["lr"] < 1:
            print("  -- every country not listed here ×1 --")
            others_shown = True
        line = f"  {row['code']} {row['name']:28} ×{row['lr']:<7g} for: {', '.join(row['support']) or '—'}"
        if row["oppose"]:
            line += f"  against: {', '.join(row['oppose'])}"
        print(line)
    if len(r["ranking"]) > args.limit:
        print(f"  … {len(r['ranking'])} countries in total; raise --limit")
    if not others_shown and len(r["ranking"]) <= args.limit:
        print("  -- every country not listed here ×1 --")
    skipped = [p["id"] for p in map(get, dict.fromkeys(args.ids)) if p.get("closed") and not closed(p, args.official)]
    if skipped:
        print(f"  Script patterns scored as open lists ({', '.join(skipped)}): pass --official if the writing is on official/public signs or repeated across the scene.")
    for p in r["patterns"]:
        if p["within"]:
            print(f"  {p['id']}: {p['within']}")
    print("Patterns are observations: they rank countries, they never exclude one. Countries no pattern mentions are left at ×1, not ruled out.")


def cmd_country(args) -> None:
    code = country_code(args.name)
    if not code:
        sys.exit(f"Unknown country '{args.name}': use the ISO code (ES, JP) or the English name")
    print(f"{code} {country_name(code)}")
    for key, label in (("countries", "expected"), ("also", "possible"), ("against", "unexpected")):
        rows = [p for p in patterns() if code in p.get(key, [])]
        if rows:
            print(f"  {label}:")
            for p in rows:
                print(f"    [{p['id']}] {p['name']} ({p['strength']})" + (f"  {p['within']}" if key == "countries" and p.get("within") else ""))
    closed = [p for p in patterns() if p.get("closed") and code not in p.get("countries", []) + p.get("also", [])]
    other = [p["id"] for p in closed if p["category"] != "script"]
    if closed:
        print(f"  unexpected (closed patterns that don't list it): {', '.join(other) or '—'}"
              + (f" + {len(closed) - len(other)} script patterns" if len(closed) > len(other) else ""))


def cmd_contrast(args) -> None:
    rows = contrast(args.names, scripts=args.scripts)
    codes = list(rows[0]["lr"]) if rows else [country_code(n) for n in args.names]
    if args.json:
        print(json.dumps(rows, ensure_ascii=False, indent=1))
        return
    print(f"What would tell {', '.join(f'{c} {country_name(c)}' for c in codes)} apart ({len(rows)} patterns):")
    for r in rows[: args.limit]:
        lrs = " ".join(f"{c}×{v:g}" for c, v in r["lr"].items())
        print(f"- [{r['id']}] ({r['category']}, {r['strength']}) favors {', '.join(r['favors'])}  [{lrs}]\n    look for: {r['look_for']}")
    if len(rows) > args.limit:
        print(f"  … {len(rows)} in total; raise --limit")
    if not rows:
        print("  The catalog has no pattern that splits these candidates: keep their shares and say so in the answer.")
    print("Zoom into the edges, poles, road lines and roofs for each one. Seen → `board.py pattern <id> --file crop.png`; "
          "not seeing it proves nothing (it may be out of frame or the catalog may miss it), so shares change only on a sighting.")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    c = sub.add_parser("checklist")
    c.add_argument("--category")
    ls = sub.add_parser("list")
    ls.add_argument("--category")
    s = sub.add_parser("search")
    s.add_argument("words", nargs="+")
    s.add_argument("--limit", type=int, default=10)
    sh = sub.add_parser("show")
    sh.add_argument("id")
    sh.add_argument("--json", action="store_true")
    m = sub.add_parser("match")
    m.add_argument("ids", nargs="+")
    m.add_argument("--json", action="store_true")
    m.add_argument("--limit", type=int, default=15)
    m.add_argument("--official", action="store_true", help="the writing is on official/public signage or repeated: script patterns' closed lists apply")
    co = sub.add_parser("country")
    co.add_argument("name")
    ct = sub.add_parser("contrast", help="patterns that would tell two or more candidate countries apart")
    ct.add_argument("names", nargs="+")
    ct.add_argument("--scripts", action="store_true", help="include writing systems")
    ct.add_argument("--limit", type=int, default=25)
    ct.add_argument("--json", action="store_true")
    args = ap.parse_args()
    {"checklist": cmd_checklist, "list": cmd_list, "search": cmd_search, "show": cmd_show, "match": cmd_match,
     "country": cmd_country, "contrast": cmd_contrast}[args.cmd](args)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8", errors="backslashreplace")
    main()
