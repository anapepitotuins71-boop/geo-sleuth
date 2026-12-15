# Revisión de hechos: [patterns.json](file:///home/pepito/geo-sleuth/skills/orbis-terrae/data/patterns.json) y [season.py](file:///home/pepito/geo-sleuth/skills/orbis-terrae/scripts/season.py)

## 1. Entradas nuevas en `patterns.json` (22)

| id | veredicto | motivo | corrección propuesta |
|---|---|---|---|
| `wall-whitewashed-trim` | dudoso | Incluye `MT` en `also` y contraejemplos, pero Malta usa caliza dorada vista, no encalado; `PT` (Alentejo) es tan típico como `ES`/`GR`. | Quitar `MT` de `also` y contraejemplos; valorar subir `PT` a `countries`. |
| `wall-azulejo-facade` | dudoso | `MA` no reviste fachadas completas con azulejo (es zellige en zócalos/interiores) y falta `MX` (talavera de Puebla). | Sustituir `MA` por `MX` en `also` y citar Puebla en contraejemplos. |
| `wall-half-timbered` | dudoso | `GB` (Tudor) es núcleo principal junto a `DE`/`FR`; la relevancia de `HR` en `also` no verificada. | Mover `GB` a `countries` y revisar/retirar `HR` de `also`. |
| `wall-crow-stepped-gable` | correcto | Área del mar del Norte/Báltico, fuerza `weak` y contraejemplos (Escocia, colonial neerlandés) acertados. | Opcional: subir `DE` (norte hanseático) a `countries`. |
| `wall-adobe-mud-brick` | dudoso | Restringir `countries` a `MA`/`YE`/`ML` es arbitrario y omite grandes zonas (`EG`, `BO`, `PK`, `CN`); el tapial en `ES` rara vez lleva techo plano. | Equilibrar `countries` (ej. `IR`, `PE`) y añadir `EG`, `BO`, `PK`, `SD` a `also`. |
| `wall-dry-stone` | correcto | `GB`/`IE` principales, Mediterráneo en `also`, fuerza `weak` y contraejemplos bien calibrados. | Ninguna obligatoria. |
| `wall-flint-flushwork` | dudoso | El sílex tallado (*flushwork*) es típico de `GB` (SE/East Anglia) y `FR` (Normandía); su peso en `DE`/`PL` (predomina canto errático) no verificado. | Verificar o retirar `DE`/`PL` de `also`. |
| `wall-slate-stone` | dudoso | Contradicción interna: cita Ardenas en contraejemplos pero omite `BE` (y `LU`) en `also`. | Añadir `BE` (y `LU`) a `also`. |
| `wall-mashrabiya` | dudoso | `IQ` (*shanasheel*) es tan central como `EG`/`SA`; `AE` apenas tiene madera histórica; faltan análogos (`PE`, `MT`) en contraejemplos. | Subir `IQ` a `countries`, añadir `PS` a `also` y citar balcones limeños (`PE`). |
| `floor-calcada-portuguesa` | correcto | Países lusófonos, fuerza `medium` y contraejemplos bien ajustados. | Opcional: subir `BR` a `countries`. |
| `floor-zellige-mosaic` | correcto | `MA` núcleo, Magreb/`ES` en `also`, fuerza `medium` y contraejemplos exactos. | Ninguna. |
| `floor-cement-tile` | dudoso | Sesgo hacia `ES` como único país principal: nació en `FR` y abunda igual en `FR`, `BE`, `IT`, `CU`, `AR`, `VN`. | Incluir `FR` (e `IT`/`CU`/`AR`) en `countries` y `BE`/`LB` en `also`. |
| `floor-clinker-brick-paving` | dudoso | `NL` es el núcleo y `weak` es adecuado, pero falta `GB` (adoquinado en espiga muy común) en `also`. | Añadir `GB` (y `PL`) a `also`. |
| `floor-tatami` | correcto | `JP`, fuerza `weak` (prudente en interiores) y contraejemplos adecuados. | Opcional: añadir `TW` a `also` por habitaciones *heshi*. |
| `ground-terra-rossa` | correcto | Cuenca mediterránea, `weak` y distinción por caliza acertados. | Opcional: añadir `BA` (karst de Herzegovina). |
| `ground-red-laterite` | dudoso | `ML` (mayormente sahariano/saheliano) pesa más que `IN` (donde se definió la laterita), `KE`, `MG` o `KH`; faltan `RW`, `SN`, `CD`. | Bajar `ML` a `also`, subir `IN`/`KE` y añadir `RW`/`SN`. |
| `ground-chernozem` | dudoso | Cita noreste de China en contraejemplos pero omite `CN` (y `RS`, Voivodina) en `also`; `MD` es casi todo chernozem. | Añadir `CN` y `RS` a `also`; valorar `MD` en `countries`. |
| `ground-white-chalk` | correcto | Cinturón cretácico anglonormando/báltico, `weak` y contraejemplos correctos. | Opcional: añadir `BE` o `RU`/`UA` (Don) a `also`. |
| `ground-black-lava` | correcto | Lava negra + musgo sin árboles apunta bien a `IS`; `weak` y contraejemplos coherentes. | Opcional: añadir `PT` (Azores) y `EC` (Galápagos) a `also`. |
| `ground-red-outback` | dudoso | Faltan `ZA` y `BW` (Kalahari: arena roja y matorral disperso), visualmente más cercanos al Outback que `JO`. | Añadir `ZA` y `BW` a `also`. |
| `light-panels-tilt-north` | dudoso | Geometría (borde superior al sur) y `weak` correctas, pero `TZ` (1°–11°S) en `also` contradice la franja ecuatorial plana (<20°). | Retirar países ecuatoriales (`TZ`) de `also`. |
| `light-panels-tilt-south` | dudoso | Inconsistencia latitudinal: `GR`, `PT`, `IL`, `IR` van en `also` a la misma latitud que `ES`/`IT`/`TR`; faltan `RU`, `DK`, `CZ`, `IE`, `TW`, `MA`. | Subir `GR`/`PT`/`IL`/`IR` a `countries`, añadir HN faltantes y quitar `PH`/`TH` (<20°). |

