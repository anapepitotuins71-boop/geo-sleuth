# Orbis Terrae · revisión Astra

## Resumen en cinco líneas

1. Corregí 39 fallos reproducidos. Los 61 comandos de regresión tienen salida satisfactoria en [repro-validated.log](astra/repro-validated.log).
2. Las [463 inyecciones](astra/matriz-final.md) acabaron en error o aviso. La disponibilidad de servicios sigue siendo irregular.
3. En [2.160 escenas sintéticas](astra/summary-checks.log), el levantamiento omitió todas las distancias sin dos direcciones y conservó 678 de 720 controles positivos.
4. Las [tres ampliaciones](astra/verify-b.log) comprueban procedencia, contrastan EXIF y buscan texto OCR dentro de una caja. Las [cinco pruebas de paquetes](astra/test-packs-v3.log) pasaron.
5. [605 pruebas directas](astra/tests-despues.log) pasaron. El [arnés](astra/despues/verificacion.json) terminó con 43 OK, 4 arranques y 0 fallos. La interrupción impidió completar las cuatro horas continuas y el benchmark ciego dentro del plazo.

## Reloj y alcance

El [registro de progreso](astra-progreso.md) empieza el 14 de diciembre a las 17:28:28 UTC. El último control interactivo antes del corte fue a las 18:18:06. Las [marcas de los procesos](astra/reanudacion.log) muestran que las comprobaciones continuaron hasta las 18:23:20 UTC. La sesión se reanudó el 15 a las 16:13:24 UTC por indicación del dueño. El intervalo de calendario supera 240 minutos. No cuento la pausa como trabajo ni doy por cumplido el calendario de fases o el cierre en el minuto 260. El [corte de medición](astra/reloj-final.log) registra 1388 minutos de calendario y unos 78 minutos de actividad incluyendo procesos. Calculé la segunda cifra sumando 3.292 segundos del primer tramo y el tiempo desde la reanudación hasta el cierre con `date +%s` (epoch 1797352640).

El [estado inicial](astra/status-antes.log) y las [huellas antes de A](astra/pre-a.sha256) distinguen el trabajo previo. Hubo ediciones concurrentes, entre ellas cobertura de panoramas, POI, señales y pruebas. Los cambios de recuento corresponden al árbol compartido. No atribuyo todo el incremento a esta revisión. No hice commit ni push.

## Reproducción de fallos

Las rutas de comandos son relativas a la raíz del proyecto. Cada fila remite a la salida fallida previa al arreglo y al inicio de las funciones en la versión revisada. [repro-tests.sh](astra/repro-tests.sh) contiene las órdenes exactas por identificador. Se ejecutó con `bash informes/astra/repro-tests.sh > informes/astra/repro-validated.log 2>&1`. Los registros rojos corresponden a distintos momentos de la intervención. No representan 39 fallos de la suite inicial. La gravedad es mi valoración del riesgo de obtener una conclusión falsa.

@@BUGS@@

## Comprobaciones cruzadas

