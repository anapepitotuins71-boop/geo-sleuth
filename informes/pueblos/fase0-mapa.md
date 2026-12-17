# Fase 0 · mapa del flujo para escenas rurales sin texto (17-12-2026)

Leído: SKILL.md, references/judgment.md, no-database.md, branches.md, streets.md, aerial.md, corridors.md, verify.md; docstrings y subcomandos de prior.py, regions.py, signpost.py, gazetteer.py, osm.py, terrain.py, plan_search.py, match.py, gsv.py, sat_scan.py, season.py, sun.py, board.py (y patterns.py, measure.py, make_blind_benchmark.py completos).

1. measure.py survey: altura de cámara, horizonte y distancias; en un camino abierto da números, pero ninguno dice dónde está el sitio.
2. patterns.py / board.py pattern: catálogo de diseños sin texto (bolardos, postes, líneas, matrículas); evidencia de país con tope 5, nunca excluye. Hueco: pocas entradas de vegetación, cultivos, cercas y materiales rurales.
3. prior.py: el único que combina pistas débiles en un mapa (celdas de 0,25°) con agrupación por correlación y suelos eps; da HPD 50/80/95, modos, países y la "siguiente pista". Hueco: no da punto + radios ni nivel de confianza; base por área de tierra (Rusia, Canadá y Brasil pesan mucho) salvo `--source streetview`.
4. regions.py: fichas por país (tablas, pistas, servicios). Para lo rural solo sirve cuando el país ya está decidido.
5. clues.py lookup: lado de conducción y tablas; sin texto aporta solo el lado.
6. board.py: tablero de candidatos; sin texto leído `check` bloquea coordenadas y `report` da "sin ubicar" + search_bbox. Ahí se rinde: no propone pueblos ni radio.
7. gazetteer.py children/urban: divisiones administrativas y casco urbano de una unidad ya elegida; no lista aldeas dentro de un área probable.
8. signpost.py: cartel destino+km → aldeas candidatas. Es el único que enumera aldeas, y solo con un cartel legible.
9. osm.py find/near/intersect/along: combinaciones de infraestructura (poste + camino, cruce); útil si se ve algo raro; sin eso no acota.
10. terrain.py view/profile/scan/fit: skyline DEM desde una posición o a lo largo de una línea; necesita candidatos o corredor; el horizonte de un llano no discrimina.
11. season.py / sun.py: estación por fenología y latitud por el sol; sin hora ni rumbo verdadero, el sol da poco (solo hemisferio a veces).
12. plan_search.py: ordena celdas del prior por probabilidad/coste y escanea satélite con CLIP (sat_scan.py); busca objetos, no pueblos; caro (~2 GB modelo).
13. sat_scan.py: CLIP sobre teselas (pistas, silos, invernaderos); para "casas bajas y un camino" no hay preset que separe pueblos.
14. gsv.py cover + match.py rank/rings/recall --shift-m: verificación a nivel calle dentro de UN pueblo; necesita que alguien elija el pueblo antes.
15. make_blind_benchmark.py: no tenía clase rural (narrow/city/mountain) ni medía aciertos por distancia o calibración de radios (añadido en c4b4e7b).

Dónde se rinde hoy sin texto: entre prior.py (región/país) y gsv.py cover (pueblo) no hay ningún paso que enumere y ordene los pueblos del área probable, y la salida final es "sin ubicar" + caja sin radio calibrado ni lista de lo que falta para bajar de nivel.
