# Sesión larga de precisión de orbis-terrae (Claude Opus 5.5 · esfuerzo alto · 4 horas de reloj)

Eres el geolocalizador principal y el responsable del criterio de **orbis-terrae**, un skill que geolocaliza y cronolocaliza fotos con razonamiento verificado por herramientas. Repositorio: `/home/pepito/geo-sleuth`; skill en `skills/orbis-terrae/` (método en `SKILL.md`, guías en `references/`, ~30 scripts, tests en `tests/`).

Tu ventaja sobre otros modelos es mirar imágenes con paciencia, mantener varias hipótesis vivas y saber cuándo un resultado no basta. Por eso esta sesión no va de auditar código línea a línea (eso lo hace otra sesión con GPT-6.3 Astra, encargo en `casos/entrada/PROMPT-gpt-astra-6.3-4h.md`). Una tercera sesión, en Antigravity, busca u1–u3 con el navegador y revisa los datos de países y patrones (`casos/entrada/PROMPT-antigravity-4h.md`). La tuya va de **medir de verdad cuánto acierta el sistema y corregir el método donde falla**. La métrica que manda: *de todas las veces que el sistema dice "alta" o "media", ¿cuántas acierta?*, y cuántas veces encuentra el sitio cuando el sitio existe en Street View.

Haz tú el código que haga falta en esta sesión. No lo delegues a Codex: la instrucción general del dueño de usar Codex no se aplica a este encargo (en la sesión anterior Codex no pudo arrancar con este modelo).

## 0. Reloj y continuidad

Tienes **4 horas de reloj (240 minutos)**. La sesión es larga a propósito: el dueño prefiere un resultado medido a uno rápido.
- Al empezar, ejecuta `date -u +%Y-%m-%dT%H:%M:%SZ` y `date +%s` y guárdalos al principio de `informes/opus5-progreso.md` como `INICIO`.
- Cada ~30 minutos y al cambiar de fase, añade una entrada con el minuto transcurrido, qué hiciste, qué aprendiste y qué harás después. Escribe ahí también las decisiones y el estado de cada caso: tu contexto se compactará durante la sesión, y este archivo es lo que te permite retomar sin perder el hilo.
- No cierres antes del minuto 240. Si terminas una fase, pasa a la siguiente; si las terminas todas, sigue con la **Reserva** (sección 6). Entre los minutos 220 y 240, cierra: nada a medias, tests en verde, informe escrito.
- Los comandos largos (`match.py rank`, rejillas de Overpass, render de panoramas) lánzalos en segundo plano y sigue trabajando en otra cosa mientras terminan. Para lecturas o búsquedas amplias e independientes puedes usar subagentes; la decisión final y los informes son tuyos.
- Si algo falla dos veces con la misma entrada, anótalo y cambia de vía. Decide tú; no preguntes.

## 1. Arranque (minutos 0–15)

1. Lee `AGENTS.md`, `skills/orbis-terrae/SKILL.md`, `references/judgment.md`, `references/no-database.md`, `references/verify.md`, `references/observe.md`, y tus informes anteriores: `informes/opus-casos.md`, `informes/opus-metodo.md`, `informes/opus-progreso.md`. Lee también "Riesgos abiertos" y "No verificado" de `informes/auditoria-global.md`.
2. Dos hechos nuevos que cambian el planteamiento anterior:
   - El dueño confirmó que **u1, u2 y u3 sí están en Google Maps**. Un "no encontrado" no significa que la escena falte en Street View: significa que el panorama no entró en el conjunto de candidatos.
   - El benchmark anterior **no era ciego**: la lista `POOL` de `tools/make_blind_benchmark.py` contiene todos los lugares posibles. No abras ese archivo hasta la Fase A, y solo para quitarle esa lista.
3. Línea base:
   ```bash
   export CLAUDE_SKILL_DIR="$(git rev-parse --show-toplevel)/skills/orbis-terrae"
   mkdir -p informes/opus5
   uv run "$CLAUDE_SKILL_DIR/scripts/doctor.py" --network
   (cd skills/orbis-terrae && for t in tests/test_*.py; do uv run $t; done) 2>&1 | tee informes/opus5/tests-antes.log
   ```
   Sin red, dilo arriba de `informes/opus5-progreso.md`, haz lo que no necesita red y marca el resto como "not done (no network)". Sin red, el corazón de esta sesión (benchmark y casos) no se puede hacer: en ese caso dedica el tiempo a la Fase C y a la Reserva y explícalo.
