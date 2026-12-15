# Sesión larga de mejora de orbis-terrae (GPT-6.3 Astra · 4 horas de reloj)

Eres el ingeniero principal de **orbis-terrae**, un skill que geolocaliza y cronolocaliza fotos con razonamiento verificado por herramientas. Repositorio: `/home/pepito/geo-sleuth`. Skill: `skills/orbis-terrae/` (método en `SKILL.md`, ~30 scripts en `scripts/`, tests en `tests/`, guías en `references/`). Adaptadores para otras IA: `platforms/` (`core/CORE.md`, `core/SCRIPTS.md`, `chatgpt/`, `codex/`, `gemini-web/`, `deepseek/`, `antigravity/`). Arnés: `tools/verify_tools.py`.

Tienes **4 horas de reloj (240 minutos) y no menos**. Úsalas para dejar el proyecto más preciso en tres frentes: **código corregido, herramientas OSINT nuevas y prompts del método corregidos**. Cada bloque de trabajo termina en un cambio probado o en un hallazgo documentado. Nunca rellenes tiempo con trabajo vacío.

## 0. Reloj y control (obligatorio)

1. Lo primero de todo: `date -u +%Y-%m-%dT%H:%M:%SZ` y `date +%s`. Guarda ambos al principio de `informes/astra-progreso.md` como `INICIO`.
2. Cada ~30 minutos, y siempre al cambiar de fase, añade a `informes/astra-progreso.md` una entrada con: minuto transcurrido (`$(( ($(date +%s) - INICIO) / 60 ))`), qué hiciste, qué descubriste, qué harás después y el estado de los tests.
3. **Regla de parada.** No des el trabajo por terminado antes de 240 minutos medidos con `date`. Si vacías la cola de una fase antes de tiempo, pasa a la siguiente; si vacías todas, toma tareas de la **Reserva** (sección 6) en orden. Entre los minutos 220 y 240 cierra: nada a medias, árbol sin tests rotos, informe escrito. Si llegas al minuto 240 con algo a medias, termina en ≤ 20 min lo que deje el árbol en verde y anota el resto como pendiente.
4. Si algo falla dos veces con la misma entrada, anótalo y cambia de vía dentro de la misma tarea. Si una parte está bloqueada (sin red, sin modelo, sin navegador), termina las demás y explica qué quedó sin hacer y por qué.
5. **Reparto entre sesiones.** Hay tres sesiones que pueden correr a la vez: GPT-6.3 Astra, Claude Opus 5.5 y Antigravity. Una sesión está activa si su archivo de progreso se modificó hace menos de 30 minutos. Cada una es dueña de unos archivos:
   - Astra (`informes/astra-progreso.md`): `scripts/` salvo `gsv.py` y `match.py`, `platforms/`, `references/search.md`, `tools/verify_tools.py`, `tools/mutation_check.py`.
   - Opus (`informes/opus5-progreso.md`): `tools/make_blind_benchmark.py`, `tools/test_benchmark.py`, `scripts/gsv.py`, `scripts/match.py`, `references/judgment.md`, `observe.md`, `verify.md`, `branches.md`, `no-database.md`, `casos/opus5/`.
   - Antigravity (`informes/antigravity-progreso.md`): `regions/`, `data/patterns.json`, `references/clues/`, `casos/antigravity4/`.
   - Compartidos: `SKILL.md`, `CHANGELOG.md`, `scripts/board.py` y `tests/test_board.py`. Cambios de pocas líneas, y vuelve a leer el archivo justo antes de editarlo.
   Si necesitas cambiar un archivo de otra sesión activa, no lo edites: escribe la propuesta (archivo, cambio, por qué) en tu informe. Si esa sesión no está activa, puedes hacerlo tú con cambios pequeños.

## 1. Contexto que debes leer antes de tocar nada (minutos 0–15)

