# Orbis Terrae

**Orbis Terrae** es una skill para investigar dónde y cuándo se tomó una foto, con pistas, alternativas y comprobaciones. Disponible como plugin de Claude y con adaptaciones para otras IAs.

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

Los servicios externos pueden bloquear consultas, cambiar o tener cobertura incompleta. Una coincidencia de tabla o una puntuación de semejanza es una pista; la respuesta debe explicar su alcance y las comprobaciones pendientes. El [inventario de scripts y fuentes](https://github.com/anapepitotuins71-boop/orbis-terrae/blob/codex/prueba-v22/skills/orbis-terrae/references/data-sources.md) detalla cada componente.

## Estado y límites

La versión actual del núcleo, las adaptaciones y la instalación móvil se publican en `master`. El [paquete móvil actual](https://github.com/anapepitotuins71-boop/orbis-terrae/releases/tag/v2.2-gemini-preview.3) usa el nombre **Orbis Terrae** en las instrucciones, carpetas, plugin y archivos generados.

No se ha medido la precisión con fotos reales. El número de tests y la cobertura de tablas no equivalen a precisión de geolocalización. Consulta el [informe de fallos y estimaciones](KNOWN_LIMITS.md) antes de interpretar una respuesta como confirmada.

Las instrucciones de cada plataforma están en [platforms/](platforms/README.md). Las fotos se usan dentro de tu sesión de Gemini; no hace falta subirlas a este repositorio público.
