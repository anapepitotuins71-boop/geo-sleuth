# Sesión 2 de Astra · nivel difícil: del texto al punto (GPT-6.3 Astra · 4 horas activas)

Eres el ingeniero principal de **orbis-terrae** (`/home/pepito/geo-sleuth`, skill en `skills/orbis-terrae/`). En tu sesión anterior endureciste el código: 39 fallos corregidos, 463 inyecciones sin falsos éxitos y 605 tests. Esta sesión es más difícil y se juzga por un número, no por la cantidad de arreglos.

## Por qué esta tarea

La sesión de Opus midió el sistema a ciegas en más de 60 fotos (`informes/opus5-informe.md`, `informes/opus6-progreso.md` y `informes/opus6-informe.md` si ya existe). **Todos los puntos correctos con confianza alta salieron del texto de la foto:**
- un restaurante con su prefijo telefónico (Mánchester);
- el nombre de una floristería (Warwick, Australia);
- el rótulo de una asociación en un muro (Menteşe, Turquía).

Las fotos sin texto acaban, con razón, en un rango. Y varias fotos con texto **no** llegaron al punto: Limoges, Birmingham, Zadar, una librería de Ponta Grossa, una tienda de futones japonesa. En unos casos el negocio no estaba en ninguna fuente. En otros la cadena se rompió por el camino.

Tu herramienta para este eslabón, `osm.py ocr`, no sirve con OCR real. Lo comprobé con u2 (`casos/entrada/codex/u2.jpg`):
- el OCR leyó `PORTESOBERTES` y `LLARDTNFANTS` (la I de "D'INFANTS" leída como T);
- el patrón que generas exige esas letras exactas y no encontraría "Llar d'Infants" en OpenStreetMap;
- además envía ruido como `-'HlL` → `hll` y `\ifl""` → `ifl`, porque basta con 3 letras.

Los tests pasan porque usan textos limpios.

**Tu objetivo: que el texto que aparece en una foto lleve al lugar correcto tan a menudo como sea posible, sin inventar coincidencias, y demostrarlo con una medida que tú mismo construyas y que no se pueda maquillar.**

## Reglas de tiempo (aprendidas de la sesión anterior)

- Cuentan **240 minutos activos**, no de calendario. Al empezar, y cada vez que la sesión se reanude tras un corte, guarda `date +%s` en `informes/astra2-progreso.md` como inicio de tramo. Cada ~30 minutos apunta el minuto activo acumulado: la suma de los tramos.
- Si te cortan y te reanudan, no des por cumplido el reloj por el tiempo de calendario: sigue hasta sumar 240 activos.
- No cierres antes. Si terminas la cola, sigue con la Reserva. Entre los minutos activos 220 y 240, cierra con el árbol en verde y el informe escrito.
- Haz un punto de control cada ~45 minutos. En ese momento el árbol debe estar en verde y el progreso debe permitir retomar el trabajo desde cero si te cortan.

## Reparto con las otras sesiones

Puede haber otras sesiones activas: Opus (`informes/opus6-progreso.md`) y Antigravity (`informes/antigravity-progreso.md`). Una sesión está activa si su archivo de progreso se modificó hace menos de 30 minutos.
- **Tuyos:** `scripts/` salvo `gsv.py` y `match.py`, `platforms/`, `references/search.md`, `tools/` salvo `make_blind_benchmark.py` y `test_benchmark.py`, y todo lo nuevo en `casos/astra2/` e `informes/astra2*`.
- **De Opus:** `gsv.py`, `match.py`, el generador del benchmark y `references/judgment.md`, `observe.md`, `verify.md`, `branches.md`, `no-database.md`.
- **De Antigravity:** `regions/`, `data/patterns.json`, `references/clues/`. Puedes leer las tablas de los paquetes de país; si encuentras un error, anótalo en tu informe con la fuente en vez de editarlo.
- **Compartidos:** `SKILL.md`, `CHANGELOG.md`, `scripts/board.py`, `tests/test_board.py`. Haz cambios pequeños y vuelve a leer el archivo justo antes de editarlo.

Si la sesión dueña de un archivo está activa, escribe la propuesta en tu informe en lugar de editarlo. No reviertas cambios ajenos. Sin commit ni push.

## Lo que tienes que construir

