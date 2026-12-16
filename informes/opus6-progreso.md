# Opus 5.5 · Sesión 2 (opus6) · Progreso

INICIO_UTC=2026-12-14T20:33:01Z
INICIO=1797280381

Minuto = $(( ($(date +%s) - 1797280381) / 60 ))

## min 0 · Arranque
- Reloj guardado. Releo informes de opus5, judgment.md, reparto de sesiones.

## min 10 · Arranque hecho → Fase A
- `doctor.py --network`: todo PASS salvo Overpass principal (curl 28; el generador ya usa el servidor que responda). Hay red.
- Tests base: `informes/opus6/tests-antes.log` (23 archivos de skills/tests con OK; tools/test_benchmark.py quedó sin salida útil en el log: base de opus5 = 17 tests OK).
- Reparto: Astra inactiva (astra-progreso.md sin cambios desde 18:58 CET, >2 h) → puedo tocar `poi.py` con cambios pequeños. Antigravity ACTIVA (progreso modificado 21:26 CET): no toco regions/, patterns.json ni references/clues/.

## min 10–17 · Fase A
- Generador mundial: sin REGIONS. Punto uniforme por área en latitudes [-56, 72] → tierra (DEM z7 > 0 m) → panorama más cercano ≤ 50 km (`--world-snap`) → (montaña) relieve; (estrecha/ciudad) nodo place de OSM a ±0,25°/±0,75° del panorama. `--regions` solo con archivo fuera del repo (si está dentro: error).
- Comprobación de clase física (medida en las 24 de control, etiquetadas a mano en una hoja de contacto, `scratchpad/dev24.jpg`): 
  - montaña: horizonte del DEM en la dirección del render (media ±40°) ≥ 4°: quita 3/5 negativas (invernadero 3,5°, carretera 2,7°, 0,6°) y conserva 3/3 positivas (5,1°, 13,3°, 15,1°). t11/t12 (huerto/ladera, 10,7°/7,6°) pasan: son laderas con cultivo, dudosas.
  - estrecha: edificios de OSM a ≤18 m a ambos lados del rumbo: la única estrecha real (bench3 t04) tiene L+R; 4 negativas medidas sin ambos lados; 3 sin dato (Overpass falló → se rechaza).
  - Las reglas de píxeles no separaban nada (orientación de bordes, verde, cielo: solapados).
- tools/test_benchmark.py: 26 tests OK (9 nuevos: World ×5, PhysicalClass ×4; los nuevos fallan con el código viejo: no existe world_point/horizon/walls y REGIONS existía).
- Tanda 1 mundial lanzada (semilla 71, 2 por tipo) → casos/opus6/tanda1, clave /tmp/opus6_key1.json, log informes/opus6/gen-tanda1.log.
- Siguiente: Fase B (regla de liberación en board.py).

## min 20 · Fase B (casi toda hecha)
- **Regla de liberación** (`board.py` `_city_release`, `check` imprime `CITY POINT ALLOWED`, `report --merge` escribe centro de la caja + radio a la esquina, confianza ≤ media): nivel ciudad/distrito/área, caja ≤25 km, ≥1 pista `read` con archivo a favor, sin alternativa ≥15 %, con contra-prueba, sin riesgos. "alta" sin cambios.
  - Simulación previa sobre los 24 tableros de opus5 (scratchpad/sim.py, sim2.py): libera **1 de 23** bloqueados (bench2 t04 Zadar: 517 m con radio 6,2 km → acierto) y **0 erróneos**. Limoges sigue bloqueado (alternativa "otro pueblo de Haute-Vienne" al 18 %); Polonia/Chile/Inglaterra tienen texto pero a nivel país → no se liberan.
  - Tests: `tests/test_board.py` CityReleaseTests (7; 2 fallaban antes, los 5 de guarda pasan antes y después). test_board 54/54.
