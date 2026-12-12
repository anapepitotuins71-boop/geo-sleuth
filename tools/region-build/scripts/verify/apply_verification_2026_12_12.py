#!/usr/bin/env python3
"""One-off data pass of 2026-12-12: promote rows that could be confirmed with cited sources out of
_meta.unverified_rows / unverified:true into `entries`, keep the rest unverified (moved to _meta.unverified_rows),
drop what a source contradicts. Run from the repo root: python3 tools/region-build/scripts/verify/apply_verification_2026_12_12.py
Evidence for every row is the `sources` list written into the row itself."""
import json
import sys
from pathlib import Path

ROOT = Path(sys.argv[1] if len(sys.argv) > 1 else "skills/orbis-terrae/regions")
LOG = {"promoted": {}, "dropped": {}, "unverified": {}}


def load(rel):
    p = ROOT / rel
    return p, json.loads(p.read_text(encoding="utf-8"))


def save(p, d, ea=False):
    p.write_text(json.dumps(d, ensure_ascii=ea, indent=1) + "\n", encoding="utf-8")


def log(kind, rel, n):
    LOG[kind][rel] = LOG[kind].get(rel, 0) + n


def finish(rel, p, d, new_sources, required, ea=False):
    m = d["_meta"]
    m["source"] = list(m["source"]) + [s for s in new_sources if s not in m["source"]]
    if m.get("unverified_rows") == {}:
        del m["unverified_rows"]
    if required:
        m["row_sources_required"] = sorted(set(m.get("row_sources_required", [])) | set(required))
    if m.get("count") is not None:
        m["count"] = len(d["entries"])
    m["verified_pass"] = "2026-12-12"
    save(p, d, ea)


def strip_unv(rows):
    for r in rows:
        r.pop("unverified", None)


# ---------------------------------------------------------------- US: 10 NANP overlays
US = {
    "436": ("Ohio", "overlay on 440, in service 2024-03-01", ["https://occ.ohio.gov/factsheet/ohio-area-code-update", "https://www.nationalnanpa.com/press_releases/OH_440-436_Press_Release_02.21.24.pdf"]),
    "457": ("Louisiana", "overlay on 318, in service 2025-09-25", ["https://lpsc.louisiana.gov/docs/press/318%20457%20Press%20release.pdf"]),
    "471": ("Mississippi", "overlay on 662, in service 2026-01-30", ["https://www.psc.ms.gov/sites/default/files/PressRelease_MPSCIntroduces471AreaCodeforGrowing662Region.pdf"]),
    "483": ("Alabama", "overlay on 334, in service 2026-02-23", ["https://psc.alabama.gov/wp-content/uploads/2024/03/NEW-483-AREA-CODE-ANNOUNCED-FOR-CENTRAL_SOUTHEAST-ALABAMA.pdf"]),
    "621": ("Texas", "overlay on 713/281/832/346 (Houston), in service 2025-01-23", ["https://www.nanpa.com/sites/default/files/2025-01/TX_621AreaCodePressRelease_01.15.2025.pdf"]),
    "624": ("New York", "overlay on 716 (Buffalo area), in service 2023-11-16", ["https://dps.ny.gov/system/files/documents/2023/09/pr23085.pdf"]),
    "679": ("Michigan", "overlay on 313 (Detroit), in service 2025-11-07", ["https://www.michigan.gov/mpsc/commission/news-releases/2025/03/17/new-10-digit-dialing-requirement-coming-for-phone-customers-in-michigans-313-area-code"]),
    "729": ("Tennessee", "overlay on 423 (East Tennessee), in service 2025-09-05", ["https://www.tn.gov/tpuc/news/2024/3/28/423-729-area-code-news.html"]),
    "837": ("California", "overlay on 530, in service 2025-01-31", ["https://www.cpuc.ca.gov/industries-and-topics/internet-and-phone/area-codes-and-numbering/530-area-code"]),
    "924": ("Minnesota", "overlay on 507, in service 2024-08-30", ["https://mn.gov/puc/consumers/new-area-code/"]),
}
NANP_WIKI = "https://en.wikipedia.org/wiki/List_of_North_American_Numbering_Plan_area_codes"
rel = "us/data/area_codes.json"
p, d = load(rel)
for k, (st, note, urls) in US.items():
    rows = d["entries"][k]
    assert len(rows) == 1 and rows[0]["admin1"] == st, (k, rows)
    rows[0].clear()
    rows[0].update(admin1=st, note=note, sources=urls + [NANP_WIKI])
    log("promoted", rel, 1)
