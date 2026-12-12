"""Structured clues from text read in a photo (OCR lines): writing systems, language-specific letters and street words,
phone numbers with a country calling code, web domains and e-mail addresses (country-code top-level domains),
currency signs, the Japanese postal mark, Chinese place names.

Every clue says what it points to as a set of ISO 3166-1 alpha-2 codes (`countries`) when it points to countries at all,
and how strong it is (`lr`, a likelihood ratio board.py clamps by status). These are hints for ranking, never grounds
for exclusion: a Thai restaurant in London has Thai script, a Spanish shop sign can be anywhere in Latin America.
Standard library only.
"""
from __future__ import annotations

import json
import re
import unicodedata
from pathlib import Path

DATA = Path(__file__).resolve().parent.parent / "data"

# (script, regex of its code points, countries it points to or None when too many to help)
SCRIPTS = [
    ("Hangul", r"[가-힯ᄀ-ᇿ㄰-㆏]", ["KR", "KP"]),
    ("Kana", r"[぀-ゟ゠-ヿㇰ-ㇿ]", ["JP"]),
    ("Han", r"[一-鿿㐀-䶿]", None),
    ("Thai", r"[฀-๿]", ["TH"]),
    ("Lao", r"[຀-໿]", ["LA"]),
    ("Khmer", r"[ក-៿]", ["KH"]),
    ("Myanmar", r"[က-႟]", ["MM"]),
    ("Sinhala", r"[඀-෿]", ["LK"]),
    ("Georgian", r"[Ⴀ-ჿᲐ-Ჿ]", ["GE"]),
    ("Armenian", r"[԰-֏]", ["AM"]),
    ("Greek", r"[Ͱ-Ͽἀ-῿]", ["GR", "CY"]),
    ("Hebrew", r"[֐-׿]", ["IL"]),
    ("Ethiopic", r"[ሀ-፿]", ["ET", "ER"]),
    ("Thaana", r"[ހ-޿]", ["MV"]),
    ("Tibetan", r"[ༀ-࿿]", ["CN", "BT", "NP", "IN"]),
    ("Mongolian", r"[᠀-᢯]", ["CN", "MN"]),
    ("Devanagari", r"[ऀ-ॿ]", ["IN", "NP"]),
    ("Bengali", r"[ঀ-৿]", ["BD", "IN"]),
    ("Gurmukhi", r"[਀-੿]", ["IN"]),
    ("Gujarati", r"[઀-૿]", ["IN"]),
    ("Tamil", r"[஀-௿]", ["IN", "LK", "SG", "MY"]),
    ("Telugu", r"[ఀ-౿]", ["IN"]),
    ("Kannada", r"[ಀ-೿]", ["IN"]),
    ("Malayalam", r"[ഀ-ൿ]", ["IN"]),
    ("Arabic", r"[؀-ۿݐ-ݿﭐ-﷿ﹰ-﻿]", None),
    ("Cyrillic", r"[Ѐ-ӿԀ-ԯ]", None),
    ("Latin", r"[A-Za-zÀ-ɏḀ-ỿ]", None),
]
_SCRIPT_RX = [(n, re.compile(rx), c) for n, rx, c in SCRIPTS]

