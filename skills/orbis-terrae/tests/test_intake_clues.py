#!/usr/bin/env python3
# /// script
# requires-python = ">=3.10"
# dependencies = ["pillow", "pillow-heif", "numpy", "tzdata"]
# ///
"""Offline regressions for the intake clue pipeline: time clues, metadata, text clues, OCR merging, engine choice,
the clue list and board.py ingest. Run: uv run skills/orbis-terrae/tests/test_intake_clues.py"""
from __future__ import annotations

import argparse
import contextlib
import io
import json
import os
from datetime import datetime, timezone
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from PIL import Image

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(SCRIPTS))
import _textclues as txc  # noqa: E402
import _timeclues as tmc  # noqa: E402


def item(text, conf=0.95, pas="full", box=(0, 0, 100, 20), agree=1, backends=1):
    return {"text": text, "conf": conf, "pass": pas, "box": list(box), "agree": agree, "backends": backends}


class TimeClueTests(unittest.TestCase):
    def test_offsets_parse_and_reject_placeholders(self):
        self.assertEqual(tmc.parse_offset("+08:00"), 480)
        self.assertEqual(tmc.parse_offset("-05:30"), -330)
        self.assertEqual(tmc.parse_offset("Z"), 0)
        self.assertIsNone(tmc.parse_offset("   :  "))
        self.assertIsNone(tmc.parse_offset("+15:00"))
        self.assertIsNone(tmc.parse_exif_dt("0000:00:00 00:00:00"))
        self.assertEqual(tmc.parse_exif_dt("2024:08:15 16:20:11"), datetime(2024, 8, 15, 16, 20, 11))

    def test_offset_from_the_gps_clock(self):
        utc = tmc.gps_utc("2024:08:15", (8.0, 20.0, 9.0))
        self.assertEqual(utc, datetime(2024, 8, 15, 8, 20, 9, tzinfo=timezone.utc))
        off, resid = tmc.derive_offset(datetime(2024, 8, 15, 16, 20, 11), utc)
        self.assertEqual(off, 480)
        self.assertLess(abs(resid), 1)
        off, _ = tmc.derive_offset(datetime(2024, 8, 15, 14, 5, 0), datetime(2024, 8, 15, 8, 20, tzinfo=timezone.utc))
        self.assertEqual(off, 345)          # Nepal, +05:45

    def test_file_name_times(self):
        self.assertEqual(tmc.filename_time("IMG_20240815_162011.jpg")["time"], "2024-08-15T16:20:11")
        pxl = tmc.filename_time("PXL_20240815_162011123.jpg")
        self.assertEqual((pxl["time"], pxl["clock"]), ("2024-08-15T16:20:11+00:00", "utc"))   # Pixel names are UTC
        self.assertEqual(tmc.filename_time("DJI_20240815_162011_0001.JPG")["kind"], "capture (DJI)")
        self.assertEqual(tmc.filename_time("DJI_20240815162011_0001.JPG")["kind"], "capture (DJI)")
        wa = tmc.filename_time("IMG-20240815-WA0003.jpg")
        self.assertEqual((wa["time"], wa["clock"]), ("2024-08-15", "local (date only)"))
        mm = tmc.filename_time("mmexport1723710011123.jpg")
        self.assertEqual((mm["time"], mm["clock"]), ("2024-08-15T08:20:11+00:00", "utc"))
        self.assertIsNone(tmc.filename_time("photo.jpg"))
        self.assertEqual(tmc.filename_time("Screenshot 2024-08-15 at 10.20.11 PM.png")["time"], "2024-08-15T22:20:11")
        self.assertEqual(tmc.filename_time("Screenshot 2024-08-15 at 4.20.11\u202fPM.png")["time"], "2024-08-15T16:20:11")
        self.assertEqual(tmc.filename_time("Screenshot 2024-08-15 at 12.05.00 AM.png")["time"], "2024-08-15T00:05:00")
        self.assertIsNone(tmc.filename_time("IMG_19000101_000000.jpg"))

    @unittest.skipUnless(tmc.zones(), "no zone table on this system")
    def test_offset_countries_follow_daylight_saving(self):
        jan = datetime(2024, 1, 15, 12, tzinfo=timezone.utc)
        jul = datetime(2024, 7, 15, 12, tzinfo=timezone.utc)
        nine = tmc.countries_with_offset(540, jan)
        self.assertIn("JP", nine)
        self.assertIn("KR", nine)
        self.assertNotIn("CN", nine)
        self.assertIn("DE", tmc.countries_with_offset(60, jan))
        self.assertNotIn("DE", tmc.countries_with_offset(60, jul))     # Germany is on +02:00 in summer
        self.assertIn("DE", tmc.countries_with_offset(120, jul))
        self.assertIn("ES", tmc.countries_with_offset(60, jul))        # ... while the Canaries keep +01:00
        self.assertEqual(tmc.nearest_zones(40.42, -3.70, 1)[0][0], "Europe/Madrid")

    @unittest.skipUnless(tmc.zones(), "no zone table on this system")
    def test_gps_zone_flags_a_local_time_the_clock_change_makes_ambiguous_or_impossible(self):
        # 02:30 on 2024-10-27 happened twice in Madrid (+02:00, then +01:00); 02:30 on 2024-03-31 never happened.
        r = tmc.resolve_utc({"time": {"original": "2024:10:27 02:30:00"}, "gps_wgs84": [40.42, -3.70]})
        self.assertEqual(r["offset_source"], "gps-zone")
        self.assertEqual(r["offset_ambiguous"], ["+02:00", "+01:00"])
        self.assertTrue(any("ambiguous" in n and "2024-10-27T01:30:00+00:00" in n for n in r["notes"]), r["notes"])
        r = tmc.resolve_utc({"time": {"original": "2024:03:31 02:30:00"}, "gps_wgs84": [40.42, -3.70]})
        self.assertTrue(any("does not exist" in n for n in r["notes"]), r["notes"])
        # Lord Howe Island moves its clock by 30 minutes: 01:30 on 2024-04-07 happened at +11:00 and at +10:30
        r = tmc.resolve_utc({"time": {"original": "2024:04:07 01:45:00"}, "gps_wgs84": [-31.55, 159.08]})
        self.assertEqual(r.get("zone"), "Australia/Lord_Howe")
        self.assertEqual(r["offset_ambiguous"], ["+11:00", "+10:30"])

    @unittest.skipUnless(tmc.zones(), "no zone table on this system")
    def test_gps_zone_ordinary_times_are_unchanged(self):
        r = tmc.resolve_utc({"time": {"original": "2024:10:27 12:00:00"}, "gps_wgs84": [40.42, -3.70]})
        self.assertNotIn("offset_ambiguous", r)
        self.assertEqual(r["utc"], "2024-10-27T11:00:00+00:00")
        r = tmc.resolve_utc({"time": {"original": "2024:08:15 12:00:00"}, "gps_wgs84": [27.70, 85.32]})   # Kathmandu, +05:45
        self.assertEqual((r["offset"], r["utc"]), ("+05:45", "2024-08-15T06:15:00+00:00"))

    @unittest.skipUnless(tmc.zones(), "no zone table on this system")
    def test_resolve_utc_sources(self):
        r = tmc.resolve_utc({"time": {"original": "2024:08:15 16:20:11", "offset_original": "+02:00"}})
        self.assertEqual((r["offset"], r["offset_source"], r["utc"]), ("+02:00", "exif", "2024-08-15T14:20:11+00:00"))
        r = tmc.resolve_utc({"time": {"original": "2024:08:15 16:20:11", "gps_date": "2024:08:15", "gps_time": [8, 20, 9]}})
        self.assertEqual((r["offset"], r["offset_source"]), ("+08:00", "gps"))
        r = tmc.resolve_utc({"time": {"original": "2024:08:15 16:20:11"}, "gps_wgs84": [40.42, -3.70]})
        self.assertEqual((r["offset"], r["offset_source"], r["zone"]), ("+02:00", "gps-zone", "Europe/Madrid"))
        r = tmc.resolve_utc({"time": {"original": "2024:08:15 16:20:11", "gps_date": "2024:08:15", "gps_time": [8, 3, 0]}})
        self.assertEqual(r["offset_source"], "gps-clock-only")          # +08:15 is no time zone's offset: one clock is wrong
        self.assertEqual(r["utc"], "2024-08-15T08:03:00+00:00")          # ... so UTC comes from the GPS clock
        self.assertTrue(r["notes"])
        # a clock conflict with a GPS position must not be papered over by the nearest time zone
        r = tmc.resolve_utc({"time": {"original": "2024:08:15 16:20:11", "gps_date": "2024:08:15", "gps_time": [8, 3, 0]},
                             "gps_wgs84": [39.9, 116.4]})
        self.assertEqual((r["offset_source"], r["offset"]), ("gps-clock-only", None))
        r = tmc.resolve_utc({"time": {"original": "2024:03:10 03:30:00"}, "gps_wgs84": [0.0, 0.0]})
        self.assertEqual((r["offset_source"], r["utc"]), ("none", None))   # null island never picks a time zone

    def test_sun_check_in_beijing_summer_afternoon(self):
        s = tmc.sun_check(39.9042, 116.4074, datetime(2023, 8, 15, 8, 20, tzinfo=timezone.utc))
        self.assertGreater(s["sun_elevation"], 30)
        self.assertTrue(200 < s["sun_azimuth"] < 270)                  # afternoon: sun to the south-west
        self.assertAlmostEqual(s["shadow_bearing"], (s["sun_azimuth"] + 180) % 360, places=1)
        self.assertEqual(s["phase"], "day")
        # Los Angeles, 16:00 local = 23:00 UTC: solar noon is that same local day (about 20:00 UTC), not the UTC day's
        la = tmc.sun_check(34.05, -118.24, datetime(2023, 8, 15, 23, 0, tzinfo=timezone.utc))
        self.assertTrue(la["solar_noon_utc"].startswith("2023-08-15T19") or la["solar_noon_utc"].startswith("2023-08-15T20"), la["solar_noon_utc"])
        night = tmc.sun_check(39.9042, 116.4074, datetime(2023, 8, 15, 18, 0, tzinfo=timezone.utc))
        self.assertEqual(night["phase"], "night")
        self.assertNotIn("shadow_bearing", night)


