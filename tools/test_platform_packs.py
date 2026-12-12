#!/usr/bin/env python3
"""Integration checks for portable skill exports and the static mobile setup."""
from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


class PortablePackages(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(cls.temp.cleanup)
        cls.packs = Path(cls.temp.name) / "packs"
        cls.site = Path(cls.temp.name) / "site"
        subprocess.run([sys.executable, str(ROOT / "tools/build_platform_packs.py"), "--out", str(cls.packs)], check=True, capture_output=True)
        subprocess.run([sys.executable, str(ROOT / "tools/build_mobile_site.py"), "--packs", str(cls.packs), "--out", str(cls.site)], check=True, capture_output=True)

    def test_single_file_contains_every_reference_and_valid_metadata(self):
        content = (self.packs / "gemini-single-file/SKILL.md").read_text()
        header, body = content.split("---\n", 2)[1:]
        self.assertIn("name: orbis-terrae\n", header)
        description = next(line for line in header.splitlines() if line.startswith("description: "))
        self.assertIsInstance(json.loads(description.removeprefix("description: ")), str)
        for reference in (self.packs / "knowledge").glob("*.md"):
            self.assertIn(reference.read_text(), body, reference.name)
        self.assertTrue((self.packs / "knowledge/05-brands.md").exists())
        self.assertIn("Never identify people", body)
        self.assertIn("no archivos externos", body)

    def test_lightweight_mode_does_not_claim_to_include_the_tables(self):
        light = (self.packs / "gemini-mobile/SKILL.md").read_text()
        self.assertLess(len(light.encode()), 8000)
        self.assertIn("No incluyen las tablas completas", light)
        prompt = (self.packs / "instalar-en-gemini.txt").read_text()
        self.assertIn("Si no puedes crear Skills", prompt)
        self.assertIn("no has instalado nada", prompt)

    def test_current_archives_and_plugin_use_only_current_name(self):
        previous = "geo" + "-sleuth"
        for archive in self.packs.glob("*.zip"):
            with zipfile.ZipFile(archive) as z:
                self.assertIsNone(z.testzip())
                for name in z.namelist():
                    self.assertNotIn(previous, name)
                    if name.endswith((".md", ".py", ".json")):
                        self.assertNotIn(previous, z.read(name).decode().lower(), (archive.name, name))
        plugin = json.loads((ROOT / ".claude-plugin/plugin.json").read_text())
        self.assertEqual(plugin["name"], "orbis-terrae")
        self.assertEqual((ROOT / ".agents/skills/orbis-terrae").resolve(), ROOT / "skills/orbis-terrae")

    def test_mobile_page_downloads_match_exports_and_has_copy_fallback(self):
        self.assertEqual((self.site / "SKILL.md").read_bytes(), (self.packs / "gemini-single-file/SKILL.md").read_bytes())
        self.assertEqual((self.site / "rapido/SKILL.md").read_bytes(), (self.packs / "gemini-mobile/SKILL.md").read_bytes())
        page = (self.site / "index.html").read_text()
        self.assertNotIn("{{PROMPT}}", page)
        self.assertNotIn("{{PLATFORMS}}", page)
        self.assertIn("navigator.clipboard.writeText", page)
        self.assertIn("instructions.setSelectionRange", page)
        self.assertIn("aria-live=\"polite\"", page)
        self.assertIn('id="copy-update"', page)
        self.assertIn('href="novedades/05-brands.md"', page)
        self.assertEqual((self.site / "novedades/05-brands.md").read_bytes(), (self.packs / "knowledge/05-brands.md").read_bytes())
        self.assertNotIn("<script src=", page)
        self.assertTrue((self.site / ".nojekyll").exists())

    def test_each_platform_has_its_own_setup_and_saved_instructions(self):
        configs = json.loads((self.packs / "mobile-platforms.json").read_text())
        self.assertEqual(set(configs), {"gemini", "chatgpt", "claude", "deepseek", "codex", "antigravity"})
        for key, spec in configs.items():
            self.assertEqual((self.site / "instrucciones" / f"{key}.txt").read_text(), spec["prompt"])
            self.assertEqual((self.site / "actualizacion" / f"{key}.txt").read_text(), spec["update_text"])
            self.assertIn("Orbis Terrae", spec["prompt"])
            self.assertIn("marcas y modelos", spec["update_text"].lower())
            self.assertTrue(spec["update_hint"])
            self.assertTrue(spec["url"].startswith("https://"))
            self.assertGreaterEqual(len(spec["steps"]), 3)
            self.assertTrue(spec["saved_text"])


if __name__ == "__main__":
    unittest.main()
