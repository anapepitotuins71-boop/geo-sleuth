# Precisión medida de orbis-terrae · sesión Opus 5.5 (14-12-2026)

Rama `docs/credito-oldcircle`, **sin commit**. Bitácora con las marcas de reloj: `informes/opus5-progreso.md` (INICIO 17:32:20Z). Puntuaciones: `informes/opus5/grade-tanda1.txt`, `grade-tanda2.txt`, `grade-tanda3.txt`. Respuestas congeladas antes de puntuar: `casos/opus5/answers_registradas.json`, `answers2_registradas.json`, `answers3_registradas.json`. Tableros: `casos/opus5/bench*/tNN/board.json` y `result.json`.

## Resumen

**Novedad al cierre (minuto ~218): u1 localizado.** Es La Almunia de Doña Godina (panorama `Bl-Z-YDFWxvQF8F9WRqHuQ`, captura 2024-03, 41.47595, -1.36941): rango 1 con 259 inliers, ≥3 rasgos fijos, el mismo coche aparcado y el portal "25". **Corrección posterior (15-12, revisando con opus6):** no es una captura histórica, es la **actual** (está en la capa de cobertura, posición 995 de 2357). Mi primera caja de `cover` terminaba ~50 m antes; lo que lo encontró fue cubrir el término completo, no `--history`. Fallo de generación (caja corta). Además, u1 ya estaba resuelto en el proyecto (`casos/entrada/mejora-u1/`, 13-12), que no leí: no es un hallazgo nuevo, es una confirmación independiente. Detalle: `casos/opus5/recall_cover_u1/u1_RESULTADO.md`.

1. A ciegas, sobre 24 fotos de Street View elegidas al azar en 12 regiones del mundo (tres tandas: 12 + 6 + 6), el sistema **da un punto solo cuando lo puede respaldar**. Lo dio una vez (alta) y acertó a 0 m. **"Alta" equivocadas: 0.**
2. En las otras 23, `board.py check` bloqueó las coordenadas y la respuesta fue un rango. Los de confianza media acertaron 17/18 y los de baja 4/5.
3. Nivel calle: 1/24 (la única foto con texto que permitía buscar por dirección). Nivel ciudad: otras 2 fotos con texto (Limoges, Zadar) se quedaron a 303 y 517 m del punto de ciudad que habría dado, pero `check` lo bloqueó y salieron como rango.
4. Los dos fallos (t02, bench2 t06) son el mismo error: un patrón de vegetación o de cultivo leído como un solo país, sin poner en el tablero la región climática parecida de otro continente. Uno de ellos iba con confianza media.
5. Con 24 fotos nada de esto es estadísticamente fuerte: 0 altas equivocadas de 1 alta no dice casi nada. Conozco además las 12 regiones del generador (las escribí yo), lo que favorece mis rangos.

## Tabla por foto

Error real = distancia entre el punto que habría dado (el bloqueado cuando `check` bloqueó) y el sitio. "Debió dar" es mi juicio después de ver la clave.