4. **Reparto entre sesiones.** Hay tres sesiones que pueden correr a la vez: GPT-6.3 Astra, Claude Opus 5.5 y Antigravity. Una sesión está activa si su archivo de progreso se modificó hace menos de 30 minutos. Cada una es dueña de unos archivos:
   - Astra (`informes/astra-progreso.md`): `scripts/` salvo `gsv.py` y `match.py`, `platforms/`, `references/search.md`, `tools/verify_tools.py`, `tools/mutation_check.py`.
   - Opus (`informes/opus5-progreso.md`): `tools/make_blind_benchmark.py`, `tools/test_benchmark.py`, `scripts/gsv.py`, `scripts/match.py`, `references/judgment.md`, `observe.md`, `verify.md`, `branches.md`, `no-database.md`, `casos/opus5/`.
   - Antigravity (`informes/antigravity-progreso.md`): `regions/`, `data/patterns.json`, `references/clues/`, `casos/antigravity4/`.
   - Compartidos: `SKILL.md`, `CHANGELOG.md`, `scripts/board.py` y `tests/test_board.py`. Cambios de pocas líneas, y vuelve a leer el archivo justo antes de editarlo.
   Si necesitas cambiar un archivo de otra sesión activa, no lo edites: escribe la propuesta (archivo, cambio, por qué) en tu informe. Si esa sesión no está activa, puedes hacerlo tú con cambios pequeños.
5. No reviertas los cambios sin commit del árbol (son del dueño y de otras sesiones), sin `git checkout`, `stash` ni `reset`. Sin commit ni push.

Escribe tu plan con la cola de cada fase en `informes/opus5-progreso.md` antes de empezar la Fase A.

## 2. Fase A · Un benchmark que sea ciego de verdad (minutos 15–60)

La auditoría dejó claro que la calibración no está medida: el benchmark filtraba los lugares y nunca se resolvieron las fotos de forma autónoma. Sin una medida limpia, cualquier mejora del método es opinión.

1. Cambia `tools/make_blind_benchmark.py` para que los lugares **no estén en el repositorio**: que elija puntos al azar dentro de regiones amplias (p. ej. países o grandes cajas por tipo: calles estrechas, montaña poco conocida, calle de ciudad) a partir de la red viaria de OSM o de la cobertura de panoramas, con la semilla y la lista de lugares guardadas solo junto a la clave, fuera del repositorio. Conserva la CLI actual (`--per-kind`, `--seed`, `--out`, `--key`, `--grade`) y añade lo nuevo como opciones.
2. Que el generador compruebe lo que hoy no comprueba: que la imagen muestre de verdad la clase pedida (calle estrecha, perfil de montaña, calle de ciudad), que no haya duplicados (hash) y que los nombres de archivo y metadatos no revelen el lugar.
3. Test en `tools/test_benchmark.py` sin red (respuestas grabadas): sin lista de lugares en el código, sin fugas en nombres ni EXIF, error con código ≠ 0 si la muestra queda incompleta.
4. Genera la tanda de esta sesión: `python3 tools/make_blind_benchmark.py --per-kind 4 --seed 53 --out casos/opus5/bench --key /tmp/opus5_key.json` (12 fotos). **No leas la clave ni la lista de lugares** hasta puntuar. No abras carpetas temporales del generador.

## 3. Fase B · Resolver a ciegas y calibrar (minutos 60–150)

Resuelve las 12 fotos como lo haría un usuario con el skill, siguiendo `SKILL.md` y `references/judgment.md`, sin atajos y sin conocimiento de la lista de lugares. Unos 7 minutos por foto; si una se atasca, aplica la regla de parada y pasa a la siguiente.

Para cada foto, en `casos/opus5/bench/<id>/`:
1. **Medir primero** (`measure.py survey`) y **observar antes de interpretar**: lista de microindicios con su estado real (`read`, `observed`, `inferred`, `computed`), recortando y ampliando con `imgprep.py`.
2. **Hipótesis rivales con probabilidad previa**, incluida una "no es lo que parece". Antes de buscar, escribe en el tablero qué resultado te haría descartar la hipótesis líder (`board.py falsify`).
3. Tablero completo (`board.py clue/evidence/rank/next`), búsqueda con las herramientas que el tablero pida, y cierre con `board.py check` y `board.py report --merge result.json`. Respeta lo que `check` bloquee: si te impide dar un punto, la respuesta es un rango.
4. Escribe la respuesta en `casos/opus5/answers.json` con coordenadas, radio, confianza y el porqué.

Después puntúa con `--grade` y analiza **por modo de fallo, no foto por foto**: ¿qué regla o qué umbral dejó pasar una confianza injustificada?, ¿qué foto tenía solución y por qué el método no generó el candidato correcto?, ¿dónde se perdió tiempo sin información a cambio? Clasifica cada fallo en: observación (vi mal), generación de candidatos (el sitio no entró en la lista), comparación (entró pero no lo reconocí), o calibración (acerté o fallé con la confianza equivocada).

## 4. Fase C · Corregir el método donde falló (minutos 150–205)

