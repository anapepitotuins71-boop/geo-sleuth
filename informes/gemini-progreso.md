# Registro de progreso — Gemini (OSINT web + navegador + datos oficiales)

Última actualización: 2026-12-15 17:19 CET

## Estado por caso

- **u1 (`casos/entrada/antigravity/u1.jpg`) — RESUELTO (nivel edificio, confianza alta)**
  - Hallazgo: **Av. del Corazón de Jesús, 25 (Z), La Almunia de Doña Godina (Zaragoza)**, referencia catastral `6230106XL3963A`.
  - Coordenadas de cámara (WGS84): `41.475948, -1.369413` (± 5 m), rumbo ≈ 115° ESE, panorama `Bl-Z-YDFWxvQF8F9WRqHuQ` (marzo 2024).
  - Vía de resolución: lectura de placa azul `25` → barrido exhaustivo en Catastro oficial (`OVCCallejero` + `OVCFotoFachada`) de todos los portales #25 y #23 de La Almunia de Doña Godina (131 calles) y Almunia de San Juan (70 calles) → 90 parcelas, 79 fotos descargadas → coincidencia directa en `AV CORAZON DE JESUS 25(Z)`.
  - Verificación cruzada: foto de fachada oficial Catastro (6 rasgos arquitectónicos fijos), ortofoto oficial IGN PNOA z19 (vuelo `2024-09`, 0,25 m/px), `sun.py overlay` (sol 2024-03-15 08:30 CET, elev 12,8°, az 104°), comprobación de Mapillary/Panoramax/Bing Maps/KartaView/Wikimedia Commons, lámina `u1_evidence.jpg` generada con `evidence.py`.

- **u2 (`casos/entrada/codex/u2.jpg`) — EN CURSO**
  - Medidas completadas (`measure.py survey/camheight/scale`, horizonte ≈ 318 px, altura de cámara 2,12 m por peatón / 2,98 m por Ford Fiesta, lona ≈ 3,32 × 1,29 m).
  - Texto leído en cartel: `PORTES OBERTES / LLAR D'INFANTS / 15 d'abril` (+ franja horaria y gráfico diagonal verde/azul a la derecha).
  - Otros rasgos: carretera de 2 carriles con mediana/parque alargado curvo y seto amarillo continuo, semáforo en brazo curvo **verde**, señal P-3 con placa azul de dos líneas debajo, dos senyeres, chalets modernos a la derecha, bosque/campo abierto a la izquierda.
  - Búsqueda inversa hecha en TinEye (0 coincidencias) y Yandex Imágenes (4 capturas limpias, sin coincidencia exacta; falló `revimg.py` en el primer intento con salida 0 y modal abierto). Bing Visual Search y Google Lens headless tuvieron fallos de interfaz/procesamiento (registrados en `fallos.md`).
  - Descargado el registro oficial completo de la Generalitat (`analisi.transparenciacatalunya.cat`, dataset `kvmv-ahh4`, curso 2026/2027): 1.019 llars d'infants / escoles bressol (702 denominadas *Llar d'infants*, 402 municipios con exactamente 1).
  - Generadas 2 hojas de contacto ICGC z16 de 59 centros prioritarios (`15 d'abril` / `13 d'abril` y comarcas afines).
  - Descargando extracto OSM oficial de Geofabrik `cataluna-latest.osm.pbf` (~263 MB, >83 %) para cruce geoespacial exhaustivo local (semáforos/parques/setos/rotondas/carreteras principales + `llars_catalunya.json`) ante la caída de los mirrors públicos de Overpass.

- **u3 (`casos/entrada/claude/u3.jpg`) — EN CURSO**
  - Medidas completadas (`measure.py vanishing` → horizonte fila 410, residuo 0,1 px; altura de torre de celosía ≈ 22 m [13–30 m]).
  - Búsqueda inversa hecha en Yandex Imágenes (3 capturas, sin coincidencia exacta) y TinEye (0 coincidencias).
  - Rasgos clave: carretera rural estrecha de 2 carriles con línea discontinua central sin arcén, pequeño puente/alcantarilla con biondas a ambos lados, señal redonda a ambos lados tras el puente, plantación joven con tutores blancos a la izquierda, masía ocre entre pinos piñoneros sobre montículo a la izquierda, poste de CT intemperie + torre de celosía (~22 m) de línea eléctrica en ángulo agudo respecto a la carretera, olivar + pinar de pino piñonero a la derecha, llanura con sierras bajas al fondo.
  - Siguiente paso: ejecutar `/tmp/geo_pbf/scan_cat.py` sobre Cataluña (puente rural + `power=tower` + `power=transformer` + olivar) y, si no aparece, ampliar a Baleares, Murcia, Comunidad Valenciana y Andalucía.

