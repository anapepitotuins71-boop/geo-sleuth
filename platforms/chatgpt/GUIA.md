# Orbis Terrae en ChatGPT web

**[Abrir la instalación guiada desde el móvil](https://anapepitotuins71-boop.github.io/orbis-terrae/#chatgpt)** · [Guía común](../INSTALACION-MOVIL.md)

**Ojo:** OpenAI retiró los GPT personalizados (fecha prevista: 11-12-2026) y los sustituye por plugins y Skills. Las Skills están oficialmente en Business, Enterprise y Edu; en Free, Go, Plus y Pro se están activando poco a poco. Por eso la vía principal es un **Proyecto**, que existe en todos los planes.

**Plan:** Plus (25 archivos por proyecto) o Pro (40). Free solo admite 5 archivos por proyecto: no caben los de orbis-terrae.
**Modo:** código sin red (la herramienta Python de ChatGPT ejecuta los scripts que no usan internet) o chat.
**Límites:** como mucho 10 archivos por subida; la herramienta Python no tiene internet; ChatGPT puede quitar los metadatos EXIF de la foto.

## Instalación (una vez)

1. Descarga los paquetes (ver "Cómo conseguir los paquetes" en `platforms/README.md`) y descomprímelos.
2. En chatgpt.com, **Proyectos → Nuevo proyecto** → nombre "orbis-terrae".
3. Abre la configuración del proyecto → **Instrucciones** → pega todo el texto de `chatgpt-project/instrucciones-del-proyecto.txt`.
4. **Archivos del proyecto** → sube los `.md` de `chatgpt-project/` (son 10; hazlo en una tanda, el límite es 10 por subida).
5. Memoria del proyecto: elige **solo del proyecto**, para que no mezcle otros chats.

Si en tu cuenta aparece **Skills** (chatgpt.com/skills o en Personalizar), puedes subir además `orbis-terrae-chatgpt-skill.zip`; es lo mismo empaquetado como skill.

## Uso (cada foto)

1. Abre un chat **dentro del proyecto**.
2. Adjunta la foto **y** `orbis-terrae-offline.zip` (el zip hay que adjuntarlo en cada chat para que la herramienta Python lo tenga).
3. Escribe: `Geolocaliza esta foto con orbis-terrae.`
4. Si quieres los metadatos reales, sube la foto como archivo original (no captura de pantalla); si ChatGPT los quitó, `exif.py` lo dirá.
5. Para una búsqueda inversa mejor, haz tú Google Lens con la foto y pega lo que salga: el agente lo apunta como pista.

## Qué no puede hacer aquí

Búsqueda inversa con Yandex/Baidu, OpenStreetMap, satélite, street view, relieve. El informe lo dirá ("no hecho (sin red)"). Para eso usa Codex web con el mismo plan Plus (ver `../codex/GUIA.md`).
