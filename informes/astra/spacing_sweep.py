# /// script
# dependencies = ["pillow", "geographiclib"]
# ///
"""Compare cover thinning and arbitrary longitude origins against an unindexed solver."""
import sys, random, math, json, statistics, itertools
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'skills/orbis-terrae/scripts'))
from geographiclib.geodesic import Geodesic
import gsv,geo
rng=random.Random(236)
g=Geodesic(geo._R,0)
def direct(point,b,d):
    r=g.Direct(*point,b,d)
    return r['lat2'],r['lon2']
def run(lat,lon,spacing,trial):
    origin=(lat,lon)
    vals=[origin]+[direct(origin,rng.random()*360,rng.choice([.99999,1.00001,rng.random()*4])*spacing) for i in range(50)]
    pts=sorted([(str(i),la,lo) for i,(la,lo) in enumerate(vals)],key=lambda p:(p[1],p[2],p[0]))
    ref=[]
    for p in pts:
        if all(g.Inverse(*p[1:],*q[1:])['s12']>=spacing for q in ref):ref.append(p)
    s=min(p[1] for p in pts)
    n=max(p[1] for p in pts)
    w=min(p[2] for p in pts)
    e=max(p[2] for p in pts)
    assert e-w<1
    responses=iter([pts])
    gsv.tile_panos=lambda *args: next(responses,[])
    result,failed=gsv.panos_in_bbox(s,w,n,e,spacing,None,Path(),threads=1)
    return dict(lat=lat,lon=lon,trial=trial,spacing=spacing,expected=len(ref),got=len(result),ok=not failed and result==ref)
for lat,lon,spacing,t in itertools.product([-85,-81,-68,-45,-1,0,1,39,50,64,76,80,85],[-179.5,-4,0,179.5],[1,5,15,25,60,100],range(12)):
    print(json.dumps(run(lat,lon,spacing,t)),flush=True)
