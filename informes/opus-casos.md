# Casos u1, u2, u3 — informe de Opus

Fecha: 13-12-2026. Carpeta de trabajo: `casos/opus/<caso>/` (tablero `board.json`, medidas en `measure/`, recortes `z_*.png`). No abrí resultados ni carpetas de otros solucionadores (`casos/entrada/*/resultado.md`, `fallos.md`, `work/`); sí `casos/entrada/mejora-u1/`, que el encargo señala. Todo lo que no tenga comando y archivo está marcado **sin verificar**.

Términos: confianza **alta / media / baja** por nivel (ciudad / zona / calle / edificio). LR = razón de verosimilitud que se apuntó en el tablero (≥1 a favor, <1 en contra); el tablero la recorta a 1/3–3 si el indicio es inferido y 1/5–5 si es observado.

## Resumen y dónde se atasca el sistema

> **Corrección del dueño (13-12-2026, después de escribir este informe):** las tres fotos **sí están en Google Maps**. El encargo decía lo contrario. Consecuencia: el panorama existe, así que un "no encontrado" en u1 y u2 se debe a un hueco del muestreo (calles que faltan en OSM, una captura histórica distinta de la que devuelve `gsv.py near`, o un pueblo que no está en la lista), no a que la escena falte en Street View. Esto sube el peso de esas causas en los pre-mortem de u1 y u2.

| Caso | Resultado | Nivel fijado | Prueba que decidiría | Coste |
|---|---|---|---|---|
| u1 | (b) tabla de hipótesis; las tres "Almunia" desfavorecidas con búsquedas verificadas por recall | país alta, valle del Ebro media | captura sin recortar (tarjeta de dirección) o fecha de captura | 1 mensaje |
| u2 | (b) ~900 entradas de pueblo de Cataluña buscadas sin coincidencia, recall 3/3 | Cataluña media | repetir sin exigir `leisure=park` en Girona + N. Barcelona | ~1,5 h |
| u3 | (b) región | Mediterráneo español baja–media | tipo exacto de pilona/poste con imagen de más resolución, y corredor OSM por provincia | 20 min + ~2 h/provincia |

Ningún caso llega a (a). **Dónde se atasca:**
1. **La generación de candidatos depende de OSM.** Las tres búsquedas fuertes (calles de OSM en u1, semáforo+parque+campo en u2) solo ven lo que OSM etiqueta. El dueño dice justo eso: "no está en OSM". La segunda fuente independiente que encontré (Catastro, plantas por parcela) solo existe en España y para edificios.
2. **El ranking de Street View es fiable cuando el panorama está en el conjunto** (recall 3/3 a rango 1 en u1 y u2), así que el cuello de botella no es la comparación de imágenes, sino **qué panoramas entran en el conjunto**.
3. **La información más barata y decisiva está fuera de la foto recortada**: la tarjeta de dirección y la fecha de captura que Google Maps muestra arriba a la izquierda. Pedirla cuesta un mensaje.

---

## u1 — "Almunia" (pueblo de Aragón)

### Resultado en una línea
**No se fija un punto.** Los tres pueblos llamados "Almunia" quedan desfavorecidos con búsquedas cuya fiabilidad sí comprobé; la hipótesis que más pesa ahora es **"otro pueblo del valle del Ebro"** (el nombre del dueño sería un error o una etiqueta de comarca). Resultado tipo (b) del criterio de éxito.

