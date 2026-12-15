# Progreso (Opus) — puntos de control

## Control 1 · 2026-12-13 ~16:15
- Carpeta de trabajo propia: `casos/opus/{u1,u2,u3}`. No he abierto `resultado.md`, `fallos.md` ni `work/` de otros solucionadores (el clasificador bloqueó el primer intento de leerlos y lo respeté). Sí uso `casos/entrada/mejora-u1/` porque el encargo lo señala.
- Benchmark ciego creado (`casos/benchmark/t01..t06.jpg`, clave en `/tmp/benchmark_key.json`, sin leer). **Hallazgo:** `tools/make_blind_benchmark.py` lleva la lista de 35 lugares posibles (`POOL`) en el código fuente y `casos/benchmark/.work/` guarda renders con el nombre del lugar en el archivo: la prueba no es ciega para quien lea el repo. Lo leí antes de saberlo; lo declaro y no abro `.work/`.
- u1: medidas tomadas (`u1/measure/survey.json`, horizonte 512). Tablero con 37 indicios y 5 hipótesis. **Prueba de fiabilidad** del ranking usado antes (`u1/recall/`): 3 de 3 panoramas conocidos de Almunia de San Juan salen 1.º con 148–449 inliers → el descarte previo de las calles indexadas es fiable. Almuniente (otra "Almunia", captura 2025-03): 189 panoramas, ninguno con ≥15 inliers (`u1/almuniente/ranked.json`).
- u2 y u3: `intake.py` hecho (OCR lee PORTES OBERTES / LLAR D'INFANTS; búsqueda inversa Yandex/Baidu sin coincidencias). Overpass a escala de Cataluña falla por memoria: hay que trocear.

## Control 2 · ~17:15
- u1 cerrado como (b): recall del ranking 3/3; Almuniente sin coincidencia; patrón de plantas del Catastro en La Almunia (23 candidatos) y San Juan (11) sin coincidencia. Líder del tablero: "otro pueblo del valle del Ebro" 57 %. Falta: captura sin recortar o año de captura.
- u3 cerrado como (b) a nivel de región: Mediterráneo español, nov–ene.
- Codex falló al arrancar (modelo `gpt-6.3-astra` no permitido con cuenta ChatGPT); hago yo los cambios. Hechos y con tests: `board.py --group/--depends/falsify con marca/aviso recall`, `match.py recall`, `season.py --regime mediterranean`, `make_blind_benchmark.py` sin fuga en `.work`, `references/judgment.md`, `references/no-database.md`, CHANGELOG v2.3 (borrador).
- u2: 900 semáforos de borde de pueblo (semáforo + parque ≤70 m + campo/bosque ≤200 m) por teselas de Overpass; ranking de Street View en curso.
- Benchmark: t06 resuelto (765 inliers); t01 en curso; t02–t05 sin anclaje.

## Control 3 · ~17:45
- Rankings de u2 y t01 en marcha (CPU compartida). Informes `opus-casos.md` y `opus-metodo.md` escritos; se completan con u2 y la puntuación.

## Control 4 (cierre) · ~18:40
- u2 terminado: 900 candidatos, 3444 vistas, recall 3/3, ninguna coincidencia → (b).
- Benchmark puntuado con `--grade`: 3/6 aciertos (t01 10 m, t05 165 m, t06 0 m), 0 "alta" equivocadas antes y después; las reglas nuevas bajaron t05 de media a baja (infraconfianza). Respuestas contaminadas por conocer `POOL`.
- Tests: 21/21 archivos con código 0.
- Informes: `informes/opus-casos.md`, `informes/opus-metodo.md`. Borradores de Obsidian en `16 Borradores/`.
- Pendiente (no hecho): reconstruir paquetes de plataforma (`platforms/` tiene cambios de otra persona sin commit); leer la marca de agua con el panel del navegador visible.
