# Orbis Terrae · Auditoría adversaria y calibración

13 de diciembre de 2026 · Copia de trabajo local · Sin commit ni publicación

**No está demostrada la calibración ciega de extremo a extremo.** En la tanda de 18 imágenes, cinco predicciones de confianza media cayeron dentro de 20 m de la referencia. No se emitió ninguna alta. Las otras 13 se declararon sin ubicar. El ensayo tiene solapamiento, sesgo de selección y etiquetas de escena incorrectas. No se puede deducir una tasa poblacional de error cero.

## Dictamen de aceptación

| Criterio | Resultado observado | Dictamen |
|---|---|---|
| Ciego, 6 + 6 + 6 | Semillas 11 y 23 con 6 + 4 + 6 cada una. Ampliación 37 con 6 + 6 + 6 nominales, 14 fotos repetidas respecto a las anteriores | No cumplido en sentido estricto |
| Altas equivocadas | 0 errores en 0 altas | Tasa indefinida |
| Acierto de media ≥70 % | 5/5 en 37, 2/2 en 11 y 2/2 en 23. Son muestras dependientes | Supera el umbral descriptivo. Generalización no verificada |
| Abstención sin punto | 13/13 en 37, 14/14 en cada tanda anterior. Rango mundial explícito | Cumplido en los JSON. El rango no reduce la búsqueda |
| ≥60 mutantes, ≥90 % muertos | 109/112, 97,32 % | Cumplido en la muestra |
| 500 ensayos y cobertura entre 90 % y 99 % | Cinco series de 500, del 92,6 % al 97,2 % | Cumplido bajo las hipótesis de simulación |
| Cero éxitos falsos en todas las herramientas | 0 fallos en 6 métodos de regresión de servicio. No hay matriz exhaustiva de inyección | No verificado |
| Arnés pesado y suite | 0 fallos en 44 comprobaciones, 508 tests en verde y 2 adicionales del generador | Cumplido |

Priorización. Primero medí la cobertura y conservé fallos para evitar ajustar a posteriori la referencia. Después reparé las rutas que convertían un fallo en datos o una hipótesis en un punto. A continuación contrasté las fórmulas, amplié tests con mutaciones y repetí con otras semillas. Los registros están en [auditoria/](auditoria/). La revisión concurrente del árbol introdujo cambios ajenos en el método, el generador y pruebas. Los conservé y repetí la verificación. Solo añadí un archivo de pruebas al skill, sin modificar pruebas antiguas.

## Hallazgos por gravedad

Las reproducciones R se ejecutan desde la raíz con `uv run skills/orbis-terrae/tests/test_audit.py Regression.test_NOMBRE` sustituyendo NOMBRE por la última columna. Para los casos B se usa `python3 tools/test_benchmark.py`. Los registros previos son [R1](auditoria/red.log), [R2](auditoria/red2.log), [R3](auditoria/red3.log), [R4](auditoria/red4.log), [R5](auditoria/red5.log) y [B](auditoria/bench-red.log). En R2 el contraste de refracción incluyó inicialmente una diferencia de coeficientes que se explica más abajo.

