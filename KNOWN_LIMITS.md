# Orbis Terrae (motor orbis-terrae v2.2): límites conocidos y estimaciones

Fecha: 2026-12-12 (fusión de la PR #6 en master, `6d0d4ba`).

Este documento separa lo **medido** (hay un comando o un test detrás) de lo **estimado** (es juicio, sin medición). La v2.2 **no se ha probado con fotos reales de principio a fin**: el banco de pruebas y las pruebas a ciegas se cancelaron. Por eso no existe ninguna cifra medida de precisión de geolocalización.

## 1. Qué está medido

| Medida | v2.1 | v2.2 | Cómo se midió |
|---|---|---|---|
| Tests automáticos | 231 | 409 (todos en verde) | `for t in tests/test_*.py; do uv run $t; done` |
| Bugs corregidos con test de regresión | — | 53 en el núcleo y los datos (39 en la auditoría + 8 y 6 en la revisión cruzada final), más los de las revisiones del intake (PR #2) y de los patrones (PR #1) | un test que falla antes del arreglo y pasa después |
| Packs de región | 18 | 34 | `regions.py list` |
| Packs con tablas de búsqueda | 11 | 30 | ídem |
| Claves en tablas de búsqueda (matrículas, prefijos, códigos postales) | 1.797 | 17.910 | conteo de `entries` en `regions/*/data/*.json` |
| Casos de test de los packs resueltos sin `--country` (449 casos) | 31 % (140) | 100 % (449) | `regions.lookup` de cada versión sobre los mismos casos |
| Precisión por país de esas respuestas (fracción de coincidencias que son del país correcto) | 33 % | 24 % | ídem |

Cómo leer las dos últimas filas:
- El 100 % es **circular**: esos casos los escribieron las mismas personas que hicieron las tablas. Prueba que las tablas responden a lo que se diseñó, no que acierten en fotos reales.
- La precisión **baja** de 33 % a 24 % porque, con más países, un mismo valor casa con más tablas: un código postal de 5 dígitos encaja en FR, DE, IT, ES, PL, UA, ID, BR, US y MX. Sin `board.py country <cc>`, un valor suelto da varias hipótesis. El board las conserva todas, pero hay que fijar el país en cuanto se pueda.

## 2. Estimaciones (no medidas)

- **Fotos con texto legible** (teléfono, código postal, matrícula) de un país que la v2.1 no cubría (FR, DE, IT, PL, PT, GB, BR, AR, RU, UA, AU, IN, ID, US, CA, MX, TH, PH, VN, ZA): es donde más mejora. La v2.1 no tenía tabla para esos países. La v2.2 llega a la región o provincia con una sola lectura y, con `intake.py` + `board.py ingest`, lo hace sola. **Estimación:** el acierto a nivel de región en este tipo de fotos pasa de bajo a alto, siempre que el OCR lea bien el texto. Es la parte que más se acerca a la "mejora enorme" que se pedía.
- **Fotos sin texto** (paisaje, calle genérica): la mejora viene de los bugs corregidos (geometría, sol, pose, terreno, escaneo de satélite) y del catálogo de patrones visuales. **Estimación:** mejora moderada, quizá entre un 0 % y un 15 % más de aciertos a nivel de país o región. Puede ser menos, porque depende sobre todo del modelo que use la skill y no de los scripts.
- **Fiabilidad** (menos respuestas falsas con mucha confianza): **estimación** de una mejora clara. Varios de los bugs corregidos producían respuestas incorrectas sin ningún aviso:
  - pruebas en contra contadas como apoyo;
  - respuesta principal dentro de una zona descartada;
  - `+44 20` leído como Erzurum;
  - horizonte con el signo al revés;
  - bordes del escaneo perdidos.
- **No puedo dar un porcentaje global** sin banco de pruebas. Cualquier cifra del tipo "x % mejor" sin medir sería inventada.

## 3. Dónde puede seguir fallando

### 3.1 Sin probar con fotos reales
- Nadie ha ejecutado el flujo completo con fotos reales: intake → board → escaneo → confirmación → informe.
- La búsqueda inversa (Yandex y Baidu con Chrome/Playwright) no se probó en esta sesión. La nube no tiene acceso a esos sitios.
- Los modelos de `match.py` y `sat_scan.py` (DINOv2, CLIP) tampoco se probaron aquí con imágenes reales. Solo los tests unitarios.

### 3.2 Servicios externos frágiles
- `revimg.py` raspa páginas de Yandex, Baidu y Bing. Si cambian su HTML o bloquean el navegador automático, la búsqueda inversa deja de funcionar. El informe lo marca como fallo, no como "sin resultados".
- Google Lens solo está disponible si hay una herramienta de navegador en la sesión.
- Overpass (OSM), Nominatim y las teselas de satélite tienen límites de uso. Los paquetes de Street View de Baidu interpretan un límite de uso como "no hay cobertura" (`baidu_pano.py near_bdmc`).
- `_net.py`: si `GEO_PROXY` no está definido, se ignora `HTTPS_PROXY`. Detrás de un proxy obligatorio (empresas, algunos entornos en la nube) fallan todas las descargas.

### 3.3 OCR y pistas de texto (falsos positivos)
- El OCR de escrituras no latinas (cirílico, tailandés, árabe…) depende de que Tesseract tenga instalados esos idiomas. Si no los tiene, esas líneas no se leen.
- Ya se corrigieron estos falsos positivos:
  - precios y horas leídos como teléfonos;
  - "Check.in" tomado como dominio;
  - "Fr." en horarios alemanes leído como franco suizo;
  - "2024 р." leído como rublos;
  - 元 atribuido solo a China.

  Quedan casos raros parecidos. Por eso las pistas de texto entran como hipótesis con tope de peso y nunca excluyen candidatos.
- `board.py apply` añade como candidato cada país que casa con una búsqueda cuando ya hay países en el board. Un código de matrícula de 2 dígitos puede añadir hasta 7 países.

### 3.4 Datos de regiones con dudas
Filas marcadas `"unverified": true` (fuente única o fuentes en conflicto):
- **MX:** prefijos LADA, 24 filas; varias listan dos estados porque las fuentes no coinciden.
- **AR:** prefijos, 16 filas.
- **US:** prefijos, 10 filas (overlays recientes vistos solo en Wikipedia).
- **IT:** códigos postales 8, matrículas 3, prefijos 2.
- **CN:** matrículas, 7 filas.
- **PL:** matrículas, 6 filas.
- **AU:** códigos postales, 5 filas.
- **RU:** matrículas, 2 filas.
- **ES:** prefijos, 2 filas.
- **ZA:** NL, sacada de la tabla.

Otras dudas por pack:
- **US, CA y MX:** las tablas administrativas se compilaron sin volver a comprobar la ortografía de OSM.
- **Varias fichas de `clues.md`:** citan Wikipedia sin haberla vuelto a consultar. Tienen fuerza débil o media y conviene revisarlas.
- **RU:** ahora se rechazan los códigos de 4 dígitos que empiezan por 8 (por ejemplo 8342, Saransk), porque no se distinguen de "8 + código". Es preferible no acertar a acertar mal.
- **RU/UA:** Crimea y Sebastopol aparecen dos veces a propósito, una por cada país, con la marca de territorio disputado. La matrícula 82 incluye también Kamchatka (código antiguo).
- **FR:** los fijos metropolitanos 01–05 no dan región, a propósito, porque Arcep eliminó la zonificación en 2023.
- **PT:** no tiene tablas de búsqueda, solo pistas.
- **ID:** los códigos postales solo usan el primer dígito, así que dan poca información.

### 3.5 Geometría y cálculo (errores pequeños conocidos)
- **Plano local** de `geo.py`, `pose.py`, `osm.py` y `board.py`: usa constantes ecuatoriales y se estira entre un 0,37 % (a 45°) y un 0,5 % (a 60°). Supone hasta ~0,15° de error de rumbo, por debajo del σ típico de 1°.
- **`terrain.py view`:** el panel renderizado y la foto usan proyecciones distintas, con ~30 px de desfase a 20° del centro (render de 1.400 px).
- **`pose.py`:** ignora la curvatura terrestre (~0,1° a 30 km).
- **Antimeridiano:** `geo.py dest` no envuelve la longitud, y los mosaicos DEM no cruzan el antimeridiano.
- **`sun.py when`/`street`:** etiquetan mal la hora en el día del cambio de horario (solo cerca de las 02:00). `compass --time 07:40+02:00` no admite un desfase UTC en la hora.
- **`geo.py frame --anchor` sin `:px=`:** termina con un error sin explicación.
- **GCJ-02:** se aplica también a Hong Kong, Macao y Taiwán, lo cual es discutible.

### 3.6 Board (sospechas no corregidas)
- `check` busca los archivos de exclusión respecto al directorio actual. Si se ejecuta desde otra carpeta, da un FAIL falso.
- Un candidato añadido a mano con otro alfabeto ("Shenzhen" frente a 深圳市) puede quedar penalizado por `apply` como si fuera "otro sitio".
- Las tablas de territorios y de lado de conducción solo conocen nombres en inglés y chino ("Francia" no se reconoce).
- La respuesta principal se elige de grueso a fino con empate exacto. Con 50,1 % frente a 49,9 %, solo compiten los hijos del primero, aunque el segundo sigue como alternativa.

### 3.7 Dependencia del modelo
- Las reglas duras más importantes están en código (`board.py`). Aun así, mirar la imagen, decidir el estado de cada pista y comparar con Street View depende del modelo que ejecute la skill. Con otros modelos (la PR #7 para Gemini, ChatGPT…) el resultado puede variar mucho, y eso no se ha medido.

## 4. Qué haría falta para medir de verdad
Un banco de fotos con licencia abierta y coordenadas conocidas, sin metadatos, ejecutado a ciegas con la v2.1 y con la v2.2. Se puntúa con la distancia al punto real (1/25/200/750/2.500 km), el acierto de país y la calibración del radio de error declarado. Se canceló en esta versión. Es el siguiente paso si se quiere una cifra real de mejora.

## 5. Versión pública de prueba para Gemini (12-12-2026)

La prerelease `v2.2-gemini-preview.1` reúne el núcleo de `master`, las adaptaciones de la PR #7 y este informe de la PR #8, sin fusionar esas dos PR en `master`.

**Comprobado en esta preparación:** los 409 tests del núcleo pasan al integrar las adaptaciones; los 34 packs pasan `regions.py lint`. Se genera el ZIP de Gemini y se comprueba su integridad, `SKILL.md` en la raíz, los nueve archivos de conocimiento, la presencia de los 34 países y de todas las claves de búsqueda. El exportador conserva también las reglas de formato de entrada, las advertencias de prefijos parciales y las licencias de las tablas; antes omitía esos datos en los archivos para chat. Estas comprobaciones validan el paquete, no la interpretación de Gemini.

**Pendiente:** instalar este paquete dentro de una cuenta real de Gemini desde Android o iPhone y resolver una foto real. Google documenta la importación de ZIP desde la web móvil; la app móvil aún no ofrece esa importación. Los pasos se han contrastado con su [ayuda oficial](https://support.google.com/gemini/answer/17094296?co=GENIE.Platform%3DAndroid).

**Dónde puede fallar más en Gemini:** la lectura de texto pequeño; la confusión entre países que comparten códigos o paisajes; la omisión de tablas si exceden el contexto disponible; y una conclusión demasiado precisa sin confirmación visual externa. Este paquete usa el método en modo chat y no ejecuta los scripts del núcleo. Los tests del núcleo no miden el acierto de ese modo.

**Estimación:** las fotos con texto legible o señales distintivas deberían ser más resolubles que los paisajes genéricos. No hay porcentaje medido para Gemini, ni se ha medido que la estimación del 0–15 % de la sección 2 se traslade a esta plataforma.

## 6. Cambio de nombre público

El repositorio público se llama ahora **Orbis Terrae** (`anapepitotuins71-boop/orbis-terrae`). La versión `v2.2-gemini-preview.2` actualiza el nombre de la skill de Gemini a `orbis-terrae`, el ZIP a `orbis-terrae-gemini-skill.zip` y los enlaces de descarga. El motor y sus tablas conservan el código de la v2.2; este cambio no aporta una medición nueva de precisión. Las limitaciones anteriores siguen vigentes.

## 7. Instalación móvil y nombre completo

La versión `v2.2-gemini-preview.3` cambia el nombre también en carpetas, plugin, instrucciones, tests y paquetes generados. Las adaptaciones y este informe se integran en `master` con esta publicación; las notas anteriores describen el estado de cada versión histórica.

Un usuario ha informado de que Gemini no reconoce el ZIP. La integridad del ZIP y su estructura eran válidas en las comprobaciones locales, pero no se ha determinado la causa del rechazo en esa cuenta. No se presenta la importación como verificada en Gemini.

Se añaden dos alternativas: una instalación por texto para crear una skill ligera o trabajar en el chat, y un `SKILL.md` único con el método y los nueve archivos de conocimiento integrados. El archivo completo conserva las tablas; la opción ligera no las incluye y lo indica. Una página móvil permite copiar las instrucciones con un botón, con selección manual si el navegador bloquea el portapapeles. La copia guardada en Gemini debe actualizarse desde Gemini; no se puede renombrar automáticamente desde este repositorio.

Las respuestas para móvil muestran primero lugar probable, confianza, hasta tres pistas y un solo siguiente paso. Esto simplifica la interacción; no aporta una medición de precisión. No se ha comprobado el resultado de la importación dentro de la cuenta del usuario.

La instalación guiada también ofrece ChatGPT, Claude, DeepSeek, Codex y Antigravity. Las opciones de chat no se presentan como instalaciones permanentes; las instrucciones distinguen Proyectos, Skills y repositorios. No se ha verificado la instalación dentro de las cuentas de esas plataformas.

Comprobación de esta publicación: 409 tests del núcleo y cinco pruebas de integración de paquetes en verde. La página se ha comprobado con Chromium en anchos de 320, 390, 430 y 1280 píxeles: selección de las seis IAs, copia al portapapeles, alternativa manual cuando el navegador lo bloquea, acceso sin JavaScript y descarga íntegra del archivo completo. Esto es una prueba de navegador, no una instalación en la app real de cada proveedor.


## 8. Sol, sombras y superficies: alcance y falsos positivos

Estas ampliaciones se prueban con datos sintéticos, referencias numéricas y regresiones del board. No añaden una medición de precisión con fotos reales. Los pesos de suelo y sombras son límites heurísticos de influencia, no probabilidades calibradas.

Validación de esta ampliación: 440 tests del núcleo (31 nuevos) y 5 pruebas de paquetes pasan; los 34 packs superan el lint. Se regeneran los paquetes y se comprueban los dos comandos nuevos desde el ZIP offline. También pasa la prueba móvil existente en Chromium para seis plataformas y cuatro anchos, portapapeles, alternativa manual, modo sin JavaScript y descarga íntegra.

### 8.1 Ecuación del tiempo y refracción

`sun.py` ya incorporaba ambos términos en la posición solar. Ahora expone `equation_of_time()` y `atmospheric_refraction()`, y `pos` informa sus valores junto a la elevación geométrica. Los tests comprueban valores de referencia, el signo de la ecuación del tiempo y la equivalencia entre instantes expresados con distintos desfases UTC. La aproximación y sus límites atmosféricos se describen en [NOAA](https://gml.noaa.gov/grad/solcalc/calcdetails.html).

- **Ecuación del tiempo:** confundir hora solar aparente, hora solar media, hora civil, longitud, huso y horario de verano produce horas falsas que pueden parecer compatibles. Este término no corrige un reloj de cámara mal ajustado. No se debe aplicar dos veces a `sun_position()`, que ya lo incluye.
- **Refracción:** supone una atmósfera estándar. Presión, temperatura, altitud, inversiones térmicas y espejismos pueden desplazar el sol aparente; cerca del horizonte el error aumenta. Un horizonte elevado por montañas o edificios no es el horizonte astronómico. El cálculo usa el centro solar; el borde difuso de una sombra no es una medida exacta de ese centro.

### 8.2 Estimación conjunta con dos o más sombras

`sun.py estimate` y `board.py sun` usan altura y longitud de cada sombra en unidades comunes, absolutas o relativas. La proporción debe proceder de geometría rectificada: contar píxeles de una altura vertical y de una sombra en perspectiva no da automáticamente una razón válida. Conocer sólo las alturas relativas de varios objetos, sin una escala comparable para sus sombras, no basta.

- **Falsos positivos físicos:** objetos inclinados, terreno en pendiente, escaleras, sombras proyectadas en paredes, penumbras, reflejos, iluminación artificial, sombras de otro objeto o montajes pueden imitar una posición solar. Una imagen invertida o un norte mal identificado altera los rumbos. Cerca del cénit, un rumbo de sombra muy corta es inestable.
- **Ambigüedad inevitable:** varias sombras simultáneas miden esencialmente una misma posición del sol. Pueden compartir soluciones en latitudes, fechas y horas diferentes; sin rumbo suelen quedar alternativas de mañana y tarde, y distintas estaciones pueden tener declinaciones parecidas. Repetir la misma sombra no reduce la incertidumbre. Una serie temporal sólo añade información si sus intervalos transcurridos se conocen y corresponde al mismo lugar.
- **Fecha y hora:** el año y los límites de búsqueda los aporta quien ejecuta el comando; no se infieren del sol. Con longitud conocida, fecha y hora se expresan en UTC. Sin longitud, se calcula hora solar media local con el meridiano de Greenwich como referencia astronómica: no se obtiene hora civil ni fecha UTC exacta, y la variación de declinación/ecuación del tiempo durante el desfase longitudinal queda aproximada. El rango de fechas cubre la primera observación; las siguientes pueden cruzar medianoche mediante `offset_minutes`.
- **Incertidumbre:** `height_error` y `length_error` son límites absolutos; `--tol` añade tolerancia angular y `bearing_error` acota el rumbo verdadero. Los rangos devueltos son envolventes de muestras compatibles, ampliadas media celda y recortadas al dominio buscado: no son intervalos estadísticos del 95 % ni garantías de cobertura continua. Las proyecciones por fecha pierden correlaciones; no se pueden combinar extremos arbitrarios. Una malla gruesa puede saltarse soluciones estrechas; se debe reducir sus pasos antes de concluir. Un resultado sin muestras compatibles no descarta países.
- **Board:** guarda el resultado completo como hipótesis `sun-estimate`. El peso conjunto queda entre 1/2 y 2 por candidato, también con varias pistas o apoyo heredado. No cuenta como verificación ni permite exclusión, aunque se intente registrar manualmente con estado `computed`. El comando no inventa límites geográficos de países a partir de sus capitales. La asignación de apoyo se hace después con `evidence`, conservando ese tope; recalcular el mismo archivo invalida su evidencia anterior.

Ejemplos y formato JSON: `skills/orbis-terrae/references/sun-ground.md` dentro del repositorio.

### 8.3 Catálogo de suelo y superficie

`data/ground.json` contiene regiones ilustrativas y contraejemplos. No identifica automáticamente materiales en una foto ni constituye un mapa exhaustivo. Las asociaciones geológicas se apoyan, entre otras fuentes, en [FAO para suelos ferrálicos](https://www.fao.org/4/Y1899E/y1899e08a.htm), [la revisión de lateritas de AFCAP](https://assets.publishing.service.gov.uk/media/57a089e040f0b652dd000450/Laterite-Final-AFCAPgen124-v140525.pdf) y [USGS para loess](https://www.usgs.gov/publications/loess-records). Las fuentes describen materiales y distribución; no validan los pesos geolocalizadores elegidos.

| Tipo | Fuerza / peso máximo individual | Falsos positivos y límites |
|---|---|---|
| Asfalto | Neutra / 1 | Uso mundial; árido, humedad, desgaste y reparaciones alteran su color. No identifica un país. |
| Tierra roja | Débil / 1,3 | También aparece en climas mediterráneos y templados; rellenos transportados, polvo de ladrillo, humedad y balance de blancos pueden imitarla. Color rojo no equivale a laterita. |
| Laterita | Débil / 1,5 | Arcilla roja, arenisca ferruginosa y relleno de carretera se parecen; existen depósitos antiguos bajo climas actuales distintos y material transportado. |
| Arena | Neutra / 1 | Playas, ríos, desiertos, canteras y obras en todo el mundo; arena importada o grava fina clara. No identifica una costa. |
| Nieve | Débil / 1,2 | Depende de mes y altitud; hay nieve en montañas tropicales. Nieve artificial, granizo, sal y sobreexposición pueden confundirse con ella. |
| Adoquín | Neutra / 1 | Centros históricos, calles reconstruidas y réplicas mundiales; piezas de hormigón imitan piedra y la piedra puede importarse. |
| Hormigón | Neutra / 1 | Material mundial; técnicas compartidas, asfalto claro, piedra caliza o polvo producen apariencias similares. |
| Césped | Neutra / 1 | Riego y césped artificial permiten superficies verdes en climas secos. Estación, siega, lluvia y edición del color dominan su aspecto. |
| Loess | Débil / 1,5 | Limo, arcilla clara, aluvión y polvo de obra se parecen. Se distribuye por varios continentes; la foto no demuestra granulometría ni origen eólico. |
| Grava volcánica | Débil / 1,5 | Se transporta para jardines y carreteras, lejos de volcanes; escoria industrial, carbón, árido basáltico y grava pintada pueden parecerse. USGS documenta estos [usos comerciales de la escoria volcánica](https://pubs.usgs.gov/circ/1368/C1368.pdf). |

`board.py ground` sólo añade apoyo a países ya presentes y citados en el catálogo; los demás mantienen peso 1, no se eliminan ni penalizan por ausencia. Los tipos ubicuos se registran sin alterar el ranking. Las pistas de suelo combinadas tienen un límite de 1,5 por candidato para evitar sumar tierra roja y laterita como pruebas independientes. `evidence --against` manual se limita a 1/1,5; `exclude` rechaza toda pista `ground`, incluso con estado `read` o `computed`. Repetir un tipo actualiza la pista, y repetir el comando tras añadir países permite puntuarlos sin duplicar evidencias.
