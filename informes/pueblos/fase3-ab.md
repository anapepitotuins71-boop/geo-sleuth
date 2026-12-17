# Sesión "pueblos" (17-12-2026): escenas rurales casi sin pistas

Rama `agente/2026-12-17-pueblos`, creada desde bc9974d en el worktree `../geo-sleuth-pueblos`. Documentos: `fase0-mapa.md`, `protocolo-linea-base.md` y `fase1-linea-base.md` (métricas del lote A y tabla de causas). Las salidas de `--grade` están en `grade-*.txt` (sin coordenadas). Los scripts de medición, que no forman parte de la skill, están en `harness/`. Las claves de los lotes no están en el repo.

## Lotes
- A (desarrollo): `--kinds rural --per-kind 40 --seed 2171`; 34 caminos y 6 aldeas, 18 países, 12 biomas, máximo 6 por país.
- B (evaluación, no reutilizado): `--seed 9029`; 34 caminos y 6 aldeas, 17 países, 11 biomas, máximo 12 por país.
- Los dos lotes los resolvieron subagentes a ciegas (4 × 10 fotos), con copias congeladas de la skill (`git archive`).

## Fase 3: A/B emparejado sobre B (mismas 40 fotos, dos brazos en paralelo)

| | antes (bc9974d) | después (con `patterns.py contrast`) |
|---|---|---|
| a 1 km | 1 | 0 |
| a 25 km | 2 | 3 |
| a 200 km | 19 | 21 |
| a 750 km | 35 | 38 |
| r50 contiene el punto real | 28 (70 %) | 29 (72 %) |
| r80 contiene el punto real | 36 (90 %) | 37 (92 %) |
| r95 contiene el punto real | 38 (95 %) | 38 (95 %) |
| r80 mediano | 550 km | 600 km |
| "alta" y equivocada | 0 | 0 |
| sin texto legible (35): a 200 / 750 km; r80 | 15 / 30; 31 | 17 / 33; 32 |
| tiempo de pared por grupo de 10 | 213–264 s | 271–395 s |
| llamadas de red añadidas | — | 0 (`contrast` es local) |

Por foto: 8 mejoran más de un 20 %, 8 empeoran más de un 25 % y 24 quedan igual. Cambian de lado del umbral de 200 km 6 fotos, en ambos sentidos. Los resolutores ejecutaron `contrast` en todos los casos con varios países y **no vieron ni una vez un patrón de la lista**, así que no cambió ninguna cuota. La diferencia de 2 fotos es varianza del resolutor y no efecto de la herramienta: se ha revertido (6c64b11).
