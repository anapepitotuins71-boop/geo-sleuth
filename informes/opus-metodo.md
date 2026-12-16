# Qué cambió en el método y por qué — informe de Opus

Fecha: 13-12-2026. Rama `docs/credito-oldcircle`, **sin commit**. Cada cambio nace de algo que pasó en los casos u1–u3 (`informes/opus-casos.md`); no hay reescrituras por gusto.

**Sobre quién escribió el código.** Tu CLAUDE.md pide delegar el código en Codex. Lo intenté (`/codex:rescue`) y falló al arrancar: *"The 'gpt-6.3-astra' model is not supported when using Codex with a ChatGPT account"* (tarea `task-mxlywi00-jw5wo2`). No toqué tu configuración de Codex; hice yo los cambios, pequeños y con tests. Para que Codex vuelva a funcionar hay que cambiar el modelo por defecto en su configuración o ejecutar `/codex:setup`.

## Resumen

| # | Cambio | Dónde | Evidencia que lo motivó | Test |
|---|---|---|---|---|
| 1 | Grupos de correlación: `clue --group` | `scripts/board.py` | u1: "clima seco" y "tradición ladrillo+tapial" salen de la misma causa (valle del Ebro) y el tablero las multiplicaba | `tests/test_board.py` `test_clues_of_one_group_count_once`, `test_ungrouped_clues_still_multiply` |
| 2 | Eslabón más débil: `clue --depends` | `scripts/board.py` (`evidence`, `apply`, `exclude`) | u1: el indicio "San Juan no tiene captura invernal" es *calculado*, pero solo significa algo junto a la *observación* "árbol sin hoja"; el tablero le dejó poner LR 0,25 (el tope de un observado es 1/5) y habría permitido `exclude` | `test_depends_caps_a_computed_clue_at_its_weakest_link` |
| 3 | Falsación antes de mirar | `scripts/board.py` (`falsify`, `check`) | El encargo lo exige y SKILL.md lo dice en prosa, pero nada lo comprobaba. En u1, al final, la hipótesis líder pasó a ser "otro pueblo del Ebro" y `check` ahora avisa de que no tiene condición de falsación | `test_falsification_written_after_support_is_flagged` |
| 4 | Prueba de recall antes de usar un "no encontrado" | `scripts/match.py recall`, aviso en `board.py check` | u1: el descarte previo de dos pueblos se apoyaba en un ranking que nadie había probado. Lo probé a mano: 3/3 panoramas conocidos a rango 1 (148–449 inliers, `casos/opus/u1/recall/`). Solo así el "no está" de tres pueblos pasa a ser evidencia | `tests/test_match.py` `RecallTests`; `test_negative_ranking_needs_a_recall_probe` |
| 5 | Régimen mediterráneo en `season.py` | `scripts/season.py --regime mediterranean` | u3: árboles jóvenes sin hoja + hierba seca con brotes verdes. La tabla templada puntuaba "hierba seca" como julio–agosto; en clima mediterráneo es otoño tardío–invierno. Con el régimen nuevo: diciembre +2,0, noviembre/enero +1,4 | `tests/test_season.py` `test_mediterranean_winter_is_green_and_its_summer_dry`, `test_regime_leaves_the_temperate_default_alone` |
| 6 | Capa de juicio corta y ejecutable con regla de parada y presupuesto por tipo de foto | nuevo `references/judgment.md`, puntero en `SKILL.md` | Los tres casos consumieron el presupuesto en búsquedas caras sin escribir antes qué hipótesis separaban | (documento) |
| 7 | Guía "la foto no está en ninguna base de datos" | nuevo `references/no-database.md`, puntero en `SKILL.md` | u1: el dueño dice "no está en Google Maps", pero la captura lleva marca de Google; el Catastro (plantas por parcela) dio una segunda pasada independiente de OSM | (documento) |
| 8 | El año de la marca de agua deja de tratarse como año de captura | `references/verify.md` | No pude confirmar qué año muestra la marca (el panel del navegador estaba oculto); la regla anterior lo daba por hecho | (documento) |
| 9 | Fuga del benchmark | `tools/make_blind_benchmark.py` | Los renders temporales iban a `casos/benchmark/.work/` con el nombre del lugar en el archivo; ahora van junto a la clave y se borran. Aviso en el docstring de que `POOL` lista los lugares posibles | `tools/test_benchmark.py` pasa (necesita `--with pillow --with numpy`; ya fallaba sin ellas) |

