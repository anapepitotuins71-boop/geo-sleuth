# Calles sin texto

País correcto entre los tres primeros: **4/12 (33,3 %) antes y 12/12 (100 %) después**. Casos fijados en d548dbf antes de implementar el modo calle.

| País | Antes | Después | Confianza |
|---|---|---|---|
| ES | ∅ | ES, FR, IT | medium |
| PT | PT | PT, BR, ES | medium |
| GB | GB, MT, CY | GB, GI, MT | medium |
| NL | CO, IL, LU | NL, CO, IL | medium |
| US | ∅ | CA, US, MX | low |
| MX | ∅ | MX, EG, MA | medium |
| BR | AR, BR, PY | BR, AR, UY | medium |
| JP | JP, KR, TH | JP, TH, AG | medium |
| IN | ∅ | IN, PK, CO | medium |
| TH | ∅ | TH, LA, AG | medium |
| ZA | ∅ | NA, ZA, BW | low |
| MA | ∅ | MA, RO, TN | medium |

Antes: se ejecutó el motor de `patterns.py match` con los identificadores reconocibles y se filtraron candidatos de lado de conducción incompatible según `driving_side.json`, conservando los de lado desconocido. Una lista vacía cuenta como fallo. Después: `board.py street` con los rasgos anotados, sin pasar el país esperado. Se conservó el orden de desempate por código ISO.

La medición comprueba el ranking a partir de observaciones humanas. Los casos son sintéticos salvo la descripción aportada de España. El catálogo se desarrolló viendo los casos: la tasa no estima precisión en fotos nuevas. EE. UU. empata con Canadá y Sudáfrica con Namibia; sus respectivos rasgos residenciales y vehículos también aparecen al otro lado de la frontera.

Repetir la regresión desde la raíz con `python skills/orbis-terrae/tests/test_street.py`.
