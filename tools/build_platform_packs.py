#!/usr/bin/env python3
"""Build the per-platform packages of orbis-terrae from the Claude skill.

Reads skills/orbis-terrae (SKILL.md, references, data, regions, scripts) and platforms/ (core and adapters) and writes
dist/platform-packs/:

  knowledge/                     text files for chat-only platforms (no code needed to use them)
    00-core.md  01-chat-mode.md  02-observe-and-global-clues.md  03-patterns.md  04-global-tables.md  05-brands.md
    regions-<continent>.md       country clues + lookup tables flattened to text, grouped by continent
  orbis-terrae-gemini-skill.zip    SKILL.md + knowledge at archive root, for Gemini web (Customize > Skills)
  gemini-single-file/SKILL.md    standalone skill with all knowledge embedded, no ZIP required
  gemini-mobile/SKILL.md         lightweight skill for mobile, no lookup tables
  instalar-en-gemini.txt         copy/paste setup for mobile chat
  chatgpt-project/               instructions.txt + knowledge files, for a ChatGPT Project (<= 20 files)
  orbis-terrae-chatgpt-skill.zip   folder orbis-terrae/ with SKILL.md + knowledge, for ChatGPT Skills where available
  orbis-terrae-offline.zip         scripts + data + region packs, to run with plain python3 in a sandbox without internet
  countries/region-<cc>.md       the same region text, one file per country
  deepseek/                      PROMPT.md + the core knowledge files + paises/region-<cc>.md (attach only the country you need)

Only the Python standard library is used. Usage: python3 tools/build_platform_packs.py [--out dist/platform-packs]
"""
from __future__ import annotations

import argparse
import json
import shutil
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SKILL = ROOT / "skills" / "orbis-terrae"
PLAT = ROOT / "platforms"

CONTINENT = {
    "europe": ["es", "pt", "fr", "it", "de", "pl", "gb", "ru", "ua", "tr", "nl", "be", "ie", "se", "no", "fi", "dk",
               "at", "ch", "cz", "gr", "ro", "hu"],
    "asia": ["cn", "jp", "kr", "in", "id", "il", "kz", "kg", "tj", "tm", "uz", "lk", "mm", "th", "vn", "ph", "my",
             "tw", "bd", "pk", "sa", "ae"],
    "americas": ["us", "ca", "mx", "br", "ar", "cl", "co", "pe", "uy", "ec", "bo", "py", "ve", "gt", "cr", "cu"],
    "oceania-africa": ["au", "nz", "za", "eg", "ma", "ng", "ke", "et", "tz", "gh", "dz", "tn"],
}
CHATGPT_INSTRUCTIONS_MAX = 7500   # project instruction fields are limited; keep a margin
DEEPSEEK_PROMPT_MAX = 6000


def read(p: Path) -> str:
    return p.read_text(encoding="utf-8")


def continent_of(cc: str) -> str:
    for name, codes in CONTINENT.items():
        if cc in codes:
            return name
    return "other"


def load_json(p: Path):
    return json.loads(read(p))


def fmt_entry(v) -> str:
    """One lookup value → short text."""
    if isinstance(v, list):
        return " | ".join(fmt_entry(x) for x in v)
    if isinstance(v, dict):
        parts = [str(v[k]) for k in ("country", "admin1", "admin2", "admin3", "city", "name") if v.get(k)]
        extra = [f"{k}: {v[k]}" for k in v if k not in ("country", "admin1", "admin2", "admin3", "city", "name") and v[k]]
        return " / ".join(parts) + (f" ({'; '.join(map(str, extra))})" if extra else "")
    return str(v)


def table_lines(d: dict) -> list[str]:
    entries = d.get("entries", d)
    out = []
    for k, v in entries.items():
        if k.startswith("_"):
            continue
        out.append(f"- `{k}` → {fmt_entry(v)}")
    return out


