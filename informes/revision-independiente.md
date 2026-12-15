## Revisión independiente (Codex y Antigravity)

Dos revisores distintos leyeron el código y los datos nuevos de esta tanda sin tocarlos. Sus informes completos están en `revisiones/`.

**Codex** (modelo `gpt-6.2-astra`, esfuerzo medio; informe `revisiones/codex-herramientas.md`) reprodujo 16 fallos reales en `measure.py`, `season.py` y `sun.py`. Todos están corregidos y los que tenían entrada reproducible se volvieron a ejecutar:

| # | Fallo hallado | Estado |
|---|---|---|
| 1 | `rings`/`depth` con `--max-rings 1` entraban en un bucle infinito | corregido (la lista siempre se acorta) |
| 2 | con `--roll` el horizonte dibujado contradecía las distancias | corregido (el cabeceo usa `cos(roll)`) |
| 3 | `season.py date --day-length` daba fechas falsas en los polos y solo una de las dos fechas del año | corregido (se barren las fechas, salen todas las ventanas) |
| 4 | `height --distance` confundía distancia oblicua con profundidad axial | corregido (`--axial`, `range` informa las dos) |
| 5 | `horizon-find` inventaba un horizonte en una imagen uniforme | corregido (exige contraste) |
| 6 | `ZeroDivisionError` en `camheight` y `height --ground-plane` con objetos diminutos | corregido (resultado "sin cota" en vez de excepción) |
| 7 | la trayectoria del sol de `overlay` empezaba el día anterior | corregido (medianoche local por zona horaria) |
| 8 | un anillo visible casi en el horizonte no se dibujaba | corregido (los anillos se proyectan de forma exacta, sin rejilla) |
| 9 | `overlay` no leía HEIC | corregido (`pillow-heif` en sus dependencias) |
| 10 | `depth` informaba un máximo de profundidad recortado por el percentil | corregido (máximo real; el percentil solo para el color) |
| 11 | `panel --tilt 90` daba latitud 114° | corregido |
| 12 | `season.py` aceptaba elevaciones y azimuts imposibles | corregido (error claro) |
| 13 | `reflect --glare-seen` sobre el azimut solar inventaba una fachada | corregido (avisa de que es degenerado) |
| 14 | sombra negativa en la noche polar | corregido ("no sun") |
| 15 | `scale --ref-m 0` y `horizon --height 0` lanzaban excepción | corregido |
| 16 | `season.py check` ordenaba meses empatados como si importara | corregido (dice que no discrimina) |

**Antigravity** (lanzado sin elegir modelo, usó el predeterminado de su CLI; en esta máquina las ejecuciones previas usaron `gemini-4-hydrogen-medium`, no pude confirmar el de esta; informe `revisiones/antigravity-patrones.md`) comprobó los 22 patrones nuevos y la tabla de pistas de temporada: 8 correctas, 12 dudosas, 2 incorrectas. Se aplicaron las correcciones de hechos que cualquier fuente confirma (Malta no encala, Puebla usa talavera, GB entra entre los países del entramado, Irak en la mashrabiya, la laterita se mueve hacia la India y Kenia, etc.), se separó la franja boreal y polar en `season.py`, y la hierba seca se acotó a veranos secos. Lo que no pude verificar no se tocó.

**Qué no cubre esta revisión:** las fuentes de Wikipedia de los patrones nuevos no se abrieron una por una; los meses de las pistas de vegetación son una regla general para tierras bajas, no una medición; las distancias de `measure.py` suponen suelo plano.