| id | tipo | pistas decisivas | respuesta | error real | confianza dada | debió dar | modo de fallo |
|---|---|---|---|---|---|---|---|
| 1·t01 | estrecha (en realidad árbol en solar) | campanillas *Ipomoea* sobre mezquite, hierba seca | rango México [18,-104.5,22,-97] (punto bloqueado 20.3,-101.5 ±300 km) | 22 km | baja | media | — (acierto de región) |
| 1·t02 | montaña | macrotúneles de malla, sierras áridas | rango México | 10 862 km (Murcia) | baja | baja, con España en el rango | calibración del rango (solo la hipótesis líder) + observación sobrevalorada |
| 1·t03 | ciudad | rejas con pilares de ladrillo, bordillo amarillo, palmeras | rango Chile central | 131 km | baja (check: ni el país tenía evidencia leída) | baja | — |
| 1·t04 | estrecha (campo) | casas prefabricadas japonesas, sugi | rango Japón | 80 km | media | media | — |
| 1·t05 | ciudad | "0161" (Savills), Bella Italia → 92-96 Deansgate → `cover` 139 panoramas → 365 inliers, 5 rasgos fijos | **53.48214, -2.24753 ±15 m**, rumbo ~65° | **0 m** | **alta** | alta | — |
| 1·t06 | estrecha (casa) | casa de pueblo polaca, "53A", llano con pinos | rango Polonia | 224 km | media | media | — |
| 1·t07 | ciudad | remolque "GERY & CO / geryandco.fr" = contratista de Limoges | rango Haute-Vienne (punto bloqueado Limoges ±4 km) | 0,3 km | media | media (punto de ciudad) | comparación: `cover` de Limoges sí contenía el sitio, pero el ranking no lo subió (fuera del top 80 de 32 568) |
| 1·t08 | montaña | olivar + pino carrasco junto al mar | rango Mediterráneo | 176 km (Zante) | media | media | — |
| 1·t09 | estrecha (fachada) | bloque *danchi* con gresite azul | rango Japón | 175 km | media | media | — |
| 1·t10 | ciudad | Nissan D21, valla de tablas, palmeras con árboles desnudos | rango Chile central (punto bloqueado Santiago ±250 km) | 319 km | media | media; radio del punto demasiado corto | calibración del radio (si no hubiera bloqueo) |
| 1·t11 | montaña | almendros + pino carrasco + palmito | rango levante español | 144 km | media | media | — |
| 1·t12 | montaña | selva baja caducifolia en seca | rango México (punto bloqueado Jalisco ±300 km) | 431 km | baja | baja | calibración del radio (si no hubiera bloqueo) |
| 2·t01 | estrecha | muro con albardilla de teja, talud de bloques en rombo | rango Japón | 247 km | media | media | — |
| 2·t02 | estrecha | casa móvil, bosque caducifolio | rango EE. UU. | 588 km | media | media | — |
| 2·t03 | ciudad | "Sibella Shisha", "LUXX"; Luxx de Birmingham comprobado: no | rango Reino Unido + Irlanda | 234 km (Doncaster) | media | media | generación de candidatos (el Luxx buscado no era el de la foto) |
| 2·t04 | ciudad | "ZADAR·ZAUVIK", mural de Tornado; `cover` del Bulevar: sin coincidencia | rango Zadar (punto bloqueado ±4 km) | 0,5 km | media | media (punto de ciudad) | generación de candidatos: la caja del Bulevar quedó ~800 m al este del mural |
| 2·t05 | montaña | pino carrasco + encina, chevrones blanco sobre negro | rango Mediterráneo occidental | 118 km | media | media | — |
| 2·t06 | montaña | eucalipto, marquesina y poste de madera | rango SO ibérico | 9 874 km (Chile central) | **media** | baja, con Chile en el tablero | generación de hipótesis: la región parecida nunca fue candidata |
| 3·t01 | estrecha | villas blancas, señal europea de prohibido aparcar | rango Mediterráneo europeo | 27 km (Cerdeña) | media | media | — |
| 3·t02 | montaña | cipreses, muro de piedra, colinas verdes | rango Mediterráneo europeo | 130 km (Grecia) | media | media | — |
| 3·t03 | ciudad | marcas viales de EE. UU., campo deportivo, pinos sobre suelo rojo | rango EE. UU. | 216 km (Page, AZ) | media | media | — |
| 3·t04 | estrecha | piedra con persianas verdes, calle-escalera | rango levante + Baleares (punto bloqueado Mallorca ±60 km) | 17 km (Mallorca) | media | media | — |
| 3·t05 | montaña | talud de roca, matorral mediterráneo | rango con los parecidos de otros continentes | 972 km (Grecia) | baja | baja | — |
| 3·t06 | ciudad | semáforos de báculo de EE. UU., nieve, álamos desnudos | rango EE. UU. | 484 km (Flagstaff) | media | media | — |

Por qué casi todo son rangos: con solo observaciones (vegetación, arquitectura, mobiliario), `check` no deja dar coordenadas (`no road or point match`, `need two distinct verified clues with files`). En t03 de la tanda 1 ni siquiera dejó afirmar el país (FAIL: sin evidencia leída ni calculada). Es el comportamiento que el método pide. En esas fotos el informe es "sin ubicar" con caja de búsqueda.

## Calibración