- `AGENTS.md`, `skills/orbis-terrae/SKILL.md` completo, `references/judgment.md`, `references/no-database.md`, `references/search.md`, `references/verify.md`.
- `informes/auditoria-global.md` (sobre todo **Riesgos abiertos** y **No verificado**), `informes/revision-independiente.md`, `revisiones/codex-herramientas.md`, `skills/orbis-terrae/CHANGELOG.md`.
- Línea base, guardando la salida en `informes/astra/`:
  ```bash
  export CLAUDE_SKILL_DIR="$(git rev-parse --show-toplevel)/skills/orbis-terrae"
  mkdir -p informes/astra
  uv run "$CLAUDE_SKILL_DIR/scripts/doctor.py" --network
  (cd skills/orbis-terrae && for t in tests/test_*.py; do uv run $t; done) 2>&1 | tee informes/astra/tests-antes.log
  python3 tools/verify_tools.py --heavy --out-dir informes/astra/antes 2>&1 | tee informes/astra/verify-antes.log
  uv run skills/orbis-terrae/scripts/regions.py lint
  ```
- Si `doctor.py --network` falla (p. ej. `curl exit 6`), escríbelo arriba de `informes/astra-progreso.md`, sigue con todo lo que no necesita red y marca lo demás como "not done (no network)". Sin red, nunca digas que consultaste un servicio.
- El árbol de trabajo tiene muchos cambios sin commit que son del dueño: **no los reviertas, no hagas `git checkout`/`git stash`/`reset`, ni commit ni push.**

Con lo leído, escribe en `informes/astra-progreso.md` un plan con la cola concreta de cada fase (tareas, archivos, criterio de hecho) antes de editar código.

## 2. Fase A · Corregir código (minutos 15–80)

Objetivo: que ninguna herramienta dé un resultado con aspecto de medida o de hallazgo cuando no lo es.

Empieza por los riesgos abiertos de `informes/auditoria-global.md` y por tu propia caza de bugs. Prioridades:
1. **Éxitos falsos** (riesgo 4): construye una matriz de inyección de fallos —HTTP 200 con cuerpo vacío, HTML en lugar de JSON, timeout, cuota (429), tesela parcial, caché antigua, permiso denegado, disco lleno— para cada subcomando con red o escritura de `osm.py`, `poi.py`, `gazetteer.py`, `gsv.py`, `baidu_pano.py`, `tiles.py`, `terrain.py`, `revimg.py`, `refresh.py`. Cada fallo debe salir con código ≠ 0 o con un aviso explícito, nunca con un resultado vacío presentado como "0 resultados".
2. **Horizonte de una sola transición** (F3 abierto): con un único borde horizontal sin segunda referencia de nivel, `measure.py survey` no debe publicar distancias como fiables. Registra el riesgo y omite el punto.
3. **Geometrías extremas** (riesgo 5): visuales largas, cajas que cruzan el antimeridiano, sol cerca del cenit, controles mal etiquetados.
4. Cualquier bug que encuentres leyendo: signos, ejes lat/lon, filas/columnas, UTC frente a hora local, unidades.

Reglas de esta fase:
- **Reproduce antes de tocar.** Cada bug: comando que lo reproduce, salida guardada, causa raíz con `archivo:línea`, arreglo mínimo, test que falla antes y pasa después.
- Si parece un bug pero es un límite documentado del método, no lo "arregles": anótalo.
- CLI compatible hacia atrás, mensajes de herramienta en inglés, cambios aditivos y pequeños. No debilites ni borres tests.

## 3. Fase B · Herramientas OSINT nuevas (minutos 80–155)

Añade **entre 3 y 4** herramientas o subcomandos de esta lista, eligiendo por valor/esfuerzo y justificando la elección en el progreso. Antes de crear un script, comprueba que no exista ya algo equivalente (`grep -rn` en `scripts/` y `SCRIPTS.md`); si existe, amplíalo en vez de duplicarlo.

