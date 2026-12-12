# Orbis Terrae

*Español abajo · [English first](#english)*

## English

**Orbis Terrae** is an open-source skill that helps an AI work out **where and when a photo was taken**. It does not guess: it lists the visible clues (text, signs, plates, vehicles, buildings, vegetation, terrain, shadows), proposes alternatives, looks for counter-examples and states what has and has not been verified.

- **Method:** three passes (inventory, candidates, counter-examples), a candidate board with evidence caps per status, and answers from coarse to fine (country, region, city, street).
- **Data:** 34 country packs (plates, phone prefixes, postal codes), a catalogue of 100+ visual patterns, global tables (driving side, dialling codes).
- **Tools (Python 3.10+):** EXIF/XMP and OCR intake, OpenStreetMap/Overpass/Nominatim, satellite and street-view comparison, sun/shadow and terrain geometry, image similarity (CLIP, DINOv2, OpenCV).
- **Platforms:** Claude (plugin), Codex, Antigravity, ChatGPT, Gemini and DeepSeek. The [guided installer](https://anapepitotuins71-boop.github.io/orbis-terrae/) generates the instructions for each one.

### Install

| Platform | How |
|---|---|
| Claude | Use `skills/orbis-terrae/` as a plugin/skill folder. |
| Codex | Follow [platforms/codex/GUIA.md](platforms/codex/GUIA.md) (`setup.sh`). |
| Antigravity | Follow [platforms/antigravity/GUIA.md](platforms/antigravity/GUIA.md). |
| ChatGPT / DeepSeek | Upload the pack from the [releases](https://github.com/anapepitotuins71-boop/orbis-terrae/releases) or paste the instructions from the installer. |
| Gemini | Import the single `SKILL.md` in *Customize → Skills → Create → Upload* (see [platforms/gemini-web/GUIA.md](platforms/gemini-web/GUIA.md)). |

Code-capable environments: `uv run skills/orbis-terrae/scripts/doctor.py` checks what is available.

### Example

Attach a street photo and ask: *"Where was this taken? Check clues and give alternatives."* You get a ranked list of candidates, the evidence for and against each, what is still unchecked and map links to verify.

### Limits (please read)

Accuracy has **not** been measured on real photos. Passing tests and table coverage are not the same as geolocation accuracy. In plain chat, without scripts, results are less reliable: treat them as hypotheses and confirm with independent sources. Photos of people or private places: use responsibly and lawfully. See [KNOWN_LIMITS.md](KNOWN_LIMITS.md).

### License

[MIT](LICENSE). Region tables are built from public third-party sources (see [data-sources](skills/orbis-terrae/references/data-sources.md) and `tools/region-build/`); each source keeps its own license.

---

## Español

**Orbis Terrae** es una skill para investigar dónde y cuándo se tomó una foto, con pistas, alternativas y comprobaciones. Disponible como plugin de Claude y con adaptaciones para otras IAs.

## Fotos sin texto

Desde `skills/orbis-terrae`, ejecuta `python scripts/analyze.py --list` para consultar los rasgos. Guarda las observaciones en un JSON, por ejemplo `{"road":["w-beam"],"relief":["plateau"],"sun":["dusk"]}`, y ejecuta `python scripts/analyze.py observaciones.json --board board.json`. El comando crea o actualiza el tablero y devuelve países, confianza, empates y comprobaciones pendientes. Para comparar dos países concretos añade `--compare ES PT`. El fichero representa todas las observaciones actuales de la foto. En interiores privados usa `private-room` en la categoría `indoor`; el informe limita la precisión a ciudad o barrio. Los resultados y los módulos pendientes están en [la medición de integración](bench/INTEGRACION.md).

## Empezar desde el móvil

Al adjuntar una foto, Orbis Terrae inspecciona la escena por su cuenta: textos, señales, vehículos, edificios, vegetación, relieve, sombras y detalles del fondo. **No necesitas decirle qué pistas buscar.** Analiza en tres pasadas —inventario, candidatos y búsqueda de contraejemplos— con o sin búsqueda web. Esto ayuda a ordenar las pistas, pero no garantiza triplicar la precisión; no está medido.

Para **calles con pocas pistas**, compara trazado, cruces, aceras, postes y fachadas, y distingue una calle candidata de una confirmada. Si la imagen no permite afinar, informa de la zona o deja la ubicación sin determinar. La mejora de acierto con este protocolo aún no se ha medido.

**Aviso:** si usas Orbis Terrae desde la web, el chat o una página que no ejecuta los scripts, puede perder precisión y fallar bastante. No dependas demasiado de sus resultados: tómalos como hipótesis, comprueba las pistas por tu cuenta y confirma el lugar con fuentes independientes antes de actuar.

**[Abrir la instalación guiada para tu IA](https://anapepitotuins71-boop.github.io/orbis-terrae/)**

1. Elige **Gemini, ChatGPT, Claude, DeepSeek, Codex o Antigravity**.
2. Pulsa **Copiar instrucciones** y **Abrir** la IA elegida; pega el texto en un chat o tarea y envíalo.
3. Para conservar el método, abre **Guardar para las próximas fotos** y sigue los pasos específicos de esa IA. Codex y Antigravity usan el repositorio; ChatGPT y Claude pueden usar Proyectos; DeepSeek se ofrece por chat. En Gemini el texto solicita crear la skill y reconoce si no puede guardarla.

El modo rápido incluye el método y respuestas breves, sin tablas completas. La misma página ofrece **un único `SKILL.md` con los 34 países y las tablas integradas**, para importar desde **Personalizar → Skills → Crear → Subir** en la web de Gemini. No requiere ZIP ni archivos adicionales.

Si tenías una copia anterior en Gemini, reemplaza esa skill o desactívala y crea la nueva. Actualizar GitHub no cambia una copia ya guardada en tu cuenta. El archivo completo y el ZIP conservan las tablas; el modo rápido es más ligero. La importación en tu cuenta sigue pendiente de prueba.

Consulta la [guía de instalación móvil](platforms/INSTALACION-MOVIL.md) y la [guía de Gemini](platforms/gemini-web/GUIA.md) si falla la importación. La página funciona sin cuenta de GitHub y no recoge fotos: la imagen se adjunta directamente en Gemini.

## Qué usa

Web y móvil funcionan sin que configures claves: la IA puede buscar en la web, abrir enlaces a mapas y usar las tablas incluidas. En entornos con código, Orbis Terrae ya consulta varias fuentes públicas sin clave. Otras APIs necesitan cuenta, autorización o una clave privada que debes configurar; algunas requieren que primero programemos un adaptador. La [lista de conexiones](platforms/CONEXIONES.md) separa las disponibles de las que requieren tu intervención.

El modelo de la IA interpreta la foto y propone hipótesis. El método organiza las pistas, compara alternativas y exige indicar qué se ha comprobado. Las herramientas disponibles dependen del entorno:

| Recurso o herramienta | Para qué sirve | En la skill de Gemini |
|---|---|---|
| Visión del modelo y búsqueda de Google, cuando esté disponible | Observar la imagen, leer texto visible y contrastar nombres de lugares | Sí; el texto pequeño puede requerir un recorte |
| Paquetes de 34 países y 17.910 claves de búsqueda | Consultar matrículas, prefijos telefónicos y códigos postales, con distinta cobertura por país | Sí, mediante archivos de conocimiento |
| Catálogo de patrones visuales | Comparar señales, bolardos, marcas viales, postes, alfabetos y diseños de matrículas | Sí |
| Tablas globales | Consultar prefijos internacionales, lado de conducción y territorios | Sí |
| Tablero de candidatos (`board.py`) | Registrar evidencias, ordenar alternativas y comprobar la conclusión | Gemini lleva la tabla de candidatos en el chat; el entorno con código usa el script |
| Metadatos EXIF y OCR con Apple Vision, RapidOCR o Tesseract | Extraer GPS, fecha y texto de la imagen | Requiere los scripts; en Gemini puedes aportar metadatos o recortes |
| Yandex, Baidu y Bing; Google Lens con ayuda del usuario o un navegador | Buscar imágenes y páginas que puedan identificar la escena | Los motores automáticos requieren scripts y red; puedes aportar resultados de Lens al chat |
| OpenStreetMap, Overpass y Nominatim | Buscar lugares, carreteras, edificios y divisiones administrativas | Las consultas automáticas requieren scripts y red |
| Google y Esri; IGN PNOA para España; Google Street View y panoramas de Baidu | Comparar vistas de satélite, ortofotos y escenas a pie de calle | La descarga y comparación automática requieren scripts y red; en Gemini se pueden contrastar enlaces y aportar capturas |
| CLIP y DINOv2, con SIFT de OpenCV | Ordenar imágenes candidatas por semejanza antes de revisarlas | Requiere ejecutar los modelos del proyecto |
| Relieve de AWS Terrain Tiles y cálculos de sol, sombras y geometría | Comparar horizontes, orientaciones y posibles posiciones de cámara | Los cálculos y la descarga de relieve requieren scripts |

El entorno con código usa **Python 3.10+, uv, NumPy y Pillow**; según el paso, añade **Playwright/Chromium, PyTorch, Transformers u OpenCV**. Los modelos de comparación se descargan desde Hugging Face al necesitarlos. La instalación de Gemini carga los archivos de instrucciones y conocimiento.

Los servicios externos pueden bloquear consultas, cambiar o tener cobertura incompleta. Una coincidencia de tabla o una puntuación de semejanza es una pista; la respuesta debe explicar su alcance y las comprobaciones pendientes. El [inventario de scripts y fuentes](skills/orbis-terrae/references/data-sources.md) detalla cada componente.

## Estado y límites

La versión actual del núcleo, las adaptaciones y la instalación móvil se publican en `master`. El [paquete móvil actual](https://github.com/anapepitotuins71-boop/orbis-terrae/releases) usa el nombre **Orbis Terrae** en las instrucciones, carpetas, plugin y archivos generados.

No se ha medido la precisión con fotos reales. El número de tests y la cobertura de tablas no equivalen a precisión de geolocalización. Consulta el [informe de fallos y estimaciones](KNOWN_LIMITS.md) antes de interpretar una respuesta como confirmada.

Las instrucciones de cada plataforma están en [platforms/](platforms/README.md). Las fotos se usan dentro de tu sesión de Gemini; no hace falta subirlas a este repositorio público.

## Licencia

[MIT](LICENSE). Las tablas por región se generan a partir de fuentes públicas de terceros (ver el [inventario](skills/orbis-terrae/references/data-sources.md) y `tools/region-build/`); cada fuente conserva su licencia.
