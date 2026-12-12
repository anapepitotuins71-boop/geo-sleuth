# Integración de observaciones sin texto

Los 30 casos se fijaron en b04235e antes de implementar el analizador. Los tres primeros recogen las escenas descritas por el usuario. Los demás son descripciones sintéticas. La entrada evaluada son rasgos anotados, sin acceso a la etiqueta de país. El desarrollo tuvo acceso a los casos. Se mide el ranking offline, sin medir la extracción visual de una fotografía ni la calibración en fotos nuevas.

La línea base ejecuta el motor de `patterns.py match` de master 2a7c0e5 con todos los patrones reconocidos y filtra candidatos incompatibles con el lado de circulación conocido. Los rasgos sin correspondencia no crean candidatos. Después se ejecuta `analyze.py` sobre un tablero nuevo por escena. Se cuentan las primeras filas emitidas. El desempate por código ISO puede producir un acierto casual o dejar fuera una respuesta igualmente compatible. Reproducir ambos rankings con `python bench/measure_integration.py`.

| Conjunto | Top 1 antes | Top 1 después | Top 3 antes | Top 3 después |
|---|---:|---:|---:|---:|
| 30 escenas | 16/30 (53,3 %) | 17/30 (56,7 %) | 17/30 (56,7 %) | 19/30 (63,3 %) |
| 10 mínimas o engañosas | 0/10 | 0/10 | 0/10 | 0/10 |

| Caso | País | Antes | Después | Empatados en primera posición después |
|---|---|---|---|---|
| 1 | ES | ∅ | ES, IT, PT | 3 |
| 2 | ES | ∅ | DE, ES, FR | 5 |
| 3 | ES | ∅ | AR, AU, CN | 11 |
| 4 | PT | PT | PT, BR, AD | 1 |
| 5 | JP | JP, KR, TH | JP, KR, TH | 1 |
| 6 | CH | CH, LI | CH, LI, AD | 2 |
| 7 | GB | GB, MT, IE | GB, MT, IE | 1 |
| 8 | MX | MX, PE, AR | MX, PE, AR | 2 |
| 9 | FR | FR, IT, AL | FR, IT, AL | 1 |
| 10 | AT | AT | AT, AD, AE | 1 |
| 11 | NZ | NZ | NZ, AG, AI | 1 |
| 12 | US | CA, US, AS | CA, US, MX | 2 |
| 13 | IT | IT, AL, FR | IT, AL, FR | 1 |
| 14 | PL | PL, CZ, LT | PL, CZ, LT | 1 |
| 15 | RU | RU | RU, AD, AE | 1 |
| 16 | CN | CN, HK, IE | CN, HK, IE | 1 |
| 17 | IE | IE, BW, HK | IE, BW, HK | 1 |
| 18 | BR | BR, AR, PY | BR, AR, PY | 1 |
| 19 | DE | DE, EE, LU | DE, EE, LU | 1 |
| 20 | TH | TH, ID, LK | TH, ID, LK | 1 |
| 21 | CA | ∅ | AD, AE, AF | 250 |
| 22 | GR | ∅ | AD, AE, AF | 250 |
| 23 | ZA | ∅ | AD, AE, AF | 250 |
| 24 | NO | BR, CA, CO | BR, CA, CO | 8 |
| 25 | AR | ∅ | AD, AE, AF | 250 |
| 26 | NL | CO, IL, LU | CO, IL, LU | 4 |
| 27 | CL | ∅ | AR, AT, CA | 12 |
| 28 | MA | ∅ | AD, AE, AF | 250 |
| 29 | FI | ∅ | AD, AE, AF | 250 |
| 30 | AU | ∅ | AD, AE, AF | 250 |

En la calle española, España comparte el primer puesto con Italia y Portugal. En el campo de pizarra, cinco países empatan y el Sistema Ibérico es una zona que contrastar. En la meseta, once candidatos comparten el primer puesto; el perfil del quitamiedos, el viento y el atardecer tienen escasa capacidad para distinguirlos. Los diez casos mínimos siguen fallando en top 3.

## Inventario al abrir la rama

Master incorpora sun.py, patterns.py, la tabla global de circulación y 34 paquetes regionales. La integración usa sus APIs y registra las observaciones restantes con peso neutro si carecen de regla. terrain.py requiere ubicación y datos de elevación para contrastar vistas. El primer pase desde una descripción devuelve zonas amplias para esa comprobación posterior.

PR abiertos al inspeccionar master: #9 CI, #10 ropa, #11 suelo y ampliación solar, #12 marcas y modelos, #13 y #18 envmatch, #14 revisión regional, #15 interiores, #16 nuevos paquetes regionales y #17 vehículos y calle. No había nature.py ni un PR abierto con ese nombre. Los módulos de esas ramas quedan pendientes de integración tras su llegada a master.

Las bandas de latitud usan las envolventes por polígono redondeadas hacia fuera de [Natural Earth Admin 0 a 1:110m](https://www.naturalearthdata.com/downloads/110m-cultural-vectors/). Las islas pequeñas pueden faltar. Una banda permite comprobar compatibilidad estacional aproximada. La zonificación de pizarra incluye el sector paleozoico de la Demanda descrito por el [IGME](https://info.igme.es/SidPDF/140000/531/140531_0000001.pdf). La grava puede proceder de una cantera distante.