class TextClueTests(unittest.TestCase):
    def kinds(self, items):
        return {(c["kind"], c["value"]): c for c in txc.from_ocr(items)}

    def test_phone_domain_currency(self):
        k = self.kinds([item("Tel. +34 915 23 45 67"), item("www.panaderia-lopez.es"), item("Menú 12,50 €"),
                        item("startup.io"), item("info@hotel.com.br")])
        self.assertEqual(k[("calling-code", "+34915234567")]["lookup"], {"kind": "calling-code", "value": "+34915234567"})
        self.assertEqual(k[("domain", "panaderia-lopez.es")]["countries"], ["ES"])
        self.assertNotIn("countries", k[("domain", "startup.io")])       # .io is sold for generic use
        self.assertEqual(k[("domain", "hotel.com.br")]["countries"], ["BR"])
        self.assertIn("ES", k[("currency", "euro")]["countries"])

    def test_status_follows_the_pass(self):
        k = self.kinds([item("+81 3 1234 5678", conf=0.9, pas="tile")])
        self.assertEqual(k[("calling-code", "+81312345678")]["status"], "inferred")
        # several passes of one reader over the same pixels share its errors: still a hypothesis, and no automatic lookup
        k = self.kinds([item("+81 3 1234 5678", conf=0.7, pas="up", agree=3)])
        self.assertEqual(k[("calling-code", "+81312345678")]["status"], "inferred")
        k = self.kinds([item("+81 3 1234 5678", conf=0.7, pas="up", agree=2, backends=2)])
        self.assertEqual(k[("calling-code", "+81312345678")]["status"], "read")
        self.assertTrue(k[("calling-code", "+81312345678")]["corroborated"])
        k = self.kinds([item("+81 3 1234 5678", conf=0.9)])
        self.assertEqual(k[("calling-code", "+81312345678")]["status"], "read")
        self.assertNotIn("corroborated", k[("calling-code", "+81312345678")])

    def test_writing_systems(self):
        k = self.kinds([item("서울특별시 강남구"), item("東京駅 とうきょう"), item("ภาษาไทย")])
        self.assertEqual(k[("script", "Hangul")]["countries"], ["KR", "KP"])
        self.assertEqual(k[("script", "Kana")]["countries"], ["JP"])
        self.assertNotIn(("script", "Han"), k)                            # Han beside Kana is Japanese
        self.assertEqual(k[("script", "Thai")]["countries"], ["TH"])
        simp = self.kinds([item("这里是银行")])[("script", "Han")]
        trad = self.kinds([item("這裡是銀行 臺灣")])[("script", "Han")]
        self.assertEqual(simp["countries"], ["CN", "SG", "MY"])
        self.assertEqual(trad["countries"], ["TW", "HK", "MO"])

    def test_repeated_number_keeps_the_best_reading(self):
        k = self.kinds([item("Tel +81 3 1234 5678", pas="tile", conf=0.7), item("+81 3 1234 5678", backends=2)])
        c = k[("calling-code", "+81312345678")]
        self.assertEqual((c["status"], c.get("corroborated")), ("read", True))

    def test_only_a_predominant_script_seeds_and_closes(self):
        heb = self.kinds([item("רחוב הרצל 12")])[("script", "Hebrew")]
        self.assertEqual(heb["countries"], ["IL", "PS"])                  # Hebrew is ordinary in the West Bank too
        self.assertTrue(heb["seed"] and heb["closed"])
        # a few non-Latin letters in Latin text (or a few misread glyphs) support their list but neither seed nor close it
        few = self.kinds([item("Welcome to the ไทย restaurant and bar")])[("script", "Thai")]
        self.assertEqual(few["countries"], ["TH"])
        self.assertNotIn("seed", few)
        self.assertNotIn("closed", few)
        thin = self.kinds([item("สวัสดี", pas="tile", conf=0.7)])[("script", "Thai")]   # zoomed-only reading
        self.assertNotIn("seed", thin)
        self.assertNotIn("closed", self.kinds([item("www.shop.de/kontakt")])[("domain", "shop.de")])   # a domain is open

    def test_portuguese_covers_every_lusophone_country(self):
        for k in (self.kinds([item("São João")])[("language", "Portuguese")], self.kinds([item("Rua Direita")])[("street-word", "Portuguese: Rua D")]):
            self.assertTrue({"GW", "ST", "TL", "MO", "CV"} <= set(k["countries"]), k)

    def test_letters_pick_the_language(self):
        k = self.kinds([item("Đường Lê Lợi")])
        self.assertIn(("language", "Vietnamese"), k)
        self.assertNotIn(("language", "Croatian/Bosnian/Serbian (Latin)"), k)
        k = self.kinds([item("Ulica Đure Đakovića")])
        self.assertIn(("language", "Croatian/Bosnian/Serbian (Latin)"), k)
        k = self.kinds([item("Łódź Główna")])
        self.assertEqual(k[("language", "Polish")]["countries"], ["PL"])
        k = self.kinds([item("Hauptstraße 5")])
        self.assertTrue(any(c[0] == "street-word" and "German" in c[1] for c in k))

    def test_sign_phrases_survive_glued_ocr(self):
        # OCR of u2.jpg read a banner as one word: the spaced street-word rules saw nothing and the board got 0 clues
        for text in ("PORTESOBERTES", "PORTES OBERTES", "Portes obertes Llar d'Infants"):
            k = self.kinds([item(text)])
            self.assertTrue(any(c[0] == "sign-phrase" and "Catalan" in c[1] for c in k), text)
        k = self.kinds([item("PORTESOBERTES")])
        sp = next(v for key, v in k.items() if key[0] == "sign-phrase")
        self.assertEqual(sp["countries"], ["ES", "AD"])
        for text in ("OPEN HOUSE", "Gate B12", "Navigate", "SORTIE DE SECOURS"):
            self.assertFalse(any(c[0] == "sign-phrase" for c in self.kinds([item(text)])), text)

    def test_no_false_clues_from_ordinary_text(self):
        # Prices, times, dates, English words and abbreviations that earlier versions read as phones, domains, streets or money
        for text in ("Menu 10.00 12.50 13.75", "09:30-18:00 2023.12.01", "12.03.2024 14:30", "Tel 12/03/2024 08:30", "Gate B12", "Navigate",
                     "SORTIE DE SECOURS", "Pay via app", "CHECK.IN", "Sign.in here", "Stand.By", "Tel.no 123", "Room RM 101", "GEL hair",
                     "PHP developer", "pâtisserie", "Investigate now", "Mo.-Fr. 08:00-18:00", "Fr. 15.08.", "2024 р.",
                     "Mo.-Fr. 9.00 - 18.00 Uhr", "Fr. 9.00-18.00", "Do. 10.00 Fr. 10.00", "Sa. 9.00 Fr. 9.30"):
            with self.subTest(text=text):
                self.assertEqual(txc.from_ocr([item(text)]), [])

    def test_swiss_franc_prices_still_read(self):
        for text in ("Kaffee Fr. 4.50", "Menü Fr. 18.-", "CHF 12.50"):
            with self.subTest(text=text):
                self.assertEqual(self.kinds([item(text)])[("currency", "Swiss franc")]["countries"], ["CH", "LI"])

    def test_bare_yuan_sign_is_shared_by_chinese_speaking_currencies(self):
        cur = [c for c in txc.from_ocr([item("牛肉面 25元")]) if c["kind"] == "currency"]
        self.assertEqual(len(cur), 1)
        self.assertEqual(sorted(cur[0]["countries"]), ["CN", "HK", "MO", "TW"])
        self.assertEqual(cur[0]["lr"], 2)
        for text in ("人民币 25", "RMB 25", "25 CNY", "人民币 25元"):
            with self.subTest(text=text):
                cur = [c for c in txc.from_ocr([item(text)]) if c["kind"] == "currency"]
                self.assertEqual([c["countries"] for c in cur], [["CN"]])     # one observation, one clue
        cur = [c for c in txc.from_ocr([item("NT$100元")]) if c["kind"] == "currency"]
        self.assertEqual([c["countries"] for c in cur], [["TW"]])

    def test_dashed_numbers_are_phones_not_dates(self):
        k = self.kinds([item("Tel. +7 495 123-45-67"), item("тел. 8 (495) 123-45-67")])
        self.assertIn(("calling-code", "+74951234567"), k)

    def test_weak_and_strong_country_hints(self):
        k = self.kinds([item("info@yandex.ru"), item("Tel. 0034 91 523 45 67"), item("Fax 0034 91 523 45 68".replace("Fax", "Ref"))])
        self.assertEqual(k[("domain", "yandex.ru")]["lr"], 2)              # free-mail host: weak, can't seed candidates
        self.assertNotIn("seed", k[("domain", "yandex.ru")])
        self.assertIn("lookup", k[("calling-code", "+34915234567")])       # 00 next to "Tel" counts
        self.assertNotIn("lookup", k[("calling-code", "+34915234568")])     # 00 with no phone cue is only a hypothesis
        self.assertEqual(k[("calling-code", "+34915234568")]["status"], "inferred")
        self.assertTrue(self.kinds([item("www.shop.de/kontakt")])[("domain", "shop.de")]["seed"])
        self.assertIn("BG", self.kinds([item("12,50 €")])[("currency", "euro")]["countries"])

    def test_chinese_place_names(self):
        k = self.kinds([item("北京市朝阳区建国路88号")])
        self.assertTrue({("place-name", "北京市"), ("place-name", "朝阳区"), ("place-name", "建国路")} <= set(k))


