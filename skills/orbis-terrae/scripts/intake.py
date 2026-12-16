#!/usr/bin/env python3
# /// script
# requires-python = ">=3.10"
# dependencies = ["pillow", "pillow-heif", "tzdata"]
# ///
"""Step 1 of geolocation in one command: metadata, zoomed four edges and four corners, search variants, OCR, reverse image search,
keyword search of the text read, the sun check, run in parallel, one report, and the clues ready for the candidate board.

Outputs (all in --out-dir):
  exif.json  edges/  variants/  ocr.json ocr.png  rev/<name>_<engine>.png + .json  q/  sun.json  intake.md  intake.json
  work/<name>.png  only when the photo needs it: HEIC/WebP/... decoded, or an EXIF orientation applied. A lossless upright
                   copy with the original's EXIF (orientation reset); every step below then uses it, and intake.json "input"
                   records it. Metadata is always read from the original. Pixel coordinates are in the upright frame either way.
  <stem>_exif_thumb.jpg  the EXIF thumbnail, only when its shape differs from the photo (cropped after capture: look at it)
Exit status: 0 ok or partial (the report says which steps failed), 1 every enabled visual step (edges, variants, OCR)
failed, 2 the photo itself can't be read (metadata is still tried and reported). Steps turned off with --no-* don't count.

intake.md is for humans (and the LLM): metadata with the capture time, its UTC offset and the countries that used that offset
on that date; OCR text (with how many passes agree) and what it points to (writing system, language letters, phone calling
codes, country-code domains, currency, street words, place names); the sun check (where the sun had to be if the metadata is
true); Baidu similar images (count, source sites, numbered contact sheet rev/<name>_baidu_similar.jpg); tiered vote count of
image-search tags (country, city, specific place) and of country-code domains among the result pages; keyword-search results
for the text read; a coverage table (which image went to which engine, and what was not searched); the clues ready for
`board.py ingest`; list of outputs, items skipped and failed.
Always open the image-search screenshots and the similar-image contact sheets; "searched, nothing found" and "not searched" are written separately in the report.

Engines (--engines auto, the default): Chinese, Japanese or Korean text, a GPS fix in China or a WeChat file name → baidu,yandex;
other text or a GPS fix elsewhere → yandex, then baidu for the original when Yandex comes back empty; no hint → baidu,yandex.
Search variants: the tight crops (--box), then crops around the signs OCR found, then the flipped image, then colour fixes.

  intake.py photo.jpg --out-dir intake/ [--box x0,y0,x1,y1 ...] [--engines auto|baidu,yandex] [--exclude word1,word2]
            [--no-rev] [--no-ocr] [--no-text-search] [--max-variants 4] [--board board.json]

Examples:
  intake.py photo.jpg --out-dir intake/
  intake.py photo.jpg --out-dir intake/ --box 300,120,900,760 --exclude 网络迷踪,<creator name>   # in blind tests, exclude walkthrough posts (网络迷踪 = photo geolocation)
  intake.py photo.jpg --out-dir intake/ --no-rev                                                   # only metadata, edge crops, OCR (under 30 seconds)
  intake.py photo.jpg --out-dir intake/ --board board.json                                         # also record the clues on the board (board.py ingest)
"""
from __future__ import annotations

import argparse
from _image import ImageReadError, file_stamp, write_working_copy
from _net import PROXY_HELP
import json
import os
import shutil
import re
import subprocess
import sys
import time
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime, timezone
from pathlib import Path
from urllib.parse import urlparse

sys.path.insert(0, str(Path(__file__).parent))
import _textclues as txc  # noqa: E402
import _timeclues as tmc  # noqa: E402

HERE = Path(__file__).parent
# uv run writes its own path into the UV env var: call child scripts with it, so uv is found even when it isn't on PATH (e.g. just installed, terminal not reopened)
UV = os.environ.get("UV") or "uv"
# Without uv (a code sandbox with no internet, e.g. ChatGPT's Python tool) run child scripts with this interpreter instead
RUN = [UV, "run"] if (os.environ.get("UV") or shutil.which("uv")) else [sys.executable]
CITY_SUFFIX = ("省", "市", "区", "县", "州", "盟", "旗", "国", "府", "道", "自治区", "特别行政区", "City", "Province", "County", "Prefecture")
PLACE_WORDS = ("公园", "大厦", "小区", "花园", "广场", "学校", "中学", "小学", "大学", "酒店", "宾馆", "景区", "寺", "塔", "桥", "大楼",
               "中心", "村", "镇", "街", "路", "湖", "山", "站", "港", "码头", "厂", "园", "苑", "府", "城", "馆", "庙", "教堂", "Park",
               "Tower", "Hotel", "Bridge", "Station", "Square", "Plaza", "Church", "Temple", "Mall", "Street", "Road", "Avenue")
KNOWN_CITIES = ("北京", "上海", "天津", "重庆", "广州", "深圳", "成都", "杭州", "武汉", "西安", "南京", "苏州", "郑州", "长沙", "青岛", "沈阳",
                "大连", "厦门", "福州", "济南", "合肥", "昆明", "贵阳", "南宁", "哈尔滨", "长春", "石家庄", "太原", "兰州", "乌鲁木齐", "拉萨",
                "呼和浩特", "银川", "西宁", "海口", "三亚", "宁波", "无锡", "东莞", "佛山", "珠海", "香港", "澳门", "台北", "东京", "大阪", "首尔",
                "曼谷", "新加坡", "吉隆坡", "伦敦", "巴黎", "纽约", "洛杉矶", "悉尼", "墨尔本", "温哥华", "多伦多", "莫斯科", "柏林", "罗马", "马德里")


def _run(cmd: list[str], cwd: Path | None = None, timeout: int = 900) -> tuple[int, str, str]:
    try:
        # Child scripts and this one both use UTF-8: Chinese Windows reads and writes GBK by default, and if the two sides differ you get mojibake or crashes
        r = subprocess.run(cmd, text=True, encoding="utf-8", errors="replace", capture_output=True, cwd=cwd, timeout=timeout,
                           env={**os.environ, "PYTHONUTF8": "1"})
        return r.returncode, r.stdout, r.stderr
    except subprocess.TimeoutExpired:
        return 124, "", f"timed out after {timeout}s"


def _script(name: str) -> str:
    return str(HERE / name)


GENERIC = ("城市街道", "城市", "街道", "市区", "街景", "建筑", "楼房", "高楼", "夜景", "风景", "天空", "道路", "马路", "小镇", "乡村", "都市",
           "city", "street", "town", "building", "skyline", "road", "urban")
KNOWN_CITIES_EN = ("hong kong", "kowloon", "tokyo", "osaka", "kyoto", "seoul", "bangkok", "singapore", "kuala lumpur", "taipei", "shanghai",
                   "beijing", "shenzhen", "guangzhou", "chengdu", "chongqing", "london", "paris", "new york", "los angeles", "sydney",
                   "melbourne", "vancouver", "toronto", "moscow", "berlin", "rome", "madrid", "dubai", "istanbul", "mumbai", "delhi",
                   "hanoi", "ho chi minh", "manila", "jakarta", "macau", "lisbon", "barcelona", "amsterdam", "prague", "vienna", "cairo")


