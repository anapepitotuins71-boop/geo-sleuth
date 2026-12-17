# Protocolo de resolución, línea base (flujo actual) · clase "rural sparse"

Para cada foto asignada (`casos/pueblos/<lote>/tNN.jpg`), con la copia CONGELADA del método en `SKILL_DIR` (commit bc9974d) y un presupuesto de ~8 min por foto:

1. `uv run $SKILL_DIR/scripts/measure.py survey --image tNN.jpg --source streetview --out-dir <work>/tNN/measure/` (paso 0 del método).
2. Mirar la imagen entera y recortes (`imgprep.py zoom` o PIL): bordes, suelo, postes, cercas, bolardos, líneas, vegetación, tejados, materiales, relieve, cielo/sol. Anotar ≥10 micro-pistas con estado (observed / inferred) y negativos.
3. `patterns.py checklist` / `search` / `match` con lo que se ve con claridad (paso 1 del método).
4. Juicio según `references/judgment.md` ("Ranges and radii"): candidatos de país/región con su parte, incluidos los parecidos climáticos de otros continentes, rango que cubra toda alternativa ≥15 %, radio del tamaño de la zona.
5. Respuesta: el punto que se daría (bloqueado), el radio que se declararía (interpretado como "80 % seguro de que contiene el sitio"), la confianza (alta/media/baja), `search_bbox`, y qué falta.
6. Además (solo registro, no forma parte del flujo actual): rellenar `prior_flags` con el vocabulario de `prior.py catalog` para poder medir después qué habría dado el prior con las mismas observaciones.

Prohibido: leer claves o cualquier archivo fuera de `casos/pueblos/<lote>/`, `casos/pueblos/<lote>_work/` y `SKILL_DIR`; búsqueda inversa o web de la imagen (0/76 útiles en opus6 sobre renders); `prior.py` y `plan_search.py` (el flujo actual no los menciona: SKILL.md y references/ no los citan). Se permite `board.py` pero no se exige.

Salida por foto: `casos/pueblos/<lote>_work/obs/tNN.json`:

```json
{"id": "tNN", "text": "none | illegible | legible: <qué>",
 "clues": [{"what": "...", "status": "observed|inferred"}],
 "prior_flags": {"driving_side": null, "flora": [], "phenology": [], "relief": null, "lithology": [], "soil_color": [],
                 "road_type": null, "guardrail": null, "pylon": null, "setting": null, "coastal": false, "pattern": []},
 "answer": {"point": [lat, lon], "radius_km": 0, "confidence": "baja", "search_bbox": [s, w, n, e],
            "candidates": [{"name": "...", "share": 0.0, "bbox": [s, w, n, e]}], "missing": "..."},
 "minutes": 0}
```