# Letters that narrow a script to a language, checked in this order (Vietnamese before the đ of the Balkans, etc.)
LETTERS = [
    ("Vietnamese", "ạảấầẩẫậắằẳẵặẹẻẽếềểễệỉịọỏốồổỗộớờởỡợụủứừửữựỳỵỷỹơư", ["VN"]),
    ("Ukrainian", "їєґ", ["UA"]),
    ("Belarusian", "ў", ["BY"]),
    ("Macedonian", "ѓќѕ", ["MK"]),
    ("Serbian/Montenegrin/Bosnian (Cyrillic)", "ђћџљњј", ["RS", "ME", "BA", "MK"]),
    ("Kazakh", "әғқңөұүһ", ["KZ"]),
    ("Tajik", "ӣӯҳҷ", ["TJ"]),
    ("Kyrgyz/Mongolian", "өү", ["KG", "MN", "KZ"]),
    ("Hungarian", "őű", ["HU"]),
    ("Polish", "łżźśńąę", ["PL"]),
    ("Czech", "řů", ["CZ"]),
    ("Slovak", "ľĺŕ", ["SK"]),
    ("Romanian", "șțăîâ", ["RO", "MD"]),
    ("Azerbaijani", "ə", ["AZ"]),
    ("Turkish", "ğış", ["TR", "CY"]),
    ("Icelandic/Faroese", "ðþ", ["IS", "FO"]),
    ("Latvian", "ķļņģ", ["LV"]),
    ("Lithuanian", "ėįų", ["LT"]),
    ("Danish/Norwegian", "øæ", ["DK", "NO", "FO", "GL"]),
    ("German", "ß", ["DE", "AT", "LU", "LI", "BE"]),
    ("Portuguese", "ãõ", ["PT", "BR", "AO", "MZ", "CV"]),
    ("Croatian/Bosnian/Serbian (Latin)", "ćđ", ["HR", "BA", "RS", "ME"]),
    ("Spanish", "ñ¿¡", None),
]
# Han characters that exist only in Simplified, or only in Traditional, Chinese (none of them is used in Japanese)
SIMPLIFIED = set("这们发说时东车门马长书华广电业银饭馆汤鸡卖买实药场运动话题网页为开关没应单贸统饮认让产贝历亚")
TRADITIONAL = set("這們國發說廣雞賣買實體醫藥頁裡麵為與單臺灣鐵區氣學會對經點縣處戰鄉豐讓產貝歷亞")
# Street and place words by language: (regex, language, countries)
STREET_WORDS = [
    (r"\b(stra(ß|ss)e|platz|gasse|weg)\b|stra(ß|ss)e\b", "German", ["DE", "AT", "CH", "LU", "LI"]),
    (r"\b(rua|avenida|travessa|largo)\b", "Portuguese", ["PT", "BR", "AO", "MZ"]),
    (r"\b(calle|avda\.?|plaza|paseo|carretera|callej[oó]n)\b", "Spanish", None),
    (r"\b(carrer|pla[cç]a|passeig|avinguda)\b", "Catalan", ["ES", "AD"]),
    (r"\b(r[uú]e|boulevard|bd|impasse|all[ée]e|chemin)\b", "French", ["FR", "BE", "CH", "LU", "MC", "CA"]),
    (r"\b(via|viale|piazza|corso|vicolo)\b", "Italian", ["IT", "CH", "SM", "VA"]),
    (r"\b(straat|laan|plein|gracht|steeg)\b|straat\b", "Dutch", ["NL", "BE", "SR"]),
    (r"(gatan|vägen|torget)\b", "Swedish", ["SE", "FI"]),
    (r"(gate|veien|vegen|plass)\b", "Norwegian", ["NO"]),
    (r"(vej|gade|torv)\b", "Danish", ["DK"]),
    (r"\b(ulica|ul\.|aleja|al\.)\s", "Polish/Slavic", ["PL", "HR", "SI", "CZ", "SK"]),
    (r"\b(utca|út|tér)\b", "Hungarian", ["HU"]),
    (r"\b(sokak|sokağı|cadde|caddesi|bulvar[ıi])\b", "Turkish", ["TR", "CY"]),
    (r"\b(jalan|jln\.?|jl\.?)\s", "Malay/Indonesian", ["ID", "MY", "BN", "SG"]),
    (r"\b(đường|phố|ngõ|hẻm)\b", "Vietnamese", ["VN"]),
    (r"\b(ул\.?|улица|проспект|пр-т|переулок|пер\.)\s?", "Russian-style", None),
    (r"\b(вул\.?|вулиця)\b", "Ukrainian", ["UA"]),
    (r"\b(katu|tie)\b|(katu|tie)\b", "Finnish", ["FI"]),
]
_STREET_RX = [(re.compile(rx, re.I), lang, c) for rx, lang, c in STREET_WORDS]
EURO = ["AT", "BE", "HR", "CY", "EE", "FI", "FR", "DE", "GR", "IE", "IT", "LV", "LT", "LU", "MT", "NL", "PT", "SK", "SI", "ES",
        "AD", "MC", "SM", "VA", "ME", "XK"]