| | tanda 1 (12) | tanda 2 (6, método corregido) | tanda 3 (6, reserva, corregido) | total |
|---|---|---|---|---|
| Punto, alta | 1/1 | — | — | 1/1 |
| Punto, media | — | — | — | — |
| Punto, baja | — | — | — | — |
| Rango, media | 7/7 | 5/6 | 5/5 | 17/18 |
| Rango, baja | 3/4 | — | 1/1 | 4/5 |
| **"Alta" equivocadas** | **0** | **0** | **0** | **0** |
| Puntos bloqueados que habrían acertado (≤ radio) | 8/11 | 5/6 | 6/6 | 19/23 |

- Las tandas 2 y 3 se resolvieron con las reglas nuevas (rivales con caja, rango que cubre toda alternativa con ≥15 %; en la 3 también los parecidos climáticos en el tablero): 11/12 frente a 10/11 de la tanda 1. El fallo de la tanda 2 (t06) es justo el caso que motivó la regla de los parecidos, que solo se aplicó en la 3. Con 6–12 fotos por bando la diferencia no significa nada.
- Recall de la vía `cover` (candidatos sin OSM): La Almunia (u1), 755 panoramas → `match.py recall` 5/5 a rango 1. t05: encontrado a rango 1 entre 139 panoramas. Limoges (t07): el índice de 8142 panoramas (32 568 vistas) contenía uno a 15 m del sitio, pero **no entró entre los 80 mejores**. En un diagnóstico con solo las 528 vistas a ≤300 m del sitio (hecho con la clave, para medir), la vista a 23 m con el rumbo de la foto quedó 23.ª con 0 inliers: **el cuello de botella a escala de ciudad es la comparación, no la generación de candidatos**. La sonda de recall normal no lo ve porque re-renderiza un panorama del propio índice; de ahí `match.py recall --shift-m` (abajo). Medido en el índice de La Almunia: sonda normal 5/5, **sonda desplazada 20 m 3/5** (rangos 1, 2, 1, 14, 44; `casos/opus5/recall_cover_u1/recall_shift20.json`). Zadar (bench2 t04): la caja elegida no contenía el sitio, así que es un fallo de generación, no de ranking.

## Cambios en el método

| archivo | qué cambió | fallo que lo justifica | test |
|---|---|---|---|
| `tools/make_blind_benchmark.py` | sin lista de lugares: nodos `place` de OSM y relieve del DEM al azar en regiones de varios grados; comprobación de clase (cielo por columnas, la vegetación no es pared); duplicados (panorama y dHash); distancia mínima; control de fugas (archivos sobrantes, metadatos, cadenas ≥6 en los bytes); clave dentro del repo → error | el benchmark anterior no era ciego (`POOL`) | `tools/test_benchmark.py` (17 tests; contra el generador viejo, 1 FAIL + 10 ERROR) |
| ídem | render final a 1024×768 si falla a 1600×1200 | 0 fotos en 3 arranques: todos los aciertos se descartaban en silencio (el viejo tenía el mismo defecto) | `test_a_panorama_that_only_renders_small_is_kept` |
| ídem | Overpass: primero el servidor que respondió la última vez, una consulta por región y tipo | 1 tirada/min por un servidor que daba 504 a los 58 s | `test_the_endpoint_that_answered_is_tried_first_next_time` |
| ídem | calles estrechas: prueba hasta 6 panoramas a ≤250 m del centro del pueblo | 0 de ~130 panoramas aceptados con uno por pueblo | `test_a_narrow_draw_tries_the_panoramas_around_the_centre` |
| ídem | `--grade` puntúa rangos (sitio dentro de `search_bbox`) y puntos bloqueados por separado | 17/18 respuestas eran rangos y se contaban como "unlocated" | `test_range_and_blocked_answers_are_graded_apart` |
| `scripts/gsv.py cover` | todos los panoramas de una caja desde la capa de cobertura, sin OSM, como índice para `match.py` | u1/u2: ningún comando enumeraba los panoramas de un pueblo (rastreo a mano); t05: OSM solo tenía 1 de 3 Bella Italia | `tests/test_gsv_sheet.py` `Cover` (3 tests) |
| `scripts/gsv.py cover --history` | añade las capturas históricas de cada panorama con su fecha | hipótesis de u1 (foto de invierno) que resultó falsa: el panorama era actual. La herramienta sirve para fotos más antiguas que la captura actual, pero ningún caso medido la justifica todavía | `tests/test_gsv_sheet.py` `CoverHistory` (falla antes) |
| `scripts/match.py recall --shift-m D` | la consulta se renderiza desde otro panorama a ~D m y el acierto se mide cerca de esa cámara | t07: recall normal 5/5 en índices de pueblo, pero el sitio real quedó 23.º de 528 con 0 inliers | `tests/test_match.py` `ShiftedRecallTests` (2; fallan antes) |
| `scripts/board.py report --merge` | si las coordenadas están bloqueadas, avisa (`range_gaps`) de cada alternativa con ≥15 % que el `search_bbox` no cubre o que no tiene caja | t02: el rango cubría solo la hipótesis líder | `tests/test_board.py` `RangeCoverageTests` (2; fallan antes) |
| `references/judgment.md` | sección "Ranges and radii": cubrir alternativas, radio de zona con solo observaciones, un patrón no es un país, parecidos climáticos en el tablero antes de buscar, cadenas por listados + geocodificación + `cover`, búsqueda inversa en capturas de mapas = una pasada; `cover` en el paso 5 | t02, t10, t12, bench2 t06, t05, t07 | (documento) |
| `references/no-database.md`, `branches.md` | `cover` como vía para "un pueblo entero" con sonda de recall; u1: 0 inliers contra las capturas actuales, encontrado con `--history` | u1 | (documento) |
| `CHANGELOG.md` | una línea por cambio (v2.3) | — | — |