- **Cadena texto → dirección** (eslabón roto por caso):
  - t07 Limoges: negocio → dirección. El texto es un remolque de obra: la dirección de la empresa no es la del sitio. La regla nueva lo deja bloqueado (honesto). Regla escrita en judgment.md.
  - bench2 t03 Luxx: texto → negocio. Un solo nombre buscado. `poi.py --with` (co-ubicación de dos nombres) + nombre exigido. En vivo: ni "Luxx" ni "Sibella" de la foto están en OSM (solo Luxx Boutique/Nails/Nail Bar y "Sibella Road"): el eslabón real es la cobertura de OSM → listados web.
  - bench2 t04 Zadar: dirección → caja. `match.py rings` (anillos 300/600/1200 m). Prueba en vivo en curso: casos/opus5/bench2/t04/rings_opus6/.
  - t05 Bella Italia: en vivo `poi.py` ya descarta el Wingstop ("Not named ...") y devuelve 0 candidatos en vez de uno falso.
- `poi.py` (de Astra, inactiva >2 h): cambio pequeño y aditivo; tests/test_poi.py (3 tests, nuevo).
- **Capturas históricas**: `gsv.py cover --history` YA existe (lo añadió opus5 al final de su sesión, m181, con test CoverHistory). Siguen corriendo dos procesos huérfanos de opus5 en casos/opus5/recall_cover_u1/: `match.py rank` de u1 contra almunia_winter_hist.index.json y `recall --shift-m 20`. No los toco; uso su resultado para (f) y mido el coste.
- CHANGELOG (4 líneas) y judgment.md ("Points between street and range").
- Generador tanda 1: narrow 1/2 tras 150 tiradas (la comprobación de OSM es estricta en el mundo). Sigue con city y mountain.

## min 23 · Tanda 1 generada
- 5/6 fotos (narrow 1/2 tras 150 tiradas, city 2/2 en 18, mountain 2/2 en 96). Incompleta: el generador sale con código 1 pero conserva la muestra. Intake de las 5 en marcha (scratchpad/setup.sh, 3 a la vez). Tanda 2 (semilla 73, --max-tries 300) generándose.
- --grade lista aparte los puntos liberados ("released and wrong" debe ser 0); test nuevo en GradeRanges.

## min 29 · Tanda 1: observación y especificaciones
- Carga de la máquina ~50 (16 núcleos): dos `match.py` huérfanos de opus5 + mis anillos (nice 15) + generador tanda 2 + intakes. Los intakes van lentos (búsqueda inversa).
- Fotos (vistas antes de intake): t01 carretera boreal sin texto; t02 aldea de troncos bajo taiga de montaña (Siberia); t03 casa rural de Borgoña con cartel 'D 2x · 15 POUILLY-…' (destino a 15 km: no fija el pueblo); t04 callejón javanés 'NITA LAUNDRY'; t05 calle de ladrillo del Medio Oeste de EE. UU., texto ilegible.
- Especificaciones (candidatos con caja, falsación antes de evidencia) en casos/opus6/specs/tanda1_tNN.json. Ninguna llega a nivel ciudad: se esperan 5 rangos.
- t03: 'Pouilly-' hay en Côte-d'Or (en-Auxois, sur-Saône, sur-Vingeanne), Nièvre (sur-Loire), Loire (sous-Charlieu, lès-Feurs). Perseguir la aldea exige cover+ranking en varias aldeas a ~15 km de cada uno: fuera de presupuesto con esta carga → rango.

## min 29 · u1, dato de opus5
- `match.py recall --shift-m 20` sobre los 755 panoramas actuales de La Almunia (proceso huérfano de opus5, casos/opus5/recall_cover_u1/recall_shift20.json): **3/5** sondas encontradas (rangos 1, 2, 1; otras dos en 14 y 44). Con consulta desplazada, el 'no está en las capturas actuales de La Almunia' de opus5 pasa a evidencia débil.

## min 31 · Tanda 1 puntuada (informes/opus6/grade-tanda1.txt; congeladas en casos/opus6/answers1_registradas.json antes de puntuar)
- Por tipo: punto alta 0/0, punto media 0/0, punto baja 0/0, **rango media 5/5**. Alta equivocadas: 0. Liberados por la regla: 0 (ningún tablero llegó a ciudad).
- Clave leída después de puntuar: t01 Columbia Británica (rango Canadá+EE. UU. norte), t02 Siberia sur (50,4 N 103,9 E), t03 Nièvre a ~14 km de Pouilly-sur-Loire (mi lectura del cartel era correcta), t04 Banten (Java), t05 Hays, Kansas.
- Modo de fallo de los puntos no dados: t03 y t05 son **generación de candidatos**: el cartel 'Pouilly' y las calles de ladrillo de Kansas acotaban a unas pocas aldeas/ciudades, pero no hice cover+ranking (carga de la máquina). Los demás, sin anclas: rango correcto.
- Clase: t03 pidió 'estrecha' y es una fachada con carretera abierta (OSM tenía edificios a ambos lados): la regla física es mejor que la de píxeles, pero no perfecta.
- Siguiente: tanda 2 (semilla 73) en cuanto termine; tanda 3 (semilla 79) en paralelo.