# (regex, currency, countries)
CURRENCIES = [
    (r"€|\bEUR\b", "euro", EURO), (r"£|\bGBP\b", "pound sterling", ["GB", "GI", "IM", "JE", "GG", "FK"]),
    (r"₩|\bKRW\b|원\b", "won", ["KR", "KP"]), (r"₽|\bруб\.?|\bRUB\b", "rouble", ["RU", "BY"]), (r"₹|\bRs\.?\s?\d|\bINR\b", "rupee", ["IN", "PK", "LK", "NP"]),
    (r"₺|\bTL\b", "Turkish lira", ["TR", "CY"]), (r"₫|\bVND\b|\d\s?đ\b", "dong", ["VN"]), (r"฿|บาท", "baht", ["TH"]), (r"₱|\bPHP\b", "peso (PH)", ["PH"]),
    (r"₴|\bгрн\b|\bUAH\b", "hryvnia", ["UA"]), (r"₸|\bKZT\b|\bтг\b", "tenge", ["KZ"]), (r"₼|\bAZN\b", "manat", ["AZ"]), (r"₾|\bGEL\b", "lari", ["GE"]),
    (r"₪|\bILS\b|\bNIS\b", "shekel", ["IL", "PS"]), (r"\d\s?zł|\bPLN\b", "złoty", ["PL"]), (r"\d\s?Kč|\bCZK\b", "koruna", ["CZ"]),
    (r"\d\s?Ft\b|\bHUF\b", "forint", ["HU"]), (r"R\$", "real", ["BR"]), (r"\bS/\.?\s?\d", "sol", ["PE"]), (r"\d\s?лв\.?|\bBGN\b", "lev", ["BG"]),
    (r"円", "yen", ["JP"]), (r"(\d|[一二三四五六七八九十百千万])\s?元|人民币|\bRMB\b|\bCNY\b", "yuan", ["CN"]), (r"NT\$|新台幣", "New Taiwan dollar", ["TW"]),
    (r"HK\$|港[币幣]", "Hong Kong dollar", ["HK"]), (r"\bMOP\$?|澳門元", "pataca", ["MO"]), (r"\bRM\s?\d", "ringgit", ["MY"]),
    (r"\bRp\.?\s?\d", "rupiah", ["ID"]), (r"₦", "naira", ["NG"]), (r"₵|\bGH₵", "cedi", ["GH"]), (r"₲", "guaraní", ["PY"]), (r"₡", "colón", ["CR", "SV"]),
    (r"₭", "kip", ["LA"]), (r"៛", "riel", ["KH"]), (r"₮", "tögrög", ["MN"]), (r"\bCHF\b|\bFr\.\s?\d", "Swiss franc", ["CH", "LI"]),
    (r"\d\s?kr\b|\bSEK\b|\bNOK\b|\bDKK\b|\bISK\b", "krona/krone", ["SE", "NO", "DK", "IS", "FO", "GL"]),
]
_CUR_RX = [(re.compile(rx), n, c) for rx, n, c in CURRENCIES]
# ccTLDs sold for generic use: they say nothing about the country
GENERIC_CCTLD = {"io", "co", "tv", "me", "ai", "ly", "fm", "am", "gg", "to", "cc", "ws", "nu", "tk", "ml", "ga", "cf", "gq", "sh", "ac",
                 "so", "vc", "la", "bz", "is", "im", "app", "sx", "st", "gl", "pw", "md", "fo"}
CCTLD_SPECIAL = {"uk": "GB", "su": "RU", "eu": None}
GTLD = {"com", "net", "org", "info", "biz", "edu", "gov", "mil", "int", "shop", "store", "online", "site", "xyz", "top", "club", "vip",
        "travel", "hotel", "restaurant", "cafe", "bar", "asia", "africa", "berlin", "london", "paris", "nyc", "tokyo", "moscow", "wien",
        "barcelona", "madrid", "amsterdam", "cat", "eus", "gal", "quebec", "swiss", "bayern", "nrw", "hamburg", "koeln", "brussels", "vlaanderen", "scot", "wales"}
# City/region gTLDs that do point somewhere
GEO_TLD = {"berlin": ["DE"], "london": ["GB"], "paris": ["FR"], "nyc": ["US"], "tokyo": ["JP"], "moscow": ["RU"], "wien": ["AT"],
           "barcelona": ["ES"], "madrid": ["ES"], "amsterdam": ["NL"], "cat": ["ES", "AD"], "eus": ["ES", "FR"], "gal": ["ES"],
           "quebec": ["CA"], "swiss": ["CH"], "bayern": ["DE"], "nrw": ["DE"], "hamburg": ["DE"], "koeln": ["DE"], "brussels": ["BE"],
           "vlaanderen": ["BE"], "scot": ["GB"], "wales": ["GB"]}
