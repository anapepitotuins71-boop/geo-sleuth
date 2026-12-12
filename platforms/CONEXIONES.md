# Conexiones de Orbis Terrae: sin claves y con intervención del usuario

Hay dos niveles de conexión. El modo web/móvil no pide claves propias. El modo con código puede consultar fuentes automáticamente; algunas conexiones públicas ya están en el proyecto y otras requieren que el usuario habilite o configure un proveedor.

## A. Conexiones que Orbis Terrae puede usar directamente

«Directamente» significa que el código incluido puede hacer la consulta sin que tú crees una cuenta de desarrollador ni pegues una clave. Siguen necesitando Internet y el proveedor puede limitar, cambiar o bloquear el servicio.

| Fuente o conexión incluida | Qué aporta | Qué puede fallar |
|---|---|---|
| OpenStreetMap Overpass | Carreteras, edificios, servicios y relaciones entre elementos del mapa | Servidores públicos saturados, límites o datos incompletos |
| OpenStreetMap Nominatim | Coordenadas de lugares y direcciones | Límite de peticiones; nombres ambiguos o ausentes |
| Google, Esri e IGN PNOA (España) | Teselas de satélite u ortofoto para contrastar formas y trazados | Cobertura y antigüedad variables; condiciones del proveedor |
| AWS Terrain Tiles | Elevaciones y perfiles del horizonte | Resolución de unos 30 m; huecos o errores locales |
| Google Street View | Panoramas oficiales disponibles fuera de China | Cobertura desigual y endpoints web que pueden cambiar |
| Baidu Maps panoramas | Vistas de calle en zonas cubiertas de China | Cobertura escasa en algunas zonas y acceso cambiante |
| Wikimedia Commons API | Búsqueda manual o integrable de imágenes geolocalizadas | No se consulta automáticamente en el flujo actual; cobertura irregular |
| Hugging Face, modelos públicos | Descarga CLIP/DINOv2 para ordenar imágenes candidatas | Varios GB, uso lento, límites de descarga o cambios de modelo |
| Tablas incluidas: 34 países, patrones y datos globales | Prefijos, matrículas, códigos postales, lado de conducción y pistas visuales | Cobertura desigual y filas marcadas como dudosas; no son una API en vivo |

Búsqueda en Google, Lens, Bing, Yandex y Baidu desde la web de una IA depende de las herramientas que tenga esa IA. Los scripts actuales automatizan algunas búsquedas con navegador; pueden romperse si el sitio cambia o presenta CAPTCHA. Google Lens suele requerir que tú abras Lens y aportes los resultados.

## B. Conexiones que requieren intervención del usuario

| Conexión | Qué tienes que aportar o habilitar | Situación en este proyecto |
|---|---|---|
| Servicios que exigen una clave (por ejemplo, Mapillary u otro proveedor comercial de panoramas) | Crear cuenta, aceptar condiciones y guardar la clave como secreto/variable de entorno en el entorno con código | No están conectados automáticamente en esta versión; requieren un adaptador y una prueba antes de usarlos |
| Amap/Gaode, Tencent Maps u otros mapas comerciales | Según el proveedor: clave, cuenta y datum correcto (GCJ-02/BD-09 en China) | No integrados como búsqueda automática general |
| Google Lens si el agente no tiene navegador controlable | Tú subes la foto a Lens y pegas los resultados; no compartas fotos sensibles | Flujo manual contemplado |
| Foto original, EXIF o recortes legibles | Adjuntar el archivo original o un recorte; exportar metadatos si la plataforma los elimina | La IA no puede leer un archivo que no se adjuntó ni recuperar EXIF borrados |
| APIs privadas, carpetas o ubicación del teléfono | Autorizar acceso explícito a la aplicación/servidor que tenga esa integración | Orbis Terrae no accede por sí sola a la galería, GPS del móvil, Drive ni otras apps |
| Internet en Codex/Antigravity/Claude Code | Habilitar red en el entorno; Overpass necesita HTTP POST | Sin red funcionan solo las herramientas locales y las tablas incluidas |
| OCR de Tesseract | Instalar Tesseract y los idiomas que aparecen en la imagen | Requiere instalación en la máquina; no se instala desde la skill móvil |
| Modelos de imagen grandes | Descargar pesos de CLIP/DINOv2, normalmente varios GB | Opcional; necesita almacenamiento, red y tiempo |

No pegues claves en el chat ni las incluyas en `SKILL.md`, el HTML de GitHub Pages, fotos, logs o commits. Configúralas en el gestor de secretos del servidor o en variables de entorno privadas. La página móvil de este proyecto es estática y no tiene un servidor que guarde claves o haga de proxy.

## Web y móvil sin API propia

En Gemini, ChatGPT, Claude y DeepSeek puedes empezar sin crear claves: usa la búsqueda integrada de la plataforma, abre los enlaces que te dé Orbis Terrae a Google Maps/OpenStreetMap, aporta capturas o recortes y pega resultados de Lens. La skill completa incluye conocimiento local, por lo que las tablas básicas no dependen de Internet. No puede hacer automáticamente solicitudes de API desde una página estática ni ejecutar los scripts en un chat que no tenga entorno de código.

## Añadir un proveedor que requiere API

Para habilitar una fuente que pide clave hace falta programar un adaptador en el entorno con código: documentar el dato y la licencia, leer la clave de un secreto, definir límites y caché, manejar errores y dejar un método manual alternativo. La conexión no se considera disponible hasta implementar y probar ese adaptador. No basta con escribir el nombre de la API en el prompt.
