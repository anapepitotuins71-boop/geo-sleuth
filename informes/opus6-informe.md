# De rangos a puntos · sesión 2 de Opus 5.5 (opus6, 14–15-12-2026)

Rama `docs/credito-oldcircle`, **sin commit**. Bitácora con marcas de reloj: `informes/opus6-progreso.md`. Puntuaciones: `informes/opus6/grade-tandaN.txt`. Respuestas congeladas antes de puntuar: `casos/opus6/answersN_registradas.json`. Claves fuera del repo: `~/.cache/opus6/keyN.json` (la de la tanda 1 se perdió con el reinicio; su puntuación ya estaba guardada). Tableros: `casos/opus6/tandaN/tNN/board.json`.

**El reloj se partió en dos tramos.** Tramo 1: 47 min (14-12, 20:33Z), cortado por el límite de uso. La máquina se reinició entre tramos. Tramo 2 desde 15-12 15:48Z (`REANUDA` en la bitácora). El total se cuenta como 47 + minutos del tramo 2.

## Resumen

1. **42 fotos nuevas** de un benchmark mundial sin lista de regiones (9 tandas). Resultado: **3 puntos "alta", los 3 correctos** (0, 1 y 0 m) y **39 rangos, los 39 correctos** (36 media, 3 baja). **"Alta" equivocadas: 0.**
2. Los tres puntos salieron de la **cadena texto → lugar → anillos → ranking** con las herramientas nuevas, sin tocar nada a mano: Detroit (430 inliers), Warwick QLD (559) y Göktepe, Muğla (387). En opus5 fue 1 punto en 24 fotos; ahora 3 en 42. La diferencia no es significativa (Fisher unilateral p ≈ 0,54).
3. La **regla de liberación de puntos de ciudad** está en `board.py` y tiene tests. En las 24 fotos de desarrollo liberaba 1 (Zadar, correcto). En las 42 nuevas **no se activó ninguna vez**: cuando el texto fijaba la ciudad, el ranking por anillos llegó a la calle y la respuesta fue "alta".
4. **u1 localizado** en La Almunia de Doña Godina (41.47600, −1.36942 ±20 m, `check` pass). No hacían falta capturas históricas: la caja de opus5 se quedaba 50 m corta. Ya estaba resuelto en `casos/entrada/mejora-u1/resultado.md`, que leí después.
5. Las fotos sin texto legible acaban, todas, en rango. Lo que más falla es la **cobertura de fuentes**: negocios que no están en OSM ni en la web ("Sibella Shisha", "Livraria São Luiz", "Disk Gás Nova Era", "KRT") y carteles ilegibles a la resolución del render.

## Calibración por tipo de respuesta y tanda

Fuente: `informes/opus6/grade-tandaN.txt`. Un rango acierta si el sitio real está dentro de su `search_bbox`.

| tanda (semilla) | fotos | punto alta | punto media | punto baja | rango media | rango baja | alta equivocadas | liberados por la regla |
|---|---|---|---|---|---|---|---|---|
| 1 (71) | 5 | — | — | — | 5/5 | — | 0 | 0 |
| 2 (73) | 4 | 1/1 | — | — | 3/3 | — | 0 | 0 |
| 3 (79) | 3 | — | — | — | 3/3 | — | 0 | 0 |
| 4 (83) | 5 | — | — | — | 5/5 | — | 0 | 0 |
| 5 (89) | 5 | 1/1 | — | — | 4/4 | — | 0 | 0 |
| 6 (97) | 5 | 1/1 | — | — | 3/3 | 1/1 | 0 | 0 |
| 7 (101) | 6 | — | — | — | 5/5 | 1/1 | 0 | 0 |
| 8 (103) | 4 | — | — | — | 3/3 | 1/1 | 0 | 0 |
| 9 (107) | 5 | — | — | — | 5/5 | — | 0 | 0 |
| **total** | **42** | **3/3** | 0 | 0 | **36/36** | **3/3** | **0** | **0** |