d["_meta"]["license"] = d["_meta"]["license"].replace("rows from this list alone carry unverified: true", "")
d["_meta"]["source"] = [s.replace("; rows from this list alone carry unverified: true", "; each overlay row cites its regulator page and this list in `sources`") for s in d["_meta"]["source"]]
finish(rel, p, d, [], US.keys())

# ---------------------------------------------------------------- MX: 12 two-state codes + 8 single-source notes
LP = "https://raw.githubusercontent.com/google/libphonenumber/master/resources/geocoding/en/52.txt"
LPES = "https://raw.githubusercontent.com/google/libphonenumber/master/resources/geocoding/es/52.txt"


def wp(h):
    return f"https://en.wikipedia.org/wiki/Area_codes_in_Mexico_by_code_({h}00%E2%80%93{h}99)".replace(f"({h}00", f"({h}00").replace(f"{h}99)", f"{h}99)")


def wpmx(code):
    h = code[0]
    return f"https://en.wikipedia.org/wiki/Area_codes_in_Mexico_by_code_({h}00%E2%80%93{h}99)"


rel = "mx/data/area_codes.json"
p, d = load(rel)
TWO = {"761": ("Hidalgo", "Estado de México", "Querétaro"), "767": ("Guerrero", "Estado de México"), "776": ("Puebla", "Hidalgo"),
       "789": ("Veracruz", "Hidalgo"), "867": ("Tamaulipas", "Coahuila", "Nuevo León"), "873": ("Nuevo León", "Coahuila"),
       "913": ("Tabasco", "Campeche"), "917": ("Tabasco", "Chiapas"), "924": ("Veracruz", "Oaxaca"), "934": ("Tabasco", "Chiapas"),
       "994": ("Oaxaca", "Chiapas"), "997": ("Yucatán", "Quintana Roo")}
LP_FIRST_ONLY = {"867": {"Tamaulipas", "Nuevo León"}}      # libphonenumber (es) names Nuevo León/Tamaulipas for 867
for k, states in TWO.items():
    old = [r["admin1"] for r in d["entries"][k]]
    assert old == list(states[:2]), (k, old)
    rows = []
    for i, st in enumerate(states):
        src = [wpmx(k)]
        if i == 0 or st in LP_FIRST_ONLY.get(k, ()):
            src = [LP if k != "867" else LPES] + src
        rows.append({"admin1": st, "note": "this clave LADA serves localities of several states; state confirmed by the Wikipedia locality list" + (" and by libphonenumber's numbering data" if len(src) > 1 else ""), "sources": src})
    d["entries"][k] = rows
    log("promoted", rel, 1)
SINGLE = ["220", "359", "440", "446", "657", "663", "720", "990"]
for k in SINGLE:
    for r in d["entries"][k]:
        assert "one secondary source" in r.get("note", ""), (k, r)
        r["note"] = "second source confirms the state (Wikipedia locality list" + (", libphonenumber" if k in ("220", "657", "720", "990") else "") + ")"
        r["sources"] = [wpmx(k)] + ([LP] if k in ("220", "657", "720", "990") else [])
    log("promoted", rel, 1)
d["_meta"]["note"] = d["_meta"]["note"].replace("Rows with unverified: true come from sources that disagree on the state.", "Rows with a `sources` list were checked against a second source on 2026-12-12 (libphonenumber numbering data and the Wikipedia locality lists).")
d["_meta"]["license"] = d["_meta"]["license"].replace(": see unverified flags", ": rows checked on 2026-12-12 cite their second source in `sources`")
finish(rel, p, d, [LP, LPES, "https://en.wikipedia.org/wiki/Area_codes_in_Mexico (per-hundred pages 200-999 list localities by code)"], list(TWO) + SINGLE)

# ---------------------------------------------------------------- AR: 16 rows
LPAR = "https://raw.githubusercontent.com/google/libphonenumber/master/resources/geocoding/es/54.txt"
rel = "ar/data/area_codes.json"
p, d = load(rel)
meta_rows = d["_meta"].pop("unverified_rows")
extra = {"2335": "Caleufú (Dpto. Rancul/Realicó)", "3438": "Alcaraz / Bovril (Dpto. La Paz)"}
for k, rows in meta_rows.items():
    assert k not in d["entries"]
    r = rows[0]
    if k == "3861":
        d["entries"][k] = [{"admin1": "Santiago del Estero", "note": "Nueva Esperanza", "sources": [LPAR]}]
        log("promoted", rel, 1)
        LOG["dropped"].setdefault(rel, 0)
        LOG["dropped"][rel] += 0
        d["_meta"].setdefault("rejected_rows", {})[k] = "Rapelli (Tucumán) claim dropped: libphonenumber's numbering data assigns 3861 to Nueva Esperanza, Santiago del Estero"
        continue
    d["entries"][k] = [{"admin1": r["admin1"], "note": extra.get(k, r["note"]), "sources": [LPAR]}]
    log("promoted", rel, 1)
