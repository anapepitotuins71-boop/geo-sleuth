# geo-sleuth en Gemini web

Desde noviembre de 2026 los Gems pasan a ser **Skills** (en cuentas personales los Gems se borran el 17-12-2026). Una skill de Gemini es un `SKILL.md` con archivos al lado, igual que la de Claude, pero **Gemini no ejecuta los scripts**: trabaja en modo chat con las tablas y catálogos.

**Plan:** las Skills están en todos los planes. Recomendado **Google AI Pro**: contexto de 1 millón de tokens (gratis: 32k, AI Plus: 128k), y los archivos de regiones son grandes.
**Límites:** hasta 100 MB de archivos por skill y 100 skills activas. No admite audio, vídeo, archivos de GitHub ni comprimidos dentro de la skill.

## Instalación (una vez)

1. Descarga los paquetes (ver `platforms/README.md`) y descomprime `geo-sleuth-gemini-skill.zip`: sale una carpeta `geo-sleuth/` con `SKILL.md` y 9 archivos `.md`.
2. En gemini.google.com: **Personalizar → Skills → Crear → Crear manualmente**.
3. Nombre: `geo-sleuth`. Descripción y instrucciones: copia las del `SKILL.md` (la descripción es la línea `description:` y las instrucciones todo lo que va después del segundo `---`). Pulsa **Crear**.
4. Para añadir los archivos: en la skill creada, **descárgala como .zip**, mete en su carpeta los 9 `.md` junto a su `SKILL.md` y usa **Reemplazar skill** subiendo la carpeta. El nombre de la carpeta tiene que ser igual al de la skill (`geo-sleuth`).
5. Si Gemini te deja subir directamente la carpeta `geo-sleuth/` del zip, sirve igual.

## Uso (cada foto)

1. Nuevo chat, adjunta la foto y escribe: `Usa geo-sleuth: ¿dónde se tomó esta foto?`
2. Si te pide un recorte ampliado de algún texto, mándaselo: así lo marca como "leído" y no como "observado".
3. Cuando sugiera Google Lens, hazlo tú (en el móvil: mantener pulsada la foto → Buscar con Google Lens) y pega lo que salga.
4. Cuando te dé un enlace de Google Maps para comprobar, míralo y dile qué coincide o no.

## Qué no puede hacer aquí

Ejecutar los scripts: no hay OCR fino, ni Yandex/Baidu, ni escaneo de satélite, ni street view automático, ni cálculo exacto del sol. El informe debe decirlo. Para el método completo con la misma suscripción de Google (AI Pro), usa Antigravity web (`../antigravity/GUIA.md`).