DOMAIN_RX = re.compile(r"(?<![@\w.\-])(?:https?://)?(?:www\.)?((?:[a-z0-9](?:[a-z0-9\-]{0,61}[a-z0-9])?\.)+([a-z]{2,12}))(?![\w\-])")
EMAIL_RX = re.compile(r"[a-z0-9._%+\-]+@((?:[a-z0-9\-]+\.)+([a-z]{2,12}))")
PHONE_INTL_RX = re.compile(r"(?:\+|＋|(?<!\d)00)\s?\(?(\d{1,3})\)?[\s.\-/]*(\d[\d\s.\-/()]{5,16}\d)")
PHONE_LOCAL_RX = re.compile(r"(?<![\d+])(\(?0\d{1,4}\)?[\s.\-/]?\d{2,4}[\s.\-]?\d{2,4}(?:[\s.\-]?\d{2,4})?)(?!\d)")
JP_POSTAL_RX = re.compile(r"〒\s?(\d{3})[\-－‐]?(\d{4})")
CN_PLACE_RX = re.compile(r"([一-鿿]{2,8}?(?:省|市|自治区|自治州|区|县|镇|乡|村|街道|路|大街|大道|街|巷|胡同))")

_ISO: dict | None = None


def iso_names() -> dict:
    """ISO alpha-2 → [English names] from data/country_names.json."""
    global _ISO
    if _ISO is None:
        try:
            _ISO = json.loads((DATA / "country_names.json").read_text(encoding="utf-8")).get("iso3166") or {}
        except Exception:  # noqa: BLE001
            _ISO = {}
    return _ISO


def norm(text: str) -> str:
    """NFKC (full-width digits and letters → ASCII), unify dashes, collapse spaces."""
    t = unicodedata.normalize("NFKC", text or "")
    t = re.sub(r"[‐‑‒–—―－]", "-", t)
    return re.sub(r"\s+", " ", t).strip()


def scripts_of(text: str) -> dict[str, int]:
    """Characters per writing system in the text (only systems that occur)."""
    out: dict[str, int] = {}
    for n, rx, _ in _SCRIPT_RX:
        k = len(rx.findall(text))
        if k:
            out[n] = k
    return out


def main_script(text: str) -> str | None:
    s = scripts_of(text)
    if not s:
        return None
    if "Kana" in s:            # Japanese mixes Kana with Han: the Kana decides
        return "Kana"
    return max(s.items(), key=lambda kv: kv[1])[0]


def _ccTLD_countries(tld: str) -> tuple[list[str] | None, str]:
    tld = tld.lower()
    if tld in GEO_TLD:
        return GEO_TLD[tld], f".{tld} is a place top-level domain"
    if tld in GTLD:
        return None, f".{tld} is a generic top-level domain"
    if tld in CCTLD_SPECIAL:
        c = CCTLD_SPECIAL[tld]
        return ([c] if c else None), f".{tld}"
    if tld in GENERIC_CCTLD:
        return None, f".{tld} is a country code sold for generic use"
    if tld.upper() in iso_names():
        return [tld.upper()], f".{tld} is the country-code domain of {iso_names()[tld.upper()][0]}"
    return None, f".{tld} unknown"


def _src(item: dict) -> str:
    return f"OCR {item.get('pass', '?')} {item.get('conf', 0):.2f} box {item.get('box')}"


def _status(item: dict, min_conf: float = 0.8) -> str:
    """Text read in the full-resolution pass with good confidence, or confirmed by two passes, counts as read;
    text only read after upscaling/tiling is a hypothesis."""
    agree = item.get("agree") or 1
    if (item.get("pass") in ("full", "enh") and item.get("conf", 0) >= min_conf) or (agree >= 2 and item.get("conf", 0) >= 0.6):
        return "read"
    return "inferred"


