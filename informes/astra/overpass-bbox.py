from pathlib import Path
import sys
sys.path.insert(0,str(Path('skills/orbis-terrae/scripts').resolve()))
import osm
for ep in osm.ENDPOINTS[1:]:
    data,why=osm._post(ep,'[out:json][timeout:12];node["amenity"](40.4159,-3.7055,40.4178,-3.7023);out count;',None,12)
    print(ep,str(data)[:580],why[:200],flush=True)
    if data: break