Tests: `cd skills/orbis-terrae && for t in tests/test_*.py; do uv run $t; done` → ver "Tests" al final.

## Detalle de cada regla en código

### 1. `--group`
`_scores` agrupa por (candidato, grupo) y deja solo la evidencia de mayor |log LR|. Los indicios sin grupo se comportan como antes, así que los tableros viejos no cambian. `check` imprime `NOTE counted once (same cause): group climate on …`.

### 2. `--depends`
`_weakest()` recorre las dependencias (con protección de ciclos) y toma el estado más débil; `evidence` y `apply` usan ese tope y lo dicen ("K36 depends on observed K24: clamped to 1/5–5"); `exclude` rechaza un indicio calculado que se apoya en uno observado o inferido.

### 3. Falsación con marca de tiempo
Cada condición nueva guarda `after_evidence` (la evidencia de apoyo más reciente que ya tenía el candidato). `check` avisa para los dos primeros candidatos si no tienen condición o si la primera se escribió cuando ya "parecían" correctos. Los tableros viejos con condiciones en texto plano se siguen leyendo.

### 4. `match.py recall`
Toma n panoramas del mismo índice, los renderiza con otro rumbo (+45°) y campo de visión ancho (105°, 1024×470, como una captura de pantalla), ejecuta exactamente el mismo `rank` y anota en qué puesto sale el panorama verdadero. `check` avisa si hay evidencia en contra que viene de un ranking (`cmd` con `match.py` o archivo `*rank*`) y no hay ningún indicio `--kind recall`.
Lo que no prueba: el recall entre capturas de distinta estación (el caso real puede ser una captura histórica). Lo dejé escrito en `no-database.md`.

### 5. `--regime mediterranean`
Solo cambia las señales de hierba y cultivos (`dry-grass`, `green-grass`, `green-shoots-in-dry-grass`, `green-crops`); los árboles siguen la tabla templada. El valor por defecto no cambia nada (test que lo comprueba para todas las señales y meses).

## Lo que **no** hice y por qué
- **Regla "≥5 hipótesis con una de 'no es lo que parece'" en código**: la dejé en `judgment.md`. Comprobarla en `check` exige marcar qué candidato es el contrario, y no lo he necesitado en ningún caso para que el resultado cambie.
- **Reconstruir los paquetes de plataforma** (`python3 tools/build_platform_packs.py`): `platforms/` ya tiene cambios sin commit de otra persona; regenerarlos ahora mezclaría su trabajo con el mío. Queda pendiente para cuando se junten.
- **Un falso positivo de `intake.py`**: en dos fotos del benchmark sin texto, el OCR leyó basura y el informe infirió "precio en libras (£) → Reino Unido". Es un indicio inferido y no movió nada, pero ensucia el tablero; lo anoto como tarea para quien audita el código.

## Medida del efecto: benchmark antes y después

Protocolo (declarado antes de puntuar): una sola pasada de resolución por foto (no dos), y dos etiquetas de confianza sobre las mismas respuestas: **antes** = tabla de niveles de v2.2; **después** = con las reglas nuevas (grupos de correlación, eslabón más débil, recall, falsación previa). Lo que mis cambios tocan es la confianza; la ubicación no cambia entre versiones. Respuestas: `casos/benchmark_answers_before.json`, `casos/benchmark_answers_after.json`; trabajo en `casos/benchmark/work/`. Clave leída solo con `--grade`.