class OcrMergeTests(unittest.TestCase):
    class Fake:
        """Answers by image size: the whole image (and its enhanced copy), the 2x upscale, and 220x110 tiles (first tile only)."""
        def __init__(self, name, full, up, tile=None):
            self.name, self.full, self.up, self.tile, self.calls = name, full, up, list(tile or []), []

        def run(self, im):
            self.calls.append(im.size)
            if im.size == (200, 100):
                return [dict(x) for x in self.full]
            if im.size == (400, 200):
                return [dict(x) for x in self.up]
            out, self.tile = self.tile, []
            return out

    def test_passes_agree_fragments_merge_and_accents_survive(self):
        import ocr
        im = Image.new("RGB", (200, 100), "white")
        line = {"text": "PANADERIA LA ESPANOLA", "conf": 0.9, "box": [10, 10, 190, 30]}
        up = {"text": "PANADERIA LA ESPANOLA", "conf": 0.95, "box": [20, 20, 380, 60]}
        primary = self.Fake("rapidocr", [line, {"text": "----", "conf": 0.9, "box": [0, 80, 50, 90]}], [up],
                            tile=[{"text": "LA ESP", "conf": 0.99, "box": [40, 30, 200, 60]}])
        second = self.Fake("tesseract", [{**line, "text": "PANADERÍA LA ESPAÑOLA", "conf": 0.8}], [{**up, "text": "PANADERÍA LA ESPAÑOLA", "conf": 0.8}])
        found = ocr.recognize(im, [primary, second], 2, (2, 2), 0.3, enhance_pass=True)
        self.assertEqual(len(found), 1, found)                           # the tile fragment and the dash run are gone
        f = found[0]
        self.assertEqual(f["text"], "PANADERÍA LA ESPAÑOLA")             # the accents one backend kept
        self.assertEqual(f["pass"], "full")
        self.assertEqual(f["agree"], 5)                                  # rapidocr full/enh/up + tesseract full/up
        self.assertEqual(f["backends"], 2)                               # but only two independent readers
        self.assertEqual(f["passes"], ["full", "enh", "up", "tile"])
        self.assertEqual(f["script"], "Latin")
        self.assertEqual(len(second.calls), 2)                           # second reader: whole image and upscaled only

    def test_passes_of_one_reader_are_not_independent(self):
        import ocr
        im = Image.new("RGB", (200, 100), "white")
        line = {"text": "+81 3 1234 5678", "conf": 0.7, "box": [10, 10, 190, 30]}
        one = self.Fake("rapidocr", [line], [{**line, "box": [20, 20, 380, 60]}])
        f = ocr.recognize(im, [one], 2, (1, 1), 0.3, enhance_pass=True)[0]
        self.assertEqual((f["agree"], f["backends"]), (3, 1))

    def test_explicit_vision_never_falls_back(self):
        import ocr
        with patch.object(ocr.sys, "platform", "linux"), self.assertRaises(SystemExit) as e:
            ocr.backend(["en"], "vision")
        self.assertIn("macOS", str(e.exception))

    def test_tesseract_reads_other_scripts_first(self):
        import ocr
        with patch.object(ocr.shutil, "which", return_value="/usr/bin/tesseract"):
            be = ocr.TesseractBackend(["ja", "fr", "es", "pt", "de", "it", "ru", "th", "ar", "el", "en"],
                                      installed=["jpn", "fra", "spa", "por", "deu", "ita", "rus", "tha", "ara", "ell", "eng"])
        self.assertEqual(be.codes, ["jpn", "rus", "tha", "ara", "ell", "fra"])

    def test_agreed_line_survives_one_other_reading(self):
        import ocr
        im = Image.new("RGB", (200, 100), "white")
        line = {"text": "HOTEL SOL", "conf": 0.9, "box": [10, 10, 190, 30]}
        be = self.Fake("rapidocr", [line], [{"text": "HOTEL SOLARIUM", "conf": 0.88, "box": [20, 20, 380, 60]}])
        found = ocr.recognize(im, be, 2, (1, 1), 0.3, enhance_pass=True)
        self.assertEqual([(f["text"], f["pass"], f["agree"]) for f in found], [("HOTEL SOL", "full", 2)])

    def test_tesseract_tsv_lines(self):
        import ocr
        tsv = ("level\tpage_num\tblock_num\tpar_num\tline_num\tword_num\tleft\ttop\twidth\theight\tconf\ttext\n"
               "5\t1\t1\t1\t1\t1\t10\t10\t50\t20\t90\tулица\n5\t1\t1\t1\t1\t2\t70\t12\t40\t18\t80\tЛенина\n"
               "5\t1\t2\t1\t1\t1\t10\t60\t30\t20\t-1\t \n")
        rows = ocr.parse_tsv(tsv)
        self.assertEqual(rows, [{"text": "улица Ленина", "conf": 0.85, "box": [10, 10, 110, 30]}])

    def test_key_folds_case_accents_and_spacing_not_lookalikes(self):
        import ocr
        self.assertEqual(ocr._key("Café 10"), ocr._key("CAFE  10."))
        self.assertNotEqual(ocr._key("ST0P"), ocr._key("STOP"))
        self.assertTrue(ocr._junk("|||", 0.9))
        self.assertTrue(ocr._junk("x", 0.5))
        self.assertFalse(ocr._junk("A1", 0.5))


