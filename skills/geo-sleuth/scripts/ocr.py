#!/usr/bin/env python3
# /// script
# requires-python = ">=3.10"
# dependencies = ["pillow", "pillow-heif", "pyobjc-framework-Vision; sys_platform == 'darwin'", "pyobjc-framework-Quartz; sys_platform == 'darwin'", "rapidocr-onnxruntime"]
# ///
"""Read the text in a photo (second reader): runs on the whole image, a contrast-enhanced copy, upscaled, and in tiles; merges
and dedupes; records which passes agree on each line and which text was only readable after zooming.

Backends: on macOS, Apple Vision (local, no download; the requested languages are matched to the ones this macOS supports,
with automatic language detection where available); on other systems or when Vision isn't available, RapidOCR (Chinese and
English models). When Tesseract is installed (`tesseract` on PATH, with language packs), it runs as a second reader for the
requested languages the first backend can't read (Cyrillic, Thai, Korean, Arabic, Greek, accented Latin ...): `--backend`
picks one explicitly. `doctor.py` lists the Tesseract languages installed.

Each item: text, conf, box, pass (the pass whose reading was kept: full / enh / up / tile), passes (every pass that saw a
line there), agree (how many passes read the same text), backends (how many different OCR readers read it the same way: passes
of one reader share its errors, two readers are an independent check), backend, script (main writing system of the text).
Text read only after upscaling or tiling (pass = up / tile) and seen by one pass is just an assumption; go back to the
original image and zoom in to take a look. A line that two passes read the same way is much more reliable.

  ocr.py photo.jpg [--langs zh-Hans,en] [--backend auto] [--upscale 2] [--tiles 2x2] [--no-enhance] [--min-conf 0.3] [--out ocr.json] [--draw ocr.png]

Examples:
  ocr.py photo.jpg --out ocr.json --draw ocr.png
  ocr.py photo.jpg --langs zh-Hans,zh-Hant,en,ja --tiles 3x3 --upscale 3     # lots of small distant text: finer tiles, more upscaling
  ocr.py photo.jpg --langs ru,uk,kk,en --backend tesseract                    # Cyrillic signage with Tesseract only
"""
from __future__ import annotations

import argparse
from _image import open_photo
import json
import re
import shutil
import subprocess
import sys
import time
import unicodedata
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageOps

sys.path.insert(0, str(Path(__file__).parent))
from _textclues import main_script  # noqa: E402

# Requested language → Tesseract traineddata name
TESS_LANG = {"zh-Hans": "chi_sim", "zh-Hant": "chi_tra", "en": "eng", "ja": "jpn", "ko": "kor", "fr": "fra", "es": "spa", "pt": "por",
             "de": "deu", "it": "ita", "ru": "rus", "th": "tha", "vi": "vie", "ar": "ara", "he": "heb", "el": "ell", "uk": "ukr",
             "tr": "tur", "pl": "pol", "hi": "hin", "ka": "kat", "hy": "hye", "km": "khm", "lo": "lao", "my": "mya", "si": "sin",
             "bn": "ben", "ta": "tam", "fa": "fas", "nl": "nld", "sv": "swe", "no": "nor", "da": "dan", "fi": "fin", "cs": "ces",
             "sk": "slk", "ro": "ron", "hu": "hun", "id": "ind", "ms": "msa", "kk": "kaz", "ky": "kir", "mn": "mon", "sr": "srp",
             "bg": "bul", "hr": "hrv", "sl": "slv", "lt": "lit", "lv": "lav", "et": "est", "ca": "cat", "eu": "eus", "gl": "glg",
             "az": "aze", "uz": "uzb", "tg": "tgk", "ur": "urd", "ne": "nep", "am": "amh", "mk": "mkd", "be": "bel", "sq": "sqi"}
# Languages RapidOCR's default Chinese model reads well; anything else goes to Tesseract when it's installed
RAPID_LANGS = {"zh-Hans", "zh-Hant", "en"}
TESS_MAX_LANGS = 6   # Tesseract slows down and guesses worse with many languages at once
NON_LATIN = {"ru", "uk", "be", "bg", "mk", "sr", "kk", "ky", "mn", "tg", "ko", "th", "ar", "fa", "ur", "he", "el", "ka", "hy", "hi", "ne",
             "bn", "ta", "si", "km", "lo", "my", "am", "ja", "zh-Hans", "zh-Hant"}


def _iou(a, b) -> float:
    x0, y0, x1, y1 = max(a[0], b[0]), max(a[1], b[1]), min(a[2], b[2]), min(a[3], b[3])
    inter = max(0, x1 - x0) * max(0, y1 - y0)
    ua = (a[2] - a[0]) * (a[3] - a[1]) + (b[2] - b[0]) * (b[3] - b[1]) - inter
    return inter / ua if ua > 0 else 0.0