d["_meta"]["note"] = d["_meta"]["note"].replace("Rows marked unverified", "Rows marked unverified").strip()
finish(rel, p, d, [LPAR], list(meta_rows))

# ---------------------------------------------------------------- AU: 5 border postcodes
rel = "au/data/postal_codes.json"
p, d = load(rel)
meta_rows = d["_meta"].pop("unverified_rows")
for k in meta_rows:
    abs_url = f"https://www.abs.gov.au/census/find-census-data/quickstats/2021/POA{k}"
    q = d["entries"][k]
    assert q[0]["admin1"] == "Queensland"
    q[0]["note"] = "postcode crosses the Queensland/New South Wales border" + ("; Texas" if k == "4385" else "")
    q[0]["sources"] = [abs_url]
    ns = {"admin1": "New South Wales", "note": "postcode crosses the Queensland/New South Wales border", "sources": [abs_url]}
    if k == "4375":
        ns["note"] += "; Cottonvale, NSW"
        ns["sources"].append("https://auspost.com.au/postcode/cottonvale")
    if k == "4385":
        ns["note"] += "; Texas, NSW"
        ns["sources"].append("https://auspost.com.au/postcode/texas")
    q.append(ns)
    log("promoted", rel, 1)
finish(rel, p, d, ["https://www.abs.gov.au/census/find-census-data/quickstats/2021/POA4375 (ABS: postcodes 4375, 4377, 4380, 4383, 4385 each 'cross QLD/NSW')"], list(meta_rows))

# ---------------------------------------------------------------- CN: 7 Chongqing letters
CN = {"A": "main urban area", "B": "main urban area", "C": "Yongchuan, Jiangjin, Hechuan, Tongnan, Tongliang, Bishan, Dazu, Qijiang, Rongchang",
      "D": "urban area, extra series for A and B", "F": "Wanzhou, Liangping, Chengkou, Wushan, Wuxi, Zhong, Kaizhou, Fengjie, Yunyang",
      "G": "Fuling, Nanchuan, Dianjiang, Fengdu, Wulong", "H": "Qianjiang, Shizhu, Xiushan, Youyang, Pengshui"}
rel = "cn/data/plates.json"
p, d = load(rel)
for l, area in CN.items():
    rows = d["entries"]["渝" + l]
    assert len(rows) == 1 and rows[0].get("unverified")
    rows[0].clear()
    rows[0].update(admin1="重庆市", note=f"whole municipality; original area of this letter: {area}. Since 2017-05-18 any 渝 letter can be issued in any district, so the letter no longer locates the district",
                   sources=["https://en.wikipedia.org/wiki/Vehicle_registration_plates_of_China#Chongqing"])
    log("promoted", rel, 1)
finish(rel, p, d, [], ["渝" + l for l in CN])

# ---------------------------------------------------------------- DE: VIB stays unverified (KBA-derived list omits it)
rel = "de/data/plates.json"
p, d = load(rel)
d["_meta"]["unverified_rows"]["VIB"][0]["note"] = ("en.wikipedia's list gives series VIB-G for Mühldorf am Inn, but the KBA-derived CSV does not; "
                                                   "checked 2026-12-12, sources disagree, so it stays out of entries")
log("unverified", rel, 1)
finish(rel, p, d, [], [])

# ---------------------------------------------------------------- ES: 952 Melilla confirmed, 956 Ceuta not
rel = "es/data/area_codes.json"
p, d = load(rel)
rows = d["entries"]["952"]
assert rows[1]["admin1"] == "Melilla"
rows[1].pop("unverified")
rows[1]["sources"] = ["https://www.xatakamovil.com/listas/todos-prefijos-espana-asi-sabras-que-provincia-te-llaman",
                      "https://www.tuexperto.com/2019/05/29/numeros-prefijos-telefonicos-espana-provincia/"]
log("promoted", rel, 1)
rows = d["entries"]["956"]
assert rows[1]["admin1"] == "Ceuta"
ceuta = rows.pop(1)
ceuta["note"] = "tuexperto.com gives 956 for Ceuta, elgrupoinformatico.com gives 951/952/851 (probably a copy error): two secondary sources disagree, no regulator page was reachable"
d["_meta"].setdefault("unverified_rows", {})["956"] = [ceuta]
log("unverified", rel, 1)
finish(rel, p, d, [], ["952"])