### Medidas (paso 1)
| Medida | Valor | Supuesto | Archivo |
|---|---|---|---|
| Fila del horizonte | 512 (503–521) | puntos de fuga de la fachada | `mejora-u1/medidas/m1_vanishing.json`; `u1/measure/survey.json` |
| Altura de cámara | ≈2,3 m (2,1 Corsa / 2,6 GLC) | alturas de coche conocidas | `mejora-u1/medidas/m2a.json`, `m2b.json` |
| Fachada blanca | 5,7 m (5,35–6,13) y 5,9 m por la puerta | dos métodos independientes | `mejora-u1/medidas/m5.json`, `m4.json` |
| Distancias al suelo | fila 602: 13–45 m; fila 669: 7,7–26 m | campo de visión 65–110° sin EXIF | `u1/measure/survey.json` |
| Eje de la calle | punto de fuga de las fachadas en x≈2200–3000 (fuera del cuadro, a la derecha) → la cámara mira ~55–65° a la izquierda del eje | sin focal, rango | K33 del tablero |

Lo que cambia la búsqueda: el "fondo" del centro **no es el final de la calle** sino una abertura lateral (plaza/aparcamiento con muro de contención) del mismo lado que la casa blanca; la calle sigue hacia la derecha, con el paso de cebra.

### Observación (paso 2): 41 indicios en `u1/board.json` (K1–K41)
Selección (estado entre corchetes):
- [leído] Marca "© 2026 Google", brújula y zoom: captura de Street View. [observado] placa azul "25" (o 23) → lado impar. [observado] placa de vado en el edificio de ladrillo.
- [observado] Secuencia de fachadas: ladrillo caravista de 3 plantas · casa blanca de 2 plantas con alero de dos hiladas de teja árabe y zócalo gris rugoso · bloque de ladrillo de 4 plantas con balcones verdes en esquina · abertura con muro de piedra y aparcamiento · casa de tapial/adobe de 2 plantas en esquina · ladrillo de 3 plantas. Paso de cebra junto al tapial.
- [observado] Calle de dos carriles con línea central discontinua y sin bordes; farola de báculo con cabeza LED plana; cables grapados en fachada; antenas Yagi; poste de hormigón.
- [observado] Árbol desmochado y parra sin hoja → reposo vegetativo; [inferido] invierno.
- [inferido] Sol bajo detrás-izquierda de la cámara (sombras de coches a la derecha; el hastial de tapial que mira hacia atrás, muy iluminado; la fachada blanca sin la sombra de su farola).
- [inferido] Era: Mercedes GLC Coupé (desde 2016) → captura ≥2016.
- Negativos [observado]: sin montañas sobre los tejados (ocultas por debajo de ~3,5°), sin parabólicas, sin aceras rojizas.
- [inferido, mismo grupo] clima seco interior y tradición ladrillo+tapial: ambos dicen "valle del Ebro / Meseta" y **cuentan una vez**.

### Hipótesis (paso 3)
| Hipótesis | Prior | Evidencia aplicada (LR) | Peso final del tablero |
|---|---|---|---|
| H1 La Almunia de Doña Godina | 0,40 | temporada compatible (×1,5); 1697 panoramas sin coincidencia (×0,3); patrón del Catastro sin coincidencia (×0,6) | 22 % |
| H2 Almunia de San Juan | 0,20 | sin captura invernal ≥2016 (×0,25, ver nota); Catastro sin coincidencia (×0,6) | 6 % |
| H3 Almuniente (otra "Almunia") | 0,07 | 189 panoramas 2025-03/04 sin coincidencia (×0,3) | 4 % |
| H4 Otro pueblo del valle del Ebro (etiqueta errónea o de comarca) | 0,28 | — | **57 %** |
| H5 "No es lo que parece" (panorama de usuario, montaje, otro país) | 0,05 | — | 10 % |

Nota de honestidad: el LR 0,25 de H2 lo admitió el tablero porque el indicio de fechas es "calculado", pero solo significa algo junto con la observación "árbol sin hoja". Ese es justo el fallo que arreglé (`--depends`, ver informe del método); con la regla nueva sería 0,2 como mínimo, no cambia la conclusión.

### Falsación escrita antes de buscar (`board.py falsify`)
1. Abandonar si ninguna calle tiene la secuencia de fachadas descrita, con el cebra junto a la casa de tapial.
2. Abandonar si todas las capturas de esa calle son con hoja (sin captura nov–mar ≥2016).
3. (H1) Abandonar si, desde el punto candidato y en la fecha de la captura (feb. 2024), el sol no queda 90–150° a la izquierda del rumbo.

