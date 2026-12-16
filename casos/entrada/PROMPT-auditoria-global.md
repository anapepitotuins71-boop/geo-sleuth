# Auditoría adversaria y calibración de orbis-terrae (nivel difícil)

Eres el ingeniero principal, auditor adversario y estadístico de este proyecto. Tienes autonomía total y presupuesto grande (varias horas, razonamiento alto). Nadie te va a dar la lista de qué está mal: tu trabajo es **descubrirlo, probarlo y arreglarlo**, y demostrar con números que el sistema deja de mentir con seguridad. Repositorio: `/home/pepito/geo-sleuth` (skill en `skills/orbis-terrae/`: ~30 scripts de geometría, sol, relieve, OCR, mapas y ranking; método en `SKILL.md`; tests en `skills/orbis-terrae/tests/`; arnés de verificación en `tools/verify_tools.py`).

## El problema de fondo
Un skill de geolocalización falla de dos maneras: no encuentra el lugar (aceptable si lo dice) o **lo da por encontrado con confianza y se equivoca** (inaceptable). Todo lo que sigue sirve para llevar la segunda cifra a cero y hacer que la primera sea honesta. La métrica que manda es: *de todas las veces que el sistema dice "alta" o "media", ¿cuántas acierta?*

## Criterios de aceptación (medibles; si no los cumples, lo dices)
1. **Calibración extremo a extremo:** en un benchmark ciego de ≥ 18 fotos (6 calles estrechas, 6 montañas poco conocidas, 6 calles de ciudad), 0 respuestas "alta" equivocadas; tasa de acierto de "media" ≥ 70 %; todo lo no resuelto sale como "sin ubicar" con rango, nunca con un punto inventado.
2. **Cobertura de los tests:** una batería de mutaciones (≥ 60 mutaciones: signos cambiados, desfases de uno, argumentos intercambiados, `<` por `<=`, ejes lat/lon cruzados) aplicada a `geo.py`, `pose.py`, `sun.py`, `measure.py`, `terrain.py`, `tiles.py`, `board.py`; los tests existentes + los nuevos deben matar ≥ 90 % de las mutaciones de módulos de geometría. Lista las que sobreviven y por qué.
3. **Barras de error honestas:** en simulaciones Monte Carlo (≥ 500 casos por herramienta), el radio de error que dan `pose.py solve`, `measure.py ground/height` y `geo.py intersect` cubre la verdad en 90–99 % de los casos. Si no, recalíbralo y documenta.
4. Ningún "éxito falso" (salida 0 con resultado vacío o inventado) en ninguna herramienta cuando falla la red, el disco o el servicio.
5. `python3 tools/verify_tools.py --heavy` en 0 fallos, todos los tests antiguos intactos, ninguno debilitado.

## Líneas de trabajo (hazlas en el orden que creas más rentable; justifícalo)

**A · Convenciones e invariantes.** Inventaría TODAS las convenciones que cruzan scripts: orden lat/lon, rumbo (0 = norte, horario), signo del cabeceo y del balanceo, marco "upright" frente a "stored" (orientación EXIF), origen de filas (arriba) y columnas, unidades, datums (WGS-84, GCJ-02, BD-09), UTC frente a hora local, hemisferio, antimeridiano y polos. Conviértelas en invariantes ejecutables con pruebas aleatorias con semilla fija y relaciones metamórficas: girar la cámara en guiñada desplaza todos los rumbos lo mismo; reflejar la foto refleja los resultados; escalar la imagen no cambia ángulos; (lat, mes) → (−lat, mes+6) da resultados simétricos; ida y vuelta de conversiones (`geo.py convert`, `tiles.py px2ll`, `pose.py project`) cierra en < 1 m. Ya hubo varios bugs de signo en el pasado: busca los que quedan.

**B · Pruebas diferenciales contra implementaciones independientes.** Comprueba `sun.py` contra una referencia independiente (tablas NOAA/USNO publicadas que guardes en `tests/data/`, o `astral`/`pysolar` si los puedes instalar) a lo largo del año, en ambos hemisferios y cerca de los polos; `geo.py` (distancia, rumbo, destino) contra geodésicas exactas (`pyproj`/`geographiclib`); la corrección de curvatura y refracción de `measure.py`/`pose.py`/`terrain.py` contra la fórmula cerrada; `pose.py solve` recuperando una cámara sintética con ruido y comprobando que el error reportado cubre la verdad.