# ---------------------------------------------------------------- IN: PIN 16 Mohali
rel = "in/data/postal_codes.json"
p, d = load(rel)
mm = d["_meta"].pop("unverified_rows")
assert list(mm) == ["16"]
d["entries"]["16"].append({"admin1": "Punjab", "note": "Mohali (S.A.S. Nagar) post offices use 160055, 160059 and similar PINs, sorted with Chandigarh",
                           "sources": ["https://www.mapsofindia.com/pincode/160055/", "https://www.mapsofindia.com/pincode/160059/", "https://www.bankbazaar.com/pin-code/punjab/mohali.html"]})
log("promoted", rel, 1)
finish(rel, p, d, [], ["16"], ea=True)

# ---------------------------------------------------------------- IT: Sardinia after the 2025 province reform
TUT = {"gal": "https://www.tuttitalia.it/sardegna/provincia-della-gallura-nord-est-sardegna/", "ogl": "https://www.tuttitalia.it/sardegna/provincia-dell-ogliastra/63-cap/",
       "sul": "https://www.tuttitalia.it/sardegna/provincia-del-sulcis-iglesiente/", "med": "https://www.tuttitalia.it/sardegna/provincia-del-medio-campidano/"}
WP = {"gal": "https://en.wikipedia.org/wiki/Province_of_Gallura_North-East_Sardinia", "med": "https://en.wikipedia.org/wiki/Province_of_Medio_Campidano",
      "ogl": "https://en.wikipedia.org/wiki/Province_of_Ogliastra", "sul": "https://en.wikipedia.org/wiki/Province_of_Sulcis_Iglesiente"}
rel = "it/data/area_codes.json"
p, d = load(rel)
mm = d["_meta"].pop("unverified_rows")
d["entries"]["070"] = [r for r in d["entries"]["070"]]
d["entries"]["070"].append({"admin1": "Sardegna", "admin2": "Medio Campidano", "note": "26 of the province's 28 comuni (Sanluri, Villacidro, Guspini, Arbus, ...)", "sources": ["https://www.tuttitalia.it/sardegna/provincia-del-medio-campidano/43-prefisso/", WP["med"]]})
d["entries"]["070"].append({"admin1": "Sardegna", "admin2": "Sulcis Iglesiente", "note": "Teulada only", "sources": ["https://www.tuttitalia.it/sardegna/provincia-del-sulcis-iglesiente/39-prefisso/", WP["sul"]]})
d["entries"]["0785"].append({"admin1": "Sardegna", "admin2": "Oristano", "note": "21 comuni of the Oristano area (Bosa, Abbasanta, Ghilarza, Cuglieri, Paulilatino, ...)", "sources": ["https://www.tuttitalia.it/sardegna/provincia-di-oristano/12-prefisso/"]})
log("promoted", rel, 2)
finish(rel, p, d, [], ["070", "0785"])

rel = "it/data/plates.json"
p, d = load(rel)
mm = d["_meta"].pop("unverified_rows")
assert "SU" not in d["entries"]
d["entries"]["SU"] = [{"admin1": "Sardegna", "admin2": a, "note": "Sud Sardegna plates (province 2016-2025, abolished): the comuni now belong to the provinces listed", "sources": [WP[k], "https://en.wikipedia.org/wiki/Vehicle_registration_plates_of_Italy"]}
                      for a, k in (("Sulcis Iglesiente", "sul"), ("Medio Campidano", "med"))]
d["entries"]["SU"].append({"admin1": "Sardegna", "admin2": "Cagliari", "note": "Sud Sardegna plates (province 2016-2025, abolished): the comuni now belong to the provinces listed", "sources": ["https://en.wikipedia.org/wiki/Vehicle_registration_plates_of_Italy", "https://en.wikipedia.org/wiki/Provinces_of_Italy"]})
log("promoted", rel, 1)
finish(rel, p, d, [], ["SU"])

rel = "it/data/postal_codes.json"
p, d = load(rel)
mm = d["_meta"].pop("unverified_rows")
G = {"admin1": "Sardegna", "admin2": "Gallura Nord-Est Sardegna", "note": "CAP 07020-07055 (Olbia, Tempio Pausania, Arzachena, ...)", "sources": [TUT["gal"], WP["gal"]]}
O = {"admin1": "Sardegna", "admin2": "Ogliastra", "note": "CAP 08040-08049 (Lanusei, Tortolì, ...)", "sources": [TUT["ogl"], WP["ogl"]]}
S1 = {"admin1": "Sardegna", "admin2": "Sulcis Iglesiente", "note": "CAP 09010-09019 (Carbonia, Iglesias, ...)", "sources": [TUT["sul"]]}
S2 = {"admin1": "Sardegna", "admin2": "Medio Campidano", "note": "CAP 09020-09039 (Sanluri, Villacidro, ...)", "sources": [TUT["med"]]}
import copy
for k in ("070", "07"):
    d["entries"][k].append(copy.deepcopy(G))