class IntakeHelperTests(unittest.TestCase):
    def test_engine_choice(self):
        import intake
        self.assertEqual(intake._choose_engines("auto", [{"text": "北京", "conf": 0.9, "script": "Han"}], {})[0], ["baidu", "yandex"])
        eng, fb, _ = intake._choose_engines("auto", [{"text": "Calle", "conf": 0.9, "script": "Latin"}], {})
        self.assertEqual((eng, fb), (["yandex"], ["baidu"]))
        self.assertEqual(intake._choose_engines("auto", [], {"gps_wgs84": [31.23, 121.47]})[0], ["baidu", "yandex"])
        self.assertEqual(intake._choose_engines("auto", [], {"gps_wgs84": [40.4, -3.7]})[0], ["yandex"])
        self.assertEqual(intake._choose_engines("auto", [], {})[0], ["baidu", "yandex"])
        self.assertEqual(intake._choose_engines("yandex", [{"script": "Han", "conf": 1}], {}), (["yandex"], [], "chosen with --engines"))

    def test_text_boxes_and_variant_order(self):
        import intake
        boxes = intake._text_boxes([item("BIG SIGN", box=(100, 100, 300, 140)), item("tiny", conf=0.4, box=(0, 0, 10, 5)),
                                    item("NEAR SIGN", box=(310, 100, 400, 140))], 1000, 800)
        self.assertEqual(len(boxes), 1)                                  # the two signs overlap after padding: one crop
        self.assertTrue(boxes[0][0] < 100 and boxes[0][2] > 400)
        stems = ["full_gray", "full_flip", "ocr1_crop", "box1_flip", "box1_crop", "full_wb", "ocr1_gray"]
        self.assertEqual(sorted(stems, key=lambda s: (intake._variant_rank(s), s))[:4], ["box1_crop", "ocr1_crop", "full_flip", "box1_flip"])

    def test_text_queries(self):
        import intake
        items = [item("www.shop-ivanov.ru"), item("+7 495 123-45-67"), item("Bäckerei Schmidt"), item("12,50", conf=0.99),
                 item("Hotel Sol y Mar", pas="tile", conf=0.9)]
        qs = intake._text_queries(items, txc.from_ocr(items))
        self.assertEqual(qs, ["shop-ivanov.ru", "Bäckerei Schmidt"])

    def test_country_votes_from_tags_and_links(self):
        import intake
        with tempfile.TemporaryDirectory() as d:
            rev = Path(d)
            (rev / "photo_yandex.json").write_text(json.dumps({"guess": ["Image appears to contain: Spain, Madrid, street"], "links": [
                {"url": "https://www.elpais.es/x"}, {"url": "https://turismo.madrid.es/y"}, {"url": "https://yandex.com/z"},
                {"url": "https://foo.io/a"}]}), encoding="utf-8")
            (rev / "photo_baidu.json").write_text(json.dumps({"guess": ["图中可能是：西班牙"], "links": []}), encoding="utf-8")
            _, votes = intake._collect_rev(rev)
        self.assertEqual(votes["country"], {"Spain": ["baidu", "yandex"]})   # one country, two engines: one vote each
        self.assertEqual(votes["link_tld"], {"ES": ["turismo.madrid.es", "www.elpais.es"]})