## min 47 · u1 localizado (punto f) y herramientas nuevas
- **u1 = La Almunia de Doña Godina, 48 Av. del Corazón de Jesús, 41.47600, -1.36942 ±20 m** (captura Street View 2024-03). Fuente: ranking huérfano de opus5 sobre almunia_winter_hist.index.json (9592 vistas, construido con `cover --history` en una caja mayor): rango 1 con **259 inliers**, el siguiente 9 (casos/opus5/recall_cover_u1/u1_winter_rank.json). Verificado a la vista (casos/opus6/u1/compare_h90.jpg, compare_h118.jpg, cams.jpg): **5 rasgos fijos** (fachada blanca con zócalo gris, 2+2 ventanas altas con persiana, ventana enrejada y puerta estrecha, farola sobre el extremo derecho, bloque de ladrillo con balcones detrás) y los mismos coches aparcados (Mercedes GLC blanco, Opel Corsa blanco): misma captura.
  - Restricciones independientes: (1) imagen (SIFT 259 + rasgos), (2) el nombre 'Almunia' de la pista del dueño, (3) dirección de `gsv.py near` del panorama (La Almunia), (4) orientación del Mercedes: cámara al norte de la casa (desde el panorama sur se ve por detrás). Tablero casos/opus6/u1/board.json: `check` → **pass**, punto **alta**, sin bloqueos.
  - **Causa del 'no está' de opus5**: el panorama es una captura **actual** (sale en la capa de cobertura: casos/opus6/u1/tiny_now.index.json). La caja de opus5 (u1town.index.json) acababa en lon −1,370 y el panorama está en −1,3694 (~50 m fuera). Fallo de **generación** (caja corta), no de capturas históricas. El índice histórico lo encontró porque se construyó con una caja más grande.
  - **Contaminación**: u1 ya estaba resuelto en casos/entrada/mejora-u1/resultado.md (13-12, 15:35; panorama n-EAV…, 10 m al sur del mío). Lo leí DESPUÉS de verificar el hallazgo. El hallazgo coincide; no es nuevo para el proyecto.
- `/usr/bin/time` no existe: mis cover --history de San Juan/Almuniente no habían arrancado. Relanzados con medición de tiempo (casos/opus6/u1/cost.log).
- Nuevo `scripts/signpost.py` (cartel 'destino + km + carretera' → aldeas candidatas) + tests/test_signpost.py (2). Destinos por Nominatim: la consulta por nombre a todo un país agotaba el tiempo en los 3 servidores de Overpass. Overpass sigue saturado a ratos.
- Zadar (anillos, en vivo): sin candidato ≥15 inliers hasta 1200 m; el sitio real estaba a **1485 m** del punto geocodificado → el radio por defecto se queda corto. Cambio: radios por defecto 300,600,1200,2400.

## min 47 · CORTE por límite de uso
- Sesión interrumpida en el minuto 47 (no 240). Informe provisional: informes/opus6-informe.md. Siguen en segundo plano las tandas 2 y 3, el cover de u1 y signpost (comandos en el informe). Hora: 2026-12-14T21:20:59Z.

## REANUDACIÓN · 2026-12-15T15:48:38Z
REANUDA=1797349718  (tramo 2; el tramo 1 duró 47 min, hasta el corte por límite de uso. Objetivo: 193 min más → fin del tramo 2 en REANUDA+193 min = 19:01Z)
Minuto total = 47 + $(( ($(date +%s) - 1797349718) / 60 ))
- La máquina se reinició (uptime 8 min): murieron los generadores de las tandas 2 y 3 (parciales: 3 y 1 fotos sin barajar ni clave → se descartan sin abrirlas) y signpost. El cover --history de u1 sí terminó (casos/opus6/u1/cost.log).