def _classify(tag: str) -> str:
    t = tag.strip("：: ，,。.")
    low = t.lower()
    if low in GENERIC or t in GENERIC:
        return "other"
    if _country_of_tag(t):
        return "country"
    if any(c in low for c in KNOWN_CITIES_EN):
        return "city"
    if any(c in t for c in KNOWN_CITIES):
        return "city"
    if len(t) >= 3 and any(t.endswith(s) for s in CITY_SUFFIX) and not any(g in t for g in ("街道", "城市")):
        return "city"
    if any(w in t for w in PLACE_WORDS):
        return "place"
    return "other"


def _new_output(path: Path, previous=None) -> bool:
    return path.is_file() and (previous is None or previous.get(path) != file_stamp(path))


def _collect_rev(rev_dir: Path, previous=None) -> tuple[list[dict], dict]:
    """Read revimg's .json files: guess/links for each image and engine, and do the tiered vote count."""
    entries = []
    for jf in sorted(rev_dir.glob("*.json")):
        if not _new_output(jf, previous):
            continue
        try:
            d = json.loads(jf.read_text(encoding="utf-8"))
        except Exception:  # noqa: BLE001
            continue
        m = re.match(r"(.+)_(baidu|yandex|bing|baiduimg|sogouimg)$", jf.stem)
        if not m:
            continue
        if d.get("error") or d.get("refused"):
            # Retain coverage diagnostics, never infer from a failed response.
            d = dict(d, guess=[], links=[], similar=[])
        simi = d.get("similar") or []
        entries.append({"variant": m.group(1), "engine": m.group(2), "guess": d.get("guess") or [], "links": (d.get("links") or [])[:8],
                        "error": d.get("error"), "refused": bool(d.get("refused")),
                        "shot": jf.with_suffix(".png").name if _new_output(jf.with_suffix(".png"), previous) else None,
                        "json": jf.name, "similar_n": len(simi), "similar_sites": Counter(x.get("site") or "?" for x in simi).most_common(),
                        "similar_sheet": Path(d["similar_sheet"]).name if d.get("similar_sheet") else None,
                        "similar_note": d.get("similar_sheet_note")})
    votes: dict = {"country": {}, "city": {}, "place": {}}
    for e in entries:
        seen_city = set()
        for g in e["guess"]:
            body = re.sub(r"^(图中可能是|Image appears to contain)[：:]?", "", g).strip()
            for tag in re.split(r"[、/，,;；|]", body):
                tag = tag.strip()
                if len(tag) < 2:
                    continue
                k = _classify(tag)
                if k == "country":       # "Spain" from Yandex and "西班牙" from Baidu are one country, two engines
                    cc = _country_of_tag(tag)
                    key = (txc.iso_names().get(cc) or [tag])[0]
                    votes["country"].setdefault(key, set()).add(e["engine"])
                elif k == "city":
                    key = tag
                    if (e["engine"], key) in seen_city:      # several variants from one engine naming the same city count as one vote
                        continue
                    seen_city.add((e["engine"], key))
                    votes["city"].setdefault(key, set()).add(e["engine"])
                elif k == "place":
                    votes["place"].setdefault(tag, set()).add(f"{e['engine']}/{e['variant']}")
    res = {k: {t: sorted(v) for t, v in d.items()} for k, d in votes.items()}
    res["link_tld"] = _link_countries(entries)
    return entries, res


def _first(err, n: int = 120) -> str:
    """First line of an error message, shortened: browser errors carry a multi-line call log."""
    return (str(err or "").strip().splitlines() or [""])[0][:n]


# ---------------------------------------------------------------- countries in tags and result links

_COUNTRY_INDEX: dict | None = None
OWN_HOSTS = ("baidu.com", "bdimg.com", "bdstatic.com", "yandex.", "ya.ru", "yastatic.net", "bing.com", "bing.net", "microsoft.com",
             "sogou.com", "sogoucdn.com", "google.", "gstatic.com")


def _country_index() -> dict:
    """lower-cased country name (English, Chinese, aliases) → ISO alpha-2."""
    global _COUNTRY_INDEX
    if _COUNTRY_INDEX is None:
        idx: dict = {}
        try:
            d = json.loads((HERE.parent / "data" / "country_names.json").read_text(encoding="utf-8"))
        except Exception:  # noqa: BLE001
            d = {}
        en2iso = {}
        for code, names in (d.get("iso3166") or {}).items():
            for n in names:
                idx[n.lower()] = code
                en2iso[n] = code
        for en, zh in (d.get("en2zh") or {}).items():
            if en in en2iso and zh:
                idx[str(zh).lower()] = en2iso[en]
        for alias, en in (d.get("aliases") or {}).items():
            if en in en2iso and len(alias) > 2:          # two-letter aliases (US, UK) collide with ordinary tags
                idx[alias.lower()] = en2iso[en]
        _COUNTRY_INDEX = idx
    return _COUNTRY_INDEX


def _country_of_tag(tag: str) -> str | None:
    return _country_index().get(tag.strip().lower())


def _host(url: str) -> str:
    try:
        return (urlparse(url).hostname or "").lower()
    except ValueError:
        return ""


def _link_countries(entries: list[dict]) -> dict:
    """ISO code → sorted hosts of result pages under that country's ccTLD (generic-use ccTLDs and the engines' own hosts left out)."""
    out: dict = {}
    for e in entries:
        for ln in e.get("links") or []:
            h = _host(ln.get("url", ""))
            if not h or any(o in h for o in OWN_HOSTS) or "." not in h:
                continue
            countries, _ = txc._ccTLD_countries(h.rsplit(".", 1)[-1])
            if countries and len(countries) == 1:
                out.setdefault(countries[0], set()).add(h)
    return {k: sorted(v) for k, v in sorted(out.items(), key=lambda kv: -len(kv[1]))}


# ---------------------------------------------------------------- engines, crops, queries

CJK = {"Han", "Kana", "Hangul"}


def _choose_engines(spec: str, ocr_items: list[dict], exif_json: dict) -> tuple[list[str], list[str], str]:
    """(engines, fallback engines run on the original when the first come back empty, reason)."""
    if spec and spec != "auto":
        return [e for e in spec.split(",") if e], [], "chosen with --engines"
    scripts = Counter(i.get("script") for i in ocr_items if i.get("script") and i.get("conf", 0) >= 0.6)
    import geo
    gps = exif_json.get("gps_wgs84")
    in_cn = bool(gps) and not geo._out_of_china(*gps)
    ft = (exif_json.get("filename_time") or {}).get("kind", "")
    if any(scripts.get(s) for s in CJK):
        return ["baidu", "yandex"], [], f"Chinese/Japanese/Korean text read ({', '.join(s for s in CJK if scripts.get(s))})"
    if in_cn:
        return ["baidu", "yandex"], [], "EXIF GPS inside China"
    if "WeChat" in ft:
        return ["baidu", "yandex"], [], "WeChat file name"
    other = [s for s in scripts if s not in CJK]
    if other or gps:
        why = f"text in {', '.join(sorted(other))}" if other else "EXIF GPS outside China"
        return ["yandex"], ["baidu"], why + ": Yandex first, Baidu only if Yandex finds nothing"
    return ["baidu", "yandex"], [], "no hint of the region"


