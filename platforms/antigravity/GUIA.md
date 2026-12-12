# Orbis Terrae en Antigravity web

**[Abrir la instalación guiada desde el móvil](https://anapepitotuins71-boop.github.io/orbis-terrae/#antigravity)** · [Guía común](../INSTALACION-MOVIL.md)

**Plan:** Google AI Pro o Ultra con cuenta personal de Google. La versión web (agentes remotos) no está en Free, AI Plus ni cuentas de Workspace, y Google la está activando poco a poco.
**Modo:** completo. El agente corre en una máquina de Google en la nube, ejecuta los scripts y sigue trabajando aunque cierres el navegador.
**Límites:** cuota que se renueva cada 5 horas hasta un tope semanal (Ultra tiene más); con Pro/Ultra se pueden comprar créditos extra. Cada archivo subido, máx. 8 MiB.

## Instalación (una vez)

1. Entra en **antigravity.google.com** con tu cuenta personal que tiene AI Pro.
2. Crea un **proyecto** nuevo, por ejemplo "orbis-terrae".
3. En el proyecto, **adjunta el repositorio de GitHub** `anapepitotuins71-boop/orbis-terrae` (te pedirá conectar GitHub la primera vez). Antigravity carga solo `AGENTS.md` y la skill de `.agents/skills/orbis-terrae`.
4. Opcional: en **Customizations > Skills** puedes subir la skill como personal, pero con el repo adjunto no hace falta.

## Uso (cada foto)

1. En el proyecto, **sube la foto** (máx. 8 MiB; si pesa más, mándala como JPG más pequeño). Queda en `/home/antigravity/upload/`.
2. Escribe, por ejemplo: `Geolocaliza la foto <nombre>.jpg con orbis-terrae. Responde en español.`
3. La primera vez el agente instala `uv` y las dependencias (unos minutos). Si `doctor.py` dice que falta el navegador, déjale instalar Chromium.
4. Al final te da el informe con coordenadas, confianza por niveles y la ruta de `evidence.jpg`.

## Si algo falla

- **"No veo la foto"**: comprueba que la subiste al proyecto, no solo pegada en el mensaje, y dile la ruta `/home/antigravity/upload/<nombre>`.
- **Bloqueos de red**: si una web no responde, el informe debe decir "no hecho (sin red)" en ese paso. Antigravity también tiene un agente de navegador propio; puedes pedirle que use Google Lens con él.
- **Se acaba la cuota**: los escaneos de satélite (`sat_scan.py`) y de street view (`match.py`) son lo que más gasta. Pide primero la pasada básica (`intake.py` + tablero) y decide luego.
