"""Find current source and regression anchors so links survive later edits."""
from pathlib import Path
import ast,sys,re
d=Path(__file__).resolve().parent
skill=d.parents[1]/'skills/orbis-terrae'
# One row per failure mechanism, even where several routes were affected.
bugs=[
('alta','services','overpass_http_and_schema overpass_bad_cache overpass_partial_not_reused_silently','osm._post osm.run','Aceptaba JSON sin lista de elementos o con HTTP de error y reutilizaba resultados incompletos.','Exigir 2xx y esquema, reconsultar la caché inválida y avisar sin guardar parciales.'),
('alta','services','lookup_services_missing_schema unknown_poi_source','poi.search_osm poi.main','La forma de la respuesta y la lista de fuentes no se comprobaban. Un error tipográfico daba cero lugares.','Distinguir fuente fallida y fuente vacía, rechazar fuentes desconocidas.'),
('alta','transport','bad_coordinates_or_malformed_list','poi._coordinates poi.search_sug','Se aceptaban coordenadas imposibles o se descartaba toda una lista de formato erróneo.','Validar puntos y estructura antes de contar.'),
('alta','services','refresh_failed_replace refresh_preserves_previous_table','refresh._fetch refresh._write refresh.refresh','Una página de error o sin filas podía reemplazar tablas útiles.','Comprobar el origen y los datos antes de reemplazar con un temporal.'),
('alta','services','gsv_curl_error_even_with_body','gsv._curl','Se usaba el cuerpo aunque curl indicase transferencia fallida.','Propagar el fallo de transporte.'),
('alta','transport','gsv_corrupt_success_body coverage_corrupt_row_not_cached','gsv.near gsv._coverage_rows','Una supuesta respuesta correcta podía perder todas sus filas o ir a caché sin validación.','Comprobar estado y registros antes de devolverlos o guardarlos.'),
('alta','transport','baidu_error_despite_null_payload','baidu_pano.near_bdmc','El contenido nulo también se admitía con error del proveedor.','Comprobar error antes de ausencia de cobertura.'),
('alta','services','wrong_size_render wrong_size_tile incomplete_sheet','tiles._paste_tile tiles.sheet gsv.render baidu_pano.render','Una imagen parcial decodificable parecía una vista completa y bastaba una tesela para dar por buena una hoja.','Validar las dimensiones y advertir de los huecos.'),
('alta','transport','transparent_tile_and_panorama','_image.check_raster terrain._decode','Al convertir a RGB se perdía la transparencia que marcaba píxeles ausentes.','Rechazar imágenes de servicio incompletas antes de medir.'),
('media','services','stale_cache_warns','_net.warn_stale','Se reutilizaban descargas antiguas sin indicarlo.','Avisar si la copia local supera 30 días. No data la escena.'),
('media','cache','render_cache_preserves_tenths','gsv.render baidu_pano.render','La URL usaba décimas y la clave redondeaba a grados.','Mantener la precisión de la consulta en las nuevas claves.'),
('media','cache','no_blank_polar_fetch polar_padding_separate_from_failures','tiles.fetch','Todas las filas podían quedar fuera de Mercator sin fallos contados.','Validar centro y separar relleno polar de teselas fallidas.'),
('media','cache','cover_spacing_is_in_metres','gsv.panos_in_bbox','La rejilla de proximidad daba el mismo ancho a un grado de longitud en todas las latitudes.','Dimensionar las celdas según el paralelo más estrecho.'),
('alta','services','revimg_unusable_page','revimg._checked revimg._watch_navigation','Una navegación fallida o sin contenido interpretable contaba como búsqueda.','Separar página inutilizable de hallazgo.'),
('alta','intake','failed_search_never_votes','intake._collect_rev','Las etiquetas de una búsqueda fallida podían votar.','Conservar el diagnóstico sin votos ni enlaces.'),
('media','shot','revimg_does_not_claim_previous_screenshot','revimg.run','Se enlazaba una captura antigua después de un error.','Solo declarar capturas nuevas o modificadas.'),
('alta','reuse','intake_reused_output_isolated error_page_cannot_supply_keyword_links','intake.main intake._collect_text','Un directorio reutilizado mezclaba recortes, votos, OCR y medidas de otras fotos.','Filtrar por escritura en la ejecución y por estado antes de enviar o interpretar.'),
('alta','reuse','board_ingest_failure_is_reported','intake.main','Se escribía que el tablero estaba actualizado antes de comprobarlo.','Comprobar init e ingest, informar de entrega parcial.'),
('alta','f3','isolated_transition_is_not_level_evidence','measure.cmd_survey intake._measure_lines','Una transición de color sin referencia independiente activaba cuatro distancias.','Exigir dos direcciones de fuga coherentes o fila explícita. Sin nivel, no_horizon y tabla vacía.'),
('alta','extremes','grid_and_cost mosaic_crosses_both_ways sheet_wrap','geo.grid_bounds gazetteer.cost tiles.grid_points','Un cruce de 0,02° se convertía en casi todo el mundo.','Desenvolver el extremo este y ajustar columnas XYZ en ambos sentidos.'),
('alta','urban','relation_crossing seat_near_date_line','gazetteer._rel_rows gazetteer.urban','Una ciudad que cruzaba 180° se centraba en Greenwich o se partía en dos bloques.','Calcular el centro y unir polígonos en longitudes continuas.'),
('alta','board-pose','board_crossing_extent coverage_cannot_exclude_other_hemisphere import_date_line','board._mid_lon board._clip board._inside','Al ordenar extremos de una caja se podía excluir la región opuesta.','Interpretar coherentemente el intervalo cruzado y recortar en esa rama.'),
('alta','sampling','osm_short_route osm_cluster_at_date_line osm_along terrain_short_route','osm._sample osm._cluster terrain._line_points','La interpolación lineal de longitud cruzaba el hemisferio incorrecto.','Interpolar por el arco corto y normalizar al salir.'),
('media','sampling','step_must_advance','osm._sample osm.cmd_along','Un paso no positivo impedía avanzar.','Rechazar pasos inválidos antes del bucle.'),
('alta','sampling','dem_does_not_extrapolate xyz_fetch_wrap unsupported_terrain_box_rejected','terrain._fetch_all terrain._cmd_scan','El DEM podía reutilizar un borde fuera de cobertura o pedir una columna inexistente.','Marcar muestras ausentes, ajustar XYZ y pedir dividir las cajas no admitidas.'),
('alta','extremes','compass_offsets_and_seconds pos_timestamp_not_truncated','sun._local_time sun.cmd_compass','Se recortaban segundos y desfase UTC. Dos instantes equivalentes daban direcciones separadas 43,6°.','Convertir el instante completo a UTC.'),
('alta','overlay','overlay_tracks_a_local_day','sun.cmd_overlay','El día civil del gráfico duraba siempre 24 horas.','Usar medianoches locales consecutivas al cambiar la hora.'),
('alta','zenith','near_zenith_direction_methods','sun.cmd_compass sun.cmd_facing sun.cmd_reflect _timeclues.sun_check','Un segundo podía invertir el acimut cerca del cenit.','Omitir las inferencias direccionales desde 89,5° y las sombras nocturnas.'),
('alta','board-pose','nonzero_fixed_roll','pose.solve pose._fit_at','Al fijar el giro se sustituía por cero.','Conservar el valor inicial tanto en solve como en check.'),
('alta','board-pose','duplicate_names_do_not_overwrite_diagnostics swapped_controls_warning_in_saved_solution','pose._control_names pose.solve','Los nombres repetidos pisaban residuos y el aviso por mal ajuste no acompañaba al JSON.','Exigir nombres únicos y guardar la advertencia.'),
('alta','robust','no_robust_exclusion_without_redundancy invalid_candidate_does_not_get_a_robust_score','pose.check pose._fit_at','Sin redundancia se llamaba robusto al ajuste completo. Un control detrás de la cámara generaba NaN y puntuación de exclusión.','Descartar ajustes no físicos y devolver null con aviso sin contraste válido.'),
('media','robust','noise_requires_physical_units','pose.solve pose.check','El error negativo del mapa anulaba el ruido y un sigma no finito invalidaba la comparación.','Validar incertidumbres y explicitar el sesgo común no simulado.'),
('alta','py310','','measure.cmd_survey','Una cadena formateada anidada impedía importar measure con Python 3.10.','Formatear la lista por separado.'),
('media','compat','pos_timestamp_not_truncated','sun._local_time','Python 3.10 no reconocía fracciones de un solo dígito.','Normalizar fracciones a microsegundos antes de interpretar el instante.'),
('alta','truncated','refresh_truncated_document_with_parsed_rows','refresh.refresh','Media página HTML aún aportaba 235 de 496 matrículas y 162 de 353 prefijos.','Rechazar documentos HTML sin cierre antes de reemplazar tablas.'),
('alta','osint','bad_offset_minutes','_timeclues.parse_offset','+01:99 se convertía en 159 minutos.','Rechazar minutos de desfase fuera del intervalo 0–59.'),
('alta','exif','impossible_gps_time','_timeclues.gps_utc','42:91:00 se normalizaba al día siguiente como hora GPS.','Comprobar el intervalo de horas, minutos y segundos.'),
('alta','search','empty_file_never_releases_city','board._city_release','Una lectura con archivo vacío permitía emitir el centro de una ciudad.','Exigir un archivo legible con contenido.'),
('media','mirror','doctor_checks_mirrors_after_status_failure','doctor.probe','La sonda de estado fallida bastaba para declarar caído Overpass aunque un intérprete alternativo respondiera.','Comprobar un recuento acotado y conservar el aviso del servidor original. Si no responde ninguno, mantener el fallo.'),
]
def anchor(name):
    module,fun=name.split('.')
    path=skill/'scripts'/(module+'.py')
    n=next(n.lineno for n in ast.walk(ast.parse(path.read_text())) if isinstance(n,(ast.FunctionDef,ast.AsyncFunctionDef)) and n.name==fun)
    return f'[{path.name}:{n}](../skills/orbis-terrae/scripts/{path.name}#L{n})'