def _text_boxes(items: list[dict], W: int, H: int, n: int = 2) -> list[tuple[int, int, int, int]]:
    """Crops around the largest reliably read text (shop signs, station names): the sign is what other photos of the place show too."""
    good = [i for i in items if i.get("conf", 0) >= 0.6 and (i.get("pass") in ("full", "enh") or i.get("agree", 1) >= 2)
            and sum(ch.isalnum() for ch in i.get("text", "")) >= 3]
    good.sort(key=lambda i: -(i["box"][2] - i["box"][0]) * (i["box"][3] - i["box"][1]))
    boxes: list[list[int]] = []
    for i in good:
        x0, y0, x1, y1 = i["box"]
        pad = max(int(2 * (y1 - y0)), int(0.06 * max(W, H)))
        b = [max(0, x0 - pad), max(0, y0 - pad), min(W, x1 + pad), min(H, y1 + pad)]
        if (b[2] - b[0]) * (b[3] - b[1]) > 0.6 * W * H:
            continue
        for o in boxes:      # merge with an overlapping crop instead of searching nearly the same pixels twice
            if not (b[2] < o[0] or o[2] < b[0] or b[3] < o[1] or o[3] < b[1]):
                o[:] = [min(o[0], b[0]), min(o[1], b[1]), max(o[2], b[2]), max(o[3], b[3])]
                break
        else:
            boxes.append(b)
        if len(boxes) >= n:
            break
    return [tuple(b) for b in boxes if (b[2] - b[0]) * (b[3] - b[1]) <= 0.7 * W * H]


def _variant_rank(stem: str) -> int:
    if stem.startswith("box") and stem.endswith("_crop"):
        return 0
    if stem.startswith("ocr") and stem.endswith("_crop"):
        return 1
    if stem == "full_flip":
        return 2
    if stem.endswith("_up"):
        return 3
    if stem.endswith("_flip"):
        return 4
    if stem.endswith("_wb"):
        return 5
    return 6


def _text_queries(items: list[dict], clues: list[dict], n: int = 3) -> list[str]:
    """Keyword searches worth running on the text read: domains first, then the longest reliable name-like lines."""
    qs: list[str] = []
    for c in clues:
        if c["kind"] == "domain" and c["status"] == "read" and c["value"] not in qs:
            qs.append(c["value"])
    seen = {txc.norm(q).lower() for q in qs}
    lines = []
    for i in items:
        t = txc.norm(i.get("text", ""))
        letters = sum(ch.isalpha() for ch in t)
        if letters < 4 or letters < 0.5 * len(t.replace(" ", "")):
            continue
        if not (i.get("conf", 0) >= 0.75 and (i.get("pass") in ("full", "enh") or i.get("agree", 1) >= 2)):
            continue
        if txc.PHONE_INTL_RX.search(t) or txc.DOMAIN_RX.search(t.lower()):
            continue
        lines.append((-(min(len(t), 30) + 10 * (i.get("agree", 1) - 1)), t[:40]))
    for _, t in sorted(lines):
        if t.lower() not in seen:
            qs.append(t)
            seen.add(t.lower())
    return qs[:n]


def _collect_text(q_dir: Path, previous=None) -> list[dict]:
    out = []
    for jf in sorted(q_dir.glob("q*_*.json")):
        if not _new_output(jf, previous):
            continue
        try:
            d = json.loads(jf.read_text(encoding="utf-8"))
        except Exception:  # noqa: BLE001
            continue
        out.append({"query": d.get("query"), "engine": d.get("engine"), "error": d.get("error"), "links": [] if d.get("error") or d.get("refused") else (d.get("links") or [])[:6],
                    "shot": jf.with_suffix(".png").name if _new_output(jf.with_suffix(".png"), previous) else None})
    return out


# ---------------------------------------------------------------- time and sun

