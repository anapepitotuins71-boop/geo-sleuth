"""Static inventory. Function reachability is checked separately by fault injection."""
import ast,sys
from pathlib import Path
for stem in 'osm poi gazetteer gsv baidu_pano tiles terrain revimg refresh'.split():
    f=Path('skills/orbis-terrae/scripts')/(stem+'.py')
    tree=ast.parse(f.read_text())
    print('##',stem)
    for fn in tree.body:
        if not isinstance(fn,(ast.FunctionDef,ast.AsyncFunctionDef)): continue
        for n in sorted(ast.walk(fn),key=lambda n:getattr(n,'lineno',0)):
            if not isinstance(n,ast.Call):continue
            call=ast.unparse(n.func)
            if call.split('.')[-1] in ('write_text','write_bytes','save','run','_post','_get','_curl','fetch_bytes','_fetch','_write','open','screenshot','goto','replace','urlopen','unlink','read_text','read_bytes','add_parser','mkdir','write','render','sheet','fetch','_fetch_all','read','request','load','_decode','near','near_bdmc','imwrite','dump','panos_around','tile_panos','find_relation','children','urban','also_children','elevations','DEM','sample','scan','_similar_sheet'):
                print(f'{n.lineno:4} {fn.name:24} {ast.unparse(n)[:120]}')