- **Fotos con un punto liberado que antes habría salido como rango: 0 de 42.** En las 24 de desarrollo, 1 de 23 (Zadar).
- Los puntos bloqueados (lo que habría dicho sin bloqueo, con "baja") fallan por cientos o miles de km en 4 casos: Groenlandia leída como Escandinavia, Sumatra como Taiwán, Magadán como Hokkaido, La Palma como Portugal. El bloqueo de coordenadas sin anclas sigue siendo necesario.

### Proporción de puntos correctos, antes y después

| | fotos | puntos correctos | proporción | IC 95 % (Wilson) |
|---|---|---|---|---|
| opus5 (24 fotos, 12 regiones conocidas) | 24 | 1 | 4,2 % | 0,7–20,2 % |
| opus6 (42 fotos, mundo) | 42 | 3 | 7,1 % | 2,5–19,0 % |

### Intervalos de error

- **"Alta"**: 0 equivocadas de 3 (opus6). Cota superior unilateral al 95 % del error: **63 %**. Con la de opus5, 0 de 4: 53 %. Con n tan pequeño, el número no dice nada de la tasa de error de "alta". Lo único medido es que en 42 fotos no apareció ninguna "alta" equivocada.
- **"Media"**: no se dio ningún punto "media". En rangos "media", 0 fallos de 36: cota superior al 95 % de **8,0 %**.
- **Rangos "baja"**: 3/3 (cajas continentales; correctas, pero poco útiles).

## Los cambios, cada uno con el fallo que lo justifica

| cambio | archivo | fallo que lo justifica | test |
|---|---|---|---|
| Muestreo mundial: punto uniforme por área, tierra por DEM, panorama más cercano ≤50 km, sin `REGIONS`; `--regions` solo desde fuera del repo | `tools/make_blind_benchmark.py` | opus5 conocía las 12 regiones del generador (fuga declarada) | `tools/test_benchmark.py` `World` (7), `test_no_region_list_by_default` |
| Clase física: montaña = horizonte del DEM ≥4° en la dirección de la vista; calle estrecha = edificios de OSM a ambos lados | ídem | en las 24 de control, 5/8 "montañas" y 6/7 "estrechas" no eran de la clase; las reglas de píxeles no separaban nada | `PhysicalClass` (4). En control: el horizonte quita 3/5 montañas falsas y conserva 3/3 buenas |
| Puntos en el mar y tierra sin cobertura no gastan tirada; motivos de descarte por tipo | ídem | tanda 4: 136/150 tiradas de "estrecha" murieron en el mar | `test_sea_points_are_redrawn_within_one_draw`, `test_land_without_coverage_is_redrawn_within_one_draw`. Tanda 7: completa 6/6 en minutos |
| `--avoid <claves anteriores>` | ídem | las tandas 6 y 8 sacaron el mismo pueblo de Australia del Sur a 600 m | `test_earlier_keys_are_avoided` |
| `--grade` lista aparte los puntos liberados ("released and wrong" debe ser 0) | ídem | medir la regla nueva | `test_released_city_points_are_listed_apart` |
| **Regla de liberación de punto de ciudad** (`_city_release`, `CITY POINT ALLOWED`; `report --merge` escribe centro + radio, máximo "media") | `scripts/board.py` | 23/24 respuestas de opus5 eran rangos; Zadar (517 m) y Limoges (303 m) habrían acertado | `tests/test_board.py` `CityReleaseTests` (7; 2 fallan sin el cambio) |
| `poi.py` exige el nombre buscado en el resultado (`--any-name` para el comportamiento viejo); `--with` para dos nombres co-ubicados | `scripts/poi.py` (de Astra, inactiva) | t05: devolvía un Wingstop por "Bella Italia"; bench2 t03: Luxx equivocado | `tests/test_poi.py` (3) |
| `match.py rings`: ranking por anillos alrededor de un punto, parada en el primero con ≥15 inliers; radios por defecto hasta 2400 m | `scripts/match.py` | Zadar: la caja se quedó ~800 m corta (en vivo: el sitio estaba a 1485 m) | `tests/test_match.py` `RingTests` (2). Medido: Detroit (anillo 2), Warwick y Göktepe (anillo 1) |
| `signpost.py`: cartel "destino + km (+ carretera)" → aldeas candidatas | `scripts/signpost.py` (nuevo) | tanda 1 t03 ("15 POUILLY-…"): no había forma de pasar de un cartel a pueblos | `tests/test_signpost.py` (2). **Sin probar en vivo**: Overpass saturado |
| Reglas de juicio: punto de ciudad, nombre → lugar, carteles de dirección, anillos, cubrir todo el casco antes de un "no está" | `references/judgment.md` ("Points between street and range") | t07, bench2 t03/t04, u1 | (documento) |
| CHANGELOG (7 líneas), `platforms/core/SCRIPTS.md` (signpost), paquetes reconstruidos | — | — | — |