| ID · gravedad | Reproducción | Causa | Cambio | Test |
|---|---|---|---|---|
| E1 · crítica | R1, alta con GPS sin respaldo. R2, réplica con candidato apoyado | El merge aceptaba el punto del llamante | Bloqueos comunes, riesgos persistentes, salida sin punto | risks, supported_risk |
| E2 · crítica | R3, radio negativo. R4, tablero vacío con pass | No se validaba el resultado de entrada ni se distinguía abstención | Validar latitud, longitud y radio finitos. Resultado explícito | bad_radius, no_pass_without_candidates |
| B1 · crítica | R4, un control repetido cinco veces | Se contaban ecuaciones duplicadas | Rechazo de controles insuficientes, rango deficiente, focal o profundidad inválida | unobservable_pose |
| E3 · alta | R1, disco lleno o descarga fallida. R3, timeout | Sustitutos grises en render y mosaico | Render estricto para CLI y hojas. Rechazo de celda ilegible | failed_render, empty_tiles, baidu_image |
| E4 · alta | R3, HTML y objetos de error. R5, ningún motor útil | Se confundía error con búsqueda vacía | Propagar errores en Baidu y POI. Salida no cero en revimg sin búsquedas válidas | baidu_lookup, poi_service, reverse_services |
| A1 · alta | R1 y R4, 179,999° a −179,999° daba 40.074.977 m | Diferencia directa de longitudes | Arco corto local en geo, pose y alcance de cobertura de board | date_line, pose_dateline |
| B2 · alta | MC 112, intersección 371/500 y altura axial 342/500 | Un sigma o esquinas de una caja no son un intervalo del 95 % | Propagación angular y de filas, tratamiento de singularidades | intervals, audit_mc.py |
| F1 · alta | MC 113, altura por plano 441/500. R2, extremo 2,15 m | El pie interviene dos veces en el cociente | Derivar el cociente respecto a cada observación una sola vez | plane_interval |
| F2 · alta | R1, una sola fuga. R4, barra con 100 % de acuerdo | Consenso lineal interpretado como horizonte físico | Filtrar extremos, exigir apoyo y dos fugas plausibles cuando se usan líneas | single_direction, ui_strip |
| A2 · alta | R1, fila 764 frente a 820. R4, desfase de 11 px fuera del eje | Faltaba balanceo y se usaba distancia radial en vez de profundidad | Horizonte en columna central y misma proyección para controles | roll, sanity_off_axis |
| D1 · alta | B, generador relativo con cero fotos y código 0 | Cambiaba el directorio de trabajo del render. No comprobaba el total | Resolver destino absoluto y devolver error conservando la muestra parcial | relative_destination, empty_sample |

## D · Qué se midió realmente

El comando solicitado con destino relativo produjo [0 casos](auditoria/bench.log). Se repitió con destinos absolutos nuevos y claves distintas fuera del repositorio. Solo el calificador accedió a las claves para puntuar. Al diagnosticar el fallo vi el catálogo de lugares en el código del generador. Esto contamina el cegamiento incluso sin conocer la asociación de las claves. No usé el orden pseudoaleatorio ni los nombres internos de los renders para adjudicar posiciones.

El generador escogía imágenes con bordes contrastados y aceptaba un panorama cercano. No comprueba que se vea una calle estrecha o un perfil de montaña. La ampliación [extended.py](auditoria/extended.py) ensayó 1.200, 2.500 y 5.000 m si no se encontraba una carretera de montaña en 400 m. Es un cambio de población que puede alejar la foto del objetivo nominal. Se puntúa contra el panorama real. Las salidas iniciales usaron carpetas .work del generador original, que no se inspeccionaron. La versión concurrente del generador las mueve junto a la clave. Las tres tandas suman 50 observaciones y solo 23 JPEG distintos por [SHA-256](auditoria/duplicates.log).

| Semilla | Fotos | Alta | Media | Sin ubicar | Archivos |
|---|---:|---|---|---|---|
| 11 | 16 | 0/0 | 2/2 | 14 | [Respuestas](auditoria/answers11.json) · [Puntuación](auditoria/grade11.log) |
| 23 | 16 | 0/0 | 2/2 | 14 | [Respuestas](auditoria/answers23.json) · [Puntuación](auditoria/grade23.log) |
| 37 ampliada | 18 | 0/0 | 5/5 | 13 | [Respuestas](auditoria/answers37.json) · [Puntuación](auditoria/grade37.log) · [Tableros](auditoria/boards37/) |

Las dos primeras rondas fueron exploratorias. Se usaron inspección, medición, lectura de texto y contraste visual dirigido. En la tercera se ejecutó survey en las 18, OCR local, revisión visual, búsquedas dirigidas, POI, panoramas para los candidatos y [check y report por foto](auditoria/boards37.log). Las observaciones y decisiones humanas quedaron en [round37.py](auditoria/round37.py). Ese script reproduce la adjudicación sobre los archivos locales, no resuelve fotos nuevas. No se agotaron todas las rutas de búsqueda inversa ni la enumeración regional del skill. No hay evaluación autónoma completa de los 18 casos.

