# Informe de herramientas de orbis-terrae (2026-12-15)

Cada herramienta se ejecutó de verdad en una carpeta temporal con las fotos de `casos/` (`tools/verify_tools.py`). Se da por buena solo si termina bien, imprime lo esperado y crea los archivos esperados.

**Resumen:** 3 herramientas probadas con datos reales ✅ · 0 que solo arrancan 🟡 · 0 que fallan ⛔ · 0 sin probar ⏭ (de 3 revisadas). Pruebas unitarias: 0/0 archivos en verde, 0 tests.

Leyenda: ✅ ejecutada con datos y verificada · 🟡 solo se comprobó que arranca (`--help`): necesita navegador, ~2 GB de modelos o escribe datos · ⛔ falló · ⏭ no se ejecutó.

## Herramientas revisadas

| # | Herramienta | Para qué sirve | Resultado | Seg. | Evidencia |
|---|---|---|---|---|---|
| 1 | `osm.py ocr` | build a local OCR query without contacting Overpass | ✅ OK | 0.3 | Created board.json |
| 2 | `exif.py --check` | list metadata checks, omissions and conflicts | ✅ OK | 0.1 | {"file": "photo.jpg", "checked": {}, "issues": [], "skipped": {"clocks": "No EXIF dates or offsets", "gps_offset": "Requires GPS, a timestam |
| 3 | `board.py provenance` | detect reused content across clues | ✅ OK | 0.4 | Created board.json |

## Pruebas unitarias del repositorio

| Archivo | Tests | Resultado | Seg. |
|---|---|---|---|

## Comandos probados

- **osm.py ocr**: `uv run board.py init --photo photo.jpg`; `uv run board.py add Test --level city --bbox 42,-8,42.01,-7.99`; `uv run osm.py ocr intake.json --candidate Test --dry-run --json --out query.json`
- **exif.py --check**: `uv run exif.py photo.jpg --check`
- **board.py provenance**: `uv run board.py init --photo photo.jpg`; `uv run board.py clue one --kind text --status read --file photo.jpg`; `uv run board.py clue two --kind text --status read --file photo.jpg`; `uv run board.py provenance --json`
