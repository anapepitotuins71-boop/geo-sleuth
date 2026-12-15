# Inyección de fallos por subcomando

463 inyecciones alcanzadas, 427 salidas de error y 36 avisos. 53 controles positivos sin error ni aviso.

E indica salida no cero o excepción sin capturar. A indica salida cero con aviso. El guion indica que el fallo no corresponde a esa ruta. Las respuestas vacías válidas son controles, nunca inyecciones.
Llamadas desde la raíz con `uv run informes/astra/matriz.py` y con el prefijo `CONTROLS=1`. Resultados y órdenes individuales en `matriz-final.jsonl` y `control-final.jsonl`.

Cada fila usa main() con argv real en un directorio temporal. Se sustituyen curl y el navegador. HTML y objetos JSON erróneos también se dan como contenido a decodificadores de imagen. El navegador simulado comprueba errores antes y después de abrir la página. Los diccionarios de proveedores se validan por separado con curl de verdad contra localhost y Chromium con rutas interceptadas.
Permiso y espacio simulan EACCES y ENOSPC en la primera escritura alcanzable. Las dos últimas columnas fuerzan fallos al guardar resultados dejando pasar escrituras de caché y capturas previas. En refresh se aíslan las escrituras sustituyendo el parser por datos mínimos y redirigiendo las tablas a temporales. Las inyecciones de red sí recorren el parser. La caché se calienta, se envejece y se comprueba su lectura. La tesela parcial es una imagen válida de 128×128 en lugar del tamaño pedido. En rutas con metadatos primero se entregan metadatos correctos. Las filas locales no consultan la red. gazetteer cost y los modos de ayuda no escriben ni consultan. refresh all recorre las tablas ensayadas por separado.

|Ruta|200 vacío|HTML|Espera|429|JSON inválido para el servicio|Parcial|Antigua|Permiso|Espacio|Permiso destino|Espacio destino|
|---|---|---|---|---|---|---|---|---|---|---|---|
|osm.find|E|E|E|E|E|–|A|E|E|E|E|
|osm.near|E|E|E|E|E|–|A|E|E|E|E|
|osm.crossings|E|E|E|E|E|–|A|E|E|E|E|
|osm.route|E|E|E|E|E|–|A|E|E|E|E|
|osm.raw|E|E|E|E|E|–|A|E|E|E|E|
|osm.intersect|E|E|E|E|E|–|A|E|E|E|E|
|osm.along|E|E|E|E|E|–|A|E|E|E|E|
|osm.buildings|E|E|E|E|E|–|A|E|E|E|E|
|osm.geom|E|E|E|E|E|–|A|E|E|E|E|
|osm.street-scan|E|E|E|E|E|–|A|E|E|E|E|
|osm.ocr|E|E|E|E|E|–|A|E|E|E|E|
|osm.coverage|E|E|E|E|E|–|A|E|E|–|–|
|gazetteer.info|E|E|E|E|E|–|A|E|E|–|–|
|gazetteer.urban|E|E|E|E|E|–|A|E|E|E|E|
|gazetteer.children|E|E|E|E|E|–|A|E|E|E|E|
|poi.osm|E|E|E|E|E|–|–|E|E|–|–|
|poi.so|E|E|E|E|E|–|–|E|E|–|–|
|poi.sug|E|E|E|E|E|–|–|E|E|–|–|
|gsv.near|E|E|E|E|E|–|–|–|–|–|–|
|gsv.render|E|E|E|E|E|E|A|E|E|E|E|
|gsv.sheet|E|E|E|E|E|E|A|E|E|E|E|
|gsv.sheet-points|A|A|A|A|A|E|A|E|E|E|E|
|baidu_pano.near|E|E|E|E|E|–|–|–|–|–|–|
|baidu_pano.render|E|E|E|E|E|E|A|E|E|E|E|
|baidu_pano.sheet|E|E|E|E|E|E|A|E|E|E|E|
|gsv.targets-sheet|E|E|E|E|E|E|A|E|E|E|E|
|gsv.targets|E|E|E|E|E|–|A|E|E|E|E|
|gsv.cover|E|E|E|E|E|–|A|E|E|E|E|
|baidu_pano.info|E|E|E|E|E|–|–|–|–|–|–|
|baidu_pano.scan|E|E|E|E|E|–|–|E|E|–|–|
|baidu_pano.sample|E|E|E|E|E|E|A|E|E|E|E|
|tiles.fetch|E|E|E|E|E|E|A|E|E|E|E|
|tiles.sheet|E|E|E|E|E|E|A|E|E|E|E|
|tiles.mark|–|–|–|–|–|–|–|E|E|–|–|
|tiles.px2ll|–|–|–|–|–|–|–|E|E|–|–|
|terrain.elev|E|E|E|E|E|E|A|E|E|–|–|
|terrain.view|E|E|E|E|E|E|A|E|E|E|E|
|terrain.profile|E|E|E|E|E|E|A|E|E|E|E|
|terrain.scan|E|E|E|E|E|E|A|E|E|E|E|
|terrain.fit|E|E|E|E|E|E|A|E|E|E|E|
|terrain.ridge|–|–|–|–|–|–|–|E|E|–|–|
|revimg.baidu|E|E|E|E|E|–|–|E|E|E|E|
|revimg.yandex|E|E|E|E|E|–|–|E|E|E|E|
|revimg.bing|E|E|E|E|E|–|–|E|E|E|E|
|revimg.baiduimg|E|E|E|E|E|–|–|E|E|E|E|
|revimg.sogouimg|E|E|E|E|E|–|–|E|E|E|E|
|revimg.bingintl|E|E|E|E|E|–|–|E|E|E|E|
|refresh.calling_codes|E|E|E|E|E|–|–|E|E|–|–|
|refresh.driving_side|E|E|E|E|E|–|–|E|E|–|–|
|refresh.territories|E|E|E|E|E|–|–|E|E|–|–|
|refresh.cn/admin|E|E|E|E|E|–|–|E|E|–|–|
|refresh.cn/plates|E|E|E|E|E|–|–|E|E|–|–|
|refresh.cn/area_codes|E|E|E|E|E|–|–|E|E|–|–|

- empty 50 pruebas, 49 errores y 1 avisos
- html 50 pruebas, 49 errores y 1 avisos
- timeout 50 pruebas, 49 errores y 1 avisos
- quota 50 pruebas, 49 errores y 1 avisos
- error_json 50 pruebas, 49 errores y 1 avisos
- partial 14 pruebas, 14 errores y 0 avisos
- stale 31 pruebas, 0 errores y 31 avisos
- denied 50 pruebas, 50 errores y 0 avisos
- full 50 pruebas, 50 errores y 0 avisos
- dest-denied 34 pruebas, 34 errores y 0 avisos
- dest-full 34 pruebas, 34 errores y 0 avisos
- transport-final 64 controles independientes correctos
- browser-final 42 controles independientes correctos