### Pruebas ejecutadas (paso 4), de barata a cara
| Prueba | Qué separa | Coste | Resultado | Archivo |
|---|---|---|---|---|
| Fechas de Street View | temporada × pueblo | segundos | San Juan: 2011-03, 2022-10, 2025-04 (ninguna invernal ≥2016; abril 2025 con árboles en hoja). La Almunia: casi todo 2024-02 (invierno). Almuniente: 2008-11, 2025-03 | `gsv.py near` (salida en consola, recogida en K36, K37); `u1/recall/q_bFCEL7EFdQ9DZp8vEfNdJg.jpg` |
| Lista de lugares "Almuni*" en OSM | ¿qué otras "Almunia" hay? | 1 min | 37; pueblos: La Almunia de D.G., Almuniente, La Almunia del Romeral (aldea en ladera), el resto parajes | `u1/almunia.ql` (salida en consola) |
| **Prueba de recall del ranking previo** | ¿vale el "no encontrado" de `mejora-u1`? | 10 min | 3/3 panoramas conocidos de San Juan, renderizados como captura ancha con otro rumbo, salen 1.º con 148–449 inliers | `u1/recall/r_q_*.json` |
| Ranking de Almuniente (189 panoramas) | H3 | 8 min | mejor 9 inliers, nada | `u1/almuniente/ranked.json`, `ranked.jpg` |
| Patrón del Catastro (INSPIRE, plantas por parcela): parcela de 2 plantas que toca una de 3 y otra de ≥4 | H1, H2 sin depender de OSM ni del muestreo de calles | 15 min | San Juan 11 candidatos (66 vistas), La Almunia 23 (138 vistas): ninguno coincide a ojo ni por SIFT (máx. 10 inliers) | `u1/catastro/sj_rank.jpg`, `al_rank.jpg`, `*_cands.json` |
| Marca de agua: ¿año de captura o de captura de pantalla? | fecha de la captura | 5 min | **no resuelto**: el panel del navegador estaba oculto y WebGL no pintó | — |

### Dos pasadas (paso 5)
Pasada 1: Street View por calles de OSM (previa, verificada con recall). Pasada 2: Catastro por plantas (independiente de OSM). Coinciden: ninguna "Almunia" muestra la escena. No difieren en decenas de km; coinciden en el "no".

### Conclusión
- **Coordenadas: ninguna.** Región: valle medio del Ebro (Zaragoza/Huesca/Navarra Ribera) o Tierra de Campos, por arquitectura y clima.
- Confianza: país alta (España: placa, idioma de la placa de vado, matrículas UE de formato español, Street View) · región (valle del Ebro) media · ciudad baja · calle y edificio no se dan.

### Pre-mortem: por qué podría estar equivocado
1. **El panorama está en La Almunia pero en una calle que OSM no tiene** (el dueño dice "no está en OSM") o solo como captura histórica. Es la causa más probable de error. Lo comprobé en parte con el Catastro (no depende de OSM), pero el filtro de plantas puede fallar si el Catastro cuenta las plantas de otra manera (bajo cubierta, parcelas fusionadas).
2. La placa no es "25" o no es la del número del portal.
3. "Almunia" es el nombre del municipio en la tarjeta de dirección recortada (el rectángulo negro de arriba a la izquierda) y la escena está en un núcleo o barrio del término fuera de mis cuadros.

### Qué falta y cuánto cuesta
- **La captura sin recortar** (la tarjeta de dirección arriba a la izquierda) o la fecha de captura: 1 mensaje al dueño, decide entre H1–H4 de inmediato.
- Leer la marca de agua de un panorama de fecha conocida con el panel del navegador visible: 5 min; dice si "2026" es la fecha de captura (si lo es, La Almunia queda fuera porque no tiene capturas de 2026 en el casco).
- Si es H4: ranking de Street View en los pueblos del valle del Ebro con capturas de invierno ≥2016 y casas de tapial; ~1 h por cada 5 pueblos de tamaño medio. Sin una pista nueva no tiene sentido empezar.