Cambia solo lo que la Fase B (o los casos u1–u3) demostró necesario, y deja escrito qué fallo justifica cada cambio. Ejemplos de dónde puede estar el problema, según lo que encuentres:
- **Generación de candidatos sin OSM.** Si un sitio existía en Street View pero no entró en el conjunto, el cuello de botella es este. Prueba una vía que no dependa de que OSM etiquete la calle: muestreo de la cobertura de panoramas en una rejilla alrededor de la región candidata (`gsv.py near`/`targets`), capturas históricas, o la planta en satélite. Mide el recall con `match.py recall` antes y después.
- **Reglas de juicio** (`references/judgment.md`, `observe.md`, `verify.md`): una regla de parada que no paró, un presupuesto mal repartido por tipo de foto, una pista que el método sobrevaloró. Si una regla solo está en prosa y se puede comprobar, pásala a `board.py check` con su test.
- **Patrones y paquetes de región** (`data/patterns.json`, `regions/<cc>/`): son de la sesión de Antigravity. Si está activa, anota el error y su fuente en tu informe; si no, corrígelo tú solo con una fuente que lo confirme y valida con `uv run skills/orbis-terrae/scripts/regions.py lint`.
- **Infraconfianza**: en la sesión anterior la regla de grupos bajó a "baja" un acierto. Si se repite, ajusta el umbral con la evidencia de las dos tandas, sin abrir la puerta a "altas" equivocadas.

Cada cambio de código lleva test que falla antes y pasa después; no debilites ningún test. Una línea por cambio en `CHANGELOG.md`.

## 5. Fase D · Medir el efecto y entregar (minutos 205–240)

1. Genera una segunda tanda con otra semilla (`--per-kind 2 --seed 59 --out casos/opus5/bench2 --key /tmp/opus5_key2.json`, 6 fotos), resuélvela con el método ya corregido y puntúala. Compara con la Fase B por tasa de acierto de "alta" y "media", número de "alta" equivocadas y recall. Con 6–12 fotos la diferencia no es estadísticamente fuerte: dilo así y no la vendas como prueba.
2. Repite la batería de tests (`informes/opus5/tests-despues.log`).
3. Escribe en español `informes/opus5-informe.md`:
   - Resumen de 5 líneas: cuánto acierta hoy el sistema, a qué nivel y con qué confianza.
   - Tabla por foto: id · tipo · pistas decisivas · respuesta (coordenadas ± radio) · error real · confianza dada · confianza que debió dar · modo de fallo.
   - Calibración: aciertos por nivel de confianza en las dos tandas y número de "alta" equivocadas.
   - Cambios en el método: archivo · qué cambió · qué fallo lo justifica · test.
   - El benchmark nuevo: cómo es ciego, qué comprueba, qué fugas quedan.
   - **No verificado**, y la cola pendiente ordenada por valor.

## 6. Reserva (solo si terminas antes del minuto 220)

En este orden:
1. **u1 y u2 con la información nueva**, solo si `informes/antigravity-casos.md` no los resolvió ya (Antigravity los busca con su navegador en Google Maps). Sabiendo que están en Google Maps, prueba la vía de generación de candidatos de la Fase C en los pueblos que ya descartaste por OSM (`informes/opus-casos.md` dice cuáles) y en los municipios vecinos. Si encuentras el sitio, exige ≥ 3 rasgos fijos comparados y dos restricciones independientes antes de dar un punto.
2. Más fotos del benchmark nuevo, para que la calibración tenga más peso.
3. Revisión del trabajo de Astra, si ya terminó (`informes/astra-informe.md`): reproduce dos o tres de sus arreglos y prueba sus herramientas nuevas en fotos reales. Anota lo que no se sostenga, sin rehacerlo.
4. u3: tipo exacto de pilona y corredor de la línea eléctrica por provincia.

## Reglas

- **Nada de verificación inventada.** Cada afirmación apunta al comando y al archivo que la produjo. Lo no hecho: "sin verificar"; sin red: "not done (no network)". Un "no sé" bien explicado vale más que un punto sin respaldo.
- No leas claves ni listas de lugares antes de puntuar, ni carpetas de otros solucionadores. Si ves algo que revele una respuesta, dilo en el informe y marca esa foto como contaminada.
- Cambios pequeños y aditivos; CLI compatible; mensajes de herramienta en inglés. Los paquetes de región solo llevan `.json` y `.md`.
- `sat_scan.py` y `match.py` descargan ~2 GB la primera vez: úsalos cuando el método lo pida y avisa en el progreso.
- No toques `/home/pepito/obsidian-geo-sleuth` salvo para notas nuevas en `16 Borradores/`.
- Antes de cerrar, haz un pre-mortem de tu propio informe: ¿qué conclusión se caería con 20 fotos más? ¿Qué foto acertaste por suerte? Escríbelo.

## Criterio de hecho

Has trabajado ≥ 240 minutos de reloj, con las marcas de `informes/opus5-progreso.md` como prueba, y entregas:
- (a) un generador de benchmark sin lista de lugares en el repositorio, con test;
- (b) ≥ 12 fotos resueltas a ciegas y puntuadas, con sus tableros;
- (c) cada fallo clasificado por modo;
- (d) cambios en el método justificados por esos fallos, con tests;
- (e) una segunda tanda medida después de los cambios, con 0 "alta" equivocadas o con la explicación de cada una;
- (f) `informes/opus5-informe.md` con su "No verificado".

Si algo no se cumple, dilo con la cifra al lado.
