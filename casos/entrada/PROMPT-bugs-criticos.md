Eres un ingeniero que corrige BUGS MUY GRAVES del skill orbis-terrae en /home/pepito/geo-sleuth (código en skills/orbis-terrae/). Un bug es "muy grave" si puede hacer que el skill diga algo FALSO con aspecto de verificado: excluir un lugar correcto, dar por confirmado algo que no lo está, mezclar datos de otra foto, o dar éxito (salida 0) cuando no se hizo nada. Los fallos cosméticos no te interesan.

## Reglas de trabajo (no te las saltes)
1. **Reproduce antes de tocar nada.** Para cada bug, ejecuta el comando que lo dispara y guarda la salida. Si NO se reproduce, no lo "arregles": anótalo como "ya corregido / no reproducible" con la salida que lo demuestra.
2. **Un bug, un cambio mínimo, un test.** Cada arreglo lleva un test de regresión en `skills/orbis-terrae/tests/` (el mismo estilo `unittest`, ejecutable con `uv run tests/test_x.py`) que FALLA antes del arreglo y PASA después. No debilites ni borres tests existentes.
3. **No rompas lo que funciona.** Al terminar cada bug: `cd skills/orbis-terrae && for t in tests/test_*.py; do uv run $t || break; done`. Al terminar todo: `python3 tools/verify_tools.py --heavy` desde la raíz (debe dar 0 fallos) y `python3 tools/build_platform_packs.py && python3 tools/test_platform_packs.py`.
4. Mensajes de herramienta y etiquetas generadas en inglés; cambios aditivos y pequeños; no hagas commit ni push; no toques `casos/` ni `informes/`.
5. Si dudas entre "bug" y "límite documentado del método", no lo cambies: déjalo en la sección "Dudas" del informe con tu razonamiento.
6. Presupuesto: unos 30-40 minutos por bug. Si uno se atasca, pasa al siguiente y déjalo anotado.

## Bugs a atacar, en orden de gravedad

### B1 · CONFIRMADO hoy: `geo.py frame` permite excluir un punto de vista válido
Comando: `uv run skills/orbis-terrae/scripts/geo.py frame --at 0,0 --heading 0 --hfov 60 --width 1000 --cam-h 100 --pt Shed:0.0001,0:h=2:w=2`
Sale: "Shed: fully in frame → absence can exclude". Es falso: una cámara a 100 m con la vista nivelada no ve en vertical un cobertizo de 2 m a 11 m de distancia, queda muy por debajo del encuadre. Un agente excluiría el punto de vista correcto. Arreglo esperado: modelar el límite vertical (alto del encuadre, cabeceo, altura de cámara y del objeto); si no hay datos verticales, devolver "unknown: visibility cannot be established" y NUNCA "absence can exclude". Test: el caso de arriba debe dar "unknown" o "outside the frame", y un caso nivelado con un edificio alto sí debe seguir dando "fully in frame".

### B2 · `terrain.py ridge` da "éxito" siguiendo árboles, postes y cables
Observado por Codex en u2: "29 points, 0 columns missing", pero los puntos siguen copas, un semáforo y un poste, no el relieve. Un perfil falso se usaría luego con `terrain.py fit` para puntuar zonas. Reproduce con `casos/entrada/codex/u2.jpg` (`--x0 244 --x1 385 --step 5 --ymin 240 --ymax 322 --drop 12`). Arreglo esperado: una comprobación de plausibilidad del perfil (saltos verticales bruscos, columnas con borde fuerte local frente a una cresta suave, poca extensión) que marque el resultado como "unreliable: follows objects" y lo escriba en el JSON (`"reliable": false`); `fit` debe negarse a usar un perfil no fiable salvo con `--force`. Test con una imagen sintética: cielo + cresta suave (debe dar fiable) y cielo + árboles dentados (debe dar no fiable).

### B3 · `board.py check` / `ingest` cuenta como "verificado" un texto que no identifica geografía
Observado en u2: `board.py check` marcó "verified" el apoyo del cartel "PORTES OBERTES" a Cataluña aunque ese texto también se usa en Andorra y el Rosellón. "Verificado" debe significar que la LECTURA es fiable, no que el lugar quede identificado. Arreglo esperado: en el informe de `check`/`report` separar "lectura verificada" de "apoyo geográfico" y, cuando el país del clue es un conjunto (`countries` con >1 entre los candidatos vivos), no permitir que ese clue solo sostenga una respuesta de nivel calle/edificio. Test con un clue de idioma compartido (catalán: ES + AD) y una respuesta de nivel calle: `check` debe dar FAIL o WARN explícito.

