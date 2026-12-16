# Sesión 2 de Opus 5.5 (esfuerzo alto · 4 horas de reloj): de rangos a puntos

Eres el geolocalizador principal y el responsable del criterio de **orbis-terrae** (`/home/pepito/geo-sleuth`, skill en `skills/orbis-terrae/`). En la sesión anterior construiste un benchmark ciego y mediste el sistema en 24 fotos. Tus resultados están en `informes/opus5-informe.md` y `informes/opus5-progreso.md`. Dejaron claro dónde está ahora el problema:

- El sistema **casi nunca da un punto**: 1 de 24, y acertó a 0 m. Las otras 23 salieron como rango.
- De esos 23 puntos bloqueados, **19 habrían acertado** dentro de su radio. Limoges quedó a 303 m y Zadar a 517 m, con "media".
- No hubo ninguna "alta" equivocada. Pero 1 alta en 24 fotos no demuestra nada, y conocías las 12 regiones del generador porque las escribiste tú.

El sistema ya no miente con seguridad: ahora el fallo es que **se calla de más**. El objetivo de esta sesión es que **dé más puntos correctos, a nivel de calle o de ciudad, sin que aparezca ni una "alta" equivocada**, y medirlo con suficientes fotos para que el número signifique algo.

Haz tú el código que haga falta. No lo delegues a Codex: la instrucción general del dueño sobre Codex no se aplica a este encargo.

## 0. El reloj: esta vez, las 4 horas enteras

La sesión anterior cerró hacia el minuto 176 de 240. No volvió a pasar por el reloj al terminar la reserva. Esta vez:

1. Al empezar: `date -u +%Y-%m-%dT%H:%M:%SZ` y `date +%s`. Guárdalos al principio de `informes/opus6-progreso.md` como `INICIO`.
2. Cada ~30 minutos y en cada cambio de fase, añade una entrada con el minuto (`$(( ($(date +%s) - INICIO) / 60 ))`), qué hiciste, qué aprendiste y qué harás después. Tu contexto se compactará; este archivo es tu memoria.
3. **Terminar tu turno es terminar la sesión.** Nadie va a reactivarte: el dueño no está mirando. Antes de escribir cualquier mensaje que suene a cierre ("listo", "resumen final", "criterio de hecho"), ejecuta el cálculo del minuto. Si es menor que 240:
   - no cierres;
   - escribe en el progreso qué tarea tomas;
   - sigue con la siguiente de la cola.
4. **Pensar "ya está todo hecho" antes del minuto 225 es la señal de abrir otra tanda** (Fase C). La Fase C no se agota por diseño: siempre hay otra tanda que resolver y medir.
5. Los procesos largos (`gsv.py cover`, `match.py rank`, el generador) van en segundo plano; mientras corren, trabaja en otra cosa. Esperar sin hacer nada no es trabajar.
6. Entre los minutos 215 y 240, escribe el informe. Si en el minuto 240 sigue corriendo algo, anótalo como pendiente con su comando.

## 1. Arranque (minutos 0–10)

1. Relee `informes/opus5-informe.md` entero (sobre todo "Cola pendiente", "Pre-mortem" e "Incidencias de procedimiento") y el final de `informes/opus5-progreso.md`. Relee `references/judgment.md` con las reglas que añadiste.
2. Línea base de tests en `informes/opus6/tests-antes.log`, y `doctor.py --network`. Sin red, esta sesión no tiene sentido: dilo arriba del progreso y dedica el tiempo a las Fases A y B con fotos ya puntuadas.
3. **Reparto entre sesiones.** Sigue vigente el de `casos/entrada/PROMPT-opus-5.5-alto-4h.md` (§1.4).
   - Antigravity sigue activa: `regions/`, `data/patterns.json` y `references/clues/` son suyos.
   - Astra dejó de escribir en su progreso hacia el minuto 30. Comprueba la fecha de `informes/astra-progreso.md`: si lleva más de 30 minutos sin cambios, puedes tocar sus archivos con cambios pequeños. `poi.py` es el que necesitas. Anótalo en tu progreso.