def region_text(rdir: Path) -> str:
    man = load_json(rdir / "region.json")
    cc = man["code"]
    lines = [f"# {cc} {man['name']}", ""]
    if man.get("names"):
        lines.append("Names: " + ", ".join(man["names"]))
    if man.get("level_names"):
        lines.append("Admin levels: " + "; ".join(f"{k} = {v}" for k, v in man["level_names"].items()))
    svc = man.get("services", {})
    if svc.get("datum"):
        lines.append(f"Datum: {svc['datum']}")
    if svc.get("street_view"):
        lines.append(f"Street view source in the full skill: {svc['street_view']}")
    if man.get("tips"):
        lines += ["", "## Discriminating tests for this country", ""]
        lines += [f"- **{k}**: {v}" for k, v in man["tips"].items()]
    for kind, spec in man.get("lookups", {}).items():
        f = rdir / spec["file"]
        if not f.exists():
            continue
        d = load_json(f)
        meta = d.get("_meta", {})
        lines += ["", f"## Lookup table: {kind}", ""]
        if meta.get("usage"):
            lines.append(f"Input: {meta['usage']}")
        if meta.get("normalize"):
            lines.append(f"Normalize before matching: {json.dumps(meta['normalize'], ensure_ascii=False)}")
        if meta.get("key_pattern"):
            lines.append(f"Accepted format (regex): `{meta['key_pattern']}`. After normalization, extract the match; "
                         "if it does not match, this country's table is not applicable.")
        src = meta.get("source")
        if src:
            lines.append("Source: " + (", ".join(src) if isinstance(src, list) else str(src))
                         + (f" (fetched {meta['fetched']})" if meta.get("fetched") else ""))
        if meta.get("license"):
            lines.append(f"License: {meta['license']}")
        lines.append("Match the longest key that is a prefix of the normalized value.")
        if meta.get("prefix_keys"):
            lines.append("Keys are intentionally coarse prefixes: report which characters matched and which were ignored; "
                         "do not treat a regional match as an exact location.")
        if meta.get("miss_note"):
            lines.append(f"If no key matches: {meta['miss_note']}")
        lines.append("")
        lines += table_lines(d)
    for doc in man.get("docs", ["clues.md"]):
        p = rdir / doc
        if p.exists():
            body = read(p)
            # demote headings so each country stays one top-level section
            body = "\n".join(("#" + ln) if ln.startswith("#") else ln for ln in body.splitlines())
            lines += ["", f"## From {doc}", "", body]
    return "\n".join(lines).strip() + "\n"


def patterns_text() -> str:
    d = load_json(SKILL / "data" / "patterns.json")
    meta = d["_meta"]
    out = ["# Visual patterns (catalog of data/patterns.json)", "",
           "Designs you can recognize without reading a word. Record only what you clearly see, as an observed clue "
           "with the pattern id. 'also' countries count at half weight. 'closed: yes' means the country list is meant "
           "to be complete, so other countries are down-weighted. Always read the counterexamples.", "",
           f"Sources: {'; '.join(meta.get('source', []))}. {meta.get('license', '')}", ""]
    cats = meta.get("categories", {})
    for cat, label in cats.items():
        out += [f"## {cat}: {label}", ""]
        for p in d["patterns"]:
            if p["category"] != cat:
                continue
            out.append(f"### [{p['id']}] {p['name']}")
            out.append(f"- Look for: {p['look_for']}")
            out.append(f"- Countries: {', '.join(p['countries'])}" + (f"; also (half weight): {', '.join(p['also'])}" if p.get("also") else "")
                       + (f"; down-weights: {', '.join(p['against'])}" if p.get("against") else ""))
            out.append(f"- Strength: {p.get('strength', '?')}; closed list: {'yes' if p.get('closed') else 'no'}")
            if p.get("within"):
                out.append(f"- Within the country: {p['within']}")
            if p.get("counterexamples"):
                out.append(f"- Counterexamples: {p['counterexamples']}")
            if p.get("compare"):
                out.append(f"- Image search to compare: \"{p['compare']}\"")
            out.append("")
    return "\n".join(out)


def global_tables_text() -> str:
    data = SKILL / "data"
    out = ["# Global lookup tables", "",
           "Calling codes, driving side and overseas territories. Values are computed evidence when the input was read "
           "cleanly. Longest matching calling-code prefix wins.", ""]
    cc = load_json(data / "calling_codes.json")
    out += ["## Calling codes", "", f"Source: {', '.join(cc['_meta']['source'])} (fetched {cc['_meta']['fetched']})", ""]
    out += [f"- `+{k}` → {fmt_entry(v)}" for k, v in cc.items() if not k.startswith("_")]
    ds = load_json(data / "driving_side.json")
    out += ["", "## Driving side", "", f"Source: {', '.join(ds['_meta']['source'])} (fetched {ds['_meta']['fetched']})", ""]
    for k, v in ds.items():
        if k.startswith("_"):
            continue
        extra = [f"switched {v['switched']}" if v.get("switched") else "", v.get("note", "")]
        extra = "; ".join(x for x in extra if x)
        out.append(f"- {k}: {v.get('side', '?')}" + (f" ({extra})" if extra else ""))
    te = load_json(data / "territories.json")
    out += ["", "## Overseas and dependent territories", "", f"Source: {', '.join(te['_meta']['source'])}", ""]
    if te.get("note"):
        out.append(str(te["note"]))
    for sov, items in te["by_sovereign"].items():
        out.append(f"- **{sov}**: " + "; ".join(f"{t['name']} ({t.get('region', '')}/{t.get('subregion', '')}, {t.get('status', '')})" for t in items))
    return "\n".join(out) + "\n"