def _exif_photo(path: Path, gps=None, offset=None, gps_clock=None, xmp: bytes | None = None, size=(160, 120)):
    ex = Image.Exif()
    ex[0x010F] = "Apple"
    sub = ex.get_ifd(0x8769)
    sub[0x9003] = "2024:08:15 16:20:11"
    if offset:
        sub[0x9011] = offset
    if gps:
        g = {1: "N" if gps[0] >= 0 else "S", 2: (abs(gps[0]), 0.0, 0.0), 3: "E" if gps[1] >= 0 else "W", 4: (abs(gps[1]), 0.0, 0.0)}
        if gps_clock:
            g.update({7: gps_clock, 29: "2024:08:15"})
        ex[0x8825] = g
    kw = {"xmp": xmp} if xmp else {}
    Image.new("RGB", size, (120, 160, 200)).save(path, exif=ex, quality=92, **kw)


class ExifTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.d = Path(self.tmp.name)

    def read(self, path):
        import exif
        return exif.read(path, self.d)

    def test_capture_time_from_the_gps_clock(self):
        _exif_photo(self.d / "a.jpg", gps=(39.9, 116.4), gps_clock=(8.0, 20.0, 9.0))
        out = self.read(self.d / "a.jpg")
        self.assertEqual((out["capture"]["offset"], out["capture"]["offset_source"]), ("+08:00", "gps"))
        self.assertEqual(out["capture"]["utc"], "2024-08-15T08:20:11+00:00")
        self.assertIn("gps_if_stored_gcj02", out)                       # inside China: the other datum reading is offered

    def test_null_island_and_void_fix(self):
        _exif_photo(self.d / "z.jpg", gps=(0.0, 0.0))
        out = self.read(self.d / "z.jpg")
        self.assertTrue(any("null island" in w for w in out["warnings"]))
        self.assertNotIn("gps_wgs84", out)                               # a placeholder is never used as a position
        self.assertEqual(out["gps_placeholder"], [0.0, 0.0])

    def test_xmp_drone_and_place_fields(self):
        xmp = (b'<x:xmpmeta xmlns:x="adobe:ns:meta/"><rdf:RDF xmlns:rdf="http://www.w3.org/1999/02/22-rdf-syntax-ns#">'
               b'<rdf:Description drone-dji:GpsLatitude="+22.5431" drone-dji:GpsLongitude="+114.0579" drone-dji:GimbalYawDegree="-87.3" '
               b'drone-dji:RelativeAltitude="+120.2" photoshop:City="Shenzhen" photoshop:Country="China"/></rdf:RDF></x:xmpmeta>')
        _exif_photo(self.d / "dji.jpg", xmp=xmp)
        out = self.read(self.d / "dji.jpg")
        self.assertEqual(out["xmp"]["dji_wgs84"], [22.5431, 114.0579])
        self.assertEqual((out["xmp"]["city"], out["xmp"]["dji_gimbal_yaw"]), ("Shenzhen", "-87.3"))

    def test_spanish_imagen_is_not_an_ai_marker(self):
        ex = Image.Exif()
        ex[0x010E] = "Imagen de la plaza mayor"
        Image.new("RGB", (40, 30)).save(self.d / "es.jpg", exif=ex)
        self.assertNotIn("ai", self.read(self.d / "es.jpg"))

    def test_ai_parameters_in_png_text(self):
        from PIL import PngImagePlugin
        info = PngImagePlugin.PngInfo()
        info.add_text("parameters", "a street in Lisbon, Steps: 30, Sampler: Euler")
        Image.new("RGB", (64, 64)).save(self.d / "gen.png", pnginfo=info)
        out = self.read(self.d / "gen.png")
        self.assertIn("generation parameters in PNG text", out["ai"])

    def test_plain_photo_stays_plain(self):
        Image.new("RGB", (60, 40)).save(self.d / "p.jpg", quality=95)
        self.assertEqual(sorted(self.read(self.d / "p.jpg")), ["file", "size"])