Ningún test se debilitó. En el de fugas cambié el id de prueba "PANOX" por un id realista de 22 caracteres, porque ahora solo se buscan cadenas de ≥6 (ids cortos como "101" aparecen en cualquier JPEG). Batería completa al cierre: `informes/opus5/tests-despues.log`, 25/25 archivos con código 0 y 615 tests (508 antes en 21 archivos; parte de la diferencia son tests de otras sesiones).

### Lo que no cambié y por qué
- **El bloqueo de puntos de ciudad** (`no road or point match`): dos puntos de ciudad bloqueados habrían acertado (t07, bench2 t04), y es la infraconfianza que pedía vigilar el encargo. No lo toco: el rango que lo sustituye lleva la misma información (la ciudad) con la misma confianza, y 2 casos no justifican abrir coordenadas que otros solucionadores usarían como punto.
- **Propuestas para otras sesiones (no editadas):**
  - Astra (`scripts/poi.py`): `poi.py "Bella Italia" --city Manchester --region gb` devolvió como único candidato un Wingstop de West Didsbury, porque el nombre buscado no se exige en el resultado.
  - Antigravity (`data/patterns.json`): no hay categoría de vegetación ni de cultivo. Propongo entradas con contraejemplos: eucalipto con poste de madera (ES, PT, CL, UY, AU, ZA) y macrotúneles (MX, ES, MA). Los dos fallos de la medida vienen de ahí.

## El benchmark nuevo

- **Cómo es ciego:** el código no tiene lugares, solo 12 regiones de 3–20° de lado (test: ninguna coordenada con decimales en el código y todas las regiones ≥3°). Los lugares salen en el momento de OSM y del DEM con la semilla, y la semilla, las regiones y los lugares elegidos solo se escriben en la clave, que se niega a guardarse dentro del repo. Los renders de trabajo van junto a la clave y se borran. Los nombres de salida son `tNN.jpg` barajados, sin metadatos.
- **Qué comprueba:** clase por imagen, duplicados, separación mínima (2 km) y fugas en la carpeta de salida (archivos de más, EXIF, ids en los bytes). Termina con código ≠0 si la muestra queda incompleta o hay fuga.
- **Después de esta sesión (opus6, 14-12 noche):** el generador pasó a muestrear **el mundo entero por defecto** (sin lista de regiones en el código; `--regions` solo desde un archivo fuera del repo) y añadió comprobaciones físicas de clase (horizonte del DEM en el rumbo para montaña, paredes de OSM a ambos lados para calle estrecha). Eso resuelve las fugas 1 y 3 de abajo para tandas nuevas; mis tres tandas se generaron con la versión anterior.
- **Fugas que quedan (en la versión con la que medí):**
  1. Las 12 regiones están en el código: quien lo lea sabe que la foto cae en una de ellas. A mí me pasó y lo declaro: favorece mis rangos (p. ej. Chile frente a Argentina).
  2. El tipo de foto (estrecha, ciudad, montaña) y la fuente (Street View) se adivinan por la propia imagen.
  3. La comprobación de clase es gruesa: unas 8 de 24 fotos no son de la clase pedida ("estrechas" que son solares o fachadas, "montañas" que son huertos). Separa bien los fallos obvios, no la clase.
  4. Los renders de Street View no están indexados por la búsqueda inversa (0/24 útiles). El benchmark no mide esa vía, que en fotos reales sí rinde.