4. No reviertas cambios ajenos. Sin commit ni push.

## 2. Fase A · Un benchmark ciego también para ti (minutos 10–40)

Tu informe reconoce la fuga: las 12 regiones están en el código y tú las escribiste.
1. Haz que el muestreo por defecto sea **mundial**: puntos al azar sobre tierra con cobertura de Street View (capa de cobertura o red viaria de OSM), sin una lista de regiones que el solucionador pueda conocer. Las regiones manuales quedan solo como opción `--regions <archivo fuera del repo>`.
2. Mejora la comprobación de clase. En la sesión anterior, 7 de 18 fotos no eran de la clase pedida. Si los pesos de CLIP o DINOv2 ya están en la caché, úsalos; si no, mejora las reglas de píxeles y mide el resultado con las 24 fotos ya puntuadas como control.
3. Test sin red para cada cambio en `tools/test_benchmark.py`.
4. Lanza en segundo plano la primera tanda mundial: `--per-kind 2 --seed 71 --out casos/opus6/tanda1 --key /tmp/opus6_key1.json`.

## 3. Fase B · Pasar de rango a punto cuando está justificado (minutos 40–100)

Trabaja sobre las 24 fotos ya puntuadas. Ya conoces sus respuestas, así que son **conjunto de desarrollo**, no de medida: dilo en el informe. Nada de lo que ajustes aquí cuenta como resultado hasta que se mida en la Fase C.

1. **La regla que bloquea puntos.** `board.py check` exige coincidencia de calle para cualquier coordenada. Diseña una salida intermedia honesta:
   - un punto de **ciudad o zona** con radio y confianza "media" o "baja";
   - solo cuando haya, por ejemplo, texto leído que fija la ciudad y ninguna alternativa con ≥ 15 %;
   - "alta" sigue exigiendo lo de ahora.

   Escribe la regla en `board.py` (archivo compartido: cambios pequeños, y vuelve a leerlo antes de editar) con tests que fallen antes y pasen después. Antes de tocar nada, calcula sobre los 23 bloqueados cuántos habría liberado la regla nueva y cuántos de esos acertaban. Una regla que habría liberado un punto equivocado con "media" necesita otra condición.
2. **De texto a dirección.** t05 acertó porque el texto llevó a una dirección. t07 (Limoges), bench2 t03 (Luxx, Birmingham) y bench2 t04 (Zadar) tenían texto y no llegaron. Para cada una, encuentra en qué eslabón se rompió la cadena: texto → negocio → dirección → caja de `cover` → ranking. Arréglalo en la herramienta.
   - Ya propusiste que `poi.py` exija el nombre buscado en el resultado (devolvió un Wingstop en lugar del Bella Italia). Hazlo si Astra no está activa.
   - Si la caja de `cover` se quedó corta (Zadar, a ~800 m), haz que se amplíe por anillos hasta encontrar un candidato o agotar un radio.
3. **Capturas históricas en `cover`.** Es el punto 3 de tu cola. `gsv.py cover` solo lista las capturas actuales. Añade una opción que incluya las históricas de cada panorama de la caja, mide su coste y pruébala en u1 sobre las tres "Almunia". Si encuentras u1, exige ≥ 3 rasgos fijos y dos restricciones independientes.
4. Una línea por cambio en `CHANGELOG.md`, y las reglas de juicio nuevas en `references/judgment.md` (no en `SKILL.md`, salvo un puntero de una línea).

## 4. Fase C · Medir en bucle (minutos 100–215)

Esta fase es abierta: resuelve tandas nuevas una tras otra hasta el minuto 215. El objetivo es **≥ 30 fotos nuevas**, para que haya suficientes puntos que medir.

