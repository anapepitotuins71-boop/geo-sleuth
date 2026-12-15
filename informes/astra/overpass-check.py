from pathlib import Path
import sys
sys.path.insert(0,str(Path('skills/orbis-terrae/scripts').resolve()))
import osm
for ep in osm.ENDPOINTS:
    data,why=osm._post(ep,'[out:json][timeout:10];node(510141904);out ids;',None,10)
    print(ep,str(data)[:580],why[:200],flush=True)
