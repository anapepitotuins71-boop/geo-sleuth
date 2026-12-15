"""Structured clues from text read in a photo (OCR lines): writing systems, language-specific letters and street words,
phone numbers with a country calling code, web domains and e-mail addresses (country-code top-level domains),
currency signs, the Japanese postal mark, Chinese place names.

Every clue says what it points to as a set of ISO 3166-1 alpha-2 codes (`countries`) when it points to countries at all,
and how strong it is (`lr`, a likelihood ratio board.py clamps by status). `seed` marks the kinds strong enough to create the
country candidates on an empty board (a predominant writing system, country-code domain, postal mark); weaker hints only weigh
candidates. `closed` marks the few hints whose list really argues against every country outside it (a predominant writing system,
the 〒 mark): only those lower the countries not listed; every other hint only raises the ones listed. `corroborated` marks a
lookup whose text two different OCR readers read the same way. These are hints for ranking, never grounds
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
    ("Hebrew", r"[֐-׿]", ["IL", "PS"]),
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
SEED_MIN_CHARS, SEED_MIN_SHARE = 6, 0.3     # a script clue creates candidates only past both
_SCRIPT_RX = [(n, re.compile(rx), c) for n, rx, c in SCRIPTS]

# Letters that narrow a script to a language, checked in this order (Vietnamese before the đ of the Balkans, etc.)
LETTERS = [
    ("Vietnamese", "ạảấầẩẫậắằẳẵặẹẻẽếềểễệỉịọỏốồổỗộớờởỡợụủứừửữựỳỵỷỹơư", ["VN"]),
    ("Ukrainian", "їєґ", ["UA"]),
    ("Belarusian", "ў", ["BY"]),
    ("Macedonian", "ѓќѕ", ["MK"]),
    ("Serbian/Montenegrin/Bosnian (Cyrillic)", "ђћџљњј", ["RS", "ME", "BA", "MK"]),
    ("Kazakh", "әұ", ["KZ"]),                    # ғ қ ң ө ү are shared with Tajik, Kyrgyz, Mongolian
    ("Tajik", "ӣӯҳҷ", ["TJ"]),
    ("Kyrgyz/Mongolian", "өү", ["KG", "MN", "KZ"]),
    ("Hungarian", "őű", ["HU"]),
    ("Polish", "łżźśńąę", ["PL"]),
    ("Czech", "řů", ["CZ"]),
    ("Slovak", "ľĺŕ", ["SK"]),
    ("Romanian", "șț", ["RO", "MD"]),            # comma-below letters only: â î ă occur in French and Vietnamese
    ("Azerbaijani", "ə", ["AZ"]),
    ("Turkish", "ğış", ["TR", "CY"]),
    ("Icelandic/Faroese", "ðþ", ["IS", "FO"]),
    ("Latvian", "ķļņģ", ["LV"]),
    ("Lithuanian", "ėįų", ["LT"]),
    ("Danish/Norwegian", "øæ", ["DK", "NO", "FO", "GL"]),
    ("German", "ß", ["DE", "AT", "LU", "LI", "BE"]),
    ("Portuguese", "ãõ", ["PT", "BR", "AO", "MZ", "CV", "GW", "ST", "TL", "MO"]),
    ("Croatian/Bosnian/Serbian (Latin)", "ćđ", ["HR", "BA", "RS", "ME"]),
    ("Spanish", "ñ¿¡", None),
]
# Han characters that exist only in Simplified, or only in Traditional, Chinese (none of them is used in Japanese)
SIMPLIFIED = set("这们发说时东车门马长书华广电业银饭馆汤鸡卖买实药场运动话题网页为开关没应单贸统饮认让产贝历亚")
TRADITIONAL = set("這們國發說廣雞賣買實體醫藥頁裡麵為與單臺灣鐵區氣學會對經點縣處戰鄉豐讓產貝歷亞")
# Street and place words by language: (regex, language, countries)
CAP = r"[A-ZÀ-ÝĀ-ŽŁŚŻŹĆŃÓÆØÅÄÖÜ]"   # a capital letter: the name after a street word, or a compound street name
# Street words by language: (regex, language, countries). Case-sensitive: "Gate B12", "Pay via app", "SORTIE" must not match
STREET_WORDS = [
    (rf"\b\w*(?:straße|strasse|platz|gasse)\b|\b(?:Straße|Strasse|STRASSE|STRAßE)\b", "German", ["DE", "AT", "CH", "LU", "LI"]),
    (rf"\b(?:Rua|RUA|Travessa|TRAVESSA|Largo do|Largo da)\s+(?:d[aeo]s?\s+)?{CAP}", "Portuguese", ["PT", "BR", "AO", "MZ", "CV", "GW", "ST", "TL", "MO"]),
    (rf"\b(?:Calle|CALLE|Avda\.?|Paseo|PASEO|Carretera|CARRETERA|Callejón)\s+(?:de\s+(?:la\s+|los\s+|las\s+)?|del\s+)?{CAP}", "Spanish", None),
    (rf"\b(?:Carrer|CARRER|Plaça|PLAÇA|Passeig|PASSEIG|Avinguda|AVINGUDA)\s+(?:de\s+|d'|del\s+)?{CAP}", "Catalan", ["ES", "AD"]),
    (rf"\b(?:Rue|RUE|Boulevard|BOULEVARD|Impasse|IMPASSE|Allée|ALLÉE|Chemin|CHEMIN|Avenue de|AVENUE DE)\s+(?:de\s+(?:la\s+)?|du\s+|des\s+|d'|l')?{CAP}", "French", ["FR", "BE", "CH", "LU", "MC", "CA"]),
    (rf"\b(?:Via|VIA|Viale|VIALE|Piazza|PIAZZA|Piazzale|Corso|CORSO|Vicolo|VICOLO)\s+(?:del(?:la|lo|le)?\s+|dei\s+|di\s+)?{CAP}", "Italian", ["IT", "CH", "SM", "VA"]),
    (rf"\b{CAP}\w+(?:straat|laan|plein|gracht|steeg|STRAAT)\b", "Dutch", ["NL", "BE", "SR"]),
    (rf"\b{CAP}\w+(?:gatan|vägen|torget|GATAN)\b", "Swedish", ["SE", "FI"]),
    (rf"\b{CAP}\w+(?:gata|gaten|veien|vegen)\b|\b{CAP}\w+gate\s+\d|\b{CAP}\w+s (?:gate|vei|veg)\b", "Norwegian", ["NO"]),   # not "Navigate"
    (rf"\b{CAP}\w+(?:vej|gade|VEJ|GADE)\b", "Danish", ["DK"]),
    (rf"\b(?:ul\.|ulica|ULICA|al\.|aleja|ALEJA)\s*{CAP}", "Polish/Slavic", ["PL", "HR", "SI", "CZ", "SK"]),
    (rf"\b{CAP}\w+ (?:utca|út|tér|UTCA)\b", "Hungarian", ["HU"]),
    (r"(?i)\b(?:sokak|sokağı|cadde|caddesi|bulvarı)\b", "Turkish", ["TR", "CY"]),
    (rf"\b(?:Jalan|JALAN|Jln\.?|Jl\.)\s+{CAP}", "Malay/Indonesian", ["ID", "MY", "BN", "SG"]),
    (r"(?i)\b(?:đường|phố|ngõ|hẻm)\b", "Vietnamese", ["VN"]),
    (r"(?i)(?:\bул\.|\bулица\b|\bпроспект\b|\bпр-т\b|\bпереулок\b|\bпер\.)", "Russian-style", None),
    (r"(?i)\b(?:вул\.|вулиця\b)", "Ukrainian", ["UA"]),
    (rf"\b{CAP}\w+(?:katu|tie|KATU)\b", "Finnish", ["FI"]),
]
_STREET_RX = [(re.compile(rx), lang, c) for rx, lang, c in STREET_WORDS]
# Distinctive sign phrases, matched on the text with spaces, apostrophes and dots removed: OCR often glues a big banner into one word
# ("PORTESOBERTES"), and street words need the spaces. (condensed upper-case regex, language, countries)
SIGN_PHRASES = [
    (r"PORTESOBERTES|LLARDINFANTS|AJUNTAMENT|ESLLOGA|ESVEN\b|TANCAT|OBERTDE", "Catalan", ["ES", "AD"]),
    (r"AYUNTAMIENTO|SESALQUILA|SEVENDE|ABIERTO(?:DE|LOS)", "Spanish", None),
    (r"CÂMARAMUNICIPAL|CAMARAMUNICIPAL|ALUGA-?SE|VENDE-?SE|JUNTADEFREGUESIA", "Portuguese", ["PT", "BR", "AO", "MZ", "CV", "GW", "ST", "TL", "MO"]),
    (r"MAIRIE|ÀLOUER|ALOUER|ÀVENDRE|AVENDRE|PORTESOUVERTES", "French", ["FR", "BE", "CH", "LU", "MC", "CA"]),
    (r"COMUNEDI|AFFITTASI|VENDESI|CHIUSO(?:PER|IL)", "Italian", ["IT", "CH", "SM", "VA"]),
    (r"CONCELLO|UDALA|UDALETXEA", "Galician/Basque", ["ES"]),
    (r"RATHAUS|GEÖFFNET|GESCHLOSSEN|ZUVERMIETEN|ZUVERKAUFEN", "German", ["DE", "AT", "CH", "LU", "LI"]),
]
_SIGN_RX = [(re.compile(rx), lang, c) for rx, lang, c in SIGN_PHRASES]
_CONDENSE_RX = re.compile(r"[\s'’`´.,;:\-_/]+")
EURO = ["AT", "BE", "BG", "HR", "CY", "EE", "FI", "FR", "DE", "GR", "IE", "IT", "LV", "LT", "LU", "MT", "NL", "PT", "SK", "SI", "ES",
        "AD", "MC", "SM", "VA", "ME", "XK"]   # Bulgaria since 2026-01-01


def _code(c: str) -> str:
    """An ISO currency code only next to an amount: "12.50 GEL", "PHP 1,200" (never "GEL hair", "PHP developer")."""
    return rf"(?:\d\s?{c}\b|\b{c}\s?\d)"


# (regex, currency, countries)
CURRENCIES = [
    (rf"€|{_code('EUR')}", "euro", EURO), (rf"£|{_code('GBP')}", "pound sterling", ["GB", "GI", "IM", "JE", "GG", "FK"]),
    (rf"₩|{_code('KRW')}|\d\s?원", "won", ["KR", "KP"]), (rf"₽|\d\s?руб\.?|{_code('RUB')}", "rouble", ["RU", "BY"]),
    (rf"₹|\bRs\.?\s?\d|{_code('INR')}", "rupee", ["IN", "PK", "LK", "NP"]),
    (rf"₺|\d\s?TL\b|{_code('TRY')}", "Turkish lira", ["TR", "CY"]), (rf"₫|{_code('VND')}|\d\s?đ\b", "dong", ["VN"]), (r"฿|\d\s?บาท", "baht", ["TH"]),
    (rf"₱|\bPHP\s?\d[\d,]*\.\d\d\b", "peso (PH)", ["PH"]),
    (rf"₴|\d\s?грн|{_code('UAH')}", "hryvnia", ["UA"]), (rf"₸|{_code('KZT')}|\d\s?тг\b", "tenge", ["KZ"]), (rf"₼|{_code('AZN')}", "manat", ["AZ"]),
    (rf"₾|{_code('GEL')}", "lari", ["GE"]), (rf"₪|{_code('ILS')}|{_code('NIS')}", "shekel", ["IL", "PS"]), (rf"\d\s?zł|{_code('PLN')}", "złoty", ["PL"]),
    (rf"\d\s?Kč|{_code('CZK')}", "koruna", ["CZ"]), (rf"\d\s?Ft\b|{_code('HUF')}", "forint", ["HU"]), (r"R\$\s?\d", "real", ["BR"]),
    (r"\bS/\.?\s?\d", "sol", ["PE"]), (rf"\d\s?лв\.?|{_code('BGN')}", "lev", ["BG"]),
    (r"\d\s?円|円\b", "yen", ["JP"]), (rf"人民币|{_code('RMB')}|{_code('CNY')}", "yuan", ["CN"]),
    (r"NT\$\s?\d|新台幣", "New Taiwan dollar", ["TW"]), (r"HK\$\s?\d|港[币幣]", "Hong Kong dollar", ["HK"]), (r"\bMOP\$?\s?\d|澳門元", "pataca", ["MO"]),
    # a bare 元 is the unit of the yuan, the New Taiwan, Hong Kong dollar and the pataca alike (Taiwanese menus say 100元)
    (r"(?:\d|[一二三四五六七八九十百千万])\s?元", "元 (yuan/dollar)", ["CN", "TW", "HK", "MO"]),
    (r"\bRM\s?\d[\d,]*(?:\.\d\d)\b", "ringgit", ["MY"]), (r"\bRp\.?\s?\d", "rupiah", ["ID"]), (r"₦", "naira", ["NG"]), (r"₵|\bGH₵", "cedi", ["GH"]),
    (r"₲", "guaraní", ["PY"]), (r"₡", "colón", ["CR", "SV"]), (r"₭", "kip", ["LA"]), (r"៛", "riel", ["KH"]), (r"₮", "tögrög", ["MN"]),
    (rf"{_code('CHF')}|\bFr\.\s?\d+[.,](?:\d\d|–|-)(?![.\d])", "Swiss franc", ["CH", "LI"]),
    (rf"\d\s?kr\b|{_code('SEK')}|{_code('NOK')}|{_code('DKK')}|{_code('ISK')}", "krona/krone", ["SE", "NO", "DK", "IS", "FO", "GL"]),
]
_CUR_RX = [(re.compile(rx), n, c) for rx, n, c in CURRENCIES]
# a named currency on the same line says which 元 it is: the bare 元 adds nothing then
_YUAN_NAMED = {"yuan", "New Taiwan dollar", "Hong Kong dollar", "pataca"}
# German opening hours write Freitag as "Fr." and times with dots ("Mo.-Fr. 9.00 - 18.00 Uhr"): not a Swiss franc price
_HOURS_RX = re.compile(r"\bUhr\b|\b(?:Mo|Di|Mi|Do|Sa|So|Mon|Tue|Wed|Thu|Sat|Sun)\b\.?\s?[-–.,]|"
                       r"\bFr\.\s?\d{1,2}[.:]\d\d\s?[-–]\s?\d{1,2}[.:]\d\d")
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
# International number: a real '+', or '00' that starts a token (never the decimals of 10.00 or the minutes of 18:00)
PHONE_INTL_RX = re.compile(r"(?:(?<![\w+])(\+)|(?<![\w.,:/\-])(00)(?=[1-9]))\s?\(?(\d{1,3})\)?[\s.\-/]*(\d[\d\s.\-/()]{5,16}\d)")
PHONE_LOCAL_RX = re.compile(r"(?<![\d+])(\(?0\d{1,4}\)?[\s.\-/]?\d{2,4}[\s.\-]?\d{2,4}(?:[\s.\-]?\d{2,4})?)(?!\d)")
PHONE_CUE = re.compile(r"(?i)\b(?:tel|tél|telf?|teléfono|telefone?|phone|ph|mob|mobile|fax|tlf|тел|факс)\b\.?|☎|📞|电话|電話|手机|携帯|전화")
# Dates and clock times (blanked before looking for phone numbers); "123-45-67" is a phone number, not a date
DATE_TIME_RX = re.compile(r"\b(?:\d{1,2}[./\-]\d{1,2}[./\-](?:19|20)\d{2}|(?:19|20)\d{2}[./\-]\d{1,2}[./\-]\d{1,2}|\d{1,2}\.\d{1,2}\.\d{2})\b"
                          r"|\b\d{1,2}:\d{2}(?::\d{2})?\b")
# ccTLDs that are also ordinary words: a bare "Check.in", "Tel.no", "Open.It" is not a domain
WORDY_TLD = {"in", "it", "no", "by", "at", "be", "us", "de", "me", "to", "is", "as", "am", "do", "go", "so", "my", "on", "an", "or",
             "id", "il", "la", "ma", "mo", "na", "ne", "nu", "pe", "re", "se", "si", "st", "tv", "us", "we"}
# Free mail and portal hosts: their users live anywhere (a mail.ru address is weak evidence for Russia, not a business there)
FREE_MAIL = {"mail.ru", "yandex.ru", "yandex.com", "bk.ru", "list.ru", "inbox.ru", "rambler.ru", "ukr.net", "web.de", "gmx.de", "gmx.at",
             "gmx.net", "t-online.de", "libero.it", "orange.fr", "free.fr", "laposte.net", "wp.pl", "o2.pl", "onet.pl", "seznam.cz",
             "naver.com", "daum.net", "hanmail.net", "yahoo.co.jp", "abv.bg", "terra.com.br", "uol.com.br", "bol.com.br", "qq.com",
             "163.com", "126.com", "sina.com", "sina.cn", "sohu.com", "rediffmail.com", "mail.bg", "post.cz", "centrum.cz", "freemail.hu"}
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


def _backends(item: dict) -> int:
    """How many different OCR readers read this line the same way (1 for older output without the field)."""
    return int(item.get("backends") or 1)


def _status(item: dict, min_conf: float = 0.8) -> str:
    """Text read in the full-resolution pass with good confidence, or read the same way by two different OCR readers, counts as
    read; text only read after upscaling/tiling is a hypothesis. Several passes of one reader over the same pixels share its
    errors, so they don't make a line read."""
    if (item.get("pass") in ("full", "enh") and item.get("conf", 0) >= min_conf) or (_backends(item) >= 2 and item.get("conf", 0) >= 0.6):
        return "read"
    return "inferred"