Para cada tanda (semillas 71, 73, 79, 83, 89… con `--per-kind 2`, en `casos/opus6/tandaN/`, clave en `/tmp/opus6_keyN.json`):
1. Lanza la siguiente tanda en segundo plano mientras resuelves la actual, para no esperar al generador.
2. Resuelve cada foto con el método y las reglas nuevas:
   - **Fotos con texto o rasgos únicos:** el método completo hasta el punto (medir, observar, hipótesis rivales, `falsify` antes de buscar, cadena de texto, `cover`, ranking, `check`, `report`). Unos 12 min por foto.
   - **Fotos sin anclas:** rango con parecidos climáticos en el tablero. Unos 5 min por foto.

   Espera a que `intake` termine antes de tocar el tablero de esa foto: en la sesión anterior hubo una carrera.
3. Cada tanda escribe en su propio archivo, `casos/opus6/answersN.json`, nunca en uno común. **Congela** una copia (`answersN_registradas.json`) antes de puntuar. Después puntúa con `--grade` y guarda la salida en `informes/opus6/grade-tandaN.txt`.
4. Tras cada tanda, apunta en el progreso:
   - aciertos por tipo de respuesta: punto alta, punto media, punto baja, rango;
   - "alta" equivocadas;
   - puntos liberados por la regla nueva que fallaron;
   - el modo de fallo de cada error: observación, generación de candidatos, comparación o calibración.
5. **Frena de inmediato** si aparece una "alta" equivocada o un punto "media" liberado que falla por más de su radio. Analízalo, corrige la regla con su test y sigue con la tanda siguiente. No reajustes nada con la tanda que acabas de ver: el arreglo se mide en la siguiente.

## 5. Fase D · Informe (minutos 215–240)

1. Tests después (`informes/opus6/tests-despues.log`): cero rotos y ninguno debilitado.
2. `informes/opus6-informe.md`, en español:
   - Resumen de 5 líneas.
   - Tabla de calibración por tipo de respuesta y tanda, con totales y con cuántas fotos se liberó un punto que antes salía como rango.
   - Intervalo de confianza del error de "alta" y de "media". Con n pequeño, di qué cota da (p. ej. 0 de n).
   - Los cambios (regla de liberación, cadena de texto, `cover` histórico, generador mundial), cada uno con el fallo que lo justifica y su test.
   - u1: resultado con capturas históricas.
   - Contaminación: qué sabías de cada tanda.
   - Pre-mortem, **No verificado** y cola pendiente.
3. Cierra el progreso con la hora y el minuto final calculados con `date`.

## Reglas

- **Nada de verificación inventada.** Cada afirmación apunta al comando y al archivo que la produjo. Lo no hecho: "sin verificar"; sin red: "not done (no network)".
- No leas claves ni listas de lugares antes de puntuar. Si algo te revela una respuesta, marca esa foto como contaminada.
- Cambios pequeños y aditivos. CLI compatible. Mensajes de herramienta en inglés. Informes en español.
- Una regla de juicio que se pueda comprobar va a `board.py check` con su test. La lección del proyecto es que lo que solo está escrito no se cumple.
- Sin commit ni push. No toques `/home/pepito/obsidian-geo-sleuth`.
- Decide tú; no preguntes.

## Criterio de hecho

Se cumple si:
- (a) has trabajado ≥ 240 minutos de reloj, con las marcas de `informes/opus6-progreso.md` como prueba;
- (b) el generador muestrea el mundo sin lista de regiones conocida, con test;
- (c) hay una regla de liberación de puntos con tests, evaluada primero en las 24 fotos de desarrollo y después medida en ≥ 30 fotos nuevas;
- (d) cero "alta" equivocadas, o la explicación y el arreglo de cada una;
- (e) más puntos correctos que en la sesión anterior: da la proporción antes y después;
- (f) `cover` con capturas históricas probado en u1;
- (g) el informe tiene sus secciones "No verificado" y "Cola pendiente".

Si algo no se cumple, dilo con la cifra al lado.