def observe_text() -> str:
    ref = SKILL / "references"
    parts = ["# How to look at the photo, cross-country clues, and how to confirm", "",
             "Observation and verification references of the full skill in one file. Commands like `board.py`, `osm.py` refer to the full "
             "skill; in chat mode do the equivalent by hand (01-chat-mode.md) or mark the step as not done.", ""]
    for name in ("observe.md", "clues/global.md", "verify.md", "streets.md", "brands.md"):
        body = read(ref / name)
        body = "\n".join(("#" + ln) if ln.startswith("#") else ln for ln in body.splitlines())
        parts += [f"# references/{name}", "", body, ""]
    return "\n".join(parts)


def brands_text() -> str:
    d = load_json(SKILL / "data" / "brands.json")
    meta = d["_meta"]
    out = [
        "# Brands, models and corporate uniforms (catalog of data/brands.json)",
        "",
        f"**Fixed privacy rule:** {meta.get('privacy_rule', 'Garments, footwear, uniforms, and visible logos only. Never identify people or use faces.')}",
        "",
        "Open-list soft clues: brands rank candidate countries with capped weight (<=3x combined across all brand clues; "
        "unverified entries capped at <=1.3x) and NEVER down-weight or exclude unmentioned countries. Always read the counterexamples.",
        "",
        f"Sources: {'; '.join(meta.get('source', []))}. {meta.get('license', '')}",
        "",
    ]
    cats = meta.get("categories", {})
    for cat, label in cats.items():
        out += [f"## {cat}: {label}", ""]
        for b in d["brands"]:
            if b["category"] != cat:
                continue
            flag = " [unverified]" if b.get("unverified") else ""
            out.append(f"### [{b['id']}] {b['name']}{flag}")
            if b.get("aliases"):
                out.append(f"- Aliases: {', '.join(b['aliases'])}")
            out.append(f"- Look for: {b['look_for']}")
            markets = ", ".join(b["countries"]) or "global (none boosted)"
            if b.get("also"):
                markets += f"; also (half weight): {', '.join(b['also'])}"
            out.append(f"- Markets: {markets}")
            out.append(f"- Strength: {b.get('strength', '?')}" + (" (unverified: weight capped <=1.3x)" if b.get("unverified") else ""))
            if b.get("unverified_reason"):
                out.append(f"- Unverified note: {b['unverified_reason']}")
            if b.get("within"):
                out.append(f"- Regional note: {b['within']}")
            for m in b.get("models", []):
                mc = ", ".join(m.get("countries", [])) or "global"
                out.append(f"- Model `{m['name']}` ({m.get('strength', b['strength'])} -> {mc}): {m['look_for']}"
                           + (f" ({m['note']})" if m.get("note") else ""))
            if b.get("counterexamples"):
                out.append(f"- Counterexamples: {b['counterexamples']}")
            if b.get("sources"):
                out.append(f"- Sources: {', '.join(b['sources'])}")
            out.append("")
    return "\n".join(out)


def build_knowledge(out: Path) -> list[Path]:
    k = out / "knowledge"
    k.mkdir(parents=True)
    files = {
        "00-core.md": read(PLAT / "core" / "CORE.md"),
        "01-chat-mode.md": read(PLAT / "core" / "CHAT-MODE.md"),
        "02-observe-and-global-clues.md": observe_text(),
        "03-patterns.md": patterns_text(),
        "04-global-tables.md": global_tables_text(),
        "05-brands.md": brands_text(),
    }
    groups: dict[str, list[str]] = {}
    for rdir in sorted((SKILL / "regions").iterdir()):
        if not rdir.is_dir() or rdir.name.startswith("_") or not (rdir / "region.json").exists():
            continue
        groups.setdefault(continent_of(rdir.name), []).append(region_text(rdir))
    for cont, texts in groups.items():
        head = (f"# Region packs: {cont}\n\nOne section per country (# CC Name). Each has its discriminating tests, "
                "lookup tables (plates, area codes, postal codes) and clue entries.\n\n")
        files[f"regions-{cont}.md"] = head + "\n\n".join(texts)
    paths = []
    for name, text in files.items():
        p = k / name
        p.write_text(text, encoding="utf-8")
        paths.append(p)
    # one file per country too, for platforms where a whole continent is too much to attach (DeepSeek)
    per = out / "countries"
    per.mkdir()
    for rdir in sorted((SKILL / "regions").iterdir()):
        if rdir.is_dir() and not rdir.name.startswith("_") and (rdir / "region.json").exists():
            (per / f"region-{rdir.name}.md").write_text(region_text(rdir), encoding="utf-8")
    return paths