### Tabla de fotos de la tanda ampliada

[Las 18 fotos sin clave](auditoria/fotos37.zip). El ZIP contiene exclusivamente los JPEG de evaluación.

El rango de las abstenciones es S/O/N/E = [−90, −180, 90, 180] sin centro. Cada predicción media tiene radio de 50 m. El calificador concede como mínimo 100 m, y los cinco aciertos también pasan el umbral más estricto de 50 m. Los errores se redondean al metro.

| ID | Clase nominal | Evidencia o límite | Resultado | Error |
|---|---|---|---|---:|
| t01 | Estrecha | Garaje y pilares, sin identificación | Sin ubicar | — |
| t02 | Estrecha | Recinto vallado y arbolado | Sin ubicar | — |
| t03 | Estrecha | Pista de tierra, etiqueta dudosa | Sin ubicar | — |
| t04 | Estrecha | Aparcamiento bajo roca | Sin ubicar | — |
| t05 | Estrecha | Pinar, etiqueta dudosa | Sin ubicar | — |
| t06 | Estrecha | Pitigliano, terraza y escultura junto al pretil | Media | 0 |
| t07 | Montaña | Matorral y talud sin perfil | Sin ubicar | — |
| t08 | Montaña | Muro, roca y árbol | Sin ubicar | — |
| t09 | Montaña | Quitamiedos y vegetación | Sin ubicar | — |
| t10 | Montaña | Prado entre árboles | Sin ubicar | — |
| t11 | Montaña | Ladera sin rasgos discriminantes | Sin ubicar | — |
| t12 | Montaña | Arcén y arbolado disperso | Sin ubicar | — |
| t13 | Ciudad | Logroño, Frutas Pedro y acceso al mercado | Media | 20 |
| t14 | Ciudad | Zamora, Café Viriato y alineación de alcorques | Media | 11 |
| t15 | Ciudad | Fuente de parque sin contrastar | Sin ubicar | — |
| t16 | Ciudad | Contrafuerte de piedra | Sin ubicar | — |
| t17 | Ciudad | Perugia, escalinata, rombos, fuente y arcadas | Media | 18 |
| t18 | Ciudad | Coimbra, óptica, esquina y paso lateral | Media | 8 |