## min 59 (tramo 2: 12) · u1 coste y control; tests intermedios
- Coste de `cover --history` (casos/opus6/u1/cost.log; caché de cobertura caliente): Almunia de San Juan 355 panoramas + 367 históricas en 9 s (actual: 1 s); Almuniente 238 + 672 en 7 s (actual: 1 s). La consulta es barata; lo caro es el ranking (2–3,5× más vistas).
- **Control negativo de u1**: ranking contra San Juan + Almuniente con históricas (6528 vistas, capturas 2008–2025): máximo **9 inliers** (casos/opus6/u1/control_rank.json), frente a 259 en el sitio real. El histórico no fabrica falsos positivos aquí.
- Batería completa intermedia (informes/opus6/tests-intermedio.log): todos los archivos OK, incluido tools/test_benchmark.py (27).
- Generador: motivos de descarte por tipo impresos al final (para el cuello de botella de las calles estrechas). CHANGELOG y judgment.md actualizados (signpost, radios de anillos, lección de u1: cubrir todo el casco antes de dar un 'no está').
- Tandas 2 (semilla 73) y 3 (79) generándose con claves en ~/.cache/opus6/ (fuera del repo; /tmp se borra al reiniciar).

## min 73 (tramo 2: 26) · Tanda 2 puntuada (informes/opus6/grade-tanda2.txt; congeladas en answers2_registradas.json)
- Generada con 4/6 (narrow 0/2 tras 150 tiradas). Claves en ~/.cache/opus6/.
- **t01 punto ALTA, 0 m**: 'Capitol' + quiosco 'CAPITOL PARK' → poi.py (14 'Capitol Park' en EE. UU.; solo Detroit y Sacramento tienen torres) → `match.py rings` alrededor del de Detroit: anillo 1 (0–300 m) máx. 8 inliers, **anillo 2 (300–600 m) 430 inliers** en 500 Woodward Ave. 6 rasgos fijos + mismos coches. Cadena texto → negocio/lugar → anillos → ranking → check pass, sin tocar nada a mano. Los anillos encontraron el sitio a ~450 m del punto geocodificado: con una caja de 300 m no habría salido.
- t02 (Pará, Brasil), t03 (Andes chilenos, 33,36 S 70,26 O: la matrícula chilena acertó), t04 (Paraná/São Paulo, Mata Atlántica): rangos media 3/3.
- Por tipo: punto alta 1/1, rango media 3/3. Alta equivocadas: 0. Liberados por la regla: 0.
- Modo de fallo: ninguno. Los tres rangos no tenían anclas para más.
- Tanda 3 (semilla 79): 3/6 fotos, intake en curso. Tanda 4 (83) y 5 (89) generándose.

## min 74 (tramo 2: 27) · Tanda 3 puntuada (informes/opus6/grade-tanda3.txt; congeladas en answers3_registradas.json)
- 3/6 fotos generadas (narrow 0, city 2, mountain 1). Las tres en Rusia: t01 cerca de Irkutsk, t02 Neriungri (Yakutia; coches con volante a la derecha → Siberia/Extremo Oriente, acertado), t03 Kamensk-Uralski (volante a la izquierda → Urales, acertado).
- Rango media 3/3. Sin puntos: las placas cirílicas (t01 'Набережная 27', t02 '…ЕБЕРЕЧЬ') estaban borrosas, y el OCR de intake no lee ruso por defecto (ocr.py --langs). Modo: observación (texto ilegible a esta resolución).
- Acumulado tandas 1–3: 12 fotos; punto alta 1/1, rango media 11/11, alta equivocadas 0, liberados 0.
- Lanzo tandas 6 (97) y 7 (101) además de 4 y 5.
- Generador: los puntos en el mar ya no gastan tirada (hasta 40 redibujos dentro de la misma; test test_sea_points_are_redrawn_within_one_draw). Diagnóstico de la tanda 4 que lo motivó: narrow 136/150, city 63/66 y mountain 80/82 tiradas muertas en 'sin semilla'. Se aplica desde la tanda 8; las 6 y 7 ya corren con el código anterior.