class IntakeRunTests(unittest.TestCase):
    """intake.py end to end with child scripts run by this Python and the search engines stubbed."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.d = Path(self.tmp.name)

    def run_intake(self, photo, *extra, search=None):
        import intake
        original = intake._run
        commands = []

        def run(cmd, **kwargs):
            if any(str(x).endswith("revimg.py") for x in cmd):
                commands.append(cmd)
                return search(cmd) if search else (0, "", "")
            return original([sys.executable, *cmd[2:]], **kwargs)

        with patch.object(intake, "_run", side_effect=run), \
                patch.object(sys, "argv", ["intake.py", str(photo), "--out-dir", str(self.d / "out"), "--no-ocr", *extra]), \
                contextlib.redirect_stdout(io.StringIO()):
            intake.main()
        js = json.loads((self.d / "out" / "intake.json").read_text(encoding="utf-8"))
        return js, (self.d / "out" / "intake.md").read_text(encoding="utf-8"), commands

    @unittest.skipUnless(tmc.zones(), "no zone table on this system")
    def test_metadata_becomes_clues_and_a_sun_check(self):
        _exif_photo(self.d / "IMG_20240815_162011.jpg", gps=(40.0, -3.0), offset="+02:00")
        js, md, _ = self.run_intake(self.d / "IMG_20240815_162011.jpg", "--no-rev")
        kinds = {c["kind"]: c for c in js["clues"]}
        self.assertEqual(kinds["exif-gps"]["status"], "inferred")
        self.assertEqual(kinds["exif-gps"]["at"], [40.0, -3.0])
        self.assertIn("ES", kinds["time-offset"]["countries"])
        self.assertEqual(kinds["sun"]["status"], "computed")
        self.assertTrue((self.d / "out" / "sun.json").exists())
        self.assertIn("**Sun check**", md)
        self.assertIn("## Clues for the board", md)

    def test_yandex_first_then_baidu_on_the_original_when_empty(self):
        _exif_photo(self.d / "photo.jpg", gps=(40.0, -3.0))
        js, md, cmds = self.run_intake(self.d / "photo.jpg", "--max-variants", "2", "--proxy", "direct")
        engines = [c[c.index("--engines") + 1] for c in cmds]
        self.assertEqual(engines, ["yandex", "baidu"])
        baidu_imgs = [x for x in cmds[1][3:] if not str(x).startswith("--")][: cmds[1].index("--out-dir") - 3]
        self.assertEqual(len(baidu_imgs), 1)
        self.assertEqual(set(js["engines"]["used"]), {"yandex", "baidu"})
        self.assertIn("### Coverage", md)
        self.assertIn("not searched", md)


class IngestTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.d = Path(self.tmp.name)
        self.board = self.d / "board.json"
        self.board_cmd("init", "--photo", "p.jpg")

    def board_cmd(self, *args):
        r = subprocess.run([sys.executable, str(SCRIPTS / "board.py"), "--board", str(self.board), *args], cwd=self.d,
                           capture_output=True, text=True, encoding="utf-8")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        return r.stdout

    def write(self, clues):
        p = self.d / "intake.json"
        p.write_text(json.dumps({"clues": clues}), encoding="utf-8")
        return p

    def test_clues_recorded_countries_weighed_once(self):
        p = self.write([
            {"id": "C1", "kind": "exif-gps", "status": "inferred", "text": "EXIF GPS", "value": "40,-3", "at": [40, -3]},
            {"id": "C2", "kind": "time-offset", "status": "inferred", "text": "offset +09:00", "value": "+09:00", "countries": ["JP", "KR", "TL"], "lr": 2},
            {"id": "C3", "kind": "script", "status": "read", "text": "Hangul", "value": "Hangul", "countries": ["KR", "KP"], "lr": 3, "seed": True},
        ])
        out = self.board_cmd("ingest", str(p))
        b = json.loads(self.board.read_text(encoding="utf-8"))
        self.assertEqual(len(b["clues"]), 3)
        self.assertEqual(b["clues"]["K1"]["at"], [40, -3])
        countries = {k: c for k, c in b["candidates"].items() if c["level"] == "country"}
        self.assertEqual({c["country"] for c in countries.values()}, {"KR", "KP"})     # the read hint made the candidates
        ev = {(e["clue"], b["candidates"][e["candidate"]]["country"]): e["lr"] for e in b["evidence"]}
        self.assertEqual(ev[("K3", "KR")], 3)
        self.assertEqual(ev[("K2", "KR")], 2)                            # the inferred offset then weighs them
        self.assertNotIn(("K2", "KP"), ev)                               # an open hint (UTC offset) only raises its set
        self.assertEqual(ev[("K3", "KP")], 3)
        self.assertIn("Follow-ups", out)
        n_ev = len(b["evidence"])
        again = self.board_cmd("ingest", str(p))
        self.assertIn("already on the board", again)
        b2 = json.loads(self.board.read_text(encoding="utf-8"))
        self.assertEqual((len(b2["clues"]), len(b2["evidence"])), (3, n_ev))
        # a re-run of intake with one new clue adds only that one
        p = self.write(json.loads(p.read_text(encoding="utf-8"))["clues"] + [
            {"id": "C4", "kind": "domain", "status": "read", "text": ".kr domain", "value": "shop.co.kr", "countries": ["KR"], "lr": 5, "seed": True}])
        self.assertIn("1 clues", self.board_cmd("ingest", str(p)))
        self.assertEqual(len(json.loads(self.board.read_text(encoding="utf-8"))["clues"]), 4)

    def test_weak_hints_never_create_candidates(self):
        p = self.write([{"id": "C1", "kind": "street-word", "status": "read", "text": "Gate", "value": "Norwegian: x", "countries": ["NO"], "lr": 2},
                        {"id": "C2", "kind": "currency", "status": "read", "text": "lira", "value": "Turkish lira", "countries": ["TR", "CY"], "lr": 3}])
        self.board_cmd("ingest", str(p))
        self.assertEqual(json.loads(self.board.read_text(encoding="utf-8"))["candidates"], {})

    def test_lookup_waits_for_a_second_reader(self):
        p = self.write([{"id": "C1", "kind": "calling-code", "status": "read", "text": "phone +81 3 1234 5678", "value": "+81312345678",
                         "lookup": {"kind": "calling-code", "value": "+81312345678"}}])
        out = self.board_cmd("ingest", str(p))
        b = json.loads(self.board.read_text(encoding="utf-8"))
        self.assertEqual((b["candidates"], b["evidence"]), ({}, []))
        self.assertIn("board.py apply --kind calling-code --value +81312345678 --clue K1", out)

    def test_closed_hint_lowers_others_open_hint_does_not(self):
        self.board_cmd("add", "Israel", "Palestine", "Jordan", "--level", "country")
        p = self.write([{"id": "C1", "kind": "script", "status": "read", "text": "Hebrew", "value": "Hebrew", "countries": ["IL", "PS"], "lr": 3,
                         "seed": True, "closed": True},
                        {"id": "C2", "kind": "letters", "status": "read", "text": "Portuguese", "value": "Portuguese", "countries": ["PT"], "lr": 3}])
        self.board_cmd("ingest", str(p))
        b = json.loads(self.board.read_text(encoding="utf-8"))
        ev = {(e["clue"], e["candidate"]): e["lr"] for e in b["evidence"]}
        self.assertEqual((ev[("K1", "Israel")], ev[("K1", "Palestine")]), (3, 3))
        self.assertAlmostEqual(ev[("K1", "Jordan")], 1 / 3)
        self.assertFalse([k for k in ev if k[0] == "K2"])                # open, and no candidate in its list

    def test_calling_code_is_looked_up(self):
        p = self.write([{"id": "C1", "kind": "calling-code", "status": "read", "text": "phone +81 3 1234 5678", "value": "+81312345678",
                         "lookup": {"kind": "calling-code", "value": "+81312345678"}, "corroborated": True}])
        self.board_cmd("ingest", str(p))
        b = json.loads(self.board.read_text(encoding="utf-8"))
        self.assertIn("Japan", b["candidates"])
        self.assertTrue(b["clues"]["K1"]["used"])
        self.assertEqual([e["lr"] for e in b["evidence"] if e["candidate"] == "Japan"], [10.0])

    def test_empty_clue_list(self):
        self.assertIn("No clues", self.board_cmd("ingest", str(self.write([]))))

    def test_clues_only_adds_no_evidence(self):
        p = self.write([{"id": "C1", "kind": "script", "status": "read", "text": "Thai", "value": "Thai", "countries": ["TH"], "lr": 3, "seed": True}])
        self.board_cmd("ingest", str(p), "--clues-only")
        b = json.loads(self.board.read_text(encoding="utf-8"))
        self.assertEqual((len(b["clues"]), b["evidence"], b["candidates"]), (1, [], {}))
        # a normal ingest afterwards applies what --clues-only held back, once
        self.assertIn("pending actions", self.board_cmd("ingest", str(p)))
        b = json.loads(self.board.read_text(encoding="utf-8"))
        self.assertEqual((len(b["clues"]), [e["lr"] for e in b["evidence"]]), (1, [3]))
        self.assertIn("already on the board", self.board_cmd("ingest", str(p)))
        self.assertEqual(len(json.loads(self.board.read_text(encoding="utf-8"))["evidence"]), 1)

    def test_same_clue_twice_in_one_run_counts_once(self):
        tag = {"id": "C1", "kind": "revimg-country", "status": "inferred", "text": "tag Japan", "value": "Japan", "countries": ["JP"], "lr": 2}
        self.board_cmd("add", "Japan", "Korea", "--level", "country")
        self.board_cmd("ingest", str(self.write([tag, {**tag, "id": "C2"}])))
        b = json.loads(self.board.read_text(encoding="utf-8"))
        self.assertEqual((len(b["clues"]), len(b["evidence"])), (1, 1))

    def test_old_board_without_action_record(self):
        p = self.write([{"id": "C1", "kind": "script", "status": "read", "text": "Thai", "value": "Thai", "countries": ["TH"], "lr": 3, "seed": True}])
        self.board_cmd("ingest", str(p))
        b = json.loads(self.board.read_text(encoding="utf-8"))
        del b["ingest_applied"]                                          # as written by the first v2.2 ingest
        self.board.write_text(json.dumps(b), encoding="utf-8")
        self.assertIn("already on the board", self.board_cmd("ingest", str(p)))

    def test_lookup_error_status_runs_again(self):
        import board
        p = self.write([{"id": "C1", "kind": "calling-code", "status": "read", "text": "phone +81 3 1234 5678", "value": "+81312345678",
                         "lookup": {"kind": "calling-code", "value": "+81312345678"}, "corroborated": True}])
        args = argparse.Namespace(intake=str(p), clues_only=False, lr=10.0, max_text=8)
        with patch.object(board, "cmd_apply", return_value="error"), contextlib.redirect_stdout(io.StringIO()):
            board.cmd_ingest(args, self.board)
        self.assertIn("pending actions", self.board_cmd("ingest", str(p)))

    def test_failed_lookup_runs_again(self):
        import board
        p = self.write([{"id": "C1", "kind": "calling-code", "status": "read", "text": "phone +81 3 1234 5678", "value": "+81312345678",
                         "lookup": {"kind": "calling-code", "value": "+81312345678"}, "corroborated": True}])
        args = argparse.Namespace(intake=str(p), clues_only=False, lr=10.0, max_text=8)
        with patch.object(board, "cmd_apply", side_effect=SystemExit("network down")), contextlib.redirect_stdout(io.StringIO()) as out:
            board.cmd_ingest(args, self.board)
        self.assertIn("runs again", out.getvalue())
        self.assertIn("pending actions", self.board_cmd("ingest", str(p)))
        b = json.loads(self.board.read_text(encoding="utf-8"))
        self.assertEqual([e["lr"] for e in b["evidence"] if e["candidate"] == "Japan"], [10.0])
        self.assertIn("already on the board", self.board_cmd("ingest", str(p)))


if __name__ == "__main__":
    os.environ.setdefault("PYTHONUTF8", "1")
    unittest.main(verbosity=1)
