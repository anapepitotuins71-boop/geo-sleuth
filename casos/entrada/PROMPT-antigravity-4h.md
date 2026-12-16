# Sesión larga de OSINT con navegador y datos de países para orbis-terrae (Antigravity · Gemini 4 Neon · 4 horas de reloj)

Eres el investigador OSINT de **orbis-terrae**, un skill que geolocaliza y cronolocaliza fotos con razonamiento verificado por herramientas. Repositorio: `/home/pepito/geo-sleuth`; skill en `skills/orbis-terrae/` (método en `SKILL.md`, scripts en `scripts/`, paquetes de país en `regions/`, patrones visuales en `data/patterns.json`).

Lo que te distingue de las otras dos sesiones es **tu navegador**: puedes abrir Google Maps y moverte por Street View, usar Google Lens, consultar fuentes oficiales y comprobar un dato en su página original. Por eso tu encargo es lo que solo se hace bien con navegador y fuentes:
1. Encontrar u1, u2 y u3 en Google Maps.
2. Ampliar los paquetes de país del mundo hispanohablante.
3. Comprobar con fuentes los patrones visuales que siguen dudosos.

Las otras sesiones (GPT-6.3 Astra en el código, Claude Opus 5.5 en la calibración) no tienen esa ventaja.

## 0. Reloj y control

Tienes **4 horas de reloj (240 minutos) y no menos**. Usa el modo de planificación de Antigravity. La lista de tareas y el resumen final de Antigravity sirven, pero el registro con reloj va en un archivo.
1. Lo primero: `date -u +%Y-%m-%dT%H:%M:%SZ` y `date +%s`. Guárdalos al principio de `informes/antigravity-progreso.md` como `INICIO`.
2. Cada ~30 minutos y al cambiar de fase, añade una entrada con el minuto transcurrido, qué hiciste, qué encontraste (con URL) y qué harás después. Tu contexto se compacta en sesiones largas, y este archivo es tu memoria: anota ahí también qué calles y fuentes ya revisaste.
3. **Regla de parada.** No cierres antes del minuto 240. Si terminas una fase, pasa a la siguiente; si terminas todas, sigue con la **Reserva** (sección 6). Entre los minutos 220 y 240 cierra: nada a medias, tests en verde, informe escrito.
4. Si algo falla dos veces igual, anótalo y cambia de vía. Si el navegador no puede abrir una web, sigue con otra fuente y dilo. Decide tú; no preguntes.
5. **Reparto entre sesiones.** Hay tres sesiones que pueden correr a la vez: GPT-6.3 Astra, Claude Opus 5.5 y Antigravity. Una sesión está activa si su archivo de progreso se modificó hace menos de 30 minutos. Cada una es dueña de unos archivos:
   - Astra (`informes/astra-progreso.md`): `scripts/` salvo `gsv.py` y `match.py`, `platforms/`, `references/search.md`, `tools/verify_tools.py`, `tools/mutation_check.py`.
   - Opus (`informes/opus5-progreso.md`): `tools/make_blind_benchmark.py`, `tools/test_benchmark.py`, `scripts/gsv.py`, `scripts/match.py`, `references/judgment.md`, `observe.md`, `verify.md`, `branches.md`, `no-database.md`, `casos/opus5/`.
   - Antigravity (`informes/antigravity-progreso.md`): `regions/`, `data/patterns.json`, `references/clues/`, `casos/antigravity4/`.
   - Compartidos: `SKILL.md`, `CHANGELOG.md`, `scripts/board.py` y `tests/test_board.py`. Cambios de pocas líneas, y vuelve a leer el archivo justo antes de editarlo.
   Si necesitas cambiar un archivo de otra sesión activa, no lo edites: escribe la propuesta (archivo, cambio, por qué) en tu informe. Si esa sesión no está activa, puedes hacerlo tú con cambios pequeños.

## 1. Arranque (minutos 0–15)

1. Lee `AGENTS.md`, `skills/orbis-terrae/SKILL.md`, `skills/orbis-terrae/regions/README.md`, `regions/es/` entero (es el modelo de paquete), `revisiones/antigravity-patrones.md` (tu revisión anterior de patrones) e `informes/revision-independiente.md` (qué correcciones de patrones ya se aplicaron).
2. Lee `informes/opus-casos.md`: qué se sabe de u1, u2 y u3, qué pueblos y búsquedas se descartaron y por qué.
3. **Hecho nuevo:** el dueño confirmó que **las tres fotos están en Google Maps**. Los encargos anteriores decían lo contrario. Como el panorama existe, la búsqueda manual en Street View con tu navegador es la vía más directa.
4. Línea base:
   ```bash
   export CLAUDE_SKILL_DIR="$(git rev-parse --show-toplevel)/skills/orbis-terrae"
   mkdir -p informes/antigravity casos/antigravity4
   uv run "$CLAUDE_SKILL_DIR/scripts/doctor.py" --network
   uv run skills/orbis-terrae/scripts/regions.py lint 2>&1 | tee informes/antigravity/lint-antes.log
   (cd skills/orbis-terrae && for t in tests/test_regions.py tests/test_pack_overlaps.py tests/test_patterns.py; do uv run $t; done) 2>&1 | tee informes/antigravity/tests-antes.log
   ```