class VisionOCR:
    name = "apple-vision"

    def __init__(self, langs: list[str]):
        import Quartz  # noqa: F401
        import Vision
        self.Vision = Vision
        self.langs, self.unsupported = self._negotiate(langs)

    def _negotiate(self, langs: list[str]) -> tuple[list[str], list[str]]:
        """Vision names languages like en-US, fr-FR, zh-Hans: match each requested one to a supported code by its language part.
        An unsupported language in the list makes some macOS versions fall back to English only, so it is left out."""
        try:
            req = self.Vision.VNRecognizeTextRequest.alloc().init()
            req.setRecognitionLevel_(self.Vision.VNRequestTextRecognitionLevelAccurate)
            sup, _ = req.supportedRecognitionLanguagesAndReturnError_(None)
            sup = [str(x) for x in (sup or [])]
        except Exception:  # noqa: BLE001
            return langs, []
        if not sup:
            return langs, []
        ok, missing = [], []
        for lang in langs:
            hit = next((x for x in sup if x == lang), None) or next((x for x in sup if x.split("-")[0] == lang.split("-")[0]), None)
            if hit and hit not in ok:
                ok.append(hit)
            elif not hit:
                missing.append(lang)
        return ok or langs, missing

    def run(self, im: Image.Image) -> list[dict]:
        import io
        from Foundation import NSData
        Vision = self.Vision
        buf = io.BytesIO()
        im.convert("RGB").save(buf, format="PNG")
        data = NSData.dataWithBytes_length_(buf.getvalue(), len(buf.getvalue()))
        handler = Vision.VNImageRequestHandler.alloc().initWithData_options_(data, None)
        req = Vision.VNRecognizeTextRequest.alloc().init()
        req.setRecognitionLevel_(Vision.VNRequestTextRecognitionLevelAccurate)
        req.setUsesLanguageCorrection_(False)      # don't "correct" proper names away
        try:
            req.setRecognitionLanguages_(self.langs)
        except Exception:  # noqa: BLE001
            pass
        try:
            req.setAutomaticallyDetectsLanguage_(True)   # macOS 13+: picks the language per line among the supported ones
        except Exception:  # noqa: BLE001
            pass
        ok, err = handler.performRequests_error_([req], None)
        if not ok:
            raise RuntimeError(f"Vision failed: {err}")
        W, H = im.size
        out = []
        for obs in req.results() or []:
            cand = obs.topCandidates_(1)
            if not cand:
                continue
            text = str(cand[0].string())
            conf = float(cand[0].confidence())
            bb = obs.boundingBox()          # normalized, origin at bottom-left
            x, y, w, h = bb.origin.x, bb.origin.y, bb.size.width, bb.size.height
            out.append({"text": text, "conf": round(conf, 3), "box": [int(x * W), int((1 - y - h) * H), int((x + w) * W), int((1 - y) * H)]})
        return out


class RapidOCRBackend:
    name = "rapidocr"

    def __init__(self, langs: list[str]):
        from rapidocr_onnxruntime import RapidOCR
        self.ocr = RapidOCR()
        self.unsupported = [x for x in langs if x not in RAPID_LANGS]

    def run(self, im: Image.Image) -> list[dict]:
        import numpy as np
        res, _ = self.ocr(np.array(im.convert("RGB"))[:, :, ::-1])
        out = []
        for box, text, conf in res or []:
            xs = [p[0] for p in box]
            ys = [p[1] for p in box]
            out.append({"text": str(text), "conf": round(float(conf), 3), "box": [int(min(xs)), int(min(ys)), int(max(xs)), int(max(ys))]})
        return out


def tesseract_langs() -> list[str]:
    """Installed Tesseract languages ([] when Tesseract isn't on PATH)."""
    exe = shutil.which("tesseract")
    if not exe:
        return []
    try:
        r = subprocess.run([exe, "--list-langs"], capture_output=True, text=True, timeout=20)
    except Exception:  # noqa: BLE001
        return []
    return [ln.strip() for ln in (r.stdout + r.stderr).splitlines()[1:] if ln.strip() and " " not in ln.strip() and ln.strip() != "osd"]