for k in ("080", "08"):
    d["entries"][k].append(copy.deepcopy(O))
for k in ("090", "09"):
    d["entries"][k] += [copy.deepcopy(S1), copy.deepcopy(S2)]
log("promoted", rel, 6)
finish(rel, p, d, [], ["070", "07", "080", "08", "090", "09"])

# ---------------------------------------------------------------- PL: six extra codes in Dz.U. 2026 poz. 891
ACT = ["https://eli.gov.pl/api/acts/DU/2026/891/text.html", "https://api.sejm.gov.pl/eli/acts/DU/2026/891/text/O/D20260891.pdf"]
rel = "pl/data/plates.json"
p, d = load(rel)
mm = d["_meta"].pop("unverified_rows")
PLN = {"CCE": "new second and third letters CE for powiat chełmiński (voivodeship letter C)", "CCM": "new second and third letters CM for powiat chełmiński (voivodeship letter C)",
       "STN": "new letters TN for powiat tarnogórski (voivodeship letter S)", "STR": "new letters TR for powiat tarnogórski (voivodeship letter S)",
       "ITN": "new letters TN for powiat tarnogórski with the second Silesian voivodeship letter I (introduced from 2022)", "ITR": "new letters TR for powiat tarnogórski with the second Silesian voivodeship letter I (introduced from 2022)"}
for k, note in PLN.items():
    rows = mm[k]
    r = rows[0]
    assert k not in d["entries"]
    d["entries"][k] = [{"admin1": r["admin1"], "admin2": r["admin2"], "note": note + "; added to annex 13 by the Minister of Infrastructure's regulation of 2026-07-01 (Dz.U. 2026 poz. 891)", "sources": ACT}]
    log("promoted", rel, 1)
finish(rel, p, d, ["https://eli.gov.pl/api/acts/DU/2026/891/text.html (Dz.U. 2026 poz. 891, amends annex 13 of the 2024 regulation: powiat chełmiński +CE, CM; powiat tarnogórski +TR, TN)"], list(PLN))

# ---------------------------------------------------------------- RU
rel = "ru/data/plates.json"
p, d = load(rel)
mm = d["_meta"]["unverified_rows"]
r = mm.pop("91")[0]
d["entries"]["91"] = [{"admin1": r["admin1"], "note": "second Kaliningrad code beside 39 (en.wikipedia footnote: issued on transit plates)", "sources": ["https://www.sravni.ru/osago/info/avtomobilnye-kody-regionov/", "https://en.wikipedia.org/wiki/Vehicle_registration_plates_of_Russia"]}]
log("promoted", rel, 1)
mm["188"][0]["note"] = ("Russian-issued plates for occupied Kupiansk (Kharkiv Oblast) in 2022, very few issued: confirmed by en.wikipedia and RBC "
                        "(https://www.rbc.ru/politics/26/08/2022/63088dae9a7947e64120749f), but the row names a Ukrainian oblast that is not in this pack's admin table, so it stays out of entries")
log("unverified", rel, 1)
finish(rel, p, d, [], ["91"])

rel = "ru/data/area_codes.json"
p, d = load(rel)
d["_meta"]["unverified_rows"]["495"][0]["note"] = ("mk.ru (2006) says Moscow Oblast subscribers then used 495 and were to move to 498; no current source says which oblast towns still use 495, "
                                                   "and Moscow Times (2012) lists only Moscow's own 495/499/498. Not confirmed, stays out of entries")
log("unverified", rel, 1)
finish(rel, p, d, [], [])

# ---------------------------------------------------------------- ZA: NL dropped
rel = "za/data/plates.json"
p, d = load(rel)
mm = d["_meta"].pop("unverified_rows")
d["_meta"].setdefault("rejected_rows", {})["NL"] = "KwaDukuza (Stanger) is NT in en.wikipedia's table (NT = Stanger & Ballito); no source lists NL, so the row was dropped on 2026-12-12"
log("dropped", rel, 1)
finish(rel, p, d, [], [], ea=False)

print(json.dumps(LOG, indent=1))