## min 85 (tramo 2: 38) · Tanda 4 puntuada (informes/opus6/grade-tanda4.txt; congeladas en answers4_registradas.json)
- 5 fotos: t01 Nayarit/Jalisco (México), t02 Maryland, t03 Mato Grosso (Brasil), t04 **Groenlandia** (cerca de Nuuk), t05 Tailandia (istmo de Kra).
- Rango media 5/5. Sin puntos. t03 'DISK GÁS NOVA ERA': búsqueda web y búsqueda de texto de intake sin resultados (sin anclas suficientes). t01 carteles electorales ilegibles.
- t04: el candidato líder era Escandinavia (55 %); Groenlandia estaba en el tablero al 10 % con caja → el rango la cubrió. El punto bloqueado habría fallado por 2873 km: los parecidos climáticos en el tablero salvaron el rango. Modo de fallo del punto (no dado): generación de hipótesis bien cubierta, comparación imposible sin anclas.
- Acumulado tandas 1–4: 17 fotos; punto alta 1/1, rango media 16/16, alta equivocadas 0, liberados 0.

## min 90 (tramo 2: 43) · Tanda 5 puntuada (informes/opus6/grade-tanda5.txt; congeladas en answers5_registradas.json)
- **t01 punto ALTA, 1 m**: 'BRYSON'S PLACE' → `poi.py` (una floristería en OSM con ese nombre exacto, Palmerin St, Warwick QLD; la búsqueda web no la encontraba) → `match.py rings` anillo 0–150 m: 559 inliers en 66 Palmerin St → check pass.
- t04 '小宅ふとん店 TEL 75-0238': ni web ni OSM; el apellido (frecuente en Tochigi/Ibaraki) llevó el punto bloqueado a 14 km del real (Utsunomiya). Rango Japón media. **Sin liberar** (correcto: el texto no fija la ciudad).
- t02 Perm, t03 Zapata (Texas), t05 Magadán: rangos media.
- Tanda 5: alta 1/1, rango media 4/4. Alta equivocadas 0.
- **Arreglo del mar comprobado**: tanda 7 completa 6/6 (narrow 2/2 en 47 tiradas; city y mountain en 5) frente a 4–5/6 antes.
- Acumulado tandas 1–5: 22 fotos; punto alta 2/2 (0 m, 1 m), rango media 20/20, alta equivocadas 0, liberados 0.

## min 94 (tramo 2: 47) · Tanda 7 puntuada (informes/opus6/grade-tanda7.txt; congeladas en answers7_registradas.json)
- 6/6 fotos (primera tanda completa, gracias al arreglo del mar). Clave: t01 Ponta Grossa (PR), t02 Tsuwano (Shimane), t03 fiordo noruego (62,1 N 5,9 E), t04 Washington (48,56 N), t05 **Lampung, Sumatra**, t06 Wyoming.
- Rango media 5/5, baja 1/1. Sin puntos. t01 'LIVRARIA SÃO LUIZ': ni OSM ni web → sin cadena (generación de candidatos: el negocio no está en ninguna fuente). t05: líder Taiwán equivocada; solo la caja enorme de 'baja' la cubría: la calibración por tipo de respuesta funciona ('baja' con caja continental), el punto bloqueado habría fallado por 3536 km.
- Acumulado tandas 1–5 y 7: 28 fotos; punto alta 2/2, rango media 25/25, rango baja 1/1, alta equivocadas 0, liberados 0.

## min 108 (tramo 2: 61) · Tanda 6 puntuada (informes/opus6/grade-tanda6.txt; congeladas en answers6_registradas.json)
- **t05 punto ALTA, 0 m**: muro 'GÖKTEPE Kültür ve Dayanışma Derneği' → Nominatim: 20 Göktepe en Turquía → orden por paisaje (oeste/sur primero) → `match.py rings` 0–400 m: Sarıveliler (Karaman) máx. 8; **Menteşe (Muğla) 387 inliers** → check pass. La regla de liberación NO se activó antes del ranking (con 20 pueblos homónimos no hay ciudad fijada): comportamiento correcto.
- t01 Suecia (Småland; rango 'baja' por la caja enorme), t02 Sumatra norte, t03 Australia del Sur, t04 norte de Perú (bosque seco): rangos 4/4.
- **Acumulado: 33 fotos nuevas** (tandas 1–7). Punto alta 3/3 (0, 1, 0 m), rango media 28/28, rango baja 2/2. Alta equivocadas 0. Liberados por la regla 0.
- Tandas 8 (103) y 9 (107) en curso.