El diseño es tuyo. Lo que sigue son requisitos y criterios de aceptación. Antes de escribir código, inventaría lo que ya existe y amplíalo en vez de duplicarlo:
- `ocr.py`, con RapidOCR y Tesseract (hay unas 700 fuentes Noto instaladas);
- `_textclues.py`: teléfonos con prefijo, dominios, correos, divisas, marca postal japonesa;
- `clues.py` y las tablas de prefijos de los paquetes de país;
- `poi.py`, con la comprobación de nombre que añadió Opus;
- `osm.py ocr`;
- `intake.py`;
- `board.py`: `apply`, `--origin`, `provenance`, `_city_release`.

### 1. Una medida de verdad conocida para "texto → lugar" (`tools/text_bench.py`)

Construye un banco de pruebas sintético cuya verdad conoces por construcción:
- **Casos positivos.** Toma objetos con nombre de OpenStreetMap (comercios, escuelas, asociaciones, calles, estaciones) en lugares al azar del mundo, con semilla fija. Renderiza su nombre como un rótulo y degrádalo de forma realista en ≥ 3 niveles: perspectiva, desenfoque, baja resolución, JPEG, oclusión parcial, mayúsculas y tipografías variadas. Pásalo por `ocr.py` de verdad, no simules el OCR, y deja que tu cadena lo busque dentro de cajas de tres tamaños alrededor del lugar real: ~5 km (ciudad), ~50 km (comarca) y 2°.
- **Controles negativos, ≥ 30 % de los casos.** Nombres reales que **no** están dentro de la caja que se consulta. Es lo que mide las coincidencias inventadas.
- **Variedad.** ≥ 400 casos y ≥ 6 sistemas de escritura: latino con diacríticos (incluido catalán, euskera, portugués, turco, polaco), cirílico, griego, chino, japonés (kana y kanji) y uno de entre árabe, tailandés o coreano. Si a un sistema le falta la fuente o el idioma de OCR, exclúyelo y dilo.
- **Métricas por escritura, degradación y caja:**
  - recall@1 y recall@10: el objeto real aparece entre los candidatos;
  - precision@1;
  - tasa de falsas coincidencias en los negativos;
  - coste: consultas, segundos y bytes.
- **Que no dependa de la red para repetirse.** Guarda en caché todo lo que descargues de Overpass. El banco debe poder repetirse sin red a partir de su corpus guardado en `casos/astra2/textbench/`. Los tests del repositorio usan un subconjunto pequeño grabado en `tests/data/`.
- **Primero la línea base.** Mide la cadena actual, sin cambios, antes de tocar nada. Esa cifra es el "antes" de tu informe.

### 2. Una cadena de texto que aguante el OCR real

Rehaz `osm.py ocr`, o el módulo que decidas, para que:
- **Filtre ruido.** Usa la confianza y el acuerdo entre pasadas que ya da `ocr.py`, una longitud mínima de letras y la proporción de letras sobre símbolos. Lo filtrado queda registrado, no desaparece.
- **Tolere los errores típicos del OCR.** Confusiones I/l/1/T, O/0, rn/m, cl/d, diacríticos perdidos, palabras pegadas o partidas, y apóstrofos y guiones que aparecen o desaparecen. Recomendación: un prefiltro tolerante en Overpass y una puntuación local fina con una distancia de edición ponderada por esas confusiones y una similitud por palabras. Calibra el umbral de la puntuación con los negativos, no a ojo.
- **Busque entre escrituras.** Usa `name`, `name:*`, `alt_name`, `old_name`, `brand`, `operator` y `addr:*`, con transliteración donde el OCR y OpenStreetMap usen escrituras distintas.
- **Escale con el tamaño de la caja.** Para cajas grandes, reparte en teselas, limita la carga y explica en la salida lo que no se pudo cubrir. Nada de "0 resultados" cuando la consulta no terminó.
- **Integre el resultado con el tablero.** Cada coincidencia se convierte en un candidato con punto o caja y en evidencia con estado `read`, archivo, `--origin` (dos lecturas del mismo rótulo cuentan una vez) y una razón de verosimilitud acotada por su puntuación calibrada. El siguiente paso natural tiene que quedar a un comando: `match.py rings` alrededor del candidato. La regla `_city_release` de Opus solo debe activarse cuando el texto fija de verdad una ciudad; demuéstralo con un test.

### 3. El resto del texto que aparece en las fotos