---

## u2 — "PORTES OBERTES / LLAR D'INFANTS" (Cataluña)

### Resultado en una línea
**No se fija un punto.** Cataluña húmeda interior (Girona o el norte de Barcelona), primavera; una búsqueda de ~900 entradas de pueblo con semáforo por toda Cataluña, con recall comprobado, no encontró la escena. Resultado tipo (b).

### Medidas
| Medida | Valor | Supuesto | Archivo |
|---|---|---|---|
| Horizonte | no encontrado automáticamente (árboles y casas) | — | `u2/measure/survey.json` |
| Cámara | 2,5 ± 0,3 m (coche de Street View) | supuesto | idem |
| Campo de visión | 65–110° | sin EXIF | idem |
No hay distancias fiables sin horizonte; no las doy.

### Observación: 38 indicios en `u2/board.json`
- [leído] "PORTES OBERTES / LLAR D'INFANTS" (catalán; OCR coincide 6 y 2 veces); tercera línea ilegible; logotipo azul/verde. [inferido] Es un anuncio municipal en una valla: la guardería puede estar en otro punto del pueblo.
- [leído] "© 2026 Google"; la flecha blanca sobre el césped es la flecha de navegación de Street View, no una pista.
- [observado] Bandera roja y amarilla en lo alto de una farola (senyera o estelada; no se ve la estrella).
- [observado] Semáforo en brazo curvo verde sobre el carril, otro más adelante; triángulo de peligro con semáforo y placa debajo (ilegible). [inferido] Posible "semàfor de control de velocitat" de entrada de pueblo.
- [observado] Carretera de dos carriles con rayas de borde que sale del pueblo hacia lomas boscosas; a la izquierda, árboles de ribera con quitamiedos; señal de dirección azul (de espaldas).
- [observado] Césped grande con margaritas, rocalla con monolito, bancos, camino; seto dorado recortado (~70 m) a lo largo del bordillo.
- [observado] Casas aisladas y pareadas modernas de 2 plantas, vallas de paneles grises de hormigón, ciprés, pino podado en nubes; farolas en "Y".
- [observado] Ford Fiesta Mk7 (2013–17) por la izquierda: circulación por la derecha. Sin cables aéreos.
- [inferido, mismo grupo "clima"] hierba verde, árboles de ribera, lomas boscosas → Cataluña húmeda, no el llano de Lleida (cuentan una vez).
- [observado, grupo "estación"] árboles brotando y margaritas → primavera (marzo–mayo).