## min 112 (tramo 2: 65) · Tanda 8 puntuada (informes/opus6/grade-tanda8.txt; congeladas en answers8_registradas.json)
- 4/6 fotos (narrow 0/2: 'sin panorama a ≤50 km' 83 y 'sin nodo place / Overpass' 49 dominan). Clave: t01 Wyoming, t02 Australia del Sur, t03 Noruega (66 N), t04 Queensland central.
- Rango media 3/3, baja 1/1. Sin puntos ('KRT …' no está en OSM).
- **Contaminación**: tanda 8 t02 está a ~600 m de tanda 6 t03 (mismo pueblo, -34,45 140,57), cuya clave ya había leído. Mi rango fue toda Australia: no aprovechó ese dato, pero el generador no evita repetir zona entre tandas (solo dentro de una). Anotado como fuga en el informe.
- **Acumulado: 37 fotos** (tandas 1–8). Punto alta 3/3, rango media 31/31, rango baja 3/3. Alta equivocadas 0. Liberados 0.
- Generador: `--avoid <claves anteriores>` (ninguna foto nueva a menos de --min-gap-km de una ya resuelta); test test_earlier_keys_are_avoided (falla sin el cambio). Tanda 10 relanzada con --avoid de las claves 2–8 (la clave 1 se perdió con el reinicio).

## min 117 (tramo 2: 70) · Tanda 9 puntuada (informes/opus6/grade-tanda9.txt; congeladas en answers9_registradas.json)
- 5/6 fotos. Clave: t01 Pelotas (RS), t02 Belagavi (Karnataka; el kannada fijó el estado), t03 Columbia Británica, t04 Nuevo Hampshire, t05 La Palma (Canarias: el líder era Portugal; el rango cubría las islas atlánticas).
- Rango media 5/5. Sin puntos (kannada ilegible a esta resolución).
- **Acumulado: 42 fotos** (tandas 1–9). Punto alta 3/3, rango media 36/36, rango baja 3/3. Alta equivocadas 0. Liberados 0.
- Generador: tampoco gastan tirada los puntos de tierra sin panorama a ≤50 km (hasta 40 redibujos); test test_land_without_coverage_is_redrawn_within_one_draw. Tanda 11 (113) con este código y --avoid.

## min 142 (tramo 2: 95) · signpost.py en vivo
- Primera pasada en vivo (tanda 1 t03, ya contaminada; solo prueba de herramienta): 28 aldeas candidatas, pero **ninguna junto a Pouilly-sur-Loire**: Nominatim solo devolvió 4 de los ~11 'Pouilly-' de Francia. Fallo de generación de la herramienta, encontrado en vivo.
- Arreglo: destinos desde **Photon** (komoot) + Nominatim, deduplicados por nombre y distancia <3 km. Photon devuelve los 11 (sur-Loire, lès-Feurs, sous-Charlieu, le-Monial, les-Nonains, sur-Meuse…). Test nuevo test_both_geocoders_are_asked (falla sin el cambio). Segunda pasada en vivo en curso (signpost3.log).

## min 149 (tramo 2: 102) · Tanda 11 puntuada (informes/opus6/grade-tanda11.txt; congeladas en answers11_registradas.json)
- 6/6 fotos con el código nuevo (narrow 2/2 en 34 tiradas, city en 3, mountain en 38). Clave: t01 Neuquén, t02 Java, t03 lago Toba (41 km del punto bloqueado), t04 Laos/NE Tailandia, t05 Ica (Perú: 'Aceros Arequipa' + móvil 9xx), t06 Cam Ranh (Vietnam: '74 LÊ DUẨN').
- Rango media 4/4, baja 2/2. Sin puntos: 'Vietwin Solar' no está en OSM ni en la web; '74 Lê Duẩn' existe en decenas de ciudades (Nominatim sin número de casa en OSM). Generación de candidatos sin fuente.
- **Acumulado: 48 fotos** (tandas 1–9 y 11). Punto alta 3/3, rango media 40/40, rango baja 5/5. Alta equivocadas 0. Liberados 0.
- Tanda 12 (127) lanzada con --avoid; la 10 sigue con el código viejo.