def _time_and_sun(exif_json: dict, out: Path) -> tuple[dict, dict | None]:
    """Capture moment, the countries whose clocks showed that offset on that date, file-name time, and the sun check."""
    cap = dict(exif_json.get("capture") or {})
    info: dict = {"capture": cap, "filename_time": exif_json.get("filename_time"), "notes": list(cap.get("notes") or [])}
    utc = datetime.fromisoformat(cap["utc"]) if cap.get("utc") else None
    if cap.get("offset") and utc and cap.get("offset_source") in ("exif", "gps"):
        off = tmc.parse_offset(cap["offset"])
        info["offset_countries"] = tmc.countries_with_offset(off, utc)
    local = cap.get("local")
    ft = exif_json.get("filename_time") or {}
    if local and ft.get("clock") == "local" and ft.get("kind", "").startswith("capture"):
        try:
            d = abs((datetime.fromisoformat(ft["time"]) - datetime.fromisoformat(local)).total_seconds())
            if d > 120:
                info["notes"].append(f"file-name time {ft['time']} and EXIF time {local} differ by {d / 60:.0f} min: one clock was changed")
        except ValueError:
            pass
    sun = None
    gps = exif_json.get("gps_wgs84")
    if gps and abs(gps[0]) + abs(gps[1]) > 1e-3:
        if utc:
            sun = {"mode": "check", **tmc.sun_check(gps[0], gps[1], utc)}
        elif local:
            try:
                day = datetime.fromisoformat(local).date()
            except ValueError:
                day = None
            near = tmc.nearest_zones(gps[0], gps[1], 1)
            if day and near:
                from zoneinfo import ZoneInfo
                o = datetime(day.year, day.month, day.day, 12, tzinfo=ZoneInfo(near[0][0])).utcoffset()
                off = int(o.total_seconds() // 60)
                sun = {"mode": "table", "date": day.isoformat(), "zone": near[0][0], "offset": tmc.fmt_offset(off),
                       "rows": tmc.sun_table(gps[0], gps[1], day, off)}
    if sun:
        (out / "sun.json").write_text(json.dumps(sun, ensure_ascii=False, indent=1), encoding="utf-8")
    return info, sun


def _time_lines(exif_json: dict, info: dict, sun: dict | None) -> list[str]:
    L = ["## Time and sun", ""]
    cap = info.get("capture") or {}
    ft = info.get("filename_time")
    if not cap.get("local") and not cap.get("utc") and not ft:
        return L + ["No capture time in the metadata or the file name. Chronolocation has to come from the image (shadows: `sun.py when`; seasons, events).", ""]
    if cap.get("local"):
        src = {"exif": "OffsetTimeOriginal", "gps": "camera clock vs GPS clock", "gps-zone": f"time zone of the nearest zone city ({cap.get('zone')}), approximate",
               "gps-clock-only": "GPS clock"}.get(cap.get("offset_source"), "unknown")
        L.append(f"- Camera local time **{cap['local']}**; UTC offset **{cap.get('offset') or 'unknown'}** (from {src})"
                 + (f"; UTC **{cap['utc']}**" if cap.get("utc") else ""))
    elif cap.get("utc"):
        L.append(f"- GPS clock (UTC) **{cap['utc']}**; no camera local time")
    if info.get("offset_countries"):
        L.append(f"- Countries whose clocks showed {cap['offset']} on that date ({len(info['offset_countries'])}): "
                 f"{', '.join(info['offset_countries'][:40])}{' …' if len(info['offset_countries']) > 40 else ''}. "
                 "A camera left on its home time zone breaks this: weak evidence only.")
    if ft:
        L.append(f"- File name `{ft['pattern']}`: {ft['kind']}, {ft['time']} ({ft['clock']})")
    for n in info.get("notes") or []:
        L.append(f"- Note: {n}")
    if sun and sun["mode"] == "check":
        if sun.get("warning"):
            L.append(f"- **Sun check**: {sun['warning']}")
        elif sun.get("shadow_bearing") is not None:
            L.append(f"- **Sun check** at the EXIF position and time: sun azimuth {sun['sun_azimuth']}°, elevation {sun['sun_elevation']}° ({sun['phase']}); "
                     f"shadows should fall toward **{sun['shadow_bearing']}°** and be **{sun['shadow_ratio']}×** the height of what casts them. "
                     "Compare with the shadows and lit faces in the photo: a clear mismatch means the time, the time zone or the position is wrong (`sun.json`).")
        else:
            L.append(f"- **Sun check**: at the EXIF position and time the sun was {abs(sun['sun_elevation'])}° below the horizon ({sun['phase']}). "
                     "A daylight photo then means the clock, the time zone or the position is wrong (`sun.json`).")
    elif sun and sun["mode"] == "table":
        L.append(f"- Sun on {sun['date']} at the EXIF position ({sun['zone']}, {sun['offset']}), local clock hours (`sun.json`):")
        L.append("")
        L.append("| Local | Sun az | Sun elev | Shadow toward | Shadow/height |")
        L.append("|---|---|---|---|---|")
        for r in sun["rows"]:
            L.append(f"| {r['local']} | {r['sun_azimuth'] if r['sun_azimuth'] is not None else '-'}° | {r['sun_elevation']}° | {r['shadow_bearing'] if r['shadow_bearing'] is not None else '-'}° | {r['shadow_ratio'] or '-'} |")
    if cap.get("utc") and not exif_json.get("gps_wgs84"):
        L.append(f"- No position: measure a shadow (length ratio and/or bearing) and run `sun.py locate --time {cap['utc'][:16]} --tz UTC --ratio <r> --tol 1.5 --bbox <s,w,n,e>` to get the band of places that fit.")
    L.append("")
    return L


# ---------------------------------------------------------------- clues for the board

def _build_clues(exif_json: dict, info: dict, sun: dict | None, text_clues: list[dict], votes: dict, out: Path, photo: Path) -> list[dict]:
    """Every clue intake found, in the shape `board.py ingest` reads: {id, kind, status, text, value, file, source, countries?, lr?, lookup?}.
    Metadata and image-search tags are hypotheses (inferred); text OCR read cleanly is read; the sun check is computed."""
    clues: list[dict] = []
    ex = str(out / "exif.json")

    def add(**c):
        c.setdefault("file", "")
        c.setdefault("source", "intake")
        clues.append(c)

    if exif_json.get("ai"):
        add(kind="ai-generated", status="read", value=", ".join(exif_json["ai"]), text=f"AI-generation markers in the file: {', '.join(exif_json['ai'])}", file=ex)
    gps = exif_json.get("gps_wgs84")
    if gps and abs(gps[0]) + abs(gps[1]) > 1e-3:
        acc = exif_json.get("gps_accuracy_m")
        add(kind="exif-gps", status="inferred", value=f"{gps[0]},{gps[1]}", file=ex,
            text=f"EXIF GPS {gps[0]}, {gps[1]}" + (f" (±{acc} m)" if acc else "") + "; metadata can be edited: check it against the image",
            at=gps)
    xmp = exif_json.get("xmp") or {}
    iptc = exif_json.get("iptc") or {}
    place = [v for v in (iptc.get("sublocation"), iptc.get("city") or xmp.get("city"), iptc.get("province_state") or xmp.get("state"),
                         iptc.get("country") or xmp.get("country"), xmp.get("location")) if v]
    if place:
        cc = (iptc.get("country_code") or xmp.get("country_code") or "").upper()[:2]
        c = {"kind": "metadata-place", "status": "inferred", "value": ", ".join(place), "file": ex,
             "text": f"place typed into the metadata (IPTC/XMP): {', '.join(place)}"}
        if cc and cc in txc.iso_names():
            c.update(countries=[cc], lr=3)
        add(**c)
    if xmp.get("dji_wgs84") and abs(xmp["dji_wgs84"][0]) + abs(xmp["dji_wgs84"][1]) > 1e-3:
        add(kind="drone", status="inferred", value=",".join(map(str, xmp["dji_wgs84"])), file=ex,
            text=f"DJI telemetry: position {xmp['dji_wgs84']}, gimbal yaw {xmp.get('dji_gimbal_yaw', '?')}°, pitch {xmp.get('dji_gimbal_pitch', '?')}°, "
                 f"relative altitude {xmp.get('dji_rel_alt', '?')} m", at=xmp["dji_wgs84"])
    cap = info.get("capture") or {}
    if cap.get("local") or cap.get("utc"):
        add(kind="exif-time", status="inferred", value=cap.get("utc") or cap.get("local"), file=ex,
            text=f"capture time {cap.get('local') or '?'} local, offset {cap.get('offset') or '?'} ({cap.get('offset_source')}), UTC {cap.get('utc') or '?'}")
    if info.get("offset_countries"):
        oc = info["offset_countries"]
        add(kind="time-offset", status="inferred", value=cap["offset"], file=ex, countries=oc, lr=2,
            text=f"clock offset {cap['offset']} on {cap['utc'][:10]}: {len(oc)} countries used it")
    ft = info.get("filename_time")
    if ft:
        add(kind="filename-time", status="inferred", value=ft["time"], text=f"file name {ft['pattern']}: {ft['kind']} {ft['time']}", source=photo.name)
    if sun and sun.get("mode") == "check" and not sun.get("warning"):
        add(kind="sun", status="computed", value=f"{sun['sun_azimuth']},{sun['sun_elevation']}", file=str(out / "sun.json"),
            text=(f"if the metadata is true: sun az {sun['sun_azimuth']}° elev {sun['sun_elevation']}°, shadows toward {sun['shadow_bearing']}°, ratio {sun['shadow_ratio']}"
                  if sun.get("shadow_bearing") is not None else f"if the metadata is true the sun was {abs(sun['sun_elevation'])}° below the horizon"))
    for c in text_clues:
        add(**{**c, "file": str(out / "ocr.png")})
    for tag, engs in sorted((votes.get("country") or {}).items(), key=lambda kv: -len(kv[1])):
        cc = _country_of_tag(tag)
        c = {"kind": "revimg-country", "status": "inferred", "value": tag, "text": f"image search tags country {tag} ({', '.join(engs)})",
             "file": str(out / "rev")}
        if cc:
            c.update(countries=[cc], lr=2 if len(engs) < 2 else 3)
        add(**c)
    for tag, engs in sorted((votes.get("city") or {}).items(), key=lambda kv: -len(kv[1]))[:5]:
        add(kind="revimg-city", status="inferred", value=tag, text=f"image search tags city {tag} ({len(engs)} engines: {', '.join(engs)})", file=str(out / "rev"))
    for tag, srcs in sorted((votes.get("place") or {}).items(), key=lambda kv: -len(kv[1]))[:5]:
        add(kind="revimg-place", status="inferred", value=tag, text=f"image search tags place {tag} ({len(srcs)}×)", file=str(out / "rev"))
    for cc, hosts in list((votes.get("link_tld") or {}).items())[:3]:
        if len(hosts) >= 2:
            add(kind="revimg-domains", status="inferred", value=cc, countries=[cc], lr=2, file=str(out / "rev"),
                text=f"{len(hosts)} result pages under .{cc.lower()} ({', '.join(hosts[:4])})")
    for k, c in enumerate(clues, 1):
        c["id"] = f"C{k}"
    return clues


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("photo")
    ap.add_argument("--out-dir", type=Path, required=True)
    ap.add_argument("--box", action="append", help="x0,y0,x1,y1: tight-crop variant, repeatable")
    ap.add_argument("--engines", default="auto", help="auto (by the text read and the GPS fix), or a list: baidu,yandex")
    ap.add_argument("--exclude", help="words to exclude from reverse image search results (for blind tests)")
    ap.add_argument("--no-rev", action="store_true")
    ap.add_argument("--no-ocr", action="store_true")
    ap.add_argument("--no-text-search", action="store_true", help="don't run keyword searches on the text read (domains, sign names)")
    ap.add_argument("--ocr-crops", type=int, default=2, help="search variants cropped around the text OCR found (0 = none)")
    ap.add_argument("--max-variants", type=int, default=4, help="max number of variants each engine searches (besides the original)")
    ap.add_argument("--source", choices=["unknown", "phone", "eye", "streetview"], default="unknown",
                    help="how the photo was taken: sets the camera height of the first measurements (default unknown: a standing person is assumed, widely)")
    ap.add_argument("--board", type=Path, help="record the clues on this candidate board too (board.py ingest; created with init if missing)")
    ap.add_argument("--proxy", default=os.environ.get("GEO_PROXY"), help=PROXY_HELP)
    args = ap.parse_args()

    photo = Path(args.photo).resolve()
    out = args.out_dir
    out.mkdir(parents=True, exist_ok=True)
    (out / "edges").mkdir(exist_ok=True)
    (out / "variants").mkdir(exist_ok=True)
    previous = {p: file_stamp(p) for name in ("edges", "variants", "rev", "q", "measure")
                for p in (out / name).glob("*") if p.is_file()}
    for p in (out / "ocr.json", out / "ocr.png"):
        if p.is_file():
            previous[p] = file_stamp(p)

    def fresh(folder, pattern="*"):
        return [p for p in folder.glob(pattern) if _new_output(p, previous)]

    t_all = time.time()
    timings: dict = {}
    status: dict = {}

    def timed(name, fn):
        t0 = time.time()
        try:
            res = fn()
            status[name] = "ok" if res[0] == 0 else f"failed: {(res[2] or res[1])[-300:].strip()}"
        except Exception as e:  # noqa: BLE001
            status[name] = f"exception: {e}"
            res = (1, "", str(e))
        timings[name] = round(time.time() - t0, 1)
        return res

    # A photo the later steps or the search engines can't take as stored gets one upright lossless working copy
    try:
        work = write_working_copy(photo, out / "work" / f"{photo.stem}.png")
    except ImageReadError as e:
        _unreadable_input(photo, out, e, timed)
        return
    src = Path(work["working"]) if work else photo

    def exif():
        return _run([*RUN, _script("exif.py"), str(photo), "--thumb-dir", str(out)])

    def edges():
        return _run([*RUN, _script("imgprep.py"), "edges", str(src), "--out-dir", str(out / "edges")])

    def variants():
        rc, so, se = _run([*RUN, _script("imgprep.py"), "variants", str(src), "--prefix", "full", "--out-dir", str(out / "variants")])
        for i, b in enumerate(args.box or [], 1):
            r2 = _run([*RUN, _script("imgprep.py"), "variants", str(src), "--box", b, "--prefix", f"box{i}", "--out-dir", str(out / "variants")])
            rc, so, se = max(rc, r2[0]), so + r2[1], se + r2[2]
        return rc, so, se

    def ocr():
        return _run([*RUN, _script("ocr.py"), str(src), "--out", str(out / "ocr.json"), "--draw", str(out / "ocr.png")])

    def measure():
        return _run([*RUN, _script("measure.py"), "survey", "--image", str(photo), "--source", args.source, "--out-dir", str(out / "measure")])

    # Step 0, before anything else: the first measurements (horizon, camera height, focal range, ground distances) with their assumptions
    timed("measure", measure)

    # Batch 1: metadata, edges, variants, OCR in parallel
    with ThreadPoolExecutor(4) as ex:
        f_exif = ex.submit(timed, "exif", exif)
        f_edges = ex.submit(timed, "edges", edges)
        f_var = ex.submit(timed, "variants", variants)
        f_ocr = None if args.no_ocr else ex.submit(timed, "ocr", ocr)
        exif_res = f_exif.result()
        f_edges.result()
        f_var.result()
        if f_ocr:
            f_ocr.result()
    try:
        exif_json = json.loads(exif_res[1].strip().splitlines()[0]) if exif_res[1].strip() else {}
    except Exception:  # noqa: BLE001
        exif_json = {"raw": exif_res[1][:500]}
    (out / "exif.json").write_text(json.dumps(exif_json, ensure_ascii=False, indent=1), encoding="utf-8")

    ocr_items, ocr_meta = [], {}
    if status.get("ocr") == "ok" and _new_output(out / "ocr.json", previous):
        try:
            ocr_meta = json.loads((out / "ocr.json").read_text(encoding="utf-8"))
            ocr_items = ocr_meta.get("items", [])
        except Exception:  # noqa: BLE001
            pass
    text_clues = txc.from_ocr(ocr_items) if ocr_items else []
    try:
        tinfo, sun = _time_and_sun(exif_json, out)
    except Exception as e:  # noqa: BLE001     a broken zone table must not cost the rest of the report
        tinfo, sun = {"capture": exif_json.get("capture") or {}, "notes": [f"time/sun step failed: {e}"]}, None

    # Batch 2: reverse image search (each engine searches the original + up to max-variants variants) and keyword search of the text read
    rev_dir, q_dir = out / "rev", out / "q"
    entries, votes, text_results = [], {"country": {}, "city": {}, "place": {}, "link_tld": {}}, []
    engines, fallback, engine_why = _choose_engines(args.engines, ocr_items, exif_json)
    searched: dict = {}
    queries = [] if (args.no_rev or args.no_text_search) else _text_queries(ocr_items, text_clues)
    if not args.no_rev:
        rev_dir.mkdir(exist_ok=True)
        if ocr_items and args.ocr_crops > 0:
            try:
                from PIL import Image
                with Image.open(src) as im0:
                    W, H = im0.size
            except Exception:  # noqa: BLE001
                W = H = 0
            boxes = _text_boxes(ocr_items, W, H, args.ocr_crops) if W else []
            if boxes:
                def ocr_crops():
                    rc, so, se = 0, "", ""
                    for i, b in enumerate(boxes, 1):
                        r2 = _run([*RUN, _script("imgprep.py"), "variants", str(src), "--box", ",".join(map(str, b)), "--prefix", f"ocr{i}",
                                   "--out-dir", str(out / "variants")])
                        rc, so, se = max(rc, r2[0]), so + r2[1], se + r2[2]
                    return rc, so, se
                timed("ocr-crops", ocr_crops)
        var_files = fresh(out / "variants", "*.jpg") + fresh(out / "variants", "*.png")
        prefer = sorted(var_files, key=lambda f: (_variant_rank(f.stem), f.stem))
        images = [str(src)] + [str(f) for f in prefer[: args.max_variants]]

        def rev(engine, imgs):
            cmd = [*RUN, _script("revimg.py"), *imgs, "--out-dir", str(rev_dir), "--engines", engine]
            if args.exclude:
                cmd += ["--exclude", args.exclude]
            if args.proxy:
                cmd += ["--proxy", args.proxy]
            return _run(cmd, timeout=900)

        def text_search():
            engs = "bing,baiduimg" if any(txc.main_script(q) in CJK for q in queries) else "bingintl"
            cmd = [*RUN, _script("revimg.py"), "--out-dir", str(q_dir), "--text-engines", engs]
            for q in queries:
                cmd += ["--query", q]
            if args.proxy:
                cmd += ["--proxy", args.proxy]
            return _run(cmd, timeout=600)

        with ThreadPoolExecutor(3) as ex:
            futs = {eng: ex.submit(timed, f"rev-{eng}", (lambda e=eng: (lambda: rev(e, images)))()) for eng in engines}
            f_q = ex.submit(timed, "text-search", text_search) if queries else None
            for eng, f in futs.items():
                f.result()
                searched[eng] = images
            if f_q:
                f_q.result()
        entries, votes = _collect_rev(rev_dir, previous)
        # Fallback: the first engine came back empty for every image → the original goes to the fallback engine
        for fb in fallback:
            empty = all(not e["guess"] and not e["links"] and not e["similar_n"] for e in entries if e["engine"] in engines)
            if empty:
                timed(f"rev-{fb}", lambda fb=fb: rev(fb, [str(src)]))
                searched[fb] = [str(src)]
                entries, votes = _collect_rev(rev_dir, previous)
        if queries and q_dir.exists():
            text_results = _collect_text(q_dir, previous)

    clues = _build_clues(exif_json, tinfo, sun, text_clues, votes, out, photo)

    # ---- report
    visual = ["edges", "variants"] + ([] if args.no_ocr else ["ocr"])
    failed = [k for k, v in status.items() if v != "ok"]
    result = "failed" if all(status.get(k) != "ok" for k in visual) else "partial" if failed else "ok"
    survey = out / "measure" / "survey.json"
    measured = status.get("measure") == "ok" and _new_output(survey, previous)
    record = {"photo": str(photo), "input": work, "result": result, "exif": exif_json, "time": tinfo, "sun": sun,
              "ocr": ocr_items, "measure": _load_json(survey) if measured else None, "rev": entries, "votes": votes, "engines": {"used": searched, "why": engine_why},
              "text_search": text_results, "clues": clues, "status": status, "timings": timings}

    def save_record():
        (out / "intake.json").write_text(json.dumps(record, ensure_ascii=False, indent=1), encoding="utf-8")

    save_record()
    if args.board:
        bcmd = [*RUN, _script("board.py"), "--board", str(args.board)]
        def ingest():
            if not args.board.exists():
                init = _run(bcmd + ["init", "--photo", str(photo)])
                if init[0]:
                    return init
            return _run(bcmd + ["ingest", str(out / "intake.json")])
        rc, so, se = timed("board", ingest)
        if rc:
            failed.append("board")
            if result == "ok":
                result = record["result"] = "partial"
            save_record()
        else:
            print(so.strip())
    L = [f"# Step 1 report: {photo.name}", "", f"Total time {time.time() - t_all:.0f}s; per step: " + ", ".join(f"{k} {v}s" for k, v in timings.items()), ""]
    if result == "failed":
        L += [f"**Result: failed.** Every enabled visual step failed ({', '.join(visual)}); reasons under Status. Fix that before going on.", ""]
    elif result == "partial":
        L += [f"**Result: partial.** Failed: {', '.join(failed)} (reasons under Status); the other steps' outputs below are usable.", ""]
    L += [(f"Next: the {len(clues)} clues below were recorded on `{args.board}` (`board.py ingest`); " if args.board and "board" not in failed else
           f"Next: `board.py ingest {out / 'intake.json'}` records the {len(clues)} clues below on the board (and applies the lookups); ")
          + "then record what you see (`clue`), list the candidates in full first (`children`), then rank.", ""]
    if work:
        L += [f"Input: {work['reason']}, so the steps below used `work/{Path(work['working']).name}` ({work['working_size'][0]}x{work['working_size'][1]}, lossless, "
              "the original's EXIF kept). Metadata was read from the original. Crops and OCR boxes are in this upright frame, the same frame "
              "every script uses when given the original, so keep passing the original photo to later commands.", ""]
    warn = (exif_json.get("warnings") or [])
    if exif_json.get("ai"):
        L += [f"**Warning: AI-generation markers in the file** ({', '.join(exif_json['ai'])}). The scene may not exist; say so in the answer.", ""]
    if previous:
        L += ["**Warning:** reused output directory. Only changed or new files count here. Use a fresh directory for each photo.", ""]
    L += _measure_lines(out, measured)
    L += ["## Metadata", ""]
    gps = exif_json.get("gps_wgs84") or exif_json.get("gps") or exif_json.get("GPS")
    has_meta = exif_json and (gps or exif_json.get("time") or exif_json.get("DateTimeOriginal") or exif_json.get("make") or exif_json.get("xmp") or exif_json.get("iptc"))
    if has_meta:
        L.append("```\n" + json.dumps({k: v for k, v in exif_json.items() if k not in ("hints", "warnings")}, ensure_ascii=False, indent=1)[:2500] + "\n```")
        L.append("Metadata is an assumption (it can be edited, it can be stripped): check both GPS and time against the image.")
    else:
        L.append("No metadata (common for forwarded images, screenshots, rephotographed images)." + (f" Raw output: `{json.dumps(exif_json, ensure_ascii=False)[:300]}`" if exif_json else ""))
    for w in warn:
        L.append(f"- **Warning:** {w}")
    for h in exif_json.get("hints") or []:
        L.append(f"- {h}")
    if (exif_json.get("thumbnail") or {}).get("file"):
        L.append(f"- Open `{Path(exif_json['thumbnail']['file']).name}`: the EXIF thumbnail of the uncropped frame.")
    L.append("")
    L += _time_lines(exif_json, tinfo, sun)
    L += ["## OCR text (second reader; pass=up/tile with agree 1 was only read after zooming, treat it as an assumption)", ""]
    if args.no_ocr:
        L.append("Not done (--no-ocr).")
    elif ocr_items:
        if ocr_meta.get("backend"):
            L.append(f"Backends: {ocr_meta['backend']}" + (f"; languages not read in this run: {', '.join(ocr_meta['langs_unread'])} (`ocr.py --langs` to choose)" if ocr_meta.get("langs_unread") else ""))
            L.append("")
        L.append("| Conf | Agree | Pass | Script | Box (px) | Text |")
        L.append("|---|---|---|---|---|---|")
        for t in ocr_items[:40]:
            L.append(f"| {t['conf']:.2f} | {t.get('agree', 1)} | {t['pass']} | {t.get('script', '')} | {t['box']} | {t['text']} |")
        L.append("")
        L.append("Phone numbers, plates, proper names on road signs, issuing authorities: first `clues.py lookup`, then `board.py apply` (`board.py ingest` does it for calling codes).")
    else:
        L.append("No text read" + (f" (OCR {status.get('ocr')})" if status.get("ocr") != "ok" else ". Maybe there really is no text, or it's too small: zoom in by hand with imgprep.py zoom and look again"))
    if text_clues:
        L += ["", "### What the text points to", ""]
        for c in text_clues:
            where = f" → {txc.country_names(c['countries'])}" if c.get("countries") and len(c["countries"]) <= 6 else \
                    (f" → {len(c['countries'])} countries" if c.get("countries") else "")
            L.append(f"- [{c['status']}] {c['text']}{where}")
        if any(c["kind"] == "place-name" for c in text_clues):
            L.append("- Place names: `poi.py \"<name>\" --city <city>` / `gazetteer.py` for coordinates; list every same-name place.")
        if any(c["kind"] == "phone-local" for c in text_clues):
            L.append("- National-format phone numbers: once the country is a candidate, `clues.py lookup area-code <prefix> --country <cc>`.")
    L += ["", "## Reverse image search", ""]
    if args.no_rev:
        L.append("Not done (--no-rev). This is not \"searched, nothing found\".")
        L.append("")
    else:
        L.append(f"Engines: {', '.join(engines)} ({engine_why})" + (f"; fallback {', '.join(fallback)} " + ("ran" if any(f in searched for f in fallback) else "not needed") if fallback else ""))
        for eng in list(engines) + [f for f in fallback if f in searched]:
            st = status.get(f"rev-{eng}", "not run")
            L.append(f"- {eng}: {st}")
        refused = [e for e in entries if e["error"] or e["refused"]]
        if refused:
            L.append("- Items the engine refused or failed (not the same as nothing found): "
                     + "; ".join(f"{e['variant']}/{e['engine']}: {_first(e['error']) or 'refused'}" for e in refused))
        L.append("")
        L.append("### Coverage")
        L.append("")
        L.append("| Image | " + " | ".join(searched) + " |")
        L.append("|---|" + "---|" * len(searched))
        all_imgs = list(dict.fromkeys(i for v in searched.values() for i in v))
        by = {(e["variant"], e["engine"]): e for e in entries}
        for img in all_imgs:
            stem = Path(img).stem
            cells = []
            for eng, imgs in searched.items():
                e = by.get((stem, eng))
                if img not in imgs:
                    cells.append("not searched")
                elif not e:
                    cells.append("no result file")
                elif e["error"] or e["refused"]:
                    cells.append("refused/failed")
                elif e["guess"] or e["links"] or e["similar_n"]:
                    cells.append(f"{len(e['guess'])} tags, {len(e['links'])} links" + (f", {e['similar_n']} similar" if e["similar_n"] else ""))
                else:
                    cells.append("nothing found")
            L.append(f"| `{stem}` | " + " | ".join(cells) + " |")
        L.append("")
        L.append("Not searched by this script: Google Lens, Bing Visual Search and TinEye (they ask a server for human verification). "
                 "With a browser tool in the session, upload the original and the first crop to https://lens.google.com and https://www.bing.com/visualsearch "
                 "and log the hits like these; without one, say they were skipped.")
        L.append("")
        baidu = sorted([e for e in entries if e["engine"] == "baidu"], key=lambda e: e["variant"] != photo.stem)
        if baidu:
            L.append("### Similar images (Baidu; open the contact sheet first)")
            L.append("")
            L.append("A near-duplicate photo is the fastest route to a location: the same object or scene has often been photographed by others and posted on Dianping, Douyin, Xiaohongshu, and the source page's shop name, scenic-area name or location tag gives the place directly. "
                     "Open the contact sheet and compare each cell with the query image in the top-left corner on **fixed features** (shapes of structural parts, soot and damage, the mountains/buildings/bridges/pylons behind); merely the same kind of object doesn't count. "
                     "For a near-duplicate: number i is `similar[i]` in that image's JSON, `from` is the source page, `site` is the site; look through the other images on the same source page too. "
                     "For sources that need a login, don't log in and don't bypass verification; instead do a keyword search from image features + site type. Look at the original image's sheet first; look at the variants' sheets only if the original's has no near-duplicate.")
            L.append("")
            for e in baidu:
                head = f"**{e['variant']}**: "
                if e["error"]:
                    L.append(f"- {head}Baidu error ({_first(e['error'])}), no similar images captured; doesn't count as searched with nothing found")
                elif not e["similar_n"]:
                    L.append(f"- {head}no similar images captured (Baidu returned none, or the page layout changed); open the screenshot `rev/{e['shot']}` and check for a \"相似图片\" (similar images) section")
                else:
                    sites = ", ".join(f"{s} {n}" for s, n in e["similar_sites"][:8])
                    sheet = f"contact sheet `rev/{e['similar_sheet']}` (first {min(24, e['similar_n'])})" if e["similar_sheet"] else "no contact sheet"
                    note = f"; {e['similar_note']}" if e["similar_note"] else ""
                    L.append(f"- {head}{e['similar_n']} images ({sites}); {sheet}{note}; source list in `similar` of `rev/{e['json']}`")
            L.append("")
        L.append("### Tiered vote count (several variants from one engine naming the same city count as one vote; conflicting specific places don't cancel city votes)")
        L.append("")
        if votes.get("country"):
            for t, engs in sorted(votes["country"].items(), key=lambda kv: -len(kv[1])):
                L.append(f"- Country level **{t}**: {len(engs)} votes ({', '.join(engs)})")
        if votes["city"]:
            for t, engs in sorted(votes["city"].items(), key=lambda kv: -len(kv[1])):
                L.append(f"- City level **{t}**: {len(engs)} votes ({', '.join(engs)})")
        else:
            L.append("- City level: none")
        if votes["place"]:
            for t, srcs in sorted(votes["place"].items(), key=lambda kv: -len(kv[1])):
                L.append(f"- Specific place **{t}**: {len(srcs)} times ({', '.join(srcs)}) → `poi.py \"{t}\" --city <city> --region <cc>` to get coordinates; list every same-name place, then verify")
        else:
            L.append("- Specific place level: none")
        if votes.get("link_tld"):
            L.append("- Result pages by country-code domain: " + "; ".join(f"**{cc}** {len(h)} ({', '.join(h[:3])})" for cc, h in list(votes["link_tld"].items())[:6])
                     + ". Pages about a place are often hosted in its country; travel sites are not.")
        L.append("")
        L.append("### Each image, each engine")
        L.append("")
        for e in entries:
            L.append(f"**{e['variant']} / {e['engine']}**" + (f" (screenshot `rev/{e['shot']}`, always open it)" if e["shot"] else " (no screenshot)"))
            if e["similar_sheet"]:
                L.append(f"- Similar images: {e['similar_n']}, contact sheet `rev/{e['similar_sheet']}` (see above)")
            for g in e["guess"]:
                L.append(f"- Tag: {g[:200]}")
            for ln in e["links"][:8]:
                L.append(f"- [{ln.get('site', '')}] {ln.get('title', '')[:80]} — {ln.get('url', '')[:100]}")
            L.append("")
        if queries:
            L.append("### Keyword search of the text read")
            L.append("")
            if not text_results:
                L.append(f"- Queries {queries}: {status.get('text-search', 'not run')}")
            for r in text_results:
                L.append(f"**\"{r['query']}\" / {r['engine']}**" + (f" (screenshot `q/{r['shot']}`)" if r["shot"] else " (no screenshot)") + (f": failed, {_first(r['error'])}" if r["error"] else ""))
                for ln in r["links"]:
                    L.append(f"- [{ln.get('site', '')}] {ln.get('title', '')[:80]} — {ln.get('url', '')[:100]}")
                L.append("")
    L += ["## Clues for the board", ""]
    if clues:
        L.append(f"`board.py ingest {out / 'intake.json'}` records these (status as shown) and applies country hints as evidence (capped by status; nothing is excluded) "
                 "and the calling-code lookups two OCR readers agree on; a number one reader read is a follow-up to check by eye. "
                 "Add `--clues-only` to only record them (a later ingest applies the rest).")
        L.append("")
        for c in clues:
            L.append(f"- {c['id']} [{c['kind']}/{c['status']}] {c['text']}")
    else:
        L.append("None found by the scripts: every clue has to come from looking at the image.")
    L.append("")
    L += ["## Output files", "", f"- Edge crops: `edges/` ({len(fresh(out / 'edges'))} images; look at the four edges and four corners one by one)",
          f"- Variants: `variants/` ({len(fresh(out / 'variants'))} images)", "- OCR annotated image: `ocr.png`" if _new_output(out / "ocr.png", previous) else None,
          f"- Image-search screenshots: `rev/` ({len(fresh(rev_dir, '*.png')) if rev_dir.exists() else 0} images)" if not args.no_rev else None,
          f"- Baidu similar-image contact sheets: `rev/*_baidu_similar.jpg` ({len(fresh(rev_dir, '*_baidu_similar.jpg')) if rev_dir.exists() else 0})" if not args.no_rev else None,
          f"- Keyword-search screenshots: `q/` ({len(fresh(q_dir, '*.png'))})" if q_dir.exists() else None,
          "- Sun check: `sun.json`" if sun else None, "",
          "## Status", ""]
    for k, v in status.items():
        L.append(f"- {k}: {v}")
    (out / "intake.md").write_text("\n".join(x for x in L if x is not None), encoding="utf-8")
    print("\n".join(L[:6]))
    print(f"-> {out / 'intake.md'} (read this)")
    if result == "failed":
        sys.exit(f"intake: every enabled visual step failed ({', '.join(visual)}); see {out / 'intake.md'}")


def _load_json(path: Path):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (ValueError, OSError):
        return None


def _measure_lines(out: Path, measured: bool = True) -> list[str]:
    """The first measurements of `measure.py survey`, at the top of the report: numbers first, then what they assume."""
    f = out / "measure" / "survey.json"
    L = ["## First measurements (measure.py survey: do these before anything else)", ""]
    if not measured or not f.exists():
        return L + ["Not available (see Status). Run `measure.py survey --image <photo>` by hand before going on.", ""]
    try:
        m = json.loads(f.read_text(encoding="utf-8"))
    except (ValueError, OSError):
        return L + ["`measure/survey.json` could not be read; rerun `measure.py survey`.", ""]
    hz, ch, fo = m["horizon"], m["camera_height"], m["focal"]
    hf = fo["hfov_deg"]
    L.append(f"- Camera height **{ch['m']:g} ± {ch['sigma_m']:g} m** ({ch['source']})")
    if hz["reliable"]:
        L.append(f"- Horizon row **{hz['row']:.0f}** of {m['image_size'][1]} ({hz['source']}), roll {hz['roll_deg']:+.1f}°")
    L.append(f"- Field of view **{hf[0]:g}°" + (f"–{hf[-1]:g}°** (assumed range)" if len(hf) > 1 else "** (" + fo["source"] + ")"))
    for t in m.get("ground_distances", []):
        L.append(f"- Ground at row {t['row']:.0f}: **{t['text']}** ({t['low']['ft']:.0f}–{t['high']['ft']:.0f} ft)")
    if hz["reliable"]:
        L.append(f"- The visible horizon from this height is {m['horizon_distance']['text']} away")
    for a in m.get("assumptions", []):
        L.append(f"- **Assumption:** {a}")
    L += ["", "Annotated image: `measure/survey.png`. Put these numbers in the report; tighten them with `measure.py camheight / vanishing / ground` as soon as the photo gives a car, a door, a person or road lines of known size. "
          "Record them on the board: `board.py clue \"<what the numbers say>\" --kind measure --status computed --file measure/survey.json`.", ""]
    return L


def _unreadable_input(photo: Path, out: Path, err: ImageReadError, timed) -> None:
    """The photo itself can't be decoded: still try its metadata (a RAW often carries GPS and time), write a short report, exit 2."""
    res = timed("exif", lambda: _run([*RUN, _script("exif.py"), str(photo)]))
    try:
        exif_json = json.loads(res[1].strip().splitlines()[0]) if res[1].strip() else {}
    except Exception:  # noqa: BLE001
        exif_json = {}
    (out / "exif.json").write_text(json.dumps(exif_json, ensure_ascii=False, indent=1), encoding="utf-8")
    L = [f"# Step 1 report: {photo.name}", "", f"**Result: input unreadable.** {err.reason}.",
         "No crops, variants, OCR or image search were done.", "", "## Metadata", "",
         "```\n" + json.dumps(exif_json, ensure_ascii=False, indent=1)[:1500] + "\n```" if exif_json else "No metadata could be read either."]
    (out / "intake.md").write_text("\n".join(L), encoding="utf-8")
    (out / "intake.json").write_text(json.dumps({"photo": str(photo), "input": {"error": err.category, "reason": err.reason}, "result": "input unreadable",
                                                 "exif": exif_json}, ensure_ascii=False, indent=1), encoding="utf-8")
    print("\n".join(L[:4]))
    print(f"-> {out / 'intake.md'}")
    sys.exit(2)


if __name__ == "__main__":
    # Chinese Windows outputs GBK by default: it crashes on m², ñ, and Chinese text the agent reads comes out garbled
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8", errors="backslashreplace")
    main()