class TesseractBackend:
    name = "tesseract"

    def __init__(self, langs: list[str], installed: list[str] | None = None):
        self.exe = shutil.which("tesseract")
        if not self.exe:
            raise RuntimeError("tesseract is not on PATH")
        have = installed if installed is not None else tesseract_langs()
        # Scripts the first backend can't read at all come first; Latin languages (whose letters it mostly reads) fill what's left
        order = sorted(langs, key=lambda x: (x not in NON_LATIN, langs.index(x)))
        want = [TESS_LANG.get(x, x) for x in order]
        self.codes = [c for c in dict.fromkeys(want) if c in have][:TESS_MAX_LANGS]
        if not self.codes:
            raise RuntimeError(f"none of the requested languages is installed for Tesseract (installed: {', '.join(have) or 'none'})")
        self.unsupported = [x for x in langs if TESS_LANG.get(x, x) not in self.codes]

    def run(self, im: Image.Image) -> list[dict]:
        import io
        buf = io.BytesIO()
        im.convert("RGB").save(buf, format="PNG")
        r = subprocess.run([self.exe, "stdin", "stdout", "-l", "+".join(self.codes), "--psm", "11", "tsv"], input=buf.getvalue(),
                           capture_output=True, timeout=300)
        if r.returncode != 0:
            raise RuntimeError(f"tesseract failed: {r.stderr.decode('utf-8', 'replace')[-200:]}")
        return parse_tsv(r.stdout.decode("utf-8", "replace"))


def parse_tsv(tsv: str) -> list[dict]:
    """Tesseract TSV words → lines: words with the same block/paragraph/line join into one item; conf is the mean word confidence."""
    lines: dict = {}
    rows = tsv.splitlines()
    for row in rows[1:]:
        f = row.split("\t")
        if len(f) < 12 or f[0] != "5":
            continue
        word = f[11].strip()
        try:
            conf = float(f[10])
        except ValueError:
            continue
        if not word or conf < 0:
            continue
        x, y, w, h = (int(v) for v in f[6:10])
        key = (f[1], f[2], f[3], f[4])
        ln = lines.setdefault(key, {"words": [], "confs": [], "box": [x, y, x + w, y + h]})
        ln["words"].append(word)
        ln["confs"].append(conf)
        b = ln["box"]
        ln["box"] = [min(b[0], x), min(b[1], y), max(b[2], x + w), max(b[3], y + h)]
    out = []
    for ln in lines.values():
        text = " ".join(ln["words"])
        out.append({"text": text, "conf": round(sum(ln["confs"]) / len(ln["confs"]) / 100, 3), "box": ln["box"]})
    return out


def backend(langs: list[str], which: str = "auto") -> list:
    """The OCR backends to run, primary first. auto = Vision on macOS (else RapidOCR) + Tesseract for the requested languages
    the primary can't read, when Tesseract is installed."""
    bes: list = []
    if which == "vision":
        # An explicit choice is that backend or an error, never a silent substitute
        if sys.platform != "darwin":
            sys.exit("Apple Vision OCR runs only on macOS: use --backend auto, rapidocr or tesseract")
        try:
            return [VisionOCR(langs)]
        except Exception as e:  # noqa: BLE001
            sys.exit(f"Apple Vision unavailable ({str(e)[:160]})")
    if which in ("auto", "all") and sys.platform == "darwin":
        try:
            bes.append(VisionOCR(langs))
        except Exception as e:  # noqa: BLE001
            print(f"Apple Vision unavailable ({str(e)[:120]}), using RapidOCR instead", file=sys.stderr)
    if which in ("rapidocr", "all") or (which == "auto" and not bes):
        try:
            bes.append(RapidOCRBackend(langs))
        except Exception as e:  # noqa: BLE001
            print(f"RapidOCR unavailable ({str(e)[:120]})", file=sys.stderr)
    if which in ("tesseract", "all") or (which == "auto" and bes and getattr(bes[0], "unsupported", None)):
        extra = langs if which in ("tesseract", "all") else bes[0].unsupported + (["en"] if "en" in langs else [])
        try:
            bes.append(TesseractBackend(extra))
        except Exception as e:  # noqa: BLE001
            if which in ("tesseract", "all") or not bes:
                print(f"Tesseract unavailable ({str(e)[:160]})", file=sys.stderr)
    if not bes:
        sys.exit("No OCR backend available: install RapidOCR (uv run does it) or Tesseract")
    return bes


def _key(text: str) -> str:
    """Comparison form of a reading: NFKC, case, accents and spacing ignored. Look-alikes (O/0, I/l/1) are NOT folded:
    "ST0P" and "STOP" are two different readings, and the better one wins on confidence."""
    t = unicodedata.normalize("NFKD", unicodedata.normalize("NFKC", text).lower())
    t = "".join(ch for ch in t if not unicodedata.combining(ch))
    return re.sub(r"[\s\W_]+", "", t)


