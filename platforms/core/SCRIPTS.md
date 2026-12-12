# Qué scripts funcionan en cada plataforma

Probado el 2026-12-12 con `python3` sin `uv` instalado y con la red cortada (simulando el entorno de código de ChatGPT): `board.py` (init, clue, apply, pattern, brand, rank, next, check, report), `clues.py lookup`, `patterns.py`, `brands.py` (salvo `nearby`/Overpass), `regions.py show`, `exif.py`, `sun.py`, `geo.py` y `pose.py` arrancan y funcionan. `board.py children` y `brands.py nearby` fallan sin red (consultan OSM).

| Script | Necesita | ChatGPT (código, sin red) | Codex web | Antigravity web | Gemini web / DeepSeek |
|---|---|---|---|---|---|
| `board.py` (salvo `children`, `urban`) | Python | sí | sí | sí | no: tabla a mano (CHAT-MODE §1) |
| `clues.py`, `regions.py`, `patterns.py`, `brands.py` (salvo `nearby`/Overpass) | Python | sí | sí | sí | no: archivos de conocimiento |
| `sun.py`, `geo.py`, `pose.py` | Python + numpy/pillow | sí | sí | sí | no: razonamiento aproximado |
| `exif.py`, `imgprep.py`, `evidence.py`* | pillow (pillow-heif para HEIC) | sí (JPG/PNG; HEIC puede fallar) | sí | sí | no: pide al usuario los metadatos |
| `ocr.py` | rapidocr / Tesseract | probablemente no (falta el paquete) | sí, con internet en la instalación | sí | no: el modelo lee el texto |
| `intake.py` | todo lo anterior + red | parcial (`--no-rev`) | sí si la red está abierta | sí | no |
| `revimg.py` (Yandex, Baidu, Bing) | navegador Playwright + red | no | solo con red abierta y Chromium instalado | probable (tiene navegador propio) | no: búsqueda propia de la plataforma |
| `osm.py`, `poi.py`, `gazetteer.py`, `board.py children/urban` | red (Overpass usa POST) | no | sí con red abierta y método POST permitido | sí | no |
| `tiles.py`, `gsv.py`, `baidu_pano.py`, `terrain.py` | red (teselas, elevación) | no | sí con red abierta | sí | no |
| `sat_scan.py`, `match.py` | torch + modelos de huggingface.co (~2 GB) | no | lento; solo si la instalación los precarga | posible, lento | no |

\* `evidence.py` necesita teselas de satélite (red) para el mapa; sin red solo sirve para los paneles de comparación.

## Modo sin código (respaldo)

Cuando no se puede ejecutar nada, el método sigue igual con `CHAT-MODE.md` y los archivos de conocimiento que genera `tools/build_platform_packs.py`:

| Archivo | Sustituye a |
|---|---|
| `00-core.md` | SKILL.md |
| `01-chat-mode.md` | board.py (tabla de candidatos a mano) |
| `02-observe-and-global-clues.md` | references/observe.md + clues/global.md + verify.md |
| `03-patterns.md` | patterns.py + data/patterns.json |
| `04-global-tables.md` | clues.py con calling codes, driving side, territories |
| `05-brands.md` | brands.py + data/brands.json (marcas, modelos y uniformes; solo prendas y logotipos, tope ≤×3, sin exclusión) |
| `regions-<continente>.md` | regions.py show + clues.py lookup de cada país |

Lo que se pierde sin código: OCR fino de texto pequeño, búsqueda inversa con Yandex/Baidu, escaneo de satélite, ranking de street view, horizonte con relieve y cálculo exacto del sol. El informe debe decir qué faltó.