## 2. Revisión de `season.py` (`CUES` y `cue_fit`)

| id | veredicto | motivo | corrección propuesta |
|---|---|---|---|
| `CUES: snow, leaf-out, full-leaf, autumn-colour, blossom, harvest` | correcto | Meses razonables como promedio templado (35°–55°N, tierras bajas); `harvest` en junio solo rige en el sur templado. | Documentar mejor el desfase norte/sur dentro de la banda templada. |
| `CUES: bare-trees` | dudoso | Penaliza abril (`4`) como `unlikely` aunque `leaf-out` sea abr–may y en 45°–55°N muchos caducifolios sigan sin hoja en abril. | Añadir `4` a `possible` (y valorar `3` en `likely`). |
| `CUES: green-crops` | dudoso | La propia nota reconoce inviernos mediterráneos verdes (nov–mar), pero `cue_fit` los penaliza como `unlikely` (`-1.0`). | Marcar nov–feb como `possible` en subtropical/mediterráneo o evitar penalización. |
| `CUES: dry-grass` | incorrecto | Atribuye hierba seca en jul–sep a «veranos continentales», falso en climas de lluvia estival (Asia oriental, Highveld de `ZA`). | Acotar a climas de verano seco (mediterráneo/estepario) o degradar peso. |
| `cue_fit` (HS +6 y trópico) | correcto | El giro `(month + 5) % 12 + 1` (+6 meses) y `uninformative` en trópico (<23,5°) son exactos. | Atenuar `snow` en HS templado marítimo (35°–40°S: Melbourne, Auckland). |
| `cue_fit` (boreal/polar) | incorrecto | No ajusta `boreal` (55°–66,5°) ni `polar` (>66,5°): da `snow` `unlikely` en mayo/oct y `blossom`/`harvest` `likely` en el Ártico. | Desplazar calendario en `boreal` y devolver `uninformative` para vegetación/cultivos en `polar`. |