| Foto | Tipo (de la clave) | Cómo la resolví | Error | Antes | Después |
|---|---|---|---|---|---|
| t01 | casco cerrado | OCR "PIATTI TIPICI / PIZZERIA" → Italia; ranking en rejilla en dos pueblos de colina, mejor 8 inliers + misma plaza a ojo | 10 m, acierto | media | media |
| t02 | casco cerrado | lo leí como bosque de montaña (pinos y abedules) y respondí por vegetación | 124 km, fallo | baja | baja |
| t03 | montaña | vegetación (robles en otoño, roca) | 236 km, fallo | baja | baja |
| t04 | montaña | vegetación (bosque húmedo, helechos) | 83 km, fallo | baja | baja |
| t05 | ciudad | rótulo en español + casco del norte; la ciudad viene en parte de conocer `POOL` | 165 m, acierto | media | **baja** |
| t06 | ciudad | torre del palacio en el fondo → rejilla de panoramas a su alrededor, 765 inliers, rasgos invariantes comprobados | 0 m, acierto | alta | alta |

Calibración (`--grade`): antes, alta 1/1 · media 2/2 · baja 0/3; después, alta 1/1 · media 1/1 · baja 1/4. **"Alta" equivocadas: 0 en las dos versiones.**

Lectura honesta:
- Mis cambios **no mejoraron la precisión** (no podían: no tocan la ubicación) y **bajaron a "baja" un acierto** (t05): la regla de grupos trata "arquitectura del norte" y "mobiliario urbano" como una sola causa, y aquí la combinación sí acertó. Es un coste de infraconfianza, no un error peligroso.
- Lo que sí evitan es el fallo caro: un "no encontrado" sin recall y un indicio calculado que se apoya en una observación ya no pueden excluir. En este benchmark no se dio ese caso, así que el efecto no se ve en el número.
- Seis fotos y respuestas contaminadas por conocer `POOL`: no permiten medir nada fino. Para medir en serio hace falta un benchmark cuya lista de lugares no esté en el repositorio y con 20–30 fotos.
- t02 enseña un fallo de observación mío: un "casco cerrado" con solo árboles en el encuadre. Con la regla de parada de `judgment.md` lo correcto era no responder (rango país) en vez de dar una región por la vegetación.

### Advertencia sobre el benchmark
El benchmark **no es ciego** para quien lea el repositorio: la lista `POOL` de `tools/make_blind_benchmark.py` contiene los 35 lugares de los que salen las fotos, y la leí al principio (antes de saber que estaba ahí). Además, los renders temporales en `casos/benchmark/.work/` llevaban el nombre del lugar en el archivo (no abrí esa carpeta). Mis respuestas, por tanto, están contaminadas: la puntuación absoluta sobreestima lo que el método consigue a ciegas. La comparación antes/después sigue teniendo sentido porque las dos versiones parten del mismo conocimiento, y lo que cambian mis reglas es sobre todo la **confianza declarada**, no la ubicación.

## Tests
`cd skills/orbis-terrae && for t in tests/test_*.py; do uv run $t; done`: los 21 archivos terminan con código 0 (`test_board.py` 45 tests, 5 nuevos; `test_season.py` 18, 2 nuevos; `test_match.py` 13, 2 nuevos). `tools/test_benchmark.py` pasa con `uv run --with pillow --with numpy` (sin esas dependencias ya fallaba antes de mi cambio). Ningún test existente se tocó ni se debilitó.

## Archivos cambiados (sin commit)
- `skills/orbis-terrae/scripts/board.py`, `scripts/match.py`, `scripts/season.py`
- `skills/orbis-terrae/tests/test_board.py`, `tests/test_match.py`, `tests/test_season.py`
- `skills/orbis-terrae/SKILL.md` (dos punteros), `references/verify.md` (marca de agua), nuevos `references/judgment.md`, `references/no-database.md`
- `skills/orbis-terrae/CHANGELOG.md` (v2.3 borrador), `tools/make_blind_benchmark.py`
- Borradores de Obsidian: `/home/pepito/obsidian-geo-sleuth/16 Borradores/` (2 notas nuevas)