def _overlap(a, b) -> float:
    """max(IoU, share of the smaller box inside the larger): a tile fragment inside a whole line counts as the same place."""
    x0, y0, x1, y1 = max(a[0], b[0]), max(a[1], b[1]), min(a[2], b[2]), min(a[3], b[3])
    inter = max(0, x1 - x0) * max(0, y1 - y0)
    small = min((a[2] - a[0]) * (a[3] - a[1]), (b[2] - b[0]) * (b[3] - b[1]))
    return max(_iou(a, b), inter / small if small > 0 else 0.0)


def _accented(text: str) -> int:
    return sum(1 for ch in text if ch.isalpha() and ord(ch) > 127)


def _junk(text: str, conf: float) -> bool:
    """OCR noise: no letter or digit, one character read with low confidence, or one character repeated."""
    t = text.strip()
    if not any(ch.isalnum() for ch in t):
        return True
    if len(t) == 1 and conf < 0.8:
        return True
    core = re.sub(r"\s", "", t)
    return len(core) >= 4 and len(set(core)) == 1


def enhance(im: Image.Image) -> Image.Image:
    """Grayscale, contrast stretched with 1% clipping, sharpened: helps faded, low-contrast and backlit signs."""
    g = ImageOps.autocontrast(im.convert("L"), cutoff=1)
    return g.filter(ImageFilter.UnsharpMask(radius=2, percent=150, threshold=3)).convert("RGB")


PASS_RANK = {"full": 0, "enh": 1, "up": 2, "tile": 3}


def recognize(im: Image.Image, be, upscale: float, tiles: tuple[int, int], min_conf: float, enhance_pass: bool = False) -> list[dict]:
    """Run every pass with every backend (be: one backend or a list) and merge overlapping readings into one item each."""
    bes = be if isinstance(be, list) else [be]
    W, H = im.size
    found: list[dict] = []

    def add(items, pass_name, bname, ox=0, oy=0, scale=1.0):
        for it in items:
            text = it["text"].strip()
            if it["conf"] < min_conf or not text or _junk(text, it["conf"]):
                continue
            b = it["box"]
            box = [int(ox + b[0] / scale), int(oy + b[1] / scale), int(ox + b[2] / scale), int(oy + b[3] / scale)]
            new = {"text": text, "conf": it["conf"], "box": box, "pass": pass_name, "backend": bname}
            for old in found:
                if _iou(old["box"], box) > 0.4 or _overlap(old["box"], box) > 0.7:
                    if pass_name not in old["passes"]:
                        old["passes"].append(pass_name)
                    k_new, k_old = _key(text), _key(old["text"])
                    if k_new == k_old:
                        old["_agree"].add(f"{bname}/{pass_name}")
                        if new["conf"] > old["conf"]:
                            old["conf"] = new["conf"]
                        if _accented(text) > _accented(old["text"]):    # same reading, one backend kept the accents (ñ, ü, ş): keep them
                            old["text"] = text
                        if PASS_RANK[pass_name] < PASS_RANK[old["pass"]]:   # the same reading from a less zoomed pass: keep that pass
                            old["pass"], old["box"] = pass_name, box
                    elif k_new and k_new in k_old:
                        pass                                            # a fragment of a line already read
                    elif len(old["_agree"]) >= 2:
                        pass                                            # two passes agreed: one other reading doesn't overturn them
                    elif new["conf"] > old["conf"] + 0.05 or (len(text) > len(old["text"]) and new["conf"] >= old["conf"] - 0.1):
                        old.update(new)
                        old["_agree"] = {f"{bname}/{pass_name}"}
                    break
            else:
                new["passes"] = [pass_name]
                new["_agree"] = {f"{bname}/{pass_name}"}
                found.append(new)

    for n, b in enumerate(bes):
        add(b.run(im), "full", b.name)
        if enhance_pass and n == 0:
            add(b.run(enhance(im)), "enh", b.name)
        if upscale and upscale > 1:
            big = im.resize((int(W * upscale), int(H * upscale)), Image.LANCZOS)
            add(b.run(big), "up", b.name, scale=upscale)
        r, c = tiles
        if r * c > 1 and n == 0:      # second readers (Tesseract) run on the whole image only: tiles cost minutes there
            tw, th = W / c, H / r
            for i in range(r):
                for j in range(c):
                    # Each tile keeps a 10% overlap so text isn't cut at the edges
                    x0, y0 = max(0, int(j * tw - tw * 0.1)), max(0, int(i * th - th * 0.1))
                    x1, y1 = min(W, int((j + 1) * tw + tw * 0.1)), min(H, int((i + 1) * th + th * 0.1))
                    s = max(upscale or 1, 2)
                    crop = im.crop((x0, y0, x1, y1)).resize((int((x1 - x0) * s), int((y1 - y0) * s)), Image.LANCZOS)
                    add(b.run(crop), "tile", b.name, ox=x0, oy=y0, scale=s)
    for f in found:
        ag = f.pop("_agree")
        f["agree"] = len(ag)                                    # passes that read the same text (correlated if one reader)
        f["backends"] = len({a.split("/")[0] for a in ag})      # different readers that read it: the independent check
        f["passes"].sort(key=lambda p: PASS_RANK[p])
        sc = main_script(f["text"])
        if sc:
            f["script"] = sc
    found.sort(key=lambda t: (-t["agree"], -t["conf"]))
    return found