def from_ocr(items: list[dict]) -> list[dict]:
    """OCR items → clue dicts {kind, value, text, status, source, countries?, lr?, lookup?}. Deduplicated by (kind, value)."""
    clues: list[dict] = []
    seen: set = set()

    def add(c: dict) -> None:
        key = (c["kind"], str(c["value"]).lower())
        if key in seen:
            # the same clue on another line: keep the better reading of it
            old = next(x for x in clues if (x["kind"], str(x["value"]).lower()) == key)
            if c.get("status") == "read" and old.get("status") != "read":
                old.update(status="read", source=c.get("source", old.get("source")))
            if c.get("corroborated"):
                old["corroborated"] = True
            if c.get("lookup") and not old.get("lookup"):
                old["lookup"] = c["lookup"]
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
        # phone numbers: dates and times are blanked first so "12.03.2024 14:30" can't pass for one
        tp = DATE_TIME_RX.sub(" ", t)
        cue = bool(PHONE_CUE.search(t))
        for m in PHONE_INTL_RX.finditer(tp):
            digits = re.sub(r"\D", "", m.group(3) + m.group(4))
            if not 8 <= len(digits) <= 15:
                continue
            plus = bool(m.group(1))
            c = {"kind": "calling-code", "value": "+" + digits, "text": f"phone number {'+' if plus else '00'}{m.group(3)} {m.group(4).strip()}",
                 "status": st if (plus or cue) else "inferred", "source": src}
            if plus or cue:      # only a real '+' (or a 00 next to "Tel") goes to the lookup
                c["lookup"] = {"kind": "calling-code", "value": "+" + digits}
                if _backends(it) >= 2:
                    c["corroborated"] = True
            add(c)
        if not PHONE_INTL_RX.search(tp):
            for m in PHONE_LOCAL_RX.finditer(tp):
                num = m.group(1)
                digits = re.sub(r"\D", "", num)
                if not (7 <= len(digits) <= 12) or re.fullmatch(r"0+", digits):
                    continue
                if not cue and not (9 <= len(digits) <= 11 and re.search(r"[\s\-]", num.strip())):
                    continue
                add({"kind": "phone-local", "value": digits, "text": f"phone number in national format {num.strip()} (area code needs the country)",
                     "status": st, "source": src})
        # domains and e-mail addresses
        for rx, what in ((EMAIL_RX, "e-mail"), (DOMAIN_RX, "domain")):
            for m in rx.finditer(t if what == "domain" else low):
                dom, tld = m.group(1).lower(), m.group(2).lower()
                whole = m.group(0)
                if what == "domain":
                    if re.fullmatch(r"[\d.]+", dom.rsplit(".", 1)[0]) or len(dom) < 5:
                        continue
                    explicit = whole.lower().startswith(("http", "www.")) or t[m.end():m.end() + 1] == "/"
                    if not explicit and (whole != whole.lower() or tld in WORDY_TLD):
                        continue        # "CHECK.IN", "Tel.no", "Sign.in": words, not domains
                countries, why = _ccTLD_countries(tld)
                if why.endswith("unknown"):
                    continue
                c = {"kind": "domain", "value": dom, "text": f"{what} {whole} ({why})", "status": st, "source": src}
                base = ".".join(dom.split(".")[-3:]) if dom.endswith((".co.jp", ".com.br", ".com.cn", ".co.uk")) else ".".join(dom.split(".")[-2:])
                if countries and base in FREE_MAIL:
                    c.update(countries=countries, lr=2, text=c["text"] + "; a free-mail/portal host, weak")
                elif countries:
                    c.update(countries=countries, lr=5 if len(countries) == 1 else 3, seed=True)
                add(c)
        # currency
        named = set()
        for rx, name, countries in _CUR_RX:
            if rx.search(t):
                if name == "元 (yuan/dollar)" and named & _YUAN_NAMED:
                    continue
                if name == "Swiss franc" and not re.search(_code("CHF"), t) and _HOURS_RX.search(t):
                    continue
                named.add(name)
                add({"kind": "currency", "value": name, "text": f"price in {name} ({rx.search(t).group(0).strip()})", "status": st,
                     "source": src, "countries": countries, "lr": 3 if len(countries) <= 3 else 2})
        m = JP_POSTAL_RX.search(t)
        if m:
            add({"kind": "postal-code", "value": f"{m.group(1)}-{m.group(2)}", "text": f"Japanese postal mark 〒{m.group(1)}-{m.group(2)}",
                 "status": st, "source": src, "countries": ["JP"], "lr": 5, "seed": True, "closed": True})
        # street words
        for rx, lang, countries in _STREET_RX:
            mm = rx.search(t)
            if mm:
                c = {"kind": "street-word", "value": f"{lang}: {mm.group(0).strip()}", "text": f"street word \"{mm.group(0).strip()}\" ({lang}) in \"{t[:60]}\"",
                     "status": st, "source": src}
                if countries:
                    c.update(countries=countries, lr=2)
                add(c)
        # sign phrases the OCR glued into one word
        glued = _CONDENSE_RX.sub("", t.upper())
        for rx, lang, countries in _SIGN_RX:
            mm = rx.search(glued)
            if mm:
                c = {"kind": "sign-phrase", "value": f"{lang}: {mm.group(0)}", "text": f"sign phrase \"{mm.group(0)}\" ({lang}) in \"{t[:60]}\"",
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
        # one lone letter is usually an OCR look-alike (Latin p read as Cyrillic р), not a writing system
        if k < 2 or n == "Latin":
            continue
        if n == "Han" and "Kana" in sc:
            continue
        share = k / total
        best = max((i for i in items if rx.search(i.get("text", ""))), key=lambda i: i.get("conf", 0), default={})
        c = {"kind": "script", "value": n, "text": f"{n} script ({k} characters, {share:.0%} of the text read)", "status": _status(best) if best else "inferred",
             "source": _src(best) if best else ""}
        if countries:
            c.update(countries=countries, lr=3)
            # Only a predominant script, with enough letters that a few misread glyphs can't make it, creates candidates
            # and argues against countries outside its list
            if k >= SEED_MIN_CHARS and share >= SEED_MIN_SHARE and c["status"] == "read":
                c.update(seed=True, closed=True)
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