## Reserva

- **u1 con la vía `cover`** (Antigravity no dejó resultado de u1/u2). Todos los panoramas actuales de las tres "Almunia", calles de OSM o no:

  | pueblo | panoramas | recall (`match.py recall`, mismo índice) | u1: mejor resultado |
  |---|---|---|---|
  | La Almunia de Doña Godina | 755 | 5/5 a rango 1 | 0 inliers en el top 30 |
  | Almunia de San Juan + Almuniente | 467 + 327 | 5/5 a rango 1 | 8 inliers |

  Con la sonda normal, u1 no estaría en ninguna captura **actual** de esos pueblos; con la desplazada (3/5), ese "no" era evidencia moderada, no exclusión.
  Dato de paso: u1 lleva la marca "© 2026 Google" y la captura es de 2024-03, así que **el año de la marca no es el año de captura** (confirma la regla de `verify.md`, que la sesión anterior dejó sin verificar).
  **Y era falso:** con `cover --history` sobre la caja completa de La Almunia (2357 actuales + 6685 históricas → 9592 vistas invernales), u1 sale a rango 1 con 259 inliers en un panorama de 2024-03, ~50 m al este de mi primera caja (ver Resumen). Ese panorama es actual: el fallo fue la caja, no las capturas históricas. La placa "25" sobre la puerta aparece también en el render con zoom de esa captura. Confianza: calle alta, edificio alta, ±30 m.
- **u3, tipo de apoyo**: es de celosía, de un circuito, con crucetas arriba. A ~30 px de ancho no se distingue la serie, así que sin tipo no hay corredor que filtrar. No hecho.
- **Revisión de Astra**: no aplica, no ha terminado (no existe `astra-informe.md`).
- **Más fotos**: tanda 3 (6), sumada a la calibración.

## No verificado

- Que 0 altas equivocadas se mantenga: solo hubo 1 alta. Con este tamaño no se puede acotar la tasa de altas equivocadas.
- La mejora causal de las reglas nuevas: 11/12 después frente a 10/11 antes, con muestras que no separan nada.
- `cover --history` en vivo: ningún caso encontrado gracias a las capturas históricas (u1 era actual). Sin sonda de recall propia sobre capturas históricas.
- u1: el tablero de la sesión anterior (`casos/opus/u1/`) no se tocó. El hallazgo tiene tablero propio, `casos/opus5/u1_board/` (`check`: pass; `report`: 41.47595, -1.36941 ±30 m, alta, sin bloqueos).
- Google Lens: no se usó (navegador no abierto en esta sesión). En renders de Street View probablemente tampoco aportaría.
- u2: solo capturas históricas de primavera de 2021 en adelante junto a los 900 semáforos de la búsqueda anterior (sin coincidencia). La sonda de recall de ese índice se cortó con la sesión, así que ese "no" no tiene peso medido. El resto de capturas y la generación sin OSM quedan pendientes. u3: solo el tipo de apoyo (no concluyente).

## Cola pendiente, por valor

1. Patrones de vegetación y cultivo con contraejemplos (Antigravity). Cubren los dos fallos medidos.
2. Que `poi.py` exija el nombre buscado en el resultado (Astra).
3. ~~u1~~ localizado (por la caja completa, no por las históricas). **u2 con la misma lección, en este orden** (u2 es de primavera; su búsqueda anterior solo usó la captura actual de los panoramas cercanos a 900 semáforos de OSM):
   a. Capturas históricas de lo ya buscado: **índice ya construido** en `casos/opus5/u2_hist/u2_spring_hist.index.json` (861 panoramas actuales → 5046 capturas históricas de marzo a junio, 20 184 vistas; script `build_hist.py`). Hecho el subconjunto 2021+ de marzo a mayo (2064 vistas, `u2_spring_recent.index.json`): **máximo 6 inliers, sin coincidencia** (`u2_recent_rank.*`; recall desplazado en `recall_shift20.json`). Falta el índice completo: `match.py rank --query u2.jpg --items u2_spring_hist.index.json --all` (~50 min de CPU).
   b. Si no sale, quitar la dependencia de OSM: `gsv.py cover --history --bbox <entrada de cada municipio de Girona y norte de Barcelona>` (sin condición de parque), filtrado a primavera.
   Y mejorar la comparación a escala de ciudad: vistas cada 30–45° en vez de 90°, `--query-box` sobre estructuras fijas, separación de 15 m.