### B4 · `intake.py` reutiliza artefactos de otra foto en un mismo `--out-dir`
(De la revisión anterior: reproducir, puede estar ya corregido.) Pasos: `intake.py A.jpg --out-dir x/`, luego `intake.py B.jpg --out-dir x/ --no-rev` con el OCR de B fallando. ¿El informe de B incluye texto/votos de A? Arreglo esperado: cada ejecución usa su carpeta o un manifiesto con la foto de origen y borra o ignora lo ajeno, y el informe avisa. Test: dos fotos, mismo directorio, comprobar que no se cuela nada de la primera.

### B5 · `measure.py survey`: horizonte automático que da distancias con confianza falsa
`measure.py survey` busca el horizonte con (1) borde de cielo, (2) puntos de fuga de líneas a ras de suelo (`detect_vanishing`). Si ambos aciertan por casualidad con líneas que no son horizontales (techos, cables, aleros), se publican distancias que parecen medidas. Pruebas: `casos/entrada/mejora-u1/u1.jpg` (referencia manual 503-521; la versión actual da 528), `casos/atardecer/photo.jpg` (manual ≈760-765; ahora "not found", correcto), y una foto de montaña sin líneas (debe decir "not found"). Arreglo esperado: devolver también `confidence` numérica y los segmentos usados; exigir ≥2 familias de líneas coherentes o un acuerdo >35 % para publicar distancias; cuando solo hay un punto de fuga, marcar el rango del horizonte como ±15 px y propagar ese error a la tabla de distancias. Tests con la escena sintética de `tests/test_measure.py::AutoVanishing` y casos negativos (rayas horizontales de una cebra, líneas de tejado inclinadas).

### B6 · Datos de región con errores factuales (España): CONFIRMADOS hoy
Hoy `clues.py lookup postal-code 50686 --country es` sigue devolviendo "Aragón / Zaragoza" como coincidencia principal (la nota de excepción de Petilla de Aragón, Navarra, aparece pero la respuesta es la equivocada) y `clues.py lookup plate "CC 50 24" --country es` devuelve "Extremadura / Cáceres" como coincidencia principal (la nota dice que es consular). Un agente que lea solo la primera línea se equivoca. Corrige SOLO si tienes una fuente oficial citada en el campo `sources` del JSON:
- `clues.py lookup postal-code 50686 --country es` devuelve Zaragoza; Petilla de Aragón (50686) está en Navarra: las excepciones de código completo deben ir antes del prefijo de provincia.
- Placa `CC 50 24` devuelve Cáceres como principal; es un ejemplo oficial de placa consular verde: `CC` + solo dígitos debe dar "ambiguous: consular plate or Cáceres", no Cáceres.
- El clue de carreteras agrupa AP-1/AP-2/AP-4 entre las radiales de Madrid. Corrige la lista.
Test por cada corrección en `tests/test_regions.py`. Si no consigues fuente, no lo cambies: va a "Dudas".

### B7 · Cualquier otro "éxito falso" que encuentres
Busca el patrón "salida 0 con resultado vacío o placeholder" (ya corregido en `tiles.py fetch`): revisa `sat_scan.py`, `gsv.py render/sheet`, `baidu_pano.py`, `terrain.py elev/view`, `osm.py` y `evidence.py`. Ejecuta cada uno con la red cortada (por ejemplo `--proxy http://127.0.0.1:9`) y comprueba que salen con error claro y código distinto de 0, no con una imagen o JSON vacío. Corrige y añade test por cada hallazgo.

## Qué entregar (español)
1. Los cambios en el código con sus tests.
2. `informes/bugs-criticos.md`: tabla con una fila por bug: id · reproducido (sí / no, con la salida) · causa · arreglo (archivo:línea) · test que falla antes y pasa después · estado. Después una sección "Dudas" (lo que no cambiaste y por qué) y "No verificado".
3. Salida final de `for t in tests/test_*.py ...` y de `python3 tools/verify_tools.py --heavy` (copia las líneas de resumen).
4. Una línea por bug en `skills/orbis-terrae/CHANGELOG.md`.
No inventes verificación: si un test no lo ejecutaste, di "no ejecutado".