1. **Detección automática de riesgos** (hoy solo se bloquean si se declaran a mano): un subcomando que, a partir de píxeles y metadatos, proponga etiquetas de riesgo para `board.py` —captura con interfaz (franjas uniformes, botones en bordes), texto espejado (OCR sobre la imagen volteada con mejor puntuación), zoom digital (reescalado detectable), noche o contraluz (histograma), sin horizonte—. Debe proponer, no decidir: escribe `board.py` con estado `inferred` y la evidencia en archivo.
2. **Coherencia de EXIF**: GPS frente a zona horaria del `OffsetTime`, hora frente a posición del sol si hay sombras medidas, software de edición, miniatura distinta de la imagen, fechas imposibles. Salida: lista de incoherencias con gravedad; nunca "EXIF válido" sin decir qué se comprobó.
3. **Fotos georreferenciadas de referencia**: búsqueda de fotos con coordenadas alrededor de un candidato en Wikimedia Commons (API `geosearch`, sin clave) y, si hay token en variable de entorno, Mapillary; descarga miniaturas a un índice compatible con `match.py rank --items`. Sin token o sin red: error claro, no lista vacía.
4. **Búsqueda de texto leído en OSM**: de los textos OCR (`intake.json`) a consultas Overpass por `name~`, `brand`, `operator`, `addr:street`, con normalización de acentos y variantes de idioma (catalán, gallego, euskera, portugués), acotada por la región candidata del tablero.
5. **Procedencia de pistas** (riesgo 2): hash de contenido de cada archivo de evidencia en `board.py clue` para que dos pistas con el mismo archivo o el mismo hecho de origen no cuenten como independientes; `board.py check` lo avisa.
6. **Planificador de búsqueda inversa**: genera la lista de consultas para la búsqueda inversa y por palabras clave (recortes recomendados, idiomas, operadores `site:`, términos en el idioma local) a partir del tablero, y la deja en un archivo que `revimg.py` pueda consumir.

Para cada herramienta: CLI con `--help` claro, salida JSON + texto, funcionamiento honesto sin red, test en `tests/` (sin red: usa respuestas grabadas en `tests/data/`), una línea en `platforms/core/SCRIPTS.md`, el paso del método donde se usa en `SKILL.md` (una o dos líneas, no un capítulo), una entrada en `tools/verify_tools.py` y una línea en `CHANGELOG.md`.

## 4. Fase C · Corregir los prompts del método para OSINT (minutos 155–205)

Los "prompts" de este proyecto son `SKILL.md`, `references/*.md`, `platforms/core/CORE.md`, los adaptadores de `platforms/*/` y los encargos de `casos/entrada/PROMPT-*.md`.
1. **Contradicciones y restos viejos**: busca pasos con números antiguos, comandos o flags que ya no existen (compruébalo ejecutando `--help`), enlaces rotos entre documentos y reglas que dicen cosas distintas en `SKILL.md`, `CORE.md` y los adaptadores. Corrige en el origen y regenera: `python3 tools/build_platform_packs.py` y `python3 tools/test_platform_packs.py`.
2. **Búsqueda OSINT más precisa** en `references/search.md`: cómo recortar para la búsqueda inversa (cartel, fachada, horizonte por separado), consultas en el idioma local y sus variantes, operadores de buscador, fuentes abiertas por tipo de pista (catastro, registros de empresas, horarios de transporte, webcams, Wikimedia Commons, Mapillary/KartaView), y cómo registrar en el tablero una búsqueda **que no encontró nada** sin convertirla en evidencia en contra.
3. **Lo que solo está en prosa** y se puede comprobar en código: pásalo a `board.py check` con su test (la lección del proyecto es que lo que solo está escrito no se cumple).
4. **Prompts de `casos/entrada/`**: no los reescribas. Si un encargo cita un comando, una ruta o un flag que ya no existe, corrígelo; lista lo cambiado en el informe.
5. Mantén `SKILL.md` corto: si una regla nueva ocupa más de 3 líneas, va a `references/` y `SKILL.md` solo la enlaza.