## min 152 (tramo 2: 105) · Tanda 10 puntuada (informes/opus6/grade-tanda10.txt; congeladas en answers10_registradas.json)
- 4/6 fotos (código viejo; narrow 0/2). Clave: t01 Oklahoma, t02 Trelew (Chubut), t03 Tesino (Suiza), t04 León (España).
- Rango media 4/4. Sin puntos.
- **Acumulado: 52 fotos** (tandas 1–11). Punto alta 3/3, rango media 44/44, rango baja 5/5. Alta equivocadas 0. Liberados 0.

## min 166 (tramo 2: 119) · Tests después y signpost
- Batería definitiva informes/opus6/tests-despues.log: 27 archivos, todos OK, 0 fallos. Ninguno debilitado: test_board 47→54, test_match 15→17, tools/test_benchmark 17→30, nuevos test_poi (3) y test_signpost (4). (test_osint y el aumento de test_regions/test_runtime son de otras sesiones.)
- signpost.py: si falla Overpass en un destino, sigue con los demás y sale con código 1 listando los no buscados (test test_one_failed_destination_does_not_drop_the_others). En vivo: la consulta de Pouilly-sur-Loire falló 3 veces → sin verificar si el pueblo real habría salido.
- Paquetes de plataformas reconstruidos (tools/build_platform_packs.py, código 0). CHANGELOG +2 líneas.
- Informe actualizado a 52 fotos. Tanda 12 (127) todavía generando.
- Generador: `--kinds` (subconjunto de clases; test test_kinds_subset). Tanda 13 (131): --kinds city,mountain --per-kind 3, porque la 12 lleva 25 min sin una foto (las calles estrechas dependen de Overpass, saturado). tests-despues.log ampliado: test_benchmark 31 OK.

## min 175 (tramo 2: 128) · Tanda 13 puntuada (informes/opus6/grade-tanda13.txt; congeladas en answers13_registradas.json)
- 6/6 fotos (--kinds city,mountain, 7 y 8 tiradas). Clave: t01 Grand Junction (CO), t02 Swift Current (SK), t03 Puno (Perú; líder Bolivia, rango cubría Perú), t04 oeste de Mongolia, t05 Konya, t06 Volos.
- Rango media 6/6. Sin puntos ('YAŞAR APT.' y el cartel de obra griego no nombran ciudad).
- **Acumulado: 58 fotos** (tandas 1–11 y 13). Punto alta 3/3, rango media 50/50, rango baja 5/5. Alta equivocadas 0. Liberados 0.
- Tanda 12 sigue atascada en 'narrow' (Overpass): pendiente. Tanda 14 (137, city+mountain) lanzada.

## min 191 · Tanda 14 puntuada (informes/opus6/grade-tanda14.txt; congeladas en answers14_registradas.json)
- 6/6 (city+mountain). Clave: t01 Aquisgrán, t02 Columbia Británica, t03 Bahía (Ipiranga: líder sur de Brasil, el rango cubría todo Brasil), t04 Apurímac (Perú), t05 Sinaloa (México; 'baja' continental), t06 Lincoln (NE).
- Rango media 5/5, baja 1/1. Sin puntos.
- **Acumulado: 64 fotos** (tandas 1–11, 13, 14). Punto alta 3/3, rango media 55/55, rango baja 6/6. Alta equivocadas 0. Liberados 0.

## min 192 · Tanda 12 puntuada (informes/opus6/grade-tanda12.txt; congeladas en answers12_registradas.json)
- 6/6 (terminó al fin: narrow 2/2 en 55 tiradas). Clave: t01 Sajalín, t02 Java oriental, t03 altiplano boliviano (Oruro), t04 Chile (Illapel/Coquimbo), t05 Michoacán ('baja' continental), t06 Aysén (Chile).
- Rango media 5/5, baja 1/1. Sin puntos.
- **Acumulado: 70 fotos** (tandas 1–14). Punto alta 3/3, rango media 60/60, rango baja 7/7. Alta equivocadas 0. Liberados 0.
- Tanda 15 (139, city+mountain) lanzada; si no llega a resolverse antes del minuto 215, queda pendiente.

