"""Generate a human-readable applicability matrix and fail the run if a fault escaped."""
from pathlib import Path
import collections,json,sys
d=Path(__file__).resolve().parent
def read(k):return [json.loads(l) for l in (d/(k+'.jsonl')).read_text().splitlines()]
v=sys.argv[1]
rows=read('matriz-'+v)
ctrl=read('control-'+v)
cases={r['case']:r for r in ctrl}
assert len(cases)==len(ctrl)==len({r['case'] for r in rows})
assert all(r['status']=='POSITIVE' and r['rc']==0 for r in ctrl)
assert all(r['hits'] and r['status'] in ['EXIT','WARN'] for r in rows)
assert all(not r['rc'] and r['status']=='WARN' or r['rc'] and r['status']=='EXIT' for r in rows)
modes=['empty','html','timeout','quota','error_json','partial','stale','denied','full','dest-denied','dest-full']
matrix={(r['case'],r['mode']):r for r in rows}
assert len(matrix)==len(rows)
print('# Inyección de fallos por subcomando\n')
print(f"{len(rows)} inyecciones alcanzadas, {sum(bool(r['rc']) for r in rows)} salidas de error y {sum(not r['rc'] for r in rows)} avisos. {len(ctrl)} controles positivos sin error ni aviso.")
print("""
E indica salida no cero o excepción sin capturar. A indica salida cero con aviso. El guion indica que el fallo no corresponde a esa ruta. Las respuestas vacías válidas son controles, nunca inyecciones.
Llamadas desde la raíz con `uv run informes/astra/matriz.py` y con el prefijo `CONTROLS=1`. Resultados y órdenes individuales en""",f"`matriz-{v}.jsonl` y `control-{v}.jsonl`.")
print("""
Cada fila usa main() con argv real en un directorio temporal. Se sustituyen curl y el navegador. HTML y objetos JSON erróneos también se dan como contenido a decodificadores de imagen. El navegador simulado comprueba errores antes y después de abrir la página. Los diccionarios de proveedores se validan por separado con curl de verdad contra localhost y Chromium con rutas interceptadas.
Permiso y espacio simulan EACCES y ENOSPC en la primera escritura alcanzable. Las dos últimas columnas fuerzan fallos al guardar resultados dejando pasar escrituras de caché y capturas previas. En refresh se aíslan las escrituras sustituyendo el parser por datos mínimos y redirigiendo las tablas a temporales. Las inyecciones de red sí recorren el parser. La caché se calienta, se envejece y se comprueba su lectura. La tesela parcial es una imagen válida de 128×128 en lugar del tamaño pedido. En rutas con metadatos primero se entregan metadatos correctos. Las filas locales no consultan la red. gazetteer cost y los modos de ayuda no escriben ni consultan. refresh all recorre las tablas ensayadas por separado.
""")
print('|Ruta|200 vacío|HTML|Espera|429|JSON inválido para el servicio|Parcial|Antigua|Permiso|Espacio|Permiso destino|Espacio destino|')
print('|---|'+'---|'*len(modes))
for k in cases:
    def status(m):
        r=matrix.get((k,m))
        if not r:return '–'
        return 'E' if r['rc'] else 'A'
    print('|'+k+'|'+'|'.join(map(status,modes))+'|')
print()
for m in modes:
    x=[r for r in rows if r['mode']==m]
    print('-',m,len(x),'pruebas,',sum(bool(r['rc']) for r in x),'errores y',sum(not r['rc'] for r in x),'avisos')
for k in ('transport-'+v,'browser-'+v):
    x=read(k)
    assert len(x)==(64 if k.startswith('transport') else 42)
    assert all(r['ok'] if 'ok' in r else r['expected']==r['accepted'] for r in x)
    print('-',k,len(x),'controles independientes correctos')