- **Fallos de servicio y escritura**. Ejecuté `uv run informes/astra/matriz.py` y su variante `CONTROLS=1`. [Matriz completa](astra/matriz-final.md), [inyecciones con argv y diagnóstico](astra/matriz-final.jsonl) y [53 controles positivos](astra/control-final.jsonl). De las 463 celdas aplicables, 427 devolvieron error y 36 emitieron avisos. El [primer conjunto comparable](astra/matriz-base.jsonl) tenía 366 celdas, 75 silencios y 10 pendientes de clasificación. El resumen por pares está en [resultados.log](astra/resultados.log). El transporte y las escrituras se sustituyeron en temporales. Los controles incluyen respuestas auténticamente vacías. No se llenó el disco del dueño.
- **Prueba independiente de los dobles**. `uv run informes/astra/transport.py` envió peticiones curl contra un servidor local. Comprobó estados HTTP, cortes de transferencia, esquema y transparencia. [55/64 antes](astra/transport-red.jsonl) y [64/64 después](astra/transport-final.jsonl). `uv run informes/astra/browser_matrix.py` abrió Chromium con rutas interceptadas. [14/42 antes](astra/browser-antes.jsonl) y [42/42 después](astra/browser-final.jsonl). `uv run informes/astra/live.py` produjo [ocho controles reales de servicio](astra/live.log) en la primera sesión.
- **Tablas remotas**. `python3 informes/astra/refresh_partial.py` descargó seis fuentes y simuló cinco cortes de cada una en copias temporales. [Antes](astra/refresh-partial-antes.jsonl) se aceptaron 12 cortes. [Después](astra/refresh-partial-despues.jsonl) se aceptaron las seis fuentes completas y ningún corte. Los SHA-256 permiten comparar los cuerpos. No actualicé datos regionales del repositorio.
- **Medición inicial**. `uv run informes/astra/horizon_probe.py` produjo [las observaciones iniciales](astra/horizon-antes.jsonl). `python3 informes/astra/horizon_summary.py informes/astra/horizon-antes.jsonl` estima la [regla anterior](astra/horizon-estimate.log). `uv run informes/astra/survey_grid.py` ejecutó [el flujo completo](astra/survey-grid.jsonl), incluidas imagen, tabla, consola e intake. Hubo 0 tablas con cero o una familia de líneas y 42 abstenciones con dos. Ninguna fila aceptada se desvió más del 2 % de la altura sintética. Conservé el ráster de dos colores del antiguo control positivo como caso negativo y di al positivo dos direcciones de fuga. Se conservan las aserciones de distancia y se exige una tabla no vacía.
- **Geometría**. `bash informes/astra/repro.sh` compara [antes](astra/repro-antes.log) y [después](astra/repro-despues.log) en hora, fuente POI y coste de barrido. `uv run informes/astra/extremos.py` comprobó [6.000 visuales esféricas](astra/extremos-despues.log). Con rumbos exactos no detecté un fallo del cruce. Sumar 180° al rumbo de salida para deducir el de vuelta produjo un error mediano de 1.144 m a 100 km. Se necesita el rumbo local. `uv run informes/astra/spacing_sweep.py` contrastó [3.744 rejillas](astra/spacing-sweep.jsonl) con una búsqueda sin índice.
- **Controles de cámara**. `uv run informes/astra/pose_stress.py` y `uv run informes/astra/check_stress.py` generaron [600 ajustes](astra/pose-stress-after.jsonl) y [1.500 comparaciones](astra/check-stress.jsonl). `python3 informes/astra/summary_checks.py` da el [desglose](astra/summary-checks.log). Hubo avisos en 120/120 desplazamientos individuales y 115/120 intercambios, ninguno en 120 controles limpios. Un desplazamiento común de 30 m dejó la verdad dentro del radio en solo 1/120 ajustes. Con seis puntos desplazados juntos la comparación robusta descartó la verdad 52/60 veces. La limitación se conserva y se explica en la CLI y en la guía. [Prueba del aviso](astra/green-shared.log).
- **Auditoría de las ampliaciones**. `uv run informes/astra/audit_new.py` comparó [1.200 agrupaciones en dos órdenes, 144 JPEG y 3.000 textos](astra/audit-new.log). El oráculo independiente comparó puntuación y liberación de coordenadas. Las fotos atraviesan los dos cambios de hora de Madrid. Los textos comprueban que los delimitadores introducidos por OCR no pasen al lenguaje de consulta.

## Herramientas añadidas a las CLI existentes

Las tres cuentan con ayuda, salida legible, JSON, [tests sin red](../skills/orbis-terrae/tests/test_osint.py), [guía de plataformas](../platforms/core/SCRIPTS.md) e [historial](../skills/orbis-terrae/CHANGELOG.md). Los ejemplos suponen el directorio de un caso y `S="$CLAUDE_SKILL_DIR/scripts"`. El [arnés reducido](astra/verify-b.log) se ejecutó con `python3 tools/verify_tools.py --skip-unit --no-network --only osm-ocr,exif-check,provenance --out-dir informes/astra/b`.

|Herramienta y finalidad|Ejemplo|Sin red y límites|Prueba|
|---|---|---|---|
|Procedencia de pistas y archivos de evidencia|`uv run "$S/board.py" clue "Rótulo oeste" --kind text --status read --file oeste.jpg --origin rotulo-oeste` y `uv run "$S/board.py" provenance --json`|Local. Agrupa copias por SHA-256 y hechos por origen declarado. Check avisa de cambios. Las copias recodificadas necesitan origen común. Los tableros antiguos solo se pueden comparar con los archivos actuales.|Provenance, [pruebas del tablero](astra/board-b2.log)|
|Contraste de metadatos|`uv run "$S/exif.py" foto.jpg --check --shadow-bearing 35 --tolerance 15`. Añadir `--text` para lectura humana.|Local. Enumera pruebas, conflictos con gravedad y omisiones. Los husos se aproximan mediante ciudades cercanas. La diferencia de píxeles de la miniatura es orientativa. El ángulo es la dirección en el suelo desde la base a la punta, medida desde norte verdadero.|Consistency, [pruebas con EXIF](astra/green-b.log)|
|Texto de OCR en OSM|`uv run "$S/osm.py" ocr intake.json --candidate Sol --dry-run --json`. Retirar `--dry-run` para consultar.|Sin red solo planifica y declara `planned`. La consulta real propaga fallos o avisa de datos incompletos. Limita la caja a 2° por lado, usa cuatro lecturas por defecto y muestra hasta 100 objetos. Los términos viarios cubren variantes habituales, sin traducir topónimos.|OCR, [respuesta reducida con licencia](../skills/orbis-terrae/tests/data/overpass-sol.json)|

En `informes/astra/ocr` ejecuté `uv run ../../../skills/orbis-terrae/scripts/osm.py ocr intake.json --candidate Sol --out result.json`. La [consulta](astra/ocr/plan.json) de «Puerta del Sol» devolvió [51 objetos](astra/ocr/result.json), algunos por su dirección. No son 51 confirmaciones independientes. Se eligieron ampliaciones sin modelos adicionales tras el [inventario](astra/equivalentes.log).

@@DOCS@@

@@RESULTS@@