### La regla de liberación, en datos

- **Antes de escribirla** (simulación sobre los 24 tableros de opus5, con el código real después): libera 1 de 23 bloqueados, que acierta (Zadar, 517 m dentro de 6,2 km). Limoges queda bloqueado por una alternativa al 18 % ("otro pueblo de Haute-Vienne"): el texto era un remolque de obra, que nombra la empresa y no el sitio.
- **Medida en 42 fotos nuevas**: 0 activaciones. Cuatro fotos tenían texto que nombraba un lugar o negocio:
  - Detroit, Warwick y Göktepe llegaron a "alta" por ranking. La regla no hacía falta.
  - Göktepe tenía 20 homónimos: la regla correctamente no liberó antes de que el ranking eligiera uno.
- Conclusión: la regla es un respaldo para cuando el ranking de calle falla (Zadar, Limoges). Su efecto medido en este benchmark es nulo, y su riesgo medido también.

## u1 con capturas históricas

- `gsv.py cover --history` (añadido por opus5 al final de su sesión) se probó en u1.
- El ranking invernal de opus5 (9592 vistas, construido con `--history` en una caja mayor de La Almunia) dio 259 inliers en el panorama `Bl-Z-YDFWxvQF8F9WRqHuQ` (2024-03). El siguiente candidato tenía 9.
- Verificado con 5 rasgos fijos y los mismos coches aparcados (`casos/opus6/u1/compare_h118.jpg`). Restricciones independientes: imagen, la pista "Almunia" y la dirección de `gsv.py near`. Tablero `casos/opus6/u1/board.json`: `check` pass, "alta".
- **La captura es actual**, no histórica (`casos/opus6/u1/tiny_now.index.json`). El "no está" de opus5 vino de una caja que acababa 50 m antes del sitio: fallo de generación de candidatos.
- **Coste** (`casos/opus6/u1/cost.log`): listar las históricas cuesta segundos (San Juan: 355 + 367 en 9 s; Almuniente: 238 + 672 en 7 s). Lo caro es el ranking, con 2–3,5 veces más vistas.
- **Control negativo**: San Juan + Almuniente con históricas (6528 vistas, 2008–2025) dan un máximo de 9 inliers (`casos/opus6/u1/control_rank.json`).
- **Contaminación**: u1 ya estaba resuelto en `casos/entrada/mejora-u1/resultado.md` (13-12, panorama a 10 m del mío). Lo leí después de verificar.

## Contaminación: qué sabía de cada tanda

- **Ninguna lista de regiones**: el generador no tiene regiones. No leí claves antes de puntuar; cada `answersN_registradas.json` se copió antes de `--grade`.
- Conozco la distribución del muestreo (cobertura de Street View, sesgo hacia donde hay coches de Google). Eso lo sabe cualquier jugador de GeoGuessr.
- **Tanda 8 t02** está a 600 m de la tanda 6 t03, cuya clave ya había leído. Mi respuesta fue toda Australia, así que no lo aprovechó. Desde la tanda 10 el generador lo evita con `--avoid`.
- **Desarrollo**: las 24 de opus5 (Fase B) son conjunto de desarrollo, no de medida. La regla se calibró ahí.
- **u1**: el resultado previo existía en el repo (ver arriba).

## Pre-mortem