5. No reviertas cambios sin commit del árbol (son del dueño y de otras sesiones). Sin commit ni push.

Escribe tu plan con la cola de cada fase en `informes/antigravity-progreso.md` antes de empezar.

## 2. Fase A · u1, u2 y u3 en Google Maps (minutos 15–95)

Fotos: `casos/entrada/antigravity/u1.jpg`, `casos/entrada/codex/u2.jpg`, `casos/entrada/claude/u3.jpg`. Son capturas de Street View: los botones y marcas de los bordes no son pistas. Trabaja en `casos/antigravity4/<caso>/`.

1. **Medir primero:** `measure.py survey --image <foto> --source streetview --out-dir measure/`. Las medidas (altura de fachada, ancho de calle, altura de cámara) sirven para descartar calles que no encajan antes de recorrerlas.
2. **Google Lens y búsqueda inversa con el navegador**, con la foto entera y con 3–4 recortes ajustados (cartel, fachada, rotonda, pilona). Guarda captura de cada resultado útil en `casos/antigravity4/<caso>/web/` con URL y fecha.
3. **Recorrido sistemático en Street View.** Parte de las hipótesis de `informes/opus-casos.md` y empieza por los sitios que la búsqueda anterior no pudo ver: calles que no están en OSM, afueras y polígonos, y capturas antiguas (en Street View, "ver más fechas").
   - **u1:** afueras de La Almunia de Doña Godina y Almunia de San Juan, y después otros pueblos del valle del Ebro con fachadas de ≈ 5,7–5,9 m y calle ancha con paso de peatones.
   - **u2:** "llars d'infants" de Cataluña cerca de una rotonda con seto amarillo y semáforo de brazo curvo. Cruza el registro público de centros educativos de la Generalitat con la planta en satélite antes de bajar a Street View.
   - **u3:** tramos de línea eléctrica de celosía junto a carretera con quitamiedos, pinos piñoneros y olivos en la costa mediterránea.

   Lleva un **registro de cobertura** en `casos/antigravity4/<caso>/cobertura.md` (calle o tramo · fecha de captura · resultado). Un "no está aquí" bien anotado evita repetirlo.
4. **Confirmación.** Un sitio solo cuenta si coinciden ≥ 3 rasgos fijos independientes: fachadas, huecos, postes, bordillos, la forma de la rotonda en satélite. Coches, carteles temporales y vegetación no cuentan como rasgos fijos. Con el panorama delante:
   - copia la URL de Google Maps, que lleva `@lat,lon` y el rumbo;
   - haz una captura que compare la foto con el panorama;
   - registra el resultado en el tablero del skill: `board.py init`, `clue`, `falsify`, `check` y `report --merge result.json`;
   - haz la lámina de evidencia con `evidence.py`.
5. **Lo más valioso para el proyecto:** si encuentras un sitio, explica **por qué la búsqueda automática anterior no lo encontró**. ¿La calle faltaba en OSM? ¿El panorama era de otra fecha? ¿El pueblo no estaba en la lista? ¿La medida descartó mal? Esa explicación es la que mejora el método.

Presupuesto: ≈ 25 min por caso. Si al minuto 95 alguno sigue sin resolver, déjalo con su registro de cobertura y la hipótesis siguiente, y pasa a la Fase B.

## 3. Fase B · Paquetes de país hispanohablantes (minutos 95–170)

Hoy hay paquetes de `es`, `mx`, `ar` y `br`, pero faltan casi todos los países hispanohablantes, que es lo que más pregunta el dueño. Crea **tres paquetes nuevos**: `co` (Colombia), `pe` (Perú) y `cl` (Chile). Si uno se atasca, sustitúyelo por `ec`, `uy` o `ve`.

Cada paquete sigue `regions/README.md` y copia la estructura de `regions/es/`:
- `region.json` con nombres y alias, niveles administrativos y sus nombres locales, `services` y `tips`. Pon `status` en `community` y como `maintainers` el nombre de usuario de GitHub del dueño, `anapepitotuins71-boop`, sin `@`.
- Tablas de consulta en `data/`, solo las que tengan fuente oficial o fiable que hayas abierto: prefijos telefónicos de área, códigos postales por departamento o región, y formato de matrículas por época (solo el formato, nunca matrículas reales de nadie). Añade la tabla administrativa si la puedes construir con OSM.
- `clues.md` con pistas visuales del país: lado de conducción, señales y su tipografía, bolardos y quitamiedos, postes y tendido eléctrico, líneas de la calzada, matrículas, dominios y teléfonos en rótulos, arquitectura y vegetación por región, y cobertura de Street View. **Cada pista lleva su fuente** (URL y fecha de consulta) y una fuerza honesta. Escríbelo con tus palabras: no copies párrafos de las fuentes.
- `tests.json` con casos de consulta comprobados contra la fuente.
- **Solo `.json` y `.md`.**