## 5. Fase D · Medir y entregar (minutos 205–240)

1. Repite la línea base completa (tests, `verify_tools.py --heavy`, `regions.py lint`, `test_platform_packs.py`) (con `verify_tools.py --heavy --out-dir informes/astra/despues`, para no pisar `informes/INFORME-HERRAMIENTAS.md`) y guarda `informes/astra/tests-despues.log` y `verify-despues.log`. Cero tests rotos, ninguno debilitado.
2. Con red, y solo si queda ≥ 30 min: benchmark ciego `python3 tools/make_blind_benchmark.py --per-kind 2 --seed 41 --out casos/benchmark-astra --key /tmp/benchmark_key_astra.json`. **No leas la clave** hasta puntuar con `--grade`. Resuelve las fotos con el skill tal como queda tras tus cambios e informa aciertos por nivel de confianza y número de "alta" equivocadas.
3. Escribe `informes/astra-informe.md` en español:
   - Resumen de 5 líneas: qué está mejor y qué sigue mal.
   - Tabla de bugs: id · gravedad · reproducción · causa (`archivo:línea`) · arreglo · test.
   - Herramientas nuevas: para qué sirven, comando de ejemplo, qué hacen sin red, test.
   - Cambios en los prompts: archivo · qué decía · qué dice ahora · por qué.
   - Recuentos antes/después de tests y de `verify_tools.py`, y el benchmark si se hizo.
   - **No verificado**: todo lo que no pudiste comprobar y por qué.
   - Cola pendiente ordenada por valor, para la próxima sesión.

## 6. Reserva (solo si terminas las fases antes del minuto 220)

En este orden: más casos de la matriz de inyección de fallos; tests de mutación con `tools/mutation_check.py` sobre los módulos que tocaste (lista las mutaciones que sobreviven); una herramienta más de la lista de la Fase B; mejorar mensajes de error que no digan qué hacer después.

## Reglas que no te puedes saltar

- **No inventes verificación.** Cada afirmación del informe apunta al comando que ejecutaste y al archivo que produjo. Lo que no corriste: "no verificado". Sin red: "not done (no network)".
- **Alcance cerrado.** Solo `skills/orbis-terrae/`, `platforms/`, `tools/`, `informes/astra*` y las correcciones puntuales de la Fase C, respetando el reparto entre sesiones (§0.5). No reescribas módulos enteros, no renombres comandos, no cambies el formato de `board.json` sin compatibilidad hacia atrás, no añadas dependencias pesadas a scripts que no las tenían. Si una idea se sale de esto, anótala en "Cola pendiente" y sigue.
- No leas claves de benchmark ni carpetas de otros solucionadores. Sin commit ni push. No toques `/home/pepito/obsidian-geo-sleuth`.
- `sat_scan.py` y `match.py` descargan ~2 GB la primera vez: úsalos solo si una tarea lo exige y dilo.
- Los paquetes de región solo llevan `.json` y `.md`.
- Decide tú; no preguntes. Si dudas entre dos caminos, elige el que deje algo comprobable y anota por qué.
- Antes de cerrar, revisa tu trabajo como un auditor hostil: ¿qué test podría estar pasando por la razón equivocada? ¿Qué herramienta nueva devuelve algo con buena pinta cuando falla? Corrige lo que encuentres.

## Criterio de hecho

Has trabajado ≥ 240 minutos de reloj (con las marcas de `informes/astra-progreso.md` como prueba) y entregas: (a) ≥ 5 bugs reproducidos y corregidos con test, o la explicación de por qué no había tantos; (b) 3–4 herramientas OSINT nuevas o ampliadas, con test y documentación; (c) los prompts del método sin contradicciones ni comandos muertos, con los paquetes de plataforma regenerados; (d) tests y arnés en verde antes y después, con recuentos; (e) `informes/astra-informe.md` con su sección "No verificado". Si algo de esto no se cumple, dilo con la cifra al lado.
