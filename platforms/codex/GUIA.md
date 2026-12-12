# Orbis Terrae en Codex web

**[Abrir la instalación guiada desde el móvil](https://anapepitotuins71-boop.github.io/orbis-terrae/#codex)** · [Guía común](../INSTALACION-MOVIL.md)

**Plan:** ChatGPT Plus (20 $/mes) o superior. Free y Go solo tienen la app de escritorio.
**Modo:** completo si activas internet para el agente; si no, solo los scripts sin red.
**Límites:** mensajes por ventana de 5 horas y límite semanal (las tareas en la nube gastan más); Pro no tiene límite de 5 horas. Se pueden comprar créditos.

## Instalación (una vez)

1. Entra en **chatgpt.com/codex** y conecta GitHub con acceso al repo `anapepitotuins71-boop/orbis-terrae`.
2. Ve a **Entornos** (Environments) y crea uno para este repo.
3. En **Install script**, pega esto:
   ```bash
   bash platforms/codex/setup.sh
   ```
   Instala `uv`, las dependencias de los scripts y Chromium (para la búsqueda inversa). Corre con internet antes de que empiece el agente. Si quieres los modelos de satélite y street view ya descargados (≈2 GB, tarda), añade la variable `ORBIS_TERRAE_ML=1`.
4. En **Internet del agente** (Agent internet access): por defecto está **apagado**. Para el modo completo elige **All (unrestricted)** y permite **todos los métodos HTTP** (OpenStreetMap usa POST; por defecto solo se permiten GET, HEAD y OPTIONS). Si prefieres una lista cerrada, añade al menos: `yandex.com`, `www.bing.com`, `graph.baidu.com`, `image.baidu.com`, `overpass-api.de`, `overpass.private.coffee`, `nominatim.openstreetmap.org`, `mt1.google.com`, `server.arcgisonline.com`, `maps.googleapis.com`, `streetviewpixels-pa.googleapis.com`, `s3.amazonaws.com`, `huggingface.co`, `raw.githubusercontent.com`, `en.wikipedia.org`.
5. Codex lee `AGENTS.md` y la skill de `.agents/skills/orbis-terrae` del repo.

## Uso (cada foto)

Codex web trabaja sobre los archivos del repo: una imagen pegada en el mensaje la ve el modelo, pero los scripts no.

1. En GitHub web, crea una rama para tus casos (por ejemplo `casos`) a partir de `master`. Hazlo una vez.
2. En esa rama, entra en la carpeta `casos/entrada/` → **Add file → Upload files** → sube la foto → **Commit**.
3. En Codex web, elige el entorno, **la rama `casos`** y escribe: `Geolocaliza casos/entrada/<foto>.jpg con orbis-terrae. Responde en español. No abras PR.`
4. El informe sale en la respuesta. Si quieres ver `evidence.jpg`, pídele: `Guarda el informe y evidence.jpg en casos/<foto>/ y crea un PR a la rama casos` y ábrelo en GitHub.

## Si algo falla

- **Errores de red**: el agente tiene internet apagado; revisa el paso 4.
- **"No se encuentra el navegador"**: el script de instalación no pudo instalar Chromium; el agente usará `intake.py --no-rev` y lo dirá en el informe.
- **Tarda mucho la primera vez**: es la instalación; las siguientes tareas reutilizan la caché del entorno.