- **"0 alta equivocadas" con n = 3 no dice nada.** Las tres "alta" tienen cientos de inliers, rasgos fijos y los mismos coches. El riesgo real es una foto de un sitio que cambió desde la captura (pocos inliers) aceptada por rasgos fijos mal elegidos. No ocurrió en esta muestra.
- **Los rangos "media" a 36/36 son en parte cajas grandes** (países o macrorregiones). Su utilidad es menor de lo que sugiere la tasa. Con cajas más finas habría fallos; el `blocked_point` lo muestra: 4 fallos de miles de km.
- **Muestra con sesgo**: Street View de coche, horario de día, verano. Calles estrechas infrarrepresentadas: 8 de 42, porque el generador no las llenaba.
- **Lo que sí aguanta**: los tres puntos "alta". Cada uno tiene dos restricciones independientes (el texto leído que generó el candidato y el ranking con cientos de inliers) más la dirección de `gsv.py near`.

## No verificado

- `signpost.py` en vivo (Overpass saturado durante toda la sesión: 502/504 en los tres servidores).
- Que la regla de liberación ayude en datos reales: 0 activaciones en 42 fotos. Solo está probada en desarrollo (1 caso).
- La comprobación de clase física fuera del control de 24 fotos. A ojo, en las tandas nuevas casi todas las "montañas" tenían relieve visible, pero no medí la precisión.
- Google Lens / búsqueda inversa útil: `intake` no aportó nada en ningún render (0/42).
- OCR cirílico y kannada: `intake` no lee esos alfabetos por defecto, y a esta resolución yo tampoco los leía.

## Cola pendiente, por valor

1. **Negocios fuera de OSM**: una fuente de listados (Google Places sin clave, Foursquare, páginas amarillas por país) detrás de `poi.py`. Habría dado candidatos en t03 Luxx, "Livraria São Luiz", "Disk Gás Nova Era" y "KRT".
2. **Calles estrechas en el generador**: siguen sin llenarse (Overpass; la clase de píxeles rechaza el 30–40 %). Opción: tomar calles `living_street` o `pedestrian` de OSM como semilla.
3. **Probar `signpost.py` en vivo** cuando Overpass responda, en la tanda 1 t03 (Pouilly, ya contaminada; solo como prueba de la herramienta).
4. **`intake` con `--langs ru,kn,...`** según el alfabeto detectado en un primer pase.
5. **Más fotos para acotar "alta"**: con ~10 % de fotos con texto útil, hacen falta ~300 fotos para tener 30 "alta".

## Incidencias de procedimiento

- **Corte por límite de uso** en el minuto 47 y **reinicio de la máquina** entre tramos: murieron los generadores de las tandas 2 y 3. Sus fotos parciales, sin abrir, se borraron y se regeneraron con las mismas semillas.
- `/tmp` se vació: perdí la clave de la tanda 1 (ya puntuada) y mis ayudantes del scratchpad (recreados en `casos/opus6/tools/`).
- `pkill -f` y `pgrep -f` coincidieron con su propia línea de órdenes y mataron mi shell tres veces. Se corrigió con patrones `[x]…` y órdenes separadas.
- `/usr/bin/time` no existe: el primer intento de medir el coste del histórico no arrancó; rehecho.
- Procesos huérfanos de opus5 corriendo al empezar (ranking de u1 y recall desplazado). No los toqué; usé su resultado.

## Criterio de hecho

| | estado |
|---|---|
| (a) ≥240 min de reloj | ver el cierre de `informes/opus6-progreso.md` (dos tramos: 47 + tramo 2) |
| (b) generador mundial sin lista de regiones, con test | sí: `test_no_region_list_by_default`, `World` |
| (c) regla de liberación con tests, en 24 de desarrollo y ≥30 nuevas | sí: desarrollo 1/23 liberado (acierta); 42 nuevas, 0 activaciones |
| (d) cero "alta" equivocadas | sí: 0/3 (cota superior 63 %) |
| (e) más puntos correctos que antes | 3/42 = 7,1 % frente a 1/24 = 4,2 %; no significativo (Fisher unilateral p ≈ 0,54) |
| (f) `cover` histórico probado en u1 | sí; u1 encontrado, pero por una captura actual (caja corta) |
| (g) "No verificado" y "Cola pendiente" | sí |
