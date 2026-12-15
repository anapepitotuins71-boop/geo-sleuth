"""Publish measured counts only after all verification commands stop."""
from pathlib import Path
import collections,json,re,time
d=Path(__file__).resolve().parent
def read(k):return (d/k).read_text()
def harness(k):return json.loads(read(k+'/verificacion.json'))
def counts(k):return collections.Counter(r['status'] for r in harness(k)['results'])
stats={}
for when in ('antes','despues'):
    log=read('tests-'+when+'.log')
    tests=re.findall('^Ran (\\d+) tests?',log,re.M)
    assert 'FAILED' not in log and len(tests)==len(re.findall('^OK',log,re.M))
    stats[when]=sum(map(int,tests))
    assert all(t['ok'] for t in harness(when)['unit_tests'])
    assert stats[when]==sum(t['tests'] for t in harness(when)['unit_tests'])
    assert 'lint=0' in read('base-'+when+'.log') and 'packs=0' in read('base-'+when+'.log')
def record(k):
    c=counts(k)
    return f"{c['OK']} OK, {c['START']} arranques, {c['FAIL']} fallos, {c['SKIP']} omitidas"
bad=[r['id'] for r in harness('despues')['results'] if r['status']=='FAIL']
retry=[r['id'] for r in harness('despues')['results'] if 'passed on' in r.get('note','')]
log=read('base-despues.log')
doctor=re.search(r'^doctor=(\d+)',log,re.M)[1]
results=f'''## Medición final

Ejecuté §bash informes/astra/base.sh antes§ y §bash informes/astra/base.sh despues§. El [script](astra/base.sh) fija CLAUDE_SKILL_DIR y guarda cada salida. El resumen de §python3 informes/astra/resultados.py§ está en [resultados.log](astra/resultados.log). Se cuentan por separado los arranques que solo prueban ayuda o carga y las funciones ejercitadas.

|Prueba|Antes|Después|
|---|---|---|
|Todos los tests directos|[{stats['antes']} en 21 archivos](astra/tests-antes.log)|[{stats['despues']} en 26 archivos](astra/tests-despues.log)|
|Arnés pesado|[{record('antes')}](astra/antes/verificacion.json)|[{record('despues')}](astra/despues/verificacion.json)|
|Segundo pase de tests dentro del arnés|[{stats['antes']} OK](astra/verify-antes.log)|[{stats['despues']} OK](astra/verify-despues.log)|
|Regiones|[lint correcto](astra/lint-antes.log)|[lint correcto](astra/lint-despues.log)|
|Paquetes|[5/5](astra/packs-antes.log)|[5/5](astra/packs-despues.log)|
|Doctor con red|[salida 0 con aviso](astra/doctor-antes.log)|[salida {doctor}](astra/doctor-despues.log)|

**Estado del arnés final**. {'Fallaron ' + ', '.join(bad) if bad else 'No quedaron fallos'}. Pasaron al segundo intento automático {', '.join(retry) or 'cero comprobaciones'}. El pase aislado con §python3 tools/verify_tools.py --skip-unit --no-network --heavy --out-dir informes/astra/offline§ dio [{record('offline')}](astra/offline/verificacion.json). No sustituyo pruebas de red por simulaciones para contar éxitos.

El [diagnóstico independiente final](astra/doctor-despues.log) salió con código 1. Overpass devolvió curl 7 y ningún espejo confirmó la consulta. Esa sonda queda como “not done (no network)”. En la ejecución posterior del [arnés](astra/verify-despues.log) pasaron doctor y gazetteer.

La [primera repetición](astra/primera-repeticion/despues/verificacion.json) dio 42 OK, 4 arranques y 1 fallo de doctor. La sonda inicial de ese pase falló en Baidu y Overpass. El [reintento](astra/doctor-reintento.log) recuperó Baidu. §python3 informes/astra/overpass-check.py§ y §python3 informes/astra/overpass-bbox.py§ documentaron [curl 7, HTTP 200 con documento de error y HTTP 504](astra/overpass-check.log) y [errores de los espejos](astra/overpass-bbox.log). Conservé la sonda de estado y añadí una consulta pequeña sin fotos si falla. Solo un recuento positivo sin errores permite continuar con aviso. El [diagnóstico local](astra/doctor-local.log) se hizo sin sondas.

La [comparación de inventarios](astra/resultados.log) incluye los cambios del dueño. Los tres archivos de tests nuevos de esta sesión son test_service_integrity, test_extremes y test_osint. También añadí un test al módulo de medición. §bash informes/astra/compat.sh§ comprobó [Python 3.10 en la fase A](astra/compat-a.log), sin reinstalar Torch para esa pasada adicional. El [control de distribución](astra/distribution.log) comparó los bytes de los 35 scripts y abrió los tres ZIP sin errores.

## No verificado

- **Benchmark ciego**. 0 fotos generadas, 0 puntuadas. Aciertos por confianza y altas equivocadas sin dato. Al entrar en D ya no quedaban los 30 minutos exigidos por el reloj original. No se generó ni se consultó la clave. Los ensayos sintéticos no estiman precisión geográfica sobre fotos reales.
- **Reloj**. No se cumplieron cuatro horas continuas de trabajo, la cadencia de hitos durante la interrupción ni el límite de cierre de 260 minutos. Véase [progreso](astra-progreso.md).
- **Red**. Sondas o consultas interrumpidas sin respuesta aprovechable quedan como “not done (no network)” cuando falló la conexión. Un error HTTP es un servicio alcanzado sin resultado utilizable. Las pruebas no certifican cobertura, actualidad ni disponibilidad futura.
- **Modelos y plataformas**. Sin descargas deliberadas de pesos para inferencia. Las comprobaciones de ayuda, presets y tests locales no acreditan calidad de DINO, CLIP ni ejecución dentro de las aplicaciones externas. No se abrieron sesiones en ellas.
- **Límites de cobertura**. La matriz no agota todas las combinaciones de opciones, condiciones de carrera, proveedores ni cortes posibles. El hash detecta igualdad exacta. La independencia semántica requiere declarar el origen. Los husos próximos y la diferencia de miniatura son indicios. El filtro de horizonte puede abstenerse ante horizontes reales sin suficientes líneas.
- **Reserva**. Al superar ya el minuto 220 por la interrupción no se abrió una fase de mutaciones, revisión regional ni cuarta herramienta.

## Cola pendiente por valor

1. Ejecutar el benchmark 41 en una ventana nueva con red y tiempo suficiente. Congelar respuestas y medir especialmente las falsas altas antes de ajustar umbrales.
2. Contrastar controles de cámara con una segunda base cartográfica y registrar el datum para detectar desplazamientos compartidos.
3. Ampliar el corpus de horizontes con costas reales, fachadas inclinadas, pantallas y carreteras en pendiente. Separar precisión de las mediciones y tasa de abstención.
4. Vincular derivados recodificados con su original, medir si una coincidencia de archivo agrupa en exceso señales distintas y ensayar tableros trasladados entre máquinas.
5. Probar mutaciones sobre los módulos modificados y ampliar los controles de servicio con muestras truncadas de otros proveedores.
'''
text=read('informe-base.md').replace('@@BUGS@@',read('bugs.md')).replace('@@DOCS@@',read('informe-docs.md')).replace('@@RESULTS@@',results.replace('§',chr(96)))
text=text.replace('605 pruebas directas',f"{stats['despues']} pruebas directas")
text=text.replace('test-packs-v3.log','test-packs-v4.log').replace('build-packs-v3.log','build-packs-v4.log')
for target in re.findall(r'\]\(([^)#]+)',text):
    assert (d.parent/target).exists(),target
assert read('repro-validated.log').count('\nOK')==61
(d.parent/'astra-informe.md').write_text(text)
print('published',len(text),'characters,',len(re.findall(r'\]\(',text)),'links checked')
