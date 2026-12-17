# Fase 1 · línea base "rural sparse", lote A (40 fotos, semilla 2171)

Lote: `make_blind_benchmark.py --kinds rural --per-kind 40 --seed 2171`: 34 caminos y 6 aldeas, 18 países y 12 biomas (máximo 6 fotos por país). Lo resolvieron 4 subagentes a ciegas con el método congelado en bc9974d (`protocolo-linea-base.md`). La clave está fuera del repo.
Clase: 5/40 fotos tenían texto legible (t01, t08, t14, t16, t30); se dejan dentro porque el generador no puede filtrarlas sin mirar, y se dan aparte.

## Métricas (`make_blind_benchmark.py --grade`, distancia ortodrómica)

| | todas (40) | sin texto legible (35) |
|---|---|---|
| a 1 km | 0 | 0 |
| a 25 km | 1 | 1 (t35, por azar: r80 de 900 km) |
| a 200 km | 14 | 10 |
| a 750 km | 31 | 26 |
| r50 contiene el punto real | 23 (57 %) | — |
| r80 contiene el punto real | 32 (80 %) | 27 (77 %) |
| r95 contiene el punto real | 40 (100 %) | — |
| r80 mediano | 700 km | — |
| "alta" y equivocada | 0 | 0 |

Sin texto, el método es honesto (r80 calibrado), pero solo llega a región: 10/35 a 200 km.

## Herramientas con las mismas observaciones (mismas `prior_flags`)

- `prior.py --source streetview`: verdad dentro del HPD80 31/40, pero ese HPD80 mide de mediana 12,3 millones de km² y el pico del modo principal falla por 7.220 km de mediana. Calibrado e inútil para acotar: las banderas de vegetación y relieve son las mismas pistas que el resolutor ya usó, y él además ve arquitectura, carretera y vehículos.
- Puntos y radios desde los candidatos del resolutor (mezcla de cuotas × cajas, `harness/spike_radii.py`): ninguna variante mejora: a 200 km da 13–14 frente a 14, y r80 cubre el 85–95 % con un r80 mediano de 770–1.250 km (más ancho, peor calibrado).
- Reordenar los candidatos con la densidad del prior (`harness/spike_rerank.py`): con β=0 la caja principal contiene la verdad 25/40; con β=0,5 baja a 23/40 y con β=1 a 20/40. Empeora.
- Con todo, la verdad estaba en ALGUNA caja candidata 38/40 veces; en la primera, solo 25/40.

## Tabla de causas (fallo = error > 200 km: 26/40)

| causa | n | fotos |
|---|---|---|
| (a) pista visible no extraída | 0 confirmadas | revisé t17, t23 y t38 a mano: nada decisivo (troncos encalados comunes a RO/UA/RU; estepa vacía; colinas sin infraestructura) |
| (b) pista extraída no usada en el tablero | 0 | el resolutor no usó el tablero, pero añadir esas pistas por prior.py no mejora (arriba) |
| (c) prior/zona demasiado amplia: candidato principal correcto, punto a más de 200 km dentro de la zona | 11 | t05, t11, t13, t14, t22, t25, t26, t27, t31, t36, t37 |
| (d) candidatos no enumerados | 0 como causa principal | la verdad quedó fuera de toda caja candidata en 2/40 casos, y ambos cuentan ya en (g) o (e) |
| (e) candidatos enumerados pero mal puntuados: la verdad en el 2.º o 3.º candidato | 10 | t02, t06, t07, t12, t18, t19, t21, t32, t34, t39 |
| (f) fuente de datos ausente | 0 | ningún fallo dependía de un negocio o un nombre |
| (g) sobreconfianza: r80 no contiene la verdad y el rival tenía ≤15 % | 5 | t09, t17, t23, t33, t38 |

Suma: 11 + 10 + 5 = 26. De los 8 fallos de r80, los otros 3 (t02, t19, t39) cuentan en (e).

Lectura: lo que más explica es (c)+(e) = 21/26. Para (e) sirve un paso que separe a los primeros candidatos (hay 9 casos entre países distintos: t07 RU/KZ, t09 US/MX, t12 GT/MX, t17 MN/RU, t18 UA/RU, t23 US/MN, t32 US/AR, t34 UY/BR, t38 UA/RO). Para (c), ninguna capa offline probada aporta. La enumeración de pueblos solo es viable con radios de menos de 50 km, que en esta clase no se alcanzan sin texto.