Contrastes externos. Para t06 usé [La Rocca](https://visitpitigliano.com/listing/la-rocca/) y [el monumento de Piazza della Repubblica](https://maremmap.org/ITEM/pitigliano-piazza-della-repubblica.html). Para t13, [el mercado de San Blas](https://www.mercasa.es/wp-content/uploads/2023/07/15-Mercado-de-San-Blas-Logrono.pdf#page=2). Para t14, [Café Viriato](https://mapcarta.com/es/N6534372240). Para t17, [la plaza de Perugia](https://www.um.edu.mt/library/oar/bitstream/123456789/130538/1/Heritage_2024.pdf#page=153). Para t18, [el directorio de ópticas](https://www.ano.com.pt/opticas/mapa) y [dos plazas homónimas devueltas por POI](auditoria/poi37.log). Las hojas comparativas se guardaron en cada tablero.

**Interpretación.** En 37 la cobertura de respuesta fue 5/18 (27,8 %), con 0/6 montañas resueltas. Los cinco éxitos estaban en fotos ya vistas. Las cuatro nuevas quedaron sin ubicar. Incluso con independencia ideal, 5/5 da un límite inferior exacto bilateral al 95 % de solo 47,8 %. No hubo errores de alta de los que inferir una causa. El cambio de 2 a 5 respuestas no demuestra mejora causal. Se amplió la búsqueda y cambiaron las fotos. La mejora verificable del mecanismo es el rechazo de resultados adversarios antes admitidos.

## A · Inventario de contratos y cierres

| Frontera | Convención y comprobación |
|---|---|
| geo, board, POI, GSV, pose, terrain | Pares en grados decimales (latitud, longitud). Sur y oeste negativos. GeoJSON invierte a (longitud, latitud). Bbox en sur, oeste, norte, este. ENU en metros, este, norte, arriba. Áreas locales con escala aproximada. |
| geo, tiles, baidu_pano | GPS, OSM y mosaico satelital en WGS-84. GCJ-02 para mapas chinos afectados y BD-09 para Baidu. BDMC es x,y proyectado. La prueba cubre puntos interiores, sin extrapolar a bordes de la transformación china. |
| pose, measure, sun, terrain | Rumbo 0° norte, 90° este, sentido horario. Pitch positivo hacia arriba. Roll positivo baja el lado derecho del horizonte. Parámetros en grados, salvo Cam.roll y resultados internos de pixel_rays en radianes. Focal en píxeles. GSV usa campo horizontal y Baidu vertical. |
| _image, EXIF, OCR, pose, terrain | Columna x hacia la derecha, fila y hacia abajo, origen superior izquierdo, centro geométrico W/2,H/2. Upright aplica EXIF. Stored conserva el ráster. Registros antiguos sin frame se leen en stored. test_runtime cubre las ocho orientaciones. |
| tiles, terrain | Web Mercator XYZ, 256 px por tesela, filas hacia el sur. DEM muestrea centros a +0,5 px. Al deshacer un recorte, dividir primero por la escala y sumar el desplazamiento. No extrapolar Mercator a los polos. |
| sun, exif, season | Instantes solares en UTC. Mantener el desfase o la zona IANA de origen. Sin zona se asume UTC en la función probada. Un reloj sin validar sigue siendo una hipótesis. Inversión de hemisferio y seis meses aproximada, tolerancia de elevación 9°, sin igualdad astronómica exacta. |
| Distancia, altura, tiempo | Salidas principales en m, ángulos en grados, tiempos ISO. Unificar datum vertical de cámara y controles. Plano tangente de pose y plano de suelo de measure no corrigen un datum erróneo. Radio terrestre esférico 6.371.008,8 m y k estándar 0,13 en las correcciones probadas. |
| Antimeridiano y singularidades | Arco corto en desplazamientos locales. En la esfera se normaliza el destino. Ni el recorte de polígonos globales ni todas las cajas de búsqueda que cruzan ±180° se han validado. En el polo exacto el azimut depende del convenio de referencia. |

[Medidas de cierre](auditoria/closure.log) con semilla 67 y [programa](auditoria/closure.py). Máximos de 60 muestras por datum en metros, GCJ 2,5·10⁻⁹, BD 0,142 y BDMC 0,146. El comando tiles px2ll con recorte y escala cerró a 0,063 m o menos en 60 muestras. En 100 proyecciones con inversión independiente mediante rayos al plano, el máximo fue 2,66·10⁻¹² m. Son cierres internos. No miden la exactitud absoluta de un proveedor. En test_projection también se rotan conjuntamente la escena y la cámara, se duplica la escala y se refleja la imagen invirtiendo roll y rumbo relativo.

## B · Diferenciales y calibración

[Pruebas diferenciales](auditoria/green6.log). GeographicLib sobre esfera verifica destino, rumbo y distancia en 100 trayectos de 0,1 a 50 km, con latitudes hasta ±88°. Frente al elipsoide WGS-84 el máximo fue 0,5454 % en distancia, 0,1826° en rumbo y 0,5514 % de la longitud del trayecto en posición de llegada. Esta diferencia es propia del modelo. No se sustituyó el modelo geodésico global.

Astral 3.2 frente a sun_position sin refracción, 12 meses × 7 latitudes (incluidas ±89°) × 4 horas = 336 casos. Máximos de 5,69·10⁻¹⁴° en azimut y 4,27·10⁻¹⁴° en elevación. Ambas implementaciones comparten la familia de fórmulas solares. No es una validación con observaciones instrumentales. A −1° la refracción difiere 0,0000318° por los coeficientes −20,772 y −20,774. Se conserva la fórmula existente y se comprueba por separado la rama de −0,575°. El contraste directo con Astral de refracción cubre 1°, 4°, 6° y 20°.

Curvatura. test_curvature compara terrain.cast en un DEM plano y geo._drop_m con (1−k)d²/(2R), además de la depresión del horizonte y el alcance en measure. test_pose comprueba el horizonte de mar a 500 m. pose.project sigue siendo una proyección ENU local, sin corrección general de curvatura para controles remotos.

### Cobertura de los intervalos

[Generador](../tools/audit_mc.py) · [antes](auditoria/mc-before.log) · [comparación emparejada](auditoria/mc-paired.log) · [semilla intermedia](auditoria/mc-after.log) · [última ejecución](auditoria/mc-verified.log).

La simulación usa 500 réplicas por fila. Para las medidas se muestrean distancias entre 6 y 45 m, alturas de cámara de 1,3 a 2,6 m, objetos de 1 a 5 m, focal fija de 1.000 px, error gaussiano independiente de 2 px por extremo, 3 px en horizonte y 0,1 m en altura. La versión axial conoce la distancia. Se ejecuta cmd_height sustituyendo dibujo y escritura, se toma el intervalo de uncertainty para ground y se prueba por separado la CLI. No se simulan las alturas por sombra. El intervalo lineal usa 1,96 desviaciones. Al aproximarse a una singularidad puede quedar abierto.

Para intersect se generan rayos desde orígenes a 200–1.500 m, 35–145° de separación y σ de 1° por rumbo. Se propaga la covarianza de ambos ángulos y se aproxima el cuantil radial entre los extremos unidimensional e isotrópico. Un cruce inestable puede carecer de radio. No se descartan esos casos para mejorar la cobertura. La prueba usa rumbos en los orígenes. Invertir un rumbo medido en la cámara con +180° sigue siendo aproximado para trayectos largos.

Para pose, nueve controles con profundidad entre 200 y 700 m, 2 m de error por eje horizontal, 2 px por coordenada, altura de control exacta, cámara inicial cercana y un arranque. Se generan los píxeles por fórmulas directas. Se evalúa la distancia horizontal entre la cámara real y la estimada, sin contar la altura. Cada llamada genera sus propias 60 perturbaciones con semilla interna fija. Se conservó su radio para soluciones observables. No se probó la cobertura para controles correlacionados o falsos.

| Herramienta | Antes 112 | Después 112 | Validación 114 | IC Wilson 95 % para la cobertura 114 |
|---|---:|---:|---:|---:|
| ground | 447/500 | 471/500 | 468/500 = 93,6 % | 91,1–95,4 % |
| height axial | 342/500 | 477/500 | 476/500 = 95,2 % | 93,0–96,8 % |
| height por plano | 463/500 | 479/500 | 463/500 = 92,6 % | 90,0–94,6 % |
| intersect | 371/500 | 483/500 | 471/500 = 94,2 % | 91,8–95,9 % |
| pose solve | 488/500 | 488/500 | 486/500 = 97,2 % | 95,4–98,3 % |

La primera corrección angular dio 480/500. La [repetición de la parte angular](auditoria/mc-intersect-paired.log) después del cambio esférico dio 483/500. La semilla 114 ya se había ejecutado con la versión intermedia. Estos ensayos verifican el modelo sintético declarado y no una muestra prospectiva de fotos reales.

**Hallazgo B3, gravedad alta.** Con rumbos exactos y un objetivo conocido el método plano erró 2,388 m ([R6](auditoria/red6.log), test_precise_intersection). Al bajar σ de 1° a 0,1° y 0,01°, la cobertura se hundió. El cambio usa el triángulo esférico, descarta el cruce antipodal y redondea el radio por exceso al centímetro. En la [prueba de tensión](auditoria/stress.py) de 500 casos por nivel, semilla 222, la serie [anterior](auditoria/stress.log) fue 474, 381 y 29. La [nueva](auditoria/stress-after.log) fue 475, 468 y 481.

**Límite fuera de modelo.** Con un sesgo sistemático en horizonte de 0, 15 y 40 px, pero declarando σ de solo 3 px, ground cubre 475, 175 y 82 de 500. Los intervalos no protegen contra un horizonte mal identificado. Para resolverlo se necesita una referencia de nivel independiente o abstención.

## C · Mutaciones

[Programa](../tools/mutation_check.py) y [salida completa con línea, columna, cambio y primer test que lo mata](auditoria/mutation-checked.log). El controlador usa biblioteca estándar y uv ejecuta las dependencias de los tests. Compila en memoria un solo cambio de AST, sustituye la función o propiedad, ejecuta test_audit y restaura el original incluso si hay excepción. Comprueba primero la línea base. Se puntúa únicamente el archivo nuevo. Los tests antiguos se ejecutan por separado y no se atribuyen muertes adicionales. Se muestrean funciones explícitas, 16 variantes por módulo con semilla 11. No es una estimación de cobertura de todos los operadores posibles.

| geo | pose | sun | measure | terrain | tiles | board | Total |
|---:|---:|---:|---:|---:|---:|---:|---:|
| 15/16 | 16/16 | 14/16 | 16/16 | 16/16 | 16/16 | 16/16 | 109/112 |

35 cambios de signo, 59 desplazamientos de uno, 6 permutas de argumentos, 6 intercambios de ejes y 6 cambios de comparación. [Primera ronda](auditoria/mutations.log) de 90/112. Se añadieron controles de refracción, fracciones de segundo, escala, componentes laterales, posición del muestreo y límites de rejilla y bbox. Al eliminar la dependencia del plano local en intersect volvió a sobrevivir un intercambio de eje en _enu. Una prueba directa de la componente norte lo mata ahora.

| Superviviente | Razón y tratamiento |
|---|---|
| geo.bearing, línea 197, +360 por −360 | Equivalencia matemática módulo 360. Solo posibles diferencias de redondeo sin significado físico |
| sun.sun_position, línea 108, +180 por −180 | Desfase de una vuelta completa reducido módulo 360 |
| sun.sun_position, línea 104, menor que por menor o igual a 10⁻⁹ | No se obtuvo igualdad exacta del producto trigonométrico con el umbral. Sigue vivo. La dirección se vuelve singular y una prueba con funciones trigonométricas simuladas no validaría la física |

## E · Riesgos adversarios y fallos de servicio

En test_supported_risk se construye un tablero positivo con dos archivos distintos y una condición de falsación. El control sin riesgo mantiene el punto. Con cada una de 13 etiquetas se bloquea, incluso conservando el respaldo aparente. Las etiquetas cubren espejo, réplica, homónimo, síntesis, captura con interfaz, recorte, zoom, noche, contraluz, hemisferio, falta de horizonte, reloj y GPS. test_risks comprueba adicionalmente un tablero vacío. El primer control evita acreditar éxitos por falta de candidatos. Son inyecciones de estado declarado, no una prueba de detección automática de falsificaciones. El uso de un EXIF falso real, una réplica real y una foto generada por IA no quedó verificado.

Para liberar el punto se comprueban nivel de calle o punto, alternativas con cuota ≥15 %, condición de falsación y dos pistas favorables leídas o calculadas con archivos distintos no vacíos. También cuentan contradicciones de jerarquía, coordenadas y radio en el merge. Los umbrales son conservadores y no están calibrados como probabilidades. El ranking sigue visible como hipótesis. Una copia de archivo con otro nombre, una etiqueta omitida o un texto engañoso pueden eludir la comprobación. check sigue siendo un diagnóstico textual. Un agente debe respetar los fallos impresos, incluidos los que no forman parte del merge.

Seis métodos prueban directamente errores de servicio o disco en test_audit. Son failed_render, empty_tiles, baidu_image, baidu_lookup, poi_service y reverse_services. La prueba baidu_image cubre tanto el render como la hoja comparativa. Se simulan escritura fallida, descarga ausente, timeout, HTML, JSON de error y motores sin éxito. Se preserva el comportamiento de biblioteca no estricto para consumidores antiguos. El uso de imágenes grises por consumidores que no soliciten strict, una descarga parcial que sí se pueda decodificar y las respuestas HTTP semánticamente vacías siguen requiriendo control.

## F · Medir primero

La rama de horizonte automático exige acuerdo ≥0,75 y fila central entre 15 % y 85 % del alto. La alternativa de fugas exige dos direcciones, acuerdo ≥0,20 en cada una, focal válida y campo entre 25° y 140°. Se conserva el filtro de balanceo de 12°. El acuerdo se publica como support_fraction. No se asigna una probabilidad de acierto sin datos etiquetados. Se propagan 3 px para horizonte suministrado y el mayor de 15 px o 2 % del alto para el automático. La focal estimada por fugas se explora con ±10°. Una fuga manual sigue siendo una hipótesis.

[Comparación de las mismas fotos](auditoria/survey-comparison.log). En la tanda 11, 11/16 fotos daban tabla antes y 3/16 después. Desaparecieron, entre otras, las filas 611 y 165 de 768. Los dos casos locales, atardecer y ladera-pizarra, quedaron sin tabla tanto antes como después. No hay distancias de verdad terreno para establecer precisión en esos dos casos. La prueba usó el supuesto streetview también para estos dos, sin influencia sobre la abstención. La comparación es una medición de frecuencia de emisión.

[Ensayo sintético](auditoria/synthetic.py) y [resultados](auditoria/synthetic.log). En el plano frontal el horizonte 300 se estimó en 298,3 y los cuatro intervalos contienen la verdad. La pendiente 0,05 se estimó en 2,86°. Sin textura, con bajo contraste o con las dos barras periféricas no se publicaron distancias. **F3 abierto**. Un borde de pared a 240 px fue aceptado a 238,3 con acuerdo 1,0 y cuatro distancias. El ráster contiene el mismo tipo de salto que el control válido. La geometría de una línea sola no permite separarlos. Se necesita comprobar el contenido de la escena o una segunda referencia de nivel.

## Riesgos abiertos, por prioridad

1. **Calibración real y fuga de información.** Hace falta otro operador o un corpus reservado con localizaciones inéditas, nombres opacos, separación por lugar y revisión visual de las clases antes de abrir las claves. Congelar el modelo y los umbrales, medir por separado acierto y abstención y obtener suficientes altas. Incluso 0 errores de 59 altas independientes solo acotaría el error por debajo del 5 % con confianza unilateral del 95 %.
2. **Confianza semántica.** Dos archivos pueden depender del mismo hecho. Falta autenticar procedencia, distinguir una consulta exitosa de una coincidencia visual y exigir controles negativos con ubicaciones rivales. Los cambios concurrentes de agrupación de pistas no resuelven por sí solos esa validación.
3. **Horizonte y sesgos sistemáticos.** Contrastar contra escenas con inclinación del terreno, fotogrametría de referencia, lente y focal conocidas. Ante una sola transición horizontal sin contexto, registrar el riesgo y omitir el punto. La etiqueta reliable actual describe aceptación geométrica y puede resultar engañosa.
4. **Servicios y disco.** Falta interceptar cada operación de red, escritura, caché y proceso externo en cada subcomando. Incluir respuestas vacías con HTTP 200, teselas parciales, caché antigua, cuota, permisos y disco lleno. El arnés comprueba patrones y archivos, por lo que un archivo no vacío puede pasar sin contener información útil.
5. **Geometrías extremas.** Faltan validación de la inversión de visuales largas, cajas transmeridianas completas, observaciones cercanas al cenit, controles mal etiquetados, errores comunes de mapa y datums verticales mixtos. Se necesita comprobar el modelo con mediciones externas. Las tasas de simulación no justifican reducir el radio real.

## No verificado

- Cero altas equivocadas en uso real, mejora causal entre semillas y seis imágenes visualmente válidas de cada clase.
- Detección automática de los trece riesgos a partir de píxeles o metadatos. Se verificó el bloqueo cuando se declaran.
- Ausencia universal de éxito falso. Cuatro comprobaciones del arnés solo arrancan herramientas. El registro de cada ejecución distingue los fallos externos.
- Cobertura fuera de los modelos ensayados, en particular sesgos de horizonte, alturas por sombra, datos correlacionados o inversión de señales lejanas.
- Inventario exhaustivo de cada interfaz externa. Los contratos descritos se limitan a las fronteras inspeccionadas. No se verificaron todas las combinaciones de recorte, EXIF y proveedores.
- Controles temporales exactos cada 45 minutos durante la interrupción de la sesión. El [registro de progreso](auditoria-progreso.md) contiene los hitos efectivos.

## Reproducción y archivos

Desde la raíz, usar un directorio de salida nuevo para conservar informes anteriores. Las claves están fuera del árbol. Los tableros, las capturas de contraste y los logs de esta auditoría se conservan en informes/auditoria. Las dependencias científicas son de pruebas. Los comandos de producción no requieren Astral ni GeographicLib.

```bash
uv run skills/orbis-terrae/tests/test_audit.py -v
python3 tools/test_benchmark.py
python3 tools/mutation_check.py
uv run tools/audit_mc.py 114
uv run --with numpy,pillow python informes/auditoria/closure.py
uv run --with numpy,pillow python informes/auditoria/stress.py
python3 informes/auditoria/synthetic.py
python3 tools/verify_tools.py --heavy --out-dir /tmp/orbis-verificacion-nueva
(cd skills/orbis-terrae && for t in tests/test_*.py; do uv run "$t" || exit 1; done)
```

[Changelog](../skills/orbis-terrae/CHANGELOG.md) · [Test por línea de trabajo](../skills/orbis-terrae/tests/test_audit.py) · [Tests del generador](../tools/test_benchmark.py) · [Reconstrucción de paquetes](auditoria/packs-verified.log). Se utilizaron directorios separados para las reconstrucciones de paquetes a fin de preservar los existentes.

## Acta de ejecución

- [Suite independiente](auditoria/tests-checked.log). **508 tests, 21 archivos, 21 OK**. El nuevo test_audit contiene 27 métodos. Los otros archivos incluyen el trabajo concurrente presente en el árbol al repetir la suite.
- [Generador](auditoria/benchmark-checked.log). **2/2 OK** fuera de la suite del skill. El caso de muestra vacía usa un directorio temporal y verifica que se devuelva error.
- [Mutaciones](auditoria/mutation-checked.log). **109/112**, incluidos los tres supervivientes en el denominador.
- [Ejecución intermedia fallida](auditoria/delivery/verificacion.json). **1 fallo de 44**. El navegador no arrancó en revimg-query. La causa de ese fallo de arranque no está establecida. La nueva ejecución consiguió arrancar el navegador y realizar la consulta en 8,2 s.
- [Huella del código auditado](auditoria/files.sha256). Se puede comprobar desde la raíz con `sha256sum -c informes/auditoria/files.sha256`. Los cambios se mantienen sin commit ni push.
- [Último arnés pesado](auditoria/heavy-verified.log) · [Informe por herramienta](auditoria/verified/INFORME-HERRAMIENTAS.md) · [JSON con órdenes y tiempos](auditoria/verified/verificacion.json) · [Código de salida](auditoria/verified.exit). **Salida 0. De 44 comprobaciones, 40 OK, 4 solo arranque, 0 fallos, 0 omitidas. Suite interna 508 pruebas en 21/21 archivos verdes.** Solo se comprobó el arranque en start-revimg, start-sat_scan, start-match y start-refresh. La consulta de texto de revimg sí se ejecutó por separado.