refs={}
for f in ('test_extremes','test_measure','test_service_integrity','test_osint'):
    path=skill/'tests'/(f+'.py')
    for node in ast.parse(path.read_text()).body:
        if isinstance(node,ast.ClassDef):
            for m in node.body:
                if isinstance(m,ast.FunctionDef) and m.name.startswith('test_'):
                    refs[m.name[5:]]=(f,node.name,m.name)
commands=[]
print('|ID|Gravedad|Rojo|Causa y ubicación actual|Arreglo|Prueba|\n|---|---|---|---|---|---|')
for i,(sev,red,tests,locations,why,fix) in enumerate(bugs,1):
    log='red-'+red+'.log' if red!='compat' else 'compat-despues.log'
    text=(d/log).read_text()
    case=f'A{i:02}'
    method=[]
    if not tests:
        assert 'SyntaxError' in text
        commands.append((case,'uv run --python 3.10 skills/orbis-terrae/tests/test_measure.py'))
        method.append('test_measure.py (3.10)')
    for t in tests.split():
        name,cls,fun=refs[t]
        assert fun in text, (case,fun)
        ver=' --python 3.10' if red=='compat' else ''
        commands.append((case,f'uv run{ver} skills/orbis-terrae/tests/{name}.py {cls}.{fun}'))
        method.append(f'`{fun}`')
    print('|'+ '|'.join([case,sev,f'[{red}](astra/{log})',' '.join(map(anchor,locations.split()))+'. '+why,fix,' '.join(method)])+'|')
(d/'repro-tests.sh').write_text('set -eu\n'+''.join(f'echo "{case} {cmd}"\n{cmd}\n' for case,cmd in commands))