def _where(box, W, H) -> str:
    cx, cy = (box[0] + box[2]) / 2 / W, (box[1] + box[3]) / 2 / H
    v = "top" if cy < 0.33 else ("bottom" if cy > 0.67 else "middle")
    h = "left" if cx < 0.33 else ("right" if cx > 0.67 else "center")
    return f"{v}-{h}" if (v, h) != ("middle", "center") else "center"


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("image")
    ap.add_argument("--langs", default="zh-Hans,zh-Hant,en,ja,ko,fr,es,pt,de,it,ru,th,vi,uk,ar,el,tr,pl",
                    help="languages to read, BCP-47 style (zh-Hans, en, ru ...); each backend uses the ones it supports")
    ap.add_argument("--backend", choices=["auto", "vision", "rapidocr", "tesseract", "all"], default="auto",
                    help="auto: Vision on macOS, else RapidOCR, plus Tesseract (if installed) for languages the first can't read")
    ap.add_argument("--no-enhance", action="store_true", help="skip the contrast-enhanced pass")
    ap.add_argument("--upscale", type=float, default=2)
    ap.add_argument("--tiles", default="2x2")
    ap.add_argument("--min-conf", type=float, default=0.3)
    ap.add_argument("--out")
    ap.add_argument("--draw")
    args = ap.parse_args()
    im = open_photo(args.image, "image")
    t0 = time.time()
    langs = [x.strip() for x in args.langs.split(",") if x.strip()]
    bes = backend(langs, args.backend)
    r, c = (int(v) for v in args.tiles.lower().split("x"))
    found = recognize(im, bes, args.upscale, (r, c), args.min_conf, not args.no_enhance)
    W, H = im.size
    names = "+".join(b.name for b in bes)
    print(f"{names}: {len(found)} items, {time.time() - t0:.1f}s (image {W}×{H})")
    unread = sorted(set.intersection(*(set(getattr(b, "unsupported", []) or []) for b in bes))) if bes else []
    if unread:
        print(f"Languages not read in this run: {', '.join(unread)}" + (f" (Tesseract reads at most {TESS_MAX_LANGS} at once: pass --langs to choose)"
              if shutil.which("tesseract") else " (install Tesseract with those language packs to read them)"))
    print(f"{'conf':>5} {'agree':>5} {'pass':<5} {'where':<13} text")
    for t in found:
        print(f"{t['conf']:>5.2f} {t['agree']:>5} {t['pass']:<5} {_where(t['box'], W, H):<13} {t['text']}")
    if any(t["pass"] in ("up", "tile") and t["agree"] < 2 for t in found):
        print("Text with pass=up/tile read by one pass only was only readable after zooming; treat it as an assumption: go back to the original, zoom in and look before using it")
    if args.out:
        Path(args.out).write_text(json.dumps({"image": args.image, "size": [W, H], "backend": names, "backends": [b.name for b in bes],
                                              "langs_unread": unread, "items": found}, ensure_ascii=False, indent=1), encoding="utf-8")
        print(f"-> {args.out}")
    if args.draw:
        im = im.convert("RGB")                       # palette / grayscale / CMYK photos can't take colored outlines
        d = ImageDraw.Draw(im)
        for t in found:
            col = "lime" if t["pass"] in ("full", "enh") or t["agree"] >= 2 else "yellow"
            d.rectangle(t["box"], outline=col, width=2)
            d.text((t["box"][0], max(0, t["box"][1] - 12)), f"{t['text'][:20]} {t['conf']:.2f}", fill=col)
        im.save(args.draw)
        print(f"-> {args.draw} (green = read from the whole image or by two passes, yellow = read by one zoomed pass only)")


if __name__ == "__main__":
    # Chinese Windows outputs GBK by default: it crashes on m², ñ, and Chinese text the agent reads comes out garbled
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8", errors="backslashreplace")
    main()