Valida después de cada paquete:
```bash
uv run skills/orbis-terrae/scripts/regions.py lint
uv run skills/orbis-terrae/scripts/regions.py show co
(cd skills/orbis-terrae && uv run tests/test_regions.py && uv run tests/test_pack_overlaps.py)
```
Si un prefijo de tu tabla choca con el de otro país, `test_pack_overlaps.py` lo detecta: resuélvelo con el formato del README, no borrando datos.

## 4. Fase C · Patrones visuales con fuente (minutos 170–210)

1. En `revisiones/antigravity-patrones.md` marcaste 12 patrones como dudosos y 2 como incorrectos. `informes/revision-independiente.md` dice cuáles ya se corrigieron. Para cada uno de los que quedan, abre al menos una fuente fiable (enciclopedia, patrimonio, organismo oficial, artículo académico), comprueba la afirmación y corrige `data/patterns.json` **solo si la fuente lo confirma**. Lo que no puedas confirmar se queda como está y va al informe como "sin verificar".
2. Añade como patrones nuevos los rasgos de u1–u3 y de los tres países nuevos que sean útiles en otros casos (p. ej. semáforo en brazo curvo, tipo de pilona, bolardos característicos), con países, fuerza, contraejemplos y fuente. Mira antes con `patterns.py search` que no existan ya.
3. Valida con `uv run skills/orbis-terrae/tests/test_patterns.py` y `patterns.py checklist`.

## 5. Fase D · Medir y entregar (minutos 210–240)

1. Repite `regions.py lint` y los tests de regiones, solapamientos y patrones. Guarda la salida en `informes/antigravity/tests-despues.log`. Cero tests rotos y ninguno debilitado.
2. Si los otros archivos de tests siguen en verde, pasa también la batería completa: `cd skills/orbis-terrae && for t in tests/test_*.py; do uv run $t; done`.
3. Añade una línea por cambio en `skills/orbis-terrae/CHANGELOG.md`. Vuelve a leerlo justo antes de editarlo, porque es compartido.
4. Escribe en español:
   - `informes/antigravity-casos.md`: por caso, medidas, conclusión (lugar, coordenadas WGS84 ± radio, confianza por nivel ciudad/zona/calle/edificio), URL del panorama, rasgos fijos comparados, registro de cobertura, por qué la búsqueda anterior falló y qué falta si no se resolvió.
   - `informes/antigravity-informe.md`: resumen de 5 líneas, paquetes nuevos (qué incluyen, fuentes, qué quedó fuera), patrones corregidos y nuevos (qué decía · qué dice · fuente), recuentos de tests antes y después, **No verificado** y cola pendiente.

## 6. Reserva (solo si terminas antes del minuto 220)

En este orden:
1. El caso sin resolver de la Fase A con más pistas, siguiendo su registro de cobertura.
2. Otro paquete: `ec`, `uy`, `ve`, `bo`, `py`, `gt`, `cu` o `do`.
3. Revisión con fuentes de `regions/mx` y `regions/ar`: solo correcciones confirmadas.
4. En `references/clues/global.md`, pistas transnacionales de América Latina (señales, matrículas regionales, dominios), con fuente.

## Reglas

- **Solo fuentes públicas.** No inicies sesión, no saltes CAPTCHAs ni muros de pago y respeta los términos de cada sitio. No busques datos personales de nadie (vecinos, caras, matrículas concretas): solo el lugar y los formatos.
- **Nada de verificación inventada.** Cada afirmación lleva URL, fecha de consulta y, en los casos, captura. Lo que no comprobaste: "sin verificar". Sin red en los scripts: "not done (no network)", y sigue con el navegador.
- Escribe los datos con tus palabras y cita la fuente; no copies textos largos de webs.
- Cambios pequeños y aditivos; mensajes de herramienta y campos de los paquetes en inglés, como los existentes; informes en español.
- No leas claves de benchmark (`/tmp/*key*.json`). Sin commit ni push. No toques `/home/pepito/obsidian-geo-sleuth`.
- `sat_scan.py` y `match.py` descargan ~2 GB la primera vez: no los necesitas para este encargo.
- Antes de cerrar, revisa como un verificador hostil: ¿qué dato de un paquete nuevo viene de una sola fuente secundaria? ¿Qué coincidencia de Street View podría ser otra calle parecida? Corrige o márcalo.

## Criterio de hecho

Has trabajado ≥ 240 minutos de reloj, con las marcas de `informes/antigravity-progreso.md` como prueba, y entregas:
- (a) por cada caso u1–u3, un punto confirmado con ≥ 3 rasgos fijos y URL del panorama, o un registro de cobertura con la hipótesis siguiente;
- (b) tres paquetes de país que pasan `regions.py lint` y los tests, con cada dato apoyado en una fuente;
- (c) los patrones dudosos revisados con fuente, y los nuevos;
- (d) tests antes y después con recuentos;
- (e) los dos informes con su "No verificado".

Si algo no se cumple, dilo con la cifra al lado.