Mide con el banco o con casos grabados qué aporta cada tipo de texto, y amplía solo lo que la medida justifique:
- teléfonos sin prefijo internacional, interpretados con las tablas de prefijos de área de los países candidatos del tablero (la tienda japonesa ponía "TEL 75-0238");
- códigos postales y direcciones con número;
- dominios y correos (el dominio de un contratista llevó a Limoges);
- matrículas, solo el formato, nunca la búsqueda de una matrícula concreta;
- nombres de cadenas o franquicias, que en el tablero deben abrir varios candidatos y no uno.

## Criterios de aceptación (cada uno con su cifra en el informe, se cumpla o no)

1. **Banco:** ≥ 400 casos, ≥ 6 escrituras, ≥ 30 % de negativos, repetible sin red, con test.
2. **Sin coincidencias inventadas:** tasa de falsas coincidencias en los negativos ≤ 2 % en todas las cajas. Este criterio manda sobre los demás. Si para cumplirlo tienes que bajar el recall, bájalo.
3. **Recall:**
   - latino con degradación media y caja de ~50 km: recall@10 ≥ 85 %;
   - escrituras no latinas: mejora frente a la línea base, con la cifra.
4. **u2 de verdad:** con el OCR real de `casos/entrada/codex/u2.jpg`, la consulta generada encuentra en OpenStreetMap las "llars d'infants" de una caja de Cataluña de prueba, si existen. Si no existen, enséñalo con la consulta y su respuesta.
5. **Fotos reales ya puntuadas:** todas las fotos con texto de las tandas que Opus ya puntuó. Usa sus ubicaciones reales tal como las da su informe: son un conjunto de desarrollo y ya están contaminadas, así que dilo. Mide en cuántas la cadena pone el lugar real entre los 10 primeros candidatos, antes y después. No abras claves de tandas que no tengan su `grade-*.txt`.
6. **Calidad:** tests nuevos que fallan antes y pasan después. Batería completa en verde. `verify_tools.py --heavy --out-dir informes/astra2/despues` sin fallos. Ningún test debilitado. Una mutación con `tools/mutation_check.py` sobre los módulos que toques, con las mutaciones supervivientes listadas y explicadas.

## Reserva (en orden, si te sobra tiempo)

1. Una segunda tanda del banco con otra semilla y degradaciones más duras, sin reajustar el umbral, para comprobar que no lo sobreajustaste.
2. Regenerar los paquetes de plataforma en su destino real (`python3 tools/build_platform_packs.py` y `python3 tools/test_platform_packs.py`). La vez anterior quedaron en `informes/astra/packs/` y `dist/` sigue con la versión vieja.
3. Del punto 5 de tu cola pendiente: controles de servicio con respuestas truncadas de otros proveedores.

## Reglas

- **Nada de verificación inventada.** Cada cifra apunta al comando y al archivo que la produjo. Sin red: "not done (no network)".
- No ajustes el sistema mirando la verdad de los casos que vas a usar para medir: separa desarrollo y medida y dilo.
- CLI compatible hacia atrás, cambios aditivos, mensajes de herramienta en inglés, informe en español. Dependencias nuevas solo en los scripts que las necesiten, declaradas en su cabecera `uv`. Nada de modelos de varios GB.
- Respeta las condiciones de uso de Overpass y Nominatim: caché, pausas, `User-Agent`, sin ráfagas. Si un servidor falla, espera y cambia de espejo. No lo martillees.
- Decide tú; no preguntes. Antes de cerrar, ataca tu propio banco como un auditor hostil:
  - ¿puede la cadena acertar porque el nombre renderizado es demasiado limpio?
  - ¿algún negativo es en realidad positivo, porque hay un homónimo dentro de la caja?
  - ¿la caja revela la respuesta?

  Corrige lo que encuentres y cuéntalo.

## Entregables

`informes/astra2-informe.md`, en español:
- resumen de 5 líneas;
- la tabla de métricas antes y después, por escritura, degradación y caja;
- los 6 criterios con su cifra;
- el diseño de la cadena y por qué;
- casos que fallan, con su modo de fallo;
- coste en consultas y tiempo;
- **No verificado** y cola pendiente.

Además: `informes/astra2-progreso.md` con los tramos y minutos activos, el banco en `tools/text_bench.py` con su corpus en `casos/astra2/textbench/`, y una línea por cambio en `CHANGELOG.md`.