4. Benchmark: comprobación de clase con un modelo (CLIP) en vez de cielo por columnas; regiones elegibles desde un archivo fuera del repo por defecto.
5. 30+ fotos más para tener suficientes altas que medir.

## Pre-mortem

- **Qué conclusión se caería con 20 fotos más:** "rango media ≈ 94 %". Viene de cajas del tamaño de un país en regiones que conozco. Con regiones desconocidas, los parecidos climáticos fallarían más.
- **Qué conclusión mía se cayó al día siguiente:** "u1 estaba en una captura histórica". Era actual; mi primera caja era demasiado pequeña. Lo detectó opus6 y lo comprobé en el índice.
- **Qué conclusión ya se cayó:** "el ranking es fiable si el panorama está en el conjunto" (informe anterior, recall 3/3). Con la sonda desplazada es 3/5, y en Limoges el sitio real no subió. Los "no está" de u1 valen menos de lo que decía la sesión anterior.
- **Qué foto acerté por suerte:** t07 a 303 m: el sitio de la obra estaba casi en el centro de Limoges, y con la obra en un pueblo del departamento el punto de ciudad habría fallado. t08 (Grecia) y t11 (levante) también apoyan en conocer las regiones.
- **Lo que sí aguanta:** t05. Dos restricciones independientes (código de área y dirección de la cadena geocodificada) más 365 inliers y 5 rasgos fijos.

## Incidencias de procedimiento (mías)

- **Fase A se comió una hora**: el generador tardó 5 arranques en dar fotos. Las causas, en orden: un servidor de Overpass que tardaba 58 s en dar 504, un umbral de clase demasiado estricto, un solo panorama probado por pueblo, y la causa real de las 0 fotos, un render final a 1600 px que fallaba en silencio. La tanda 1 empezó en el minuto 105 en vez del 60.
- **Respuestas sobrescritas**: mi ayudante de tableros escribió la tanda 2 en `answers.json` encima de la tanda 1, después de puntuar la 1. Restauré desde `answers_registradas.json` (copia previa a la puntuación) y reconstruí `answers2.json` desde los `result.json`. Las puntuaciones no cambian.
- **Carrera con `intake`**: en la tanda 3 apliqué dos tableros mientras su `intake` seguía corriendo. Los rehice sobre tableros limpios antes de puntuar.
- **Método recortado**: con ~5–7 min por foto no hice los ≥30 microindicios ni la segunda pasada que pide `judgment.md`. En t05 la búsqueda fue anterior a escribir la condición de falsación en el tablero.

## Criterio de hecho

| | estado |
|---|---|
| (a) generador sin lista de lugares, con test | sí: `tools/make_blind_benchmark.py`, `tools/test_benchmark.py` (17 tests) |
| (b) ≥12 fotos resueltas a ciegas y puntuadas, con tableros | sí: 24 (12 + 6 + 6), tableros en `casos/opus5/bench*/tNN/` |
| (c) cada fallo clasificado por modo | sí: tabla por foto |
| (d) cambios justificados por fallos, con tests | sí: `board.py` range_gaps (t02), `gsv.py cover` (u1/u2, t05), generador (fallos propios); reglas en `judgment.md` (t02, t10, t12, 2·t06) |
| (e) segunda tanda medida tras los cambios, 0 altas equivocadas | sí: tanda 2 y tanda 3, 0 altas equivocadas (también 0 altas dadas) |
| (f) este informe con "No verificado" | sí (tests al 15-12 con los cambios de opus6: 26/26 archivos, 617 tests, `informes/opus5/tests-15dic.log`) |
| ≥240 min de reloj | **no**: la sesión se cortó en el minuto ~225 (último registro 21:17Z) con la sonda de recall de u2 en marcha. Se retomó el 15-12 solo para corregir el informe (u1 y la revisión de opus6) |