**C · Pruebas de mutación.** Construye `tools/mutation_check.py` (solo biblioteca estándar) que aplique mutaciones automáticas a los scripts de geometría, ejecute sus tests y reporte las mutaciones supervivientes. Cada superviviente es un test que falta o código muerto: arréglalo.

**D · Calibración extremo a extremo.** Usa `python3 tools/make_blind_benchmark.py --per-kind 6 --seed 11 --out casos/benchmark --key /tmp/benchmark_key.json` (requiere red; la clave queda fuera del repo; NO la leas hasta puntuar). Resuelve cada foto como lo haría un agente con el skill —sin mirar la clave, sin atajos—, escribe tus respuestas en JSON y puntúalas con `--grade`. Analiza los fallos por **modo de fallo sistemático**, no foto por foto: ¿qué regla de `SKILL.md` o qué umbral de `board.py` dejó pasar una respuesta con confianza injustificada? Corrige el mecanismo, repite con otra semilla y demuestra la mejora. Si no puedes tener red, dilo al principio y haz A, B y C con el mismo rigor.

**E · Red team del método.** Fabrica entradas adversarias y comprueba que el sistema produce incertidumbre, no confianza: foto reflejada; réplica o copia de un monumento famoso; calles homónimas en ciudades distintas; imagen generada por IA; captura de pantalla con interfaz; recorte y zoom digital; foto nocturna o a contraluz; hemisferio ambiguo; escena sin horizonte; reloj de la cámara mal puesto; EXIF con GPS falso. Donde `SKILL.md` solo lo pida en prosa, impónlo en código (`board.py check` / `report`): la lección de la versión 2 es que lo que solo está escrito no se cumple.

**F · Medir primero.** Revisa el paso "medir primero" (`measure.py survey`, `detect_vanishing`): ¿cuándo da distancias con aspecto de medida que no lo son? Pon umbrales, confianza numérica y propagación de error, y valida con escenas sintéticas de verdad conocida y con las fotos de `casos/`.

## Reglas
- **Prueba antes de tocar:** cada bug se reproduce con un comando y se guarda la salida; cada arreglo lleva un test que falla antes y pasa después. Si algo parece bug pero es un límite documentado del método, no lo "arregles": anótalo.
- Cambios mínimos y estables; API de línea de comandos compatible; mensajes de herramienta en inglés. Sin commit ni push. No edites `casos/`, `informes/` ni la clave del benchmark.
- **Honestidad ante todo:** si no pudiste verificar algo, escribe "no verificado" y por qué. Prefiero un informe que dice "esto sigue mal" a uno que parece perfecto. Un resultado negativo bien documentado vale más que un arreglo no probado.
- Decide tú sin preguntar. Revisa tu propio trabajo antes de entregarlo como lo haría un auditor hostil: ¿qué tests podrían estar pasando por el motivo equivocado?
- Puntos de control cada ~45 min: escribe en `informes/auditoria-progreso.md` qué has hecho, qué has descubierto y qué vas a hacer.

## Entregables (español)
1. Parches con tests, agrupados por línea de trabajo, y una línea por cambio en `skills/orbis-terrae/CHANGELOG.md`.
2. `informes/auditoria-global.md`: (a) tabla de hallazgos ordenados por gravedad (id · cómo se reproduce · causa raíz · arreglo · test); (b) calibración extremo a extremo: tabla de fotos, aciertos por nivel de confianza y número de "alta equivocada"; (c) resultado de las pruebas de mutación y diferenciales; (d) cobertura real de las barras de error (Monte Carlo); (e) registro de riesgos que siguen abiertos, ordenado, con lo que haría falta para cerrarlos; (f) "No verificado".
3. Salida de `verify_tools.py --heavy` y de toda la batería de tests, con los recuentos.
No declares terminado hasta que cada criterio de aceptación tenga una cifra al lado, cumplida o no.
