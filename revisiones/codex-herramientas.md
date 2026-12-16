# Revisión de `measure.py`, `season.py` y `sun.py`

Los archivos citados están en `skills/orbis-terrae/scripts/`. Reproduje los casos con los intérpretes de los entornos existentes y capturé las salidas gráficas en memoria. Pasaron 17 pruebas de `test_sun.py` y las 14 pruebas de geometría, horizonte y unidades de `test_measure.py` que no crean archivos. Un JPEG con orientación EXIF 6 y focal equivalente de 35 mm pasó de 480×320 a 320×480 y conservó la focal correcta.

## Gravedad alta

1. **Bucle infinito — `measure.py:728`.** `rings --size 1000x800 --height 2 --focal-px 500 --flat --max-rings 1` seguía ejecutándose al cortar a los tres segundos. Cuando solo quedan valores que empiezan por 1 o 5, el filtro devuelve la misma lista indefinidamente. Afecta también a `depth`. Exigir un máximo positivo y reducir estrictamente la lista en cada iteración. **Certeza alta.**

2. **El horizonte dibujado contradice las distancias — `measure.py:144`.** Con los mismos tamaño, altura, focal y plano anteriores, `ground --roll 60 --horizon-row 500 --row 550` dice que no hay suelo. El horizonte central dibujado está en 500, pero los rayos lo sitúan en 600. Para deducir el cabeceo, multiplicar el desplazamiento vertical central por `cos(roll)` antes de dividir por la focal. Aplicar la transformación inversa al dibujar desde un cabeceo conocido. **Certeza alta.**

3. **Fechas polares falsas — `season.py:107`.** `date --at 80,0 --day-length 24` devuelve 11–15 de abril y 27–31 de agosto de 2025, excluido junio. A −80°, con 0 horas, también excluye junio. En el ecuador, `--day-length 12.12` devuelve solo −22,2°, aunque +22,2° da la misma duración. El mínimo selecciona una sola declinación entre muchas igualmente válidas. Evaluar la duración por fecha y agrupar todos los días compatibles con la precisión de la observación. **Certeza alta.**

4. **Distancia oblicua confundida con profundidad axial — `measure.py:550,623`.** Cámara nivelada, `--size 1200x800 --focal-px 500 --top 1100,350 --bottom 1100,450`. A 45° del eje, `height --distance 14.142` devuelve 2,83 m para un segmento de 2 m cuyo centro está a esa distancia. `range` devuelve la profundidad axial de 10 m. Especificar profundidad axial en ambos comandos o convertir la distancia oblicua mediante el rayo al centro del objeto. **Certeza alta.**

## Gravedad media

5. **Horizonte inventado — `measure.py:875`.** `horizon-find` sobre gris uniforme de 480×320 declara fiable la fila 17 con acuerdo del 100 %. Todos los gradientes valen cero y empatan. Exigir contraste mínimo antes del ajuste. **Certeza alta.**

6. **Incertidumbre singular — `measure.py:421,605`.** `camheight --object-height 2 --top 10,100 --bottom 10,104 --horizon-row 90` lanza `ZeroDivisionError`. También ocurre en `height --ground-plane --size 1000x800 --height 2 --horizon-row 400 --top 500,300 --bottom 500,405`. Detectar si el intervalo del denominador contiene cero y marcar la estimación como no acotada. **Certeza alta.**

7. **Trayectoria solar del día anterior — `sun.py:652`.** Con `overlay --at 35,139 --time 2025-03-20T07:00 --tz Asia/Tokyo --heading 90 --hfov 90`, la primera muestra corresponde al 19 de marzo a medianoche local. El marcador sí corresponde al 20. Construir ambas medianoches desde la fecha local y recorrer su intervalo en UTC, incluidos los cambios de hora. **Certeza alta.**

8. **Anillo visible omitido — `measure.py:754`.** Con la cámara plana del punto 1, `rings --distances 3000` marca el anillo invisible. Cruza la columna central en la fila 400,333. El muestreo descarta el cruce entre cielo y primer píxel de suelo. Proyectar el círculo directamente o resolver el cruce subpíxel. **Certeza alta.**

9. **HEIC ilegible en `overlay` — `sun.py:4,627`.** Un HEIF válido falla con «needs pillow-heif» en el entorno de `sun.py`. Añadir `pillow-heif` a sus dependencias como hace `measure.py`. **Certeza alta.**

10. **Máximo de profundidad incorrecto — `measure.py:830,857`.** Con la cámara del punto 1 y `--distances 50`, `depth` declara 611,75 m de máximo y `rings` obtiene 2544,17 m sobre la misma cuadrícula. Usar el percentil exclusivamente para el color y exportar el máximo real. **Certeza alta.**

11. **Latitud imposible — `sun.py:539`.** `panel --facing 0 --tilt 90` estima 114° con banda 101°–90°. Intersectar la banda con [0°, 90°] e informar de incompatibilidad si queda vacía. **Certeza alta.**

12. **Medidas imposibles producen fechas — `season.py:95,101`.** `date --at 0,0 --noon-elev 95` da cuatro ventanas. `date --at 40,0 --sunrise-az 270` devuelve ambos equinoccios. Validar elevación y sector de salida o puesta antes de invertirlos. **Certeza alta.**

13. **Reflejo rasante imposible — `sun.py:595`.** En `reflect --at 40,0 --time 2025-03-20T12:00`, pasando a `--glare-seen` el azimut solar exacto calculado, el programa elige una fachada orientada a 87°. Ambas normales son perpendiculares al Sol y el rayo es tangente al vidrio. Detectar la degeneración y omitir la inferencia de cara iluminada. **Certeza alta.**

## Gravedad baja

14. **Sombra negativa — `season.py:173`.** `table --at -80,0` imprime −4,22 para junio con el Sol a −13,3°. Mostrar «sin sombra solar» cuando la elevación sea negativa y tratar por separado la tangencia a 0°. **Certeza alta.**

15. **Entradas nulas terminan en excepción — `measure.py:513,691`.** `scale --size 500x400 --ref 10,10,20,10 --ref-m 0` y `horizon --height 0` lanzan `ZeroDivisionError`. Exigir una referencia positiva y tratar explícitamente el horizonte de un observador a nivel del suelo. **Certeza alta.**

16. **Clasificación arbitraria de meses — `season.py:218`.** `check --at 0,0 --cue snow` destaca diciembre a agosto, aunque los doce meses empatan a cero. Devolver todos los empatados o indicar que la pista carece de poder discriminante. **Certeza alta.**
