# Orbis Terrae en DeepSeek web

**[Abrir la instalación guiada desde el móvil](https://anapepitotuins71-boop.github.io/orbis-terrae/#deepseek)** · [Guía común](../INSTALACION-MOVIL.md)

**Plan:** el chat de DeepSeek no tiene plan de pago: es gratis. Solo la API se paga por uso (y ahí sí hay un modelo con visión, `deepseek-v4-flash-vision-exp`).
**Modo:** chat. No guarda instrucciones entre chats ni ejecuta código, así que en cada chat se pega el prompt y se adjuntan los archivos.
**Límites (no oficiales):** unos 50 archivos por chat y 100 MB por archivo.
**Ojo con las imágenes:** la visión real en la web de DeepSeek empezó en abril de 2026 como beta limitada a algunos usuarios. Si tu cuenta no la tiene, DeepSeek solo saca el texto de la foto y no "ve" la escena. El prompt le obliga a decirlo; en ese caso descríbele tú la escena o usa otra plataforma.

## Preparación (una vez)

Descarga los paquetes (ver `platforms/README.md`) y quédate con la carpeta `deepseek/`: `PROMPT.md`, los archivos `00` a `05` y `paises/region-<código>.md`.

## Uso (cada foto)

1. Abre chat.deepseek.com, chat nuevo. Activa **Búsqueda** (Search) y, si quieres más cuidado, **Pensamiento profundo** (DeepThink).
2. Adjunta: la foto, `00-core.md`, `01-chat-mode.md`, `03-patterns.md`, `04-global-tables.md` y `05-brands.md`. Añade `02-observe-and-global-clues.md` si el país está abierto, y `paises/region-<código>.md` de los países que sospeches (por ejemplo `region-es.md`).
3. Pega todo el texto de `PROMPT.md` como mensaje y envíalo.
4. Primera comprobación: la respuesta debe empezar por "Modo: chat (DeepSeek, sin scripts)" y describir la foto. Si dice que solo tiene el texto extraído, no tiene visión en tu cuenta.
5. Sigue la conversación: mándale recortes ampliados cuando los pida, y los resultados de Google Lens o de los enlaces de Google Maps que te proponga comprobar.

## Qué no puede hacer aquí

Ejecutar los scripts, búsqueda inversa de imágenes, satélite ni street view. Es la opción más limitada; úsala como segunda opinión o cuando la foto tiene texto legible.