def from_ocr(items: list[dict]) -> list[dict]:
    """OCR items → clue dicts {kind, value, text, status, source, countries?, lr?, lookup?}. Deduplicated by (kind, value)."""
    clues: list[dict] = []
    seen: set = set()

    def add(c: dict) -> None:
        key = (c["kind"], str(c["value"]).lower())
        if key in seen:
            return
        seen.add(key)
        clues.append(c)

    all_text = " ".join(norm(i.get("text", "")) for i in items)
    for it in items:
        raw = it.get("text", "")
        t = norm(raw)
        low = t.lower()
        st = _status(it)
        src = _src(it)
        # phone numbers with a country calling code
        for m in PHONE_INTL_RX.finditer(t):
            digits = re.sub(r"\D", "", m.group(1) + m.group(2))
            if 8 <= len(digits) <= 15:
                add({"kind": "calling-code", "value": "+" + digits, "text": f"phone number +{m.group(1)} {m.group(2).strip()}",
                     "status": st, "source": src, "lookup": {"kind": "calling-code", "value": "+" + digits}})
        if not PHONE_INTL_RX.search(t):
            for m in PHONE_LOCAL_RX.finditer(t):
                num = m.group(1)
                digits = re.sub(r"\D", "", num)
                if 7 <= len(digits) <= 12 and not re.fullmatch(r"0+", digits):
                    add({"kind": "phone-local", "value": digits, "text": f"phone number in national format {num.strip()} (area code needs the country)",
                         "status": st, "source": src})
        # domains and e-mail addresses
        for rx, what in ((EMAIL_RX, "e-mail"), (DOMAIN_RX, "domain")):
            for m in rx.finditer(low):
                dom, tld = m.group(1), m.group(2)
                if what == "domain" and (re.fullmatch(r"[\d.]+", dom.rsplit(".", 1)[0]) or len(dom) < 5):
                    continue
                countries, why = _ccTLD_countries(tld)
                if why.endswith("unknown"):
                    continue
                c = {"kind": "domain", "value": dom, "text": f"{what} {m.group(0)} ({why})", "status": st, "source": src}
                if countries:
                    c.update(countries=countries, lr=5 if len(countries) == 1 else 3)
                add(c)
        # currency
        for rx, name, countries in _CUR_RX:
            if rx.search(t):
                add({"kind": "currency", "value": name, "text": f"price in {name} ({rx.search(t).group(0).strip()})", "status": st,
                     "source": src, "countries": countries, "lr": 3 if len(countries) <= 3 else 2})
        m = JP_POSTAL_RX.search(t)
        if m:
            add({"kind": "postal-code", "value": f"{m.group(1)}-{m.group(2)}", "text": f"Japanese postal mark 〒{m.group(1)}-{m.group(2)}",
                 "status": st, "source": src, "countries": ["JP"], "lr": 5})
        # street words
        for rx, lang, countries in _STREET_RX:
            mm = rx.search(t)
            if mm:
                c = {"kind": "street-word", "value": f"{lang}: {mm.group(0).strip()}", "text": f"street word \"{mm.group(0).strip()}\" ({lang}) in \"{t[:60]}\"",
                     "status": st, "source": src}
                if countries:
                    c.update(countries=countries, lr=2)
                add(c)
        # Chinese place names: names for poi.py / gazetteer, no country weight on their own
        for m in CN_PLACE_RX.finditer(t):
            name = m.group(1)
            if len(name) >= 3:
                add({"kind": "place-name", "value": name, "text": f"place name {name}", "status": st, "source": src})
    # writing systems and letters, over all text at once (one clue each)
    sc = scripts_of(all_text)
    total = sum(sc.values()) or 1
    for n, rx, countries in _SCRIPT_RX:
        k = sc.get(n, 0)
        if not k or n == "Latin":
            continue
        if n == "Han" and "Kana" in sc:
            continue
        share = k / total
        best = max((i for i in items if rx.search(i.get("text", ""))), key=lambda i: i.get("conf", 0), default={})
        c = {"kind": "script", "value": n, "text": f"{n} script ({k} characters, {share:.0%} of the text read)", "status": _status(best) if best else "inferred",
             "source": _src(best) if best else ""}
        if countries and k >= 2:
            c.update(countries=countries, lr=3)
        if n == "Han":
            simp = sum(1 for ch in all_text if ch in SIMPLIFIED)
            trad = sum(1 for ch in all_text if ch in TRADITIONAL)
            if simp >= 2 and not trad:
                c.update(text=c["text"] + f"; Simplified characters ({simp})", countries=["CN", "SG", "MY"], lr=3)
            elif trad >= 2 and not simp:
                c.update(text=c["text"] + f"; Traditional characters ({trad})", countries=["TW", "HK", "MO"], lr=3)
            elif simp and trad:
                c["text"] += f"; both Simplified ({simp}) and Traditional ({trad}) characters"
        add(c)
    low_all = all_text.lower()
    for lang, letters, countries in LETTERS:
        hit = sorted({ch for ch in low_all if ch in letters})
        if not hit:
            continue
        if lang.startswith("Croatian") and any(ch in low_all for ch in LETTERS[0][1]):
            continue                    # đ belongs to Vietnamese there
        c = {"kind": "language", "value": lang, "text": f"{lang} letters {''.join(hit)}", "status": "inferred", "source": "OCR text"}
        best = max((i for i in items if any(ch in i.get("text", "").lower() for ch in hit)), key=lambda i: i.get("conf", 0), default=None)
        if best:
            c.update(status=_status(best), source=_src(best))
        if countries:
            c.update(countries=countries, lr=2 if len(countries) > 2 else 3)
        add(c)
    return clues


def country_names(codes: list[str]) -> str:
    iso = iso_names()
    return ", ".join(f"{c} {iso.get(c, [c])[0]}" for c in codes)
