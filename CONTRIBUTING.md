# Contribuir / Contributing

## Español

Gracias por ayudar a mejorar Orbis Terrae.

**Antes de abrir un PR**, desde `skills/orbis-terrae`:

```bash
python3 scripts/regions.py lint                      # valida todos los paquetes de región
for t in tests/test_*.py; do uv run "$t"; done       # pruebas de la skill
python3 ../../tools/test_platform_packs.py           # pruebas de los paquetes de plataforma
```

La CI (`.github/workflows/ci.yml`) ejecuta lo mismo en cada push y PR a `master`, además de un escaneo de secretos (gitleaks) y una comprobación de que no se suben `.pyc` ni archivos de más de 5 MB.

Reglas:
- Los paquetes de región (`regions/<cc>/`) contienen solo datos y documentos, nunca código. Cada dato lleva su fuente y licencia.
- No subas claves, tokens ni archivos de caché (`.geo-cache/`, `__pycache__/`).
- Un PR por tema, con mensaje de commit claro. No se hace merge sin revisión.
- ¿Un dato de región es incorrecto? Abre un issue con la plantilla «Dato de región incorrecto» (país, fila y fuente).

## English

Thanks for helping improve Orbis Terrae.

**Before opening a PR**, from `skills/orbis-terrae`:

```bash
python3 scripts/regions.py lint                      # validate every region pack
for t in tests/test_*.py; do uv run "$t"; done       # skill tests
python3 ../../tools/test_platform_packs.py           # platform pack tests
```

CI (`.github/workflows/ci.yml`) runs the same on every push and PR to `master`, plus a secrets scan (gitleaks) and a check that no `.pyc` files or files over 5 MB are committed.

Rules:
- Region packs (`regions/<cc>/`) hold data and documents only, never code. Every datum carries its source and license.
- Never commit keys, tokens or cache files (`.geo-cache/`, `__pycache__/`).
- One topic per PR, with a clear commit message. Nothing is merged without review.
- Found wrong region data? Open an issue with the "Incorrect region data" template (country, row, source).