## min 202 (fin del tramo 2) · Tanda 15 puntuada (informes/opus6/grade-tanda15.txt; congeladas en answers15_registradas.json)
- 6/6 (city+mountain). Clave: t01 **Bahía/Piauí, Brasil** (líder México; rango 'baja' latinoamericano lo cubría; punto bloqueado a 5252 km), t02 Michigan, t03 Ayacucho/Ica (Perú), t04 Arequipa (Perú), t05 Saskatchewan (sureste), t06 Nuevo México (líder Grandes Llanuras; rango cubría).
- Rango media 5/5, baja 1/1. Sin puntos.
- **Acumulado final: 76 fotos** (tandas 1–15). Punto alta 3/3, rango media 65/65, rango baja 8/8. Alta equivocadas 0. Liberados por la regla 0.

## TRAMO 3 · 2026-12-16T13:28:33Z
REANUDA3=1797427713 (la máquina se reinició otra vez entre tramos; el tramo 2 cerró en el minuto total 202). Minuto total = 202 + $(( ($(date +%s) - 1797427713) / 60 )). Objetivo: llegar a 240 con la Fase D (informe, tests, cierre).

## min 206 · Tramo 3
- Informe actualizado a 76 fotos: criterio (e) **no se cumple en proporción** (3/76 = 3,9 % frente a 1/24 = 4,2 %; sí en número, 3 frente a 1). Añadida la tabla de las 12 fotos con texto y el eslabón donde se rompió cada una (6 de 9 fallos: el negocio no está en ninguna fuente).
- Tras el reinicio, mis tests siguen OK: test_board 54, test_match 17, test_poi 3, test_signpost 4, test_benchmark 31.
- Tanda 16 (149, tres clases, --avoid) generándose.

## min 230 · Fase D
- Pasada final de tests (tests-despues.log, sección 'pasada final, tramo 3'): 28 archivos, todos OK.
- **signpost.py verificado en vivo**: con Overpass respondiendo, el anillo de Pouilly-sur-Loire da 199 aldeas y el sitio real de la tanda 1 t03 está a **103 m de Les Bertins**. Con `--road '^D ?2[0-9]$'` quedaba fuera porque la carretera es la **D 38** (y la N 151): mi lectura 'D 2x' estaba mal. Regla en judgment.md + CHANGELOG. Sin hacer: el ranking de las 199 aldeas.
- Informe completo: informes/opus6-informe.md (76 fotos; criterio (e) no se cumple en proporción).
- **Pendiente al cerrar**: la tanda 16 sigue generándose (1 foto; atascada en calles estrechas con Overpass). Comando: `uv run tools/make_blind_benchmark.py --per-kind 2 --seed 149 --max-tries 120 --out casos/opus6/tanda16 --key ~/.cache/opus6/key16.json --avoid ~/.cache/opus6/key*.json`. Al terminar: casos/opus6/tools/setup.sh casos/opus6/tanda16, resolver, congelar answers16_registradas.json y --grade.

## CIERRE · 2026-12-16T14:06:55Z
- Minuto total = 47 (tramo 1) + 155 (tramo 2: REANUDA 1797349718 → minuto 202) + 38 (tramo 3: REANUDA3 1797427713) = **240**.
- Resultado: 76 fotos nuevas en 15 tandas. Punto alta 3/3 (0, 1 y 0 m), rango media 65/65, rango baja 8/8. Alta equivocadas 0. Puntos liberados por la regla 0 (desarrollo 1/23, correcto). u1 resuelto (alta, check pass).
- Criterio (e) no se cumple en proporción: 3/76 = 3,9 % frente a 1/24 = 4,2 %.
- Pendiente con comando: tanda 16 (ver la entrada anterior), sigue en marcha con 1 foto. Ranking de las 199 aldeas de signpost para tanda 1 t03.
- Sin commit ni push.

## Después del cierre (2026-12-16T14:41:02Z)
- La tanda 16 terminó de generarse después del minuto 240: 5 fotos en casos/opus6/tanda16, clave en ~/.cache/opus6/key16.json. **Sin abrir ni resolver**; no cuenta en el informe. Siguiente paso: casos/opus6/tools/setup.sh casos/opus6/tanda16, resolver, congelar answers16_registradas.json y --grade.