def frontmatter(name: str, description: str, body: str) -> str:
    return f"---\nname: {name}\ndescription: {json.dumps(description, ensure_ascii=False)}\n---\n\n{body.strip()}\n"


def mobile_files(out: Path, knowledge: list[Path]) -> None:
    body = read(PLAT / "gemini-web" / "MOBILE.md")
    description = "Geolocaliza fotos con pistas comprobables. Usa Orbis Terrae cuando pregunten dónde o cuándo se tomó una imagen."
    mobile = out / "gemini-mobile"
    mobile.mkdir()
    (mobile / "SKILL.md").write_text(frontmatter("orbis-terrae", description, body), encoding="utf-8")
    prompt = ("Crea y guarda una skill llamada orbis-terrae, con nombre visible Orbis Terrae, "
              "usando las instrucciones que siguen. Confirma que está guardada solo si la herramienta de creación "
              "lo confirma. Si no puedes crear Skills en esta cuenta, aplica el método en este chat y explica "
              "que no has instalado nada. Después pídeme una foto.\n\n" + body)
    (out / "instalar-en-gemini.txt").write_text(prompt, encoding="utf-8")
    platforms = load_json(PLAT / "mobile-platforms.json")
    brands_delta = (
        "## Novedad: pista «marcas y modelos» (calzado, ropa y uniformes)\n\n"
        "- **Regla fija de privacidad:** inspecciona únicamente prendas, calzado, uniformes y logotipos visibles. "
        "Nunca identifiques a personas, infieras rasgos personales ni uses la cara.\n"
        "- **Peso limitado y sin exclusión:** trata las marcas y uniformes como lista abierta y pista blanda "
        "(tope combinado ≤×3 por país; entradas `unverified` ≤×1,3). Nunca penalices ni excluyas países no listados, "
        "ni confirmes una ubicación solo con ropa o uniformes.\n"
        "- **Cautelas:** la ropa viaja (turistas, e-commerce, segunda mano, diáspora); comprueba el emblema o texto "
        "(no solo el color del uniforme) y revisa homónimos o salidas de mercado (Munich es español, Woolworths AU≠ZA, "
        "Migros CH≠TR, Penneys solo IE, Getir/Deliveroo/Glovo cambiaron mercados).\n"
        "- **Acotado con coordenadas:** si ya hay zona o coordenadas candidatas, busca tiendas, sucursales o sedes "
        "cercanas de esa marca en mapas/OpenStreetMap (Overpass); que no aparezca una tienda nunca descarta la zona.\n"
        "- **Catálogo de referencia:** si adjunto `05-brands.md`, consúltalo antes de responder de memoria "
        "(en entornos con código usa `scripts/brands.py` y `board.py brand`)."
    )
    install = out / "mobile-install"
    install.mkdir()
    updates = out / "mobile-update"
    updates.mkdir()
    for key, spec in platforms.items():
        spec["prompt"] = spec["lead"] + ("" if spec.get("repository") else "\n\n" + body)
        spec["saved_text"] = spec["lead"] if spec.get("repository") else body
        spec["update_text"] = spec["update_lead"] + ("" if spec.get("repository") else "\n\n" + brands_delta)
        (install / f"{key}.txt").write_text(spec["prompt"], encoding="utf-8")
        (updates / f"{key}.txt").write_text(spec["update_text"], encoding="utf-8")
    (out / "mobile-platforms.json").write_text(json.dumps(platforms, ensure_ascii=False), encoding="utf-8")
    complete = out / "gemini-single-file"
    complete.mkdir()
    intro = ("\n\n# Conocimiento integrado\n\nEsta edición completa incluye el método, los catálogos (patrones y marcas/modelos/uniformes) y las tablas "
             "de 34 países en este mismo archivo. La nota anterior sobre tablas ausentes se aplica solo al modo rápido. "
             "Los nombres de archivo citados a continuación identifican secciones integradas, no archivos externos "
             "que debas pedir al usuario. Lee las secciones pertinentes y conserva las fuentes y las advertencias.\n")
    sections = "\n".join(f"\n## Referencia integrada: {p.name}\n\n{read(p)}" for p in knowledge)
    (complete / "SKILL.md").write_text(frontmatter("orbis-terrae", description, body + intro + sections), encoding="utf-8")


