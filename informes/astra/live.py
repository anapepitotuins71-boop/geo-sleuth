# /// script
# dependencies = ["pillow", "numpy"]
# ///
"""Small positive controls at the same public landmark used by verify_tools."""
from pathlib import Path
import tempfile,sys,json
sys.path.insert(0,str(Path("skills/orbis-terrae/scripts").resolve()))
import gsv,terrain,tiles,poi,baidu_pano
def run():
    coords=(40.4155,-3.7074)
    results={}
    def probe(name,fn):
        try:
            v=fn()
            print(name, v, flush=True)
            results[name]=True
            return v
        except Exception as e:
            print(name, type(e).__name__,str(e)[:200],flush=True)
            results[name]=False
    with tempfile.TemporaryDirectory() as d:
        cache=Path(d)
        def near():
            p=gsv.near(*coords,60,None)
            assert p and p['id']
            return {k:p.get(k) for k in ('id','date','wgs')}
        p=probe('gsv.near',near)
        if p:
            probe('gsv.render',lambda:gsv.render(p['id'],90,0,90,640,480,None,cache,strict=True).size)
        x,y=gsv.geo.ll2px(17,*coords)
        probe('gsv.coverage',lambda:len(gsv.tile_panos(int(x//256),int(y//256),None,cache)))
        def cn():
            p=baidu_pano.near(39.9042,116.4074)
            assert p and p['id']
            return p['id']
        pid=probe('baidu.near',cn)
        if pid:
            probe('baidu.render',lambda:baidu_pano.render(pid,90,cache=cache,strict=True).size)
        def alt():
            x,y=gsv.geo.ll2px(13,*coords)
            data=terrain._fetch(13,int(x//256),int(y//256),cache,None)
            assert data is not None
            return float(data[int(y%256),int(x%256)])
        probe('terrain._fetch',alt)
        def satellite():
            data=tiles.fetch(coords,17,0,cache/'a.jpg','google',None,cache)
            assert data['failed_tiles']==0
            return data['size']
        probe('tiles.fetch',satellite)
        def geocode():
            r=poi.search_osm('Plaza Mayor','Madrid',3,None,'es')
            assert r
            return r[0]['wgs']
        probe('poi.osm',geocode)
    print(json.dumps(results))
run()
