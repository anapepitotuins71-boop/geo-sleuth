#!/usr/bin/env python3
"""Build the static mobile setup page from the current generated platform packs."""
from __future__ import annotations

import argparse
import html
import json
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--packs", type=Path, default=ROOT / "dist/platform-packs")
    parser.add_argument("--out", type=Path, default=ROOT / "docs")
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    platforms = json.loads((args.packs / "mobile-platforms.json").read_text(encoding="utf-8"))
    prompt = platforms["gemini"]["prompt"]
    template = (ROOT / "platforms/gemini-web/mobile.html").read_text(encoding="utf-8")
    page = template.replace("{{PROMPT}}", html.escape(prompt))
    page = page.replace("{{PLATFORMS}}", json.dumps(platforms, ensure_ascii=False).replace("<", "\\u003c"))
    (args.out / "index.html").write_text(page, encoding="utf-8")
    shutil.copy(args.packs / "gemini-single-file/SKILL.md", args.out / "SKILL.md")
    (args.out / "rapido").mkdir(exist_ok=True)
    shutil.copy(args.packs / "gemini-mobile/SKILL.md", args.out / "rapido/SKILL.md")
    shutil.copy(args.packs / "instalar-en-gemini.txt", args.out / "instalar-en-gemini.txt")
    shutil.copytree(args.packs / "mobile-install", args.out / "instrucciones", dirs_exist_ok=True)
    shutil.copytree(args.packs / "mobile-update", args.out / "actualizacion", dirs_exist_ok=True)
    (args.out / "novedades").mkdir(exist_ok=True)
    shutil.copy(args.packs / "knowledge/05-brands.md", args.out / "novedades/05-brands.md")
    shutil.copy(ROOT / "KNOWN_LIMITS.md", args.out / "KNOWN_LIMITS.md")
    (args.out / ".nojekyll").touch()
    print(f"Mobile setup page built: {args.out}")


if __name__ == "__main__":
    main()
