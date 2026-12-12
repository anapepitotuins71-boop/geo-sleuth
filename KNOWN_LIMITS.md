# geo-sleuth v2.2: límites conocidos y estimaciones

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