def skill_zip(out: Path, adapter: Path, knowledge: list[Path], zip_name: str, *, flat: bool = False) -> Path:
    """Package the skill; flat archives put SKILL.md directly at the archive root."""
    tmp = out / ("_" + zip_name.replace(".zip", ""))
    folder = tmp / "orbis-terrae"
    folder.mkdir(parents=True)
    shutil.copy(adapter, folder / "SKILL.md")
    for p in knowledge:
        shutil.copy(p, folder / p.name)
    z = out / zip_name
    with zipfile.ZipFile(z, "w", zipfile.ZIP_DEFLATED) as zf:
        for f in sorted(folder.rglob("*")):
            zf.write(f, f.relative_to(folder if flat else tmp))
    shutil.rmtree(tmp)
    return z


def offline_zip(out: Path) -> Path:
    z = out / "orbis-terrae-offline.zip"
    skip = {"__pycache__", ".geo-cache", "tests"}
    with zipfile.ZipFile(z, "w", zipfile.ZIP_DEFLATED) as zf:
        for f in sorted(SKILL.rglob("*")):
            rel = f.relative_to(SKILL)
            if f.is_dir() or skip & set(rel.parts) or f.suffix == ".pyc":
                continue
            zf.write(f, Path("orbis-terrae") / rel)
        zf.write(PLAT / "core" / "SCRIPTS.md", "orbis-terrae/SCRIPTS-por-plataforma.md")
    return z


def check_len(path: Path, limit: int) -> None:
    n = len(read(path))
    if n > limit:
        sys.exit(f"{path.relative_to(ROOT)} has {n} characters; the platform field takes about {limit}. Shorten it.")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", default=str(ROOT / "dist" / "platform-packs"))
    args = ap.parse_args()
    out = Path(args.out)
    if out.exists():
        shutil.rmtree(out)
    out.mkdir(parents=True)

    knowledge = build_knowledge(out)
    mobile_files(out, knowledge)

    # Gemini web: skill folder zip
    skill_zip(out, PLAT / "gemini-web" / "SKILL.md", knowledge, "orbis-terrae-gemini-skill.zip", flat=True)

    # ChatGPT: project folder (instructions + knowledge) and skill zip
    check_len(PLAT / "chatgpt" / "INSTRUCCIONES.md", CHATGPT_INSTRUCTIONS_MAX)
    cp = out / "chatgpt-project"
    cp.mkdir()
    shutil.copy(PLAT / "chatgpt" / "INSTRUCCIONES.md", cp / "instrucciones-del-proyecto.txt")
    for p in knowledge:
        shutil.copy(p, cp / p.name)
    if len(knowledge) > 20:
        sys.exit(f"ChatGPT project would get {len(knowledge)} files; Plus allows 25 and 10 per upload. Merge some.")
    skill_zip(out, PLAT / "chatgpt" / "SKILL.md", knowledge, "orbis-terrae-chatgpt-skill.zip")

    # Code sandbox without internet
    offline_zip(out)

    # DeepSeek: prompt + knowledge
    check_len(PLAT / "deepseek" / "PROMPT.md", DEEPSEEK_PROMPT_MAX)
    ds = out / "deepseek"
    ds.mkdir()
    shutil.copy(PLAT / "deepseek" / "PROMPT.md", ds / "PROMPT.md")
    for p in knowledge:
        if not p.name.startswith("regions-"):
            shutil.copy(p, ds / p.name)
    shutil.copytree(out / "countries", ds / "paises")

    total = sum(f.stat().st_size for f in out.rglob("*") if f.is_file())
    print(f"Built {out.relative_to(ROOT) if out.is_relative_to(ROOT) else out} ({total / 1e6:.1f} MB):")
    for f in sorted(out.iterdir()):
        size = f.stat().st_size if f.is_file() else sum(x.stat().st_size for x in f.rglob('*') if x.is_file())
        print(f"  {f.name:<34} {size / 1e3:8.0f} kB")


if __name__ == "__main__":
    main()