### Hipótesis
| Hipótesis | Prior | Evidencia aplicada (LR) | Peso |
|---|---|---|---|
| Girona interior (Gironès, Selva, Pla de l'Estany, Garrotxa) | 0,35 | búsqueda OSM+Street View sin coincidencia (×0,8) | 34 % |
| Norte de Barcelona interior (Osona, Vallès, Moianès, Bages, Maresme interior) | 0,33 | ×0,8 | 32 % |
| Lleida o Tarragona | 0,14 | ×0,8 | 13 % |
| Catalanohablante fuera de Cataluña (Andorra, Franja, Cataluña Norte) | 0,10 | — | 12 % |
| "No es lo que parece" (cartel reutilizado, otro país) | 0,08 | — | 10 % |

El LR es solo 0,8 porque la búsqueda únicamente cubre los sitios donde OSM etiqueta el césped como `leisure=park` y el semáforo existe en el mapa.

### Falsación escrita antes de buscar
1. Abandonar un punto si el semáforo no está en el borde del casco (campo o árboles a ≤150 m por delante).
2. Abandonar si el césped queda a la izquierda de la carretera saliendo del pueblo.
3. Abandonar si no hay una calle de casas aisladas al otro lado del césped.

### Pruebas ejecutadas
| Prueba | Qué separa | Coste | Resultado | Archivo |
|---|---|---|---|---|
| `intake.py` (OCR, Yandex, Baidu) | búsqueda inversa | 4 min | OCR lee el cartel; sin coincidencias | `u2/intake/intake.md` |
| OSM: semáforo ≤60 m de parque y ≤1,5 km de guardería (NE de Cataluña) | — | 5 min | 3529 resultados: demasiado amplio (Barcelona) | `u2/sig_park.json` |
| OSM por teselas de 0,5°×0,8°: semáforo ≤70 m de `leisure=park` y ≤200 m de campo/prado/bosque/frutal | entrada de pueblo | 25 min (Overpass saturado; la consulta de toda Cataluña se queda sin memoria) | **900** semáforos (las 20 teselas respondieron tras reintentos) | `u2/edge/t*.json`, `u2/edge_all.json` |
| Panoramas de cada uno (4 rumbos, fov 100) | — | 20 min | 3444 vistas | `u2/edge_sheet.index.json` |
| **Recall** (`match.py recall`, nuevo) sobre 400 vistas del mismo índice | ¿el ranking encuentra lo que hay? | 10 min | 3/3 en el puesto 1 (257–302 inliers) | `u2/recall.json`, `u2/recall.log` |
| Ranking de las 3444 vistas contra la foto | — | 15 min | mejor 6 inliers; nada coincide | `u2/edge_rank.json`, `u2/edge_rank.jpg` |

### Conclusión
- **Coordenadas: ninguna.** Cataluña (por el cartel y la bandera), mitad húmeda; primavera.
- Confianza: país alta (España: catalán oficial en un cartel municipal, señal P-3, Street View) · comunidad (Cataluña) media · comarca baja · resto no se da.

### Pre-mortem
1. **El césped no está en OSM como parque** (puede ser `landuse=grass`, `leisure=garden` o nada). Es la causa más probable de que la búsqueda no lo encontrara.
2. El semáforo no está mapeado en OSM (en pueblos pasa a menudo).
3. La foto es de una captura de Street View más antigua que la que devuelve `gsv.py near` y la escena cambió (seto o casas nuevas).

### Qué decidiría y cuánto cuesta
- **Repetir la búsqueda con `landuse=grass|recreation_ground` o sin la condición de parque**, solo en Girona y el norte de Barcelona: ~1,5 h (más candidatos, mismo recall).
- Pedir al dueño la imagen sin recortar o, si la tiene, la fecha de captura: decide de inmediato.
- Leer el logotipo del cartel en una imagen de más resolución: si es de un ayuntamiento, da el municipio.

---

## u3 — carretera rural mediterránea

### Resultado en una línea
**Región, no punto.** Mediterráneo español a finales de otoño o invierno; Cataluña costera/prelitoral es la hipótesis más pesada (37 %) pero sin ninguna prueba verificada que la separe de Valencia o Andalucía. Resultado tipo (b).

### Medidas
| Medida | Valor | Supuesto | Archivo |
|---|---|---|---|
| Horizonte | fila 423, alabeo −2,4° | dos puntos de fuga (acuerdo 42 % y 21 %) | `u3/measure/survey.json` |
| Campo de visión | ≈67° (±10°) | estimado de los puntos de fuga | idem |
| Suelo | fila 618: 9,6–25 m; fila 505: 17–66 m | cámara 2,5 m supuesta | idem |
| Carretera | ~5–6 m de calzada, un carril por sentido | a ojo con la raya central y el quitamiedos | **sin verificar** (`measure.py ground` con dos bordes: pendiente) |
| Colinas del fondo | 0,3–0,8° sobre el horizonte | hfov 67° | a ojo sobre `z_center.png` |

### Observación: 35 indicios en `u3/board.json`
- [leído] "© 2025 Google". [observado] ningún texto.
- [observado] Calzada estrecha con raya central discontinua, sin rayas de borde, parches; quitamiedos a ambos lados en un tramo corto (paso de arroyo o terraplén); el de la derecha se abre (camino o cruce).
- [observado] **Pilona de celosía** de un circuito, cintura estrecha, crucetas arriba (clase 66–132 kV) a 100–300 m a la izquierda; poste de media tensión con cruceta y aparato a media altura.
- [observado] **Los pinos de la izquierda no son piñoneros**: copas altas e irregulares (pino resinero o carrasco); a la derecha, una masa densa de copas planas oscuras (piñoneros o encinas/alcornoques); un olivo aislado; garriga en la loma de la izquierda.
- [observado] **Plantación joven de árboles caducifolios sin hoja**, en filas con tubos blancos (almendro o frutal). [inferido] Hierba seca con brotes verdes → otoño tardío–invierno mediterráneo.
- [observado] Pared ocre detrás de los pinos; llano abierto y colinas bajas lejanas.
- Negativos [observado]: sin eucaliptos (que empujarían a Portugal/Huelva), sin viñas, sin palmeras, sin nieve.

### Hipótesis
| Hipótesis | Prior | LR aplicado | Peso |
|---|---|---|---|
| Cataluña costa/prelitoral | 0,30 | ×1,5 (mezcla de especies, inferido) | 37 % |
| Comunidad Valenciana (llanos) | 0,15 | ×1,5 | 19 % |
| Andalucía/Murcia | 0,15 | ×1,3 | 16 % |
| Portugal (Setúbal, Alentejo litoral, Algarve) | 0,15 | ×0,8 | 10 % |
| Italia/Francia mediterránea | 0,15 | ×0,8 | 10 % |
| "No es lo que parece" (interior: Extremadura, Castilla) | 0,10 | — | 8 % |

### Pruebas ejecutadas
| Prueba | Resultado | Archivo |
|---|---|---|
| `intake.py` (OCR + Yandex + Baidu) | sin texto; búsqueda inversa sin coincidencias | `u3/intake/intake.md` |
| `season.py check` régimen templado | da diciembre–febrero para "árboles sin hoja" pero puntúa "hierba seca" como verano: **la tabla no sirve para clima mediterráneo** | consola; motivó el cambio de `season.py` |
| `season.py check --regime mediterranean` (nuevo) | diciembre +2,0; noviembre y enero +1,4 | consola |

No ejecuté búsquedas de corredor (pilona × carretera estrecha) ni ranking de Street View: en todo el Mediterráneo ibérico es del orden de 10⁴ cruces, y sin acotar a una provincia no cabe en el presupuesto.

### Conclusión
- **Coordenadas: ninguna.** Mediterráneo ibérico, llano litoral o prelitoral; fecha probable noviembre–enero.
- Confianza: país media (España; Portugal e Italia no descartados) · región baja · resto no se da.

### Pre-mortem
1. Los "pinos piñoneros" de la descripción previa eran en parte otra especie: si son pino resinero, Portugal y el interior suben.
2. La plantación podría ser de cerezos o pistachos (pistacho → Castilla-La Mancha/interior).
3. "Mediterráneo" viene del dueño: es una hipótesis, no un dato.

### Qué decidiría entre las dos primeras y cuánto cuesta
- **Tipo exacto de pilona y de poste**: Red Eléctrica/E-Distribución en Cataluña frente a Iberdrola en Valencia usan crucetas distintas. Recortar a mayor resolución la imagen original (si el dueño la tiene) y comparar con catálogos: 20 min.
- **Corredor OSM**: `power=tower` a ≤300 m de una carretera `tertiary/unclassified` con `bridge`/`culvert` y huerta de frutales a ≤200 m, por teselas, en Girona+Barcelona primero, y ranking con `match.py` + `recall`: ~2 h por provincia.
